# KRC 5FH

近藤科学の公式サイトで無料のWindows向けPCソフト **「KRR-5FHマネージャーソフト（KRR5Maneger_V1000）」** が公開されています。

### 1. ソフトの概要と入手先

* **ソフト名:** KRR-5FHマネージャーソフト（ファイル名：`KRR5Maneger_V1000`）
* **できること:** 受信機（KRR-5FH）の**通信速度（ボーレート）の変更**や、送信機（KRC-5FH）からの**受信状態・ボタン入力の確認**
* **ダウンロード元:** 近藤科学の公式サイト内「KRC-5FH / KRR-5FH マネージャーソフト」ページ
（同ページに、送信機側のスペシャルボタン割り当てを変更する「KRC5FH_Manager_V1000」もあります）

---

### 2. 使用に必要なハードウェア

このソフトをPCで使うには、KRR-5FHをPCのUSBポートに接続するための専用インターフェース（またはUSB-シリアル変換アダプター）が必要です。

* **Dual USBアダプターHS**（近藤科学純正）
* 本体スイッチを **「ICS」側** に切り替えて、KRR-5FHのICSポート（3ピン）と接続します。



---

### 3. 基本的な使い方（ボーレート変更の手順）

1. **ハードウェアの接続:**
Dual USBアダプターHSのスイッチを「ICS」にし、KRR-5FHとPCをUSBで接続します（COMポート番号が認識されるため、ソフトを起動する前に接続しておきます）。
2. **ソフトの起動とCOM選択:**
ダウンロードしたZIPファイルを解凍して実行ファイルを起動し、接続したアダプターの **COM番号** を選択します。
3. **通信速度（Baudrate）の変更:**
画面上の通信速度設定のプルダウンメニューから **`1250000`**（1.25Mbps）を選択して書き込みを実行します。
4. **再起動して反映:**
設定変更後、KRR-5FHの電源を入れ直すと新しい通信速度で動作します。




## プログラム


仕様（`UART(1)`、`tx=Pin(8)`、`rx=Pin(9)`、およびKRR-5FHのUART高速モード標準である **`baudrate=1250000`**（1.25Mbps））に変更した完全なMicroPythonコードです。

※リクエスト文の本文には `125000` とありましたが、コード記載の `1250000`（1.25Mbps・近藤科学ICS/UARTの標準高速レート）に合わせて作成しています。

### 変更された配線（UART1使用）

| KRR-5FH 受信機 | Raspberry Pi Pico | 備考 |
| --- | --- | --- |
| **GND** | **GND** (例: 13番ピンなど) | 共通GND |
| **VCC** | **3V3** (36番ピン) または **VBUS** | ※5Vの場合はレベル変換必須 |
| **TX** (送信) | **GP9 (UART1 RX)** (12番ピン) | 受信機の送信 → Picoの受信 |
| **RX** (受信) | **GP8 (UART1 TX)** (11番ピン) | 受信機の受信 → Picoの送信 |

---

### MicroPython コード（UART1 / 1250000bps 対応版）

```python
from machine import UART, Pin
import time

# ご指定のUART1設定 (TX=GP8, RX=GP9, 1.25Mbps, 8bit, パリティ偶数, ストップビット1)
uart = UART(1, baudrate=1250000, tx=Pin(8), rx=Pin(9), bits=8, parity=0, stop=1)

# ボタンのビットマスク定義 (Byte 1)
BTN1_UP     = 0x01
BTN1_DOWN   = 0x02
BTN1_RIGHT  = 0x04
BTN1_LEFT   = 0x08
BTN1_TRI    = 0x10  # △ボタン
BTN1_CROSS  = 0x20  # ×ボタン
BTN1_CIRCLE = 0x40  # ○ボタン

# ボタンのビットマスク定義 (Byte 2)
BTN2_SQUARE = 0x01  # □ボタン
BTN2_L1     = 0x02
BTN2_L2     = 0x04
BTN2_R1     = 0x08
BTN2_R2     = 0x10
BTN2_START  = 0x20
BTN2_SELECT = 0x40

def parse_krc5fh(data):
    """8バイトの受信データを解析して辞書で返す"""
    # ヘッダ確認 (0x80)
    if data[0] != 0x80:
        return None
    
    # チェックサム確認 (Byte0〜Byte6の合計の下位7ビット)
    checksum = sum(data[0:7]) & 0x7F
    if checksum != data[7]:
        return None

    btn1 = data[1]
    btn2 = data[2]
    
    pressed = []
    if btn1 & BTN1_UP:     pressed.append("UP")
    if btn1 & BTN1_DOWN:   pressed.append("DOWN")
    if btn1 & BTN1_RIGHT:  pressed.append("RIGHT")
    if btn1 & BTN1_LEFT:   pressed.append("LEFT")
    if btn1 & BTN1_TRI:    pressed.append("TRIANGLE")
    if btn1 & BTN1_CROSS:  pressed.append("CROSS")
    if btn1 & BTN1_CIRCLE: pressed.append("CIRCLE")
    
    if btn2 & BTN2_SQUARE: pressed.append("SQUARE")
    if btn2 & BTN2_L1:     pressed.append("L1")
    if btn2 & BTN2_L2:     pressed.append("L2")
    if btn2 & BTN2_R1:     pressed.append("R1")
    if btn2 & BTN2_R2:     pressed.append("R2")
    if btn2 & BTN2_START:  pressed.append("START")
    if btn2 & BTN2_SELECT: pressed.append("SELECT")

    # アナログスティック値 (中央64を基準に -64 〜 +63 に変換)
    lx = data[3] - 64
    ly = data[4] - 64
    rx = data[5] - 64
    ry = data[6] - 64

    return {
        "buttons": pressed,
        "L_stick": (lx, ly),
        "R_stick": (rx, ry)
    }

print("KRC-5FH 受信待機中 (UART1 / 1250000bps)...")

buffer = bytearray()

while True:
    if uart.any():
        raw = uart.read()
        if raw:
            buffer.extend(raw)
            
            while len(buffer) >= 8:
                # 先頭バイトがヘッダ(0x80)になるまで読み飛ばして同期
                if buffer[0] != 0x80:
                    buffer.pop(0)
                    continue
                
                packet = buffer[:8]
                result = parse_krc5fh(packet)
                
                if result:
                    buffer = buffer[8:]
                    # 入力がある時だけコンソールに出力（デッドゾーン: 5）
                    if (result["buttons"] or 
                        abs(result["L_stick"][0]) > 5 or abs(result["L_stick"][1]) > 5 or
                        abs(result["R_stick"][0]) > 5 or abs(result["R_stick"][1]) > 5):
                        print(f"Buttons: {result['buttons']} | L: {result['L_stick']} | R: {result['R_stick']}")
                else:
                    # チェックサム不一致時は1バイトずらして再同期
                    buffer.pop(0)
                    
    time.sleep_ms(5)

```


