# Pico WのBLE（Bluetooth Low Energy）

Pico W（またはPico 2 W）とWindows PCを **BLE（Bluetooth Low Energy）** で接続して双方向通信（PCからのコマンド送信＋Picoからの状態通知）を行うための手順と完全なコードです。

ノートブックにある通り、Windows環境では `bleak` と `pygame` を同時にインポートするとスレッド競合エラーが発生するため、PC側のキーボード入力には **`msvcrt`** を使う構成にしています。

---

### 1. 事前準備（PC側）

コマンドプロンプト（またはPowerShell）を開き、`bleak` ライブラリをインストールします。

```bash
pip install bleak

```

---

### 2. Pico W側のコード（`main.py`）

Thonnyを使って、以下のコードをPico W本体に `main.py` という名前で保存・実行します。Nordic UART Service（NUS）のUUIDを使用し、PCからのコマンド受信と、内蔵温度センサー等のデータ通知（Notify）を行います。

```python
import bluetooth
import time
import ubinascii
from machine import ADC, Pin
from micropython import const

# BLEイベント定数
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)

# Nordic UART Service (NUS) UUID
_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX = (
    bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"),
    bluetooth.FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE,
)
_UART_RX = (
    bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"),
    bluetooth.FLAG_NOTIFY,
)
_UART_SERVICE = (_UART_UUID, (_UART_TX, _UART_RX))

class PicoBLE:
    def __init__(self, name="Pico-Robot"):
        self._name = name.encode()
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        self._ble.irq(self._irq)
        ((self._tx_handle, self._rx_handle),) = self._ble.gatts_register_services((_UART_SERVICE,))
        self._connections = set()
        self._led = Pin("LED", Pin.OUT)
        self._led.value(0)
        self._temp_sensor = ADC(4)
        self._pending_cmd = None
        self._advertise()

    def get_mac(self):
        mac_data = self._ble.config("mac")
        mac_bytes = mac_data[1] if isinstance(mac_data, tuple) else mac_data
        return ubinascii.hexlify(mac_bytes, ":").decode().upper()

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data
            self._connections.add(conn_handle)
            self._led.value(1)
            print("[BLE] PCが接続しました")
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data
            if conn_handle in self._connections:
                self._connections.remove(conn_handle)
            self._led.value(0)
            print("[BLE] PCが切断されました")
            self._advertise()
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, value_handle = data
            if value_handle == self._tx_handle:
                data_bytes = self._ble.gatts_read(self._tx_handle)
                cmd = data_bytes.decode().strip().lower()
                if cmd:
                    self._pending_cmd = cmd

    def _advertise(self):
        adv_data = bytearray(b"\x02\x01\x06") + bytearray([len(self._name) + 1, 0x09]) + self._name
        self._ble.gap_advertise(100000, adv_data)
        print(f"[BLE] 接続待機中... (Device: {self._name.decode()})")

    def send_data(self, msg):
        if not self._connections:
            return
        data = msg.encode()
        for conn_handle in self._connections:
            try:
                self._ble.gatts_notify(conn_handle, self._rx_handle, data)
            except Exception as e:
                print("[BLE] 送信エラー:", e)

    def read_temperature(self):
        adc_value = self._temp_sensor.read_u16()
        voltage = adc_value * (3.3 / 65535)
        temperature = 27 - (voltage - 0.706) / 0.001721
        return round(temperature, 1)

    def handle_command(self, cmd):
        print(f"[CMD] 受信: '{cmd}'")
        if cmd == "f":
            self.send_data("STAT:forward")
        elif cmd == "b":
            self.send_data("STAT:backward")
        elif cmd == "s":
            self.send_data("STAT:stop")
        elif cmd == "t":
            temp = self.read_temperature()
            self.send_data(f"TEMP:{temp}C")
        else:
            self.send_data(f"ERR:UNKNOWN({cmd})")

    def loop(self):
        print("Pico MAC Address:", self.get_mac())
        try:
            while True:
                if self._pending_cmd is not None:
                    cmd = self._pending_cmd
                    self._pending_cmd = None
                    self.handle_command(cmd)
                time.sleep_ms(10)
        except KeyboardInterrupt:
            print("終了します")
        finally:
            self._led.value(0)

if __name__ == "__main__":
    ble_dev = PicoBLE("Pico-Robot")
    ble_dev.loop()
```

[cite: 1, 3]

---

### 3. Windows PC側のコード（`pc_ble_control.py`）
パソコン上の任意のフォルダに `pc_ble_control.py` として保存します。デバイス名 `"Pico-Robot"` で自動検索し、もし見つからない場合はPico起動時に表示されるMACアドレスを指定して直接接続できます[cite: 1, 3]。

