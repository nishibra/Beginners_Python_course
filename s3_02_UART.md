# UART
**Raspberry Pi PicoのUART（ユーアート）**とは、マイコン（RP2040 / RP2350）が外部のデバイス（PC、GPSモジュール、Bluetoothモジュール、別のマイコンなど）と**1対1でシリアル通信を行うための機能**です。

正式名称は *Universal Asynchronous Receiver-Transmitter*（汎用非同期送受信機）で、クロック信号線を使わず、あらかじめ決めた通信速度（ボーレート）を頼りにデータを1ビットずつ順番に送受信します。

---

### PicoにおけるUARTの主な特徴

* **2つの独立したUART回路を搭載**
Picoのチップ内部には、**UART0** と **UART1** の2系統のハードウェアUARTが内蔵されています。それぞれ別の機器と同時に通信が可能です。
* **割り当て可能なピンが複数ある**
図の紫色のラベル（`UART0 TX` / `UART0 RX` など）が割り当て候補です。1つのUARTにつき複数のピン候補がありますが、実際に同時に使えるのはそれぞれ1ペア（TXとRXを1本ずつ）です。
* **UART0 の代表ピン:** GP0 (TX), GP1 (RX)
* **UART1 の代表ピン:** GP4 (TX), GP5 (RX)


* **電圧レベルは 3.3V**
PicoのGPIOは **3.3V専用** です。5V動作のArduinoや古いUSB-シリアル変換器と直結すると故障の原因になるため、レベル変換器（レベルシフタ）を挟む必要があります。

### 配線と通信の基本ルール

UARTで機器同士をつなぐ際は、以下の3つを合わせる必要があります。

| 項目 | 設定・つなぎ方のルール |
| --- | --- |
| **配線（クロス接続）** | Picoの **TX（送信）** ⇔ 相手の **RX（受信）**<br>

<br>Picoの **RX（受信）** ⇔ 相手の **TX（送信）**<br>

<br>Picoの **GND** ⇔ 相手の **GND**（基準電位を揃えるため必須） |
| **ボーレート（通信速度）** | `9600` や `115200` bps など、送受信側で完全に同じ数値に設定する |
| **データ形式** | 通常は「データ8ビット / パリティなし / ストップビット1（8N1）」を使用 |

https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTqFup7czFKehhmW7pfX9CJnQz1Xkgfn-N3Xeq6JRbV-j27kufKXn0BHWc&s=10

## MicroPythonでの基本的なコード例

Raspberry Pi Pico（MicroPython）で **KRS-3301** をシリアル制御する基本的なコード例と、それを **Windows PC** から操作・確認するための接続コードです。
---

### 1. Pico側（MicroPython）の基本コード

KRS-3301とシリアル通信（ICS 3.6）を行う最小構成のコードです（`UART1` / TX=GP8, RX=GP9, 115200bps, 偶数パリティ）。

```python
from machine import UART, Pin
import time

class KRS3301:
    def __init__(self, uart_id=1, tx_pin=8, rx_pin=9, baudrate=115200):
        # ICS 3.6仕様: 8bit, 偶数パリティ(parity=0), ストップビット1[cite: 4, 8]
        self.uart = UART(
            uart_id,
            baudrate=baudrate,
            tx=Pin(tx_pin),
            rx=Pin(rx_pin),
            bits=8,
            parity=0,
            stop=1,
            timeout=50
        )

    def set_position(self, servo_id, pos):
        """
        目標位置を設定し、現在位置を返す
        pos: 3500〜11500（中央は 7500、脱力は 0）
        """
        while self.uart.any():
            self.uart.read()

        # 送信パケット3バイト: [コマンド(0x80|ID), 位置上位7bit, 位置下位7bit]
        cmd = bytes([
            0x80 | (servo_id & 0x1F),
            (pos >> 7) & 0x7F,
            pos & 0x7F
        ])
        self.uart.write(cmd)
        time.sleep_ms(5)

        res = self.uart.read()
        if not res:
            return None

        # 1線式半二重のため、送信3バイトのエコーバックが含まれる場合は後ろ3バイトを取得
        if len(res) >= 6 and res[0:3] == cmd:
            res = res[3:]

        if len(res) >= 3:
            current_pos = ((res[1] & 0x7F) << 7) | (res[2] & 0x7F)
            return current_pos
        return None

# --- 単体動作テスト ---
if __name__ == "__main__":
    servo = KRS3301(uart_id=1, tx_pin=8, rx_pin=9, baudrate=115200)
    SERVO_ID = 0  # 出荷時初期IDは 0

    print("中央(7500)へ移動:", servo.set_position(SERVO_ID, 7500))
    time.sleep(1)
    print("右(9500)へ移動:", servo.set_position(SERVO_ID, 9500))
    time.sleep(1)
    print("左(5500)へ移動:", servo.set_position(SERVO_ID, 5500))
    time.sleep(1)
    print("脱力(0):", servo.set_position(SERVO_ID, 0))

```

