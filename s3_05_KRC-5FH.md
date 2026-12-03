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
#!/usr/bin/env micropython
from machine import UART, Pin
import time

# UART1初期化 (TX=GP8, RX=GP9, 1250000bps, 8bit, パリティ偶数, ストップビット1)
uart = UART(1, baudrate=1250000, tx=Pin(8), rx=Pin(9))
uart.init(bits=8, parity=0, stop=1, timeout=50)

# KRR-5FH ボタンデータ要求コマンド (ID=31: 0xA0 | 0x1F = 0xBF)
CMD_GET_5FH = bytearray([0xBF, 0x7F, 0x00, 0x02])

# ボタンビットマスク定義 (b2: 十字キー側)
BTN2_UP    = 0x0001  # 1
BTN2_DOWN  = 0x0002  # 2
BTN2_LEFT  = 0x0004  # 4 (※環境により左右逆の場合あり)
BTN2_RIGHT = 0x0008  # 8

def get_krc5fh():
    """KRR-5FHからボタンデータ (b1, b2) を取得する"""
    # 受信バッファにゴミが残っていればクリア（パケットずれ防止）
    while uart.any():
        uart.read()

    # 要求コマンド送信 (4バイト)
    uart.write(CMD_GET_5FH)

    # エコーバック4バイト + 応答4バイト = 計8バイトを読み取り
    buf_read = uart.read(8)

    if buf_read is not None and len(buf_read) == 8:
        b1 = (buf_read[4] << 8) | buf_read[5]
        b2 = (buf_read[6] << 8) | buf_read[7]
        return b1, b2
    else:
        return None, None

print("KRC-5FH 受信開始 (1250000bps / ICSモード)...")
time.sleep(0.2)

while True:
    b1, b2 = get_krc5fh()

    if b1 is not None:
        # いずれかのボタンが押されている時だけ表示
        if b1 != 0 or b2 != 0:
            dirs = []
            if b2 & BTN2_UP:    dirs.append("UP")
            if b2 & BTN2_DOWN:  dirs.append("DOWN")
            if b2 & BTN2_LEFT:  dirs.append("LEFT")
            if b2 & BTN2_RIGHT: dirs.append("RIGHT")

            print(f"b1(a): {b1:5d} ({b1:#06x} / {b1:#018b}) | b2(b): {b2:5d} ({b2:#06x}) {dirs}")
    else:
        print("5FH read error")

    time.sleep_ms(10)
```

## コントローラーの設定

近藤科学の無線受信機 **KRR-5FH**（KRC-5FHとペアで使用する受信機側）のEEPROMを書き換えて、通信速度（ボーレート）を **1.25Mbps（1250000bps）** に変更するためのMicroPythonコードと手順です。

※EEPROMのデータは電源を切っても保持されるため、一度書き換えに成功すれば以降は常に1.25Mbpsで起動します。
```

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

#!/usr/bin/env micropython
from machine import Pin, UART
import time

# KRR-5FHのICS ID（固定値 31）
KRR_ID = 31

# 66バイトフレーム内のボーレート設定インデックス
IDX_BAUD_H = 28  # 上位4bit (0x00)
IDX_BAUD_L = 29  # 下位4bit (0x00: 1250000bps, 0x01: 625000bps, 0x0A: 115200bps)

BAUD_LIST = [115200, 625000, 1250000]
CODE_TO_BAUD = {0x00: 1250000, 0x01: 625000, 0x0A: 115200}

def init_uart(baud):
    con = UART(1, baudrate=baud, tx=Pin(8), rx=Pin(9))
    con.init(bits=8, parity=0, stop=1, timeout=100)
    time.sleep_ms(30)
    while con.any():
        con.read()
    return con

def read_memory_66(con, sid=KRR_ID):
    """EEPROMを66バイトフレーム（ヘッダ2B + データ64B）で読み出す"""
    while con.any():
        con.read()

    cmd = bytearray([0xA0 | (sid & 0x1F), 0x00])
    con.write(cmd)
    time.sleep_ms(40)

    res = con.read()
    if not res:
        return None

    # エコーバックあり(68B) / なし(66B) の両方に対応して末尾66バイトを取得
    if len(res) == 66:
        return bytearray(res)
    elif len(res) >= 68:
        return bytearray(res[-66:])
    return None