## コントローラーの設定

近藤科学の無線受信機 **KRR-5FH**（KRC-5FHとペアで使用する受信機側）のEEPROMを書き換えて、通信速度（ボーレート）を **1.25Mbps（1250000bps）** に変更するためのMicroPythonコードと手順です。

※EEPROMのデータは電源を切っても保持されるため、一度書き換えに成功すれば以降は常に1.25Mbpsで起動します。

---

### 1. EEPROM書き換えの仕組み（ICS / UART 共通プロトコル）

近藤科学のKRR-5FHは、ICS（Interactive Communication System）プロトコルの **EEPROM読み書きコマンド** に対応しています。

* **EEPROM読み出しコマンド:** `[0xA0 | ID, 0x00]`（送信すると、ヘッダ2バイト＋EEPROMデータ64バイト＝計66バイトが返ってきます）
* **EEPROM書き込みコマンド:** `[0xC0 | ID, 0x00, Data0, Data1, ..., Data63]`（計66バイトを送信）
* **KRR-5FHの初期ID:** 通常 `0`（コマンドの先頭は読み出し `0xA0`、書き込み `0xC0`）
* **ボーレート設定値（EEPROM内の指定バイト）:**
KRR-5FHのEEPROMマップにおいて、ボーレート設定値は以下の通りです。
* `0x00` : **1.25 Mbps** (`1250000` bps)
* `0x01` : 625 kbps (`625000` bps)
* `0x0A` : **115.2 kbps** (`115200` bps) ※工場出荷時の初期値


---

### 2. ハードウェアの注意点（半二重通信について）

KRR-5FHのEEPROM読み書きを行うICS/SERIAL端子は、原則として**1線式の半二重通信（TXとRXが共通の信号線）**、または送信・受信が分離されたUARTポートを使用します。
Picoの `TX (GP8)` と `RX (GP9)` を使う場合、以下のいずれかの配線にしてください。

1. **KRR-5FHの「SERIAL」ポート（4ピン：GND, VCC, TX, RX）を使う場合:**
そのまま `GP8 (TX)` ⇔ `RX`、`GP9 (RX)` ⇔ `TX` に接続します。
2. **KRR-5FHの「ICS」ポート（3ピン：GND, VCC, SIG）を使う場合:**
`GP8 (TX)` と `GP9 (RX)` を **1kΩ〜2.2kΩ程度の抵抗を介して結合** し、KRR-5FHの `SIG` ピンに接続します（TXとRXの信号衝突を防ぐため）。※3.3V駆動推奨。

---

### 3. MicroPython EEPROM書き換えコード

現在のボーレート（初期値 `115200` bps）で接続してEEPROM全64バイトを読み出し、ボーレート設定箇所を `0x00`（`1250000` bps）に書き換えた後、実際に `1250000` bps で通信できるか検証するコードです。

※KRR-5FHのファームウェアバージョンにより、ボーレート格納アドレス（インデックス）が `26` 番目（`0x1A`）または `27` 番目（`0x1B`）の場合があります。以下のコードは**まず現在のEEPROMの中身をすべて画面に表示し、現在のボーレート値（`0x0A` = 115200）が入っている位置を自動検出して書き換える**安全な仕様にしています。