```python
import asyncio
import msvcrt
from bleak import BleakClient, BleakScanner

DEVICE_NAME = "Pico-Robot"
# 自動検索で見つからない場合は、Picoのコンソールに出るMACアドレスをここに入力
PICO_MAC_ADDRESS = None  # 例: "88:A2:9E:02:40:3A"

UART_TX_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
UART_RX_UUID = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"

def handle_rx(sender, data):
    print(f"\n[Pico応答] {data.decode().strip()}")

async def find_pico():
    if PICO_MAC_ADDRESS:
        return PICO_MAC_ADDRESS
    print(f"[BLE] '{DEVICE_NAME}' をスキャン中...")
    device = await BleakScanner.find_device_by_name(DEVICE_NAME, timeout=10.0)
    return device.address if device else None

async def main():
    address = await find_pico()
    if not address:
        print("[エラー] Picoが見つかりませんでした。電源やBluetooth設定を確認してください。")
        return

    print(f"[BLE] 接続中: {address} ...")
    try:
        async with BleakClient(address, timeout=15.0) as client:
            print("[BLE] 接続成功！")
            await client.start_notify(UART_RX_UUID, handle_rx)

            print("=" * 45)
            print("【操作キー】 f: 前進 | b: 後退 | s: 停止 | t: 温度取得 | q: 終了")
            print("=" * 45)

            while True:
                if msvcrt.kbhit():
                    key = msvcrt.getch().decode("utf-8", errors="ignore").lower()
                    if key == "q":
                        print("\n[BLE] 終了します。")
                        break
                    elif key in ("f", "b", "s", "t"):
                        await client.write_gatt_char(UART_TX_UUID, key.encode())
                        print(f"\n[送信] '{key}'")
                await asyncio.sleep(0.05)

            await client.stop_notify(UART_RX_UUID)
    except Exception as e:
        print(f"[エラー] 接続・通信に失敗しました: {e}")

if __name__ == "__main__":
    asyncio.run(main())
```

[cite: 1, 3]

---

### 4. 実行と動作確認の手順
<Steps>
<Step title="Pico W側を待機状態にする">
Thonnyで `main.py` を実行し、Shell画面に `[BLE] 接続待機中... (Device: Pico-Robot)` と表示され、基板上のLEDが消灯していることを確認します。
*Verification:* Shell画面にMACアドレスと待機メッセージが表示されていること。
</Step>
<Step subtitle="コマンドプロンプト / PowerShellを使用" title="Windows側でスクリプトを実行する">
ThonnyやIDLEのシェルではなく、**コマンドプロンプト**または**PowerShell**を開き、`pc_ble_control.py` のあるフォルダで `python pc_ble_control.py` を実行します（`msvcrt` はコンソールでのみ動作します）。
*Verification:* コマンドプロンプトに `[BLE] 接続成功！` と表示され、同時にPico基板上のLEDが**点灯**してThonnyに `[BLE] PCが接続しました` と出ること。
</Step>
<Step title="双方向通信をテストする">
コマンドプロンプトのウィンドウを選択した状態で `t` キーや `f` キーを押します。
*Verification:* コマンドプロンプトに `[Pico応答] TEMP:...C` や `[Pico応答] STAT:forward` と返ってくれば通信は成功です。
</Step>
</Steps>[cite: 1]

### 接続に失敗する場合のチェックポイント
* **Windowsの設定画面でペアリングしない：** イヤホンのようにWindowsのBluetooth設定からペアリングすると、逆に `bleak` から接続できなくなることがあります。そのままアプリ側からスキャン・接続してください。
* **タイムアウトする場合：** 近くにBluetooth機器が多い場合は、Windowsの「設定 → Bluetooth とデバイス」画面を一度開いた状態で実行すると見つかりやすくなります[cite: 1]。
* **他の端末と接続中になっていないか：** Pico基板のLEDがすでに点灯している場合は、スマホなど別の端末が掴んでいるため切断してください[cite: 1]。

<ElicitationsGroup message="次に進めたいステップや、うまくいかない点があれば選んでください：">
  <Elicitation label="KRSサーボと組み合わせたい" query="このBLEコードにKRS-3301サーボの制御処理を組み込む方法を教えてください。"/>
  <Elicitation label="見つからないエラーが出る" query="PCからスキャンしてもPico-Robotが見つからない時の対処法を教えてください。"/>
  <Elicitation label="ゲームパッドで操作したい" query="Windows環境でpygameとbleakの競合を避けてゲームパッド操作する方法を教えてください。"/>
</ElicitationsGroup>

<FollowUp label="Want me to add automatic reconnect or disconnect safety stop to this BLE code?" query="Yes, show me how to add a safety stop on disconnect and handle auto-reconnect in the Pico BLE code."/>

```