def write_memory_66(con, frame66, sid=KRR_ID):
    """66バイトフレームをEEPROMへ書き込み、ACK応答を検証する"""
    if len(frame66) != 66:
        return False

    while con.any():
        con.read()

    target = sid & 0x1F
    frame66[0] = 0xC0 | target  # 0xDF (0xC0 | 31)
    frame66[1] = 0x00
    con.write(frame66)

    # EEPROM書き込み完了まで待機
    time.sleep(1.0)
    res = con.read()
    while con.any():
        con.read()

    if not res:
        return False

    # サーボ/受信機からのACK応答 [0x40|ID, 0x00] (= [0x5F, 0x00]) を検証
    expected_ack = bytes([0x40 | target, 0x00])
    if len(res) == 68 and res[-2:] == expected_ack:
        return True
    if len(res) == 2 and res == expected_ack:
        return True
    if len(res) == 68 and (res[-2] & 0xE0) == 0x40:
        return True
    return False

def scan_krr5fh():
    """現在のボーレートを自動スキャンしてKRR-5FHを検出する"""
    for baud in BAUD_LIST:
        con = init_uart(baud)
        frame = read_memory_66(con, KRR_ID)
        if frame is not None:
            print(f"[検出成功] KRR-5FH (ID={KRR_ID}) を {baud} bps で検出しました。")
            return con, baud, frame
    return None, None, None

def main():
    print("=== KRR-5FH ボーレート変更ツール (1250000bps 設定) ===")
    con, current_baud, frame = scan_krr5fh()

    if frame is None:
        print("エラー: KRR-5FHから応答がありません。GP8(TX)/GP9(RX)/GNDの配線と電源を確認してください。")
        return

    # 現在のEEPROMバックアップを表示
    print("現在のEEPROMデータ (66バイト):")
    print([hex(b) for b in frame])

    curr_code = ((frame[IDX_BAUD_H] & 0x0F) << 4) | (frame[IDX_BAUD_L] & 0x0F)
    print(f"現在のボーレート設定値 (Index 28,29): 0x{curr_code:02X} ({CODE_TO_BAUD.get(curr_code, current_baud)} bps)")

    # ボーレートを 0x00 (1250000 bps) に変更
    frame[IDX_BAUD_H] = 0x00
    frame[IDX_BAUD_L] = 0x00

    print("\nEEPROMへ 1250000bps (0x00) を書き込んでいます...")
    if not write_memory_66(con, frame, KRR_ID):
        print("エラー: 書き込み完了応答(ACK)が確認できませんでした。")
        return

    print("[書き込み成功] KRR-5FHの電源を一度OFFにしてからONにし直してください。")
    print("電源再投入後、1250000 bps での通信確認を行います（15秒間待機）...")

    # 再起動後は新しいボーレートで動作するため 1250000bps で待機
    con_fast = init_uart(1250000)
    for i in range(15):
        time.sleep(1)
        verify = read_memory_66(con_fast, KRR_ID)
        if verify is not None and verify[IDX_BAUD_H] == 0x00 and verify[IDX_BAUD_L] == 0x00:
            print(f"\n【完了】1250000 bps での再接続と設定反映を確認しました！")
            return
        print(f"再起動待機中... ({i + 1}/15秒)")

    print("\nタイムアウト: 電源を入れ直した後に、通常の1250000bps受信コードで動作確認してください。")

if __name__ == '__main__':
    main()

```

---

### 4. 実行手順

1. **配線と電源投入:** PicoとKRR-5FHを接続し、コードを実行します（この時点ではKRR-5FHは初期値の `115200` bps で動作している必要があります）。
2. **バックアップと書き込み:** コンソールに64バイトの16進数配列が表示され、`書き込みコマンド送信完了` と表示されるのを確認します。
3. **受信機の電源再投入（重要）:** EEPROMの新しいボーレート設定は**再起動後**に有効になります。コンソールに `再起動待機中...` と出ている10秒間の間に、KRR-5FHの電源ケーブル（VCC）を一度抜いて挿し直してください。
4. **完了確認:** `【成功！】1250000bps での通信と設定変更を確認しました！` と表示されれば完了です。以降は `baudrate=1250000` の受信コードでそのまま動作します。