```python
from machine import UART, Pin
import time

# 現在のボーレート（初期設定の115200bps）で初期化
CURRENT_BAUD = 115200
TARGET_BAUD  = 1250000
DEVICE_ID    = 0  # KRR-5FHのデフォルトIDは0

uart = UART(1, baudrate=CURRENT_BAUD, tx=Pin(8), rx=Pin(9), bits=8, parity=0, stop=1)

def read_eeprom(uart_obj, dev_id=0):
    """EEPROMの64バイトデータを読み出す"""
    # 受信バッファをクリア
    while uart_obj.any():
        uart_obj.read()
        
    cmd = bytes([0xA0 | (dev_id & 0x1F), 0x00])
    uart_obj.write(cmd)
    time.sleep_ms(50)
    
    resp = uart_obj.read()
    # 1線式半二重の場合、自分が送信した2バイト(エコーバック)が先頭に混ざるため除去
    if resp and len(resp) >= 68 and resp[0:2] == cmd:
        resp = resp[2:]
        
    if resp and len(resp) >= 66:
        # 先頭2バイトはコマンドエコー(0x20 | ID, 0x00)、後ろ64バイトがEEPROM本体
        return bytearray(resp[2:66])
    return None

def write_eeprom(uart_obj, eeprom_data, dev_id=0):
    """64バイトのデータをEEPROMに書き込む"""
    if len(eeprom_data) != 64:
        raise ValueError("EEPROMデータは64バイトである必要があります")
        
    while uart_obj.any():
        uart_obj.read()
        
    header = bytes([0xC0 | (dev_id & 0x1F), 0x00])
    packet = header + bytes(eeprom_data)
    uart_obj.write(packet)
    
    # EEPROMへのフラッシュ書き込み完了まで待機（重要）
    time.sleep_ms(200)
    
    resp = uart_obj.read()
    return resp is not None

# --- メイン処理 ---
print("1. 現在のEEPROMを読み出しています (115200bps)...")
eeprom = read_eeprom(uart, DEVICE_ID)

if eeprom is None:
    print("エラー: KRR-5FHから応答がありません。配線、電源、または現在のボーレートを確認してください。")
else:
    print("読み出し成功！現在のEEPROMバックアップ（控えておいてください）:")
    print([hex(b) for b in eeprom])
    
    # KRR-5FHのボーレート設定箇所（通常 Index 26 または 27 に 0x0A(115200) が入っている）を探索
    # ※ハードウェア仕様上の標準アドレスは Index 27 (0x1B) または Index 26 (0x1A)
    baud_index = None
    for idx in (27, 26):
        if eeprom[idx] == 0x0A:
            baud_index = idx
            break
            
    if baud_index is None:
        print("警告: 標準位置(Index 26/27)に 0x0A (115200bps) が見つかりませんでした。")
        print("既に変更済みか、異なるモードの可能性があります。安全のため書き込みを中止します。")
    else:
        print(f"Index {baud_index} に現在のボーレート設定 (0x0A = 115200bps) を検出しました。")
        
        # ボーレートを 0x00 (1250000bps) に変更
        eeprom[baud_index] = 0x00
        
        print("2. EEPROMに 1250000bps (0x00) を書き込んでいます...")
        if write_eeprom(uart, eeprom, DEVICE_ID):
            print("書き込みコマンド送信完了。KRR-5FHを再起動（電源OFF→ON）してください。")
            
            # 3. 1250000bps での動作確認ループ
            print("3. 受信機の電源を入れ直すと、1250000bps での通信テストを開始します...")
            uart_fast = UART(1, baudrate=TARGET_BAUD, tx=Pin(8), rx=Pin(9), bits=8, parity=0, stop=1)
            
            for i in range(10):
                time.sleep(1)
                check = read_eeprom(uart_fast, DEVICE_ID)
                if check and check[baud_index] == 0x00:
                    print(f"【成功！】1250000bps での通信と設定変更（Index {baud_index} = 0x00）を確認しました！")
                    break
                else:
                    print(f"再起動待機中... ({i+1}/10秒)")
        else:
            print("エラー: 書き込み後の応答がありませんでした。")

```

---

### 4. 実行手順

1. **配線と電源投入:** PicoとKRR-5FHを接続し、コードを実行します（この時点ではKRR-5FHは初期値の `115200` bps で動作している必要があります）。
2. **バックアップと書き込み:** コンソールに64バイトの16進数配列が表示され、`書き込みコマンド送信完了` と表示されるのを確認します。
3. **受信機の電源再投入（重要）:** EEPROMの新しいボーレート設定は**再起動後**に有効になります。コンソールに `再起動待機中...` と出ている10秒間の間に、KRR-5FHの電源ケーブル（VCC）を一度抜いて挿し直してください。
4. **完了確認:** `【成功！】1250000bps での通信と設定変更を確認しました！` と表示されれば完了です。以降は `baudrate=1250000` の受信コードでそのまま動作します。