---

### 2. Windows PCと「USBケーブル」で接続するコード

最もシンプルで確実に通信できる方法です。PicoのUSBシリアル（`sys.stdin` / `print`）を使って、Windows PCから数値やコマンドを送信します。

#### ① Pico側コード（`main.py` として保存）



※上記の `KRS3301` クラスと同じファイルに記述して保存してください。

```python
import sys
import select

servo = KRS3301(uart_id=1, tx_pin=8, rx_pin=9, baudrate=115200)
SERVO_ID = 0

poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

print("READY")

while True:
    # PCからのUSBシリアル受信をチェック
    if poll.poll(10):
        line = sys.stdin.readline().strip()
        if line:
            try:
                target_pos = int(line)  # 3500〜11500 または 0(脱力)
                cur = servo.set_position(SERVO_ID, target_pos)
                print(f"POS:{cur}")
            except ValueError:
                print("ERR:INVALID_NUMBER")

```

#### ② Windows PC側コード（Python）

事前に `pip install pyserial` を実行し、デバイスマネージャー等で確認したPicoのCOMポート（例: `COM14`）を指定します。※実行前にThonnyは閉じておきます。

```python
import time
import serial

PORT = "COM14"  # 環境に合わせて変更
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=1.0)
time.sleep(1.0)
ser.reset_input_buffer()

print(f"{PORT} に接続しました。")
print("目標位置を入力してください（例: 7500=中央, 5500〜9500=可動範囲, 0=脱力, q=終了）")

try:
    while True:
        val = input("目標位置 > ").strip()
        if val.lower() == "q":
            break
        if not val.isdigit():
            print("数値を入力してください。")
            continue

        # Picoへ改行付きで送信
        ser.write((val + "\n").encode("utf-8"))
        time.sleep(0.05)

        # Picoからの応答（現在位置）を表示
        while ser.in_waiting > 0:
            reply = ser.readline().decode("utf-8", errors="ignore").strip()
            if reply:
                print("Pico応答:", reply)
finally:
    ser.close()
    print("切断しました。")

```

---

### 3. （参考）Windows PCと「BLE（Bluetooth）」で無線接続する場合

Pico W / Pico 2 W を使って無線で操作したい場合は、`bleak` ライブラリを使用します。

* **事前準備:** `pip install bleak`


* **Windows特有の注意点:** Windows環境で `bleak` を使う際、`pygame` などのGUI系ライブラリを同時にインポートすると `Thread is configured for Windows GUI but callbacks are not working.` というスレッド競合エラーが発生するため、コンソール操作には標準の `msvcrt` や `input()` を使用してください。



```python
import asyncio
from bleak import BleakScanner, BleakClient

UART_TX_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
UART_RX_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"

def handle_rx(sender, data):
    print(f"\n[Picoからの受信]: {data.decode().strip()}")

async def main():
    print("Pico-Robot を検索中...")
    device = await BleakScanner.find_device_by_name("Pico-Robot")
    if not device:
        print("見つかりませんでした。")
        return

    async with BleakClient(device) as client:
        print("BLE接続成功！")
        await client.start_notify(UART_RX_UUID, handle_rx)

        while True:
            cmd = await asyncio.to_thread(input, "送信コマンド (7500 / 0 / q) > ")
            if cmd.strip().lower() == "q":
                break
            await client.write_gatt_char(UART_TX_UUID, (cmd.strip() + "\n").encode())

if __name__ == "__main__":
    asyncio.run(main())

```

（※BLE接続を使う場合は、Pico側の受信処理を `sys.stdin` ではなく `bluetooth.BLE()` の `_IRQ_GATTS_WRITE` イベントに置き換えて使用します。）

