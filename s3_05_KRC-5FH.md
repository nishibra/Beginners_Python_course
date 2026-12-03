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

通信テストプログラム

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

現在のボーレートで接続してEEPROM全64バイトを読み出し、ボーレート設定箇所を `0x00`（`1250000` bps）に書き換えるコードです。

```python
#!/usr/bin/env micropython
from machine import Pin, UART
import time


class KRR5FHBaudChanger:
    # KRR-5FH 対応ボーレートとEEPROM設定コード
    BAUD_OPTIONS = {
        "1": (115200,  0x0A),
        "2": (625000,  0x01),
        "3": (1250000, 0x00),
    }
    CODE_TO_BAUD = {
        0x0A: 115200,
        0x01: 625000,
        0x00: 1250000,
    }
    SCAN_BAUDS = [1250000, 625000, 115200]

    def __init__(self, uart_id=1, tx_pin=8, rx_pin=9):
        self.uart_id = uart_id
        self.tx_pin = tx_pin
        self.rx_pin = rx_pin
        self.con = None

    def init_uart(self, baud):
        """指定したボーレートでUARTを初期化する"""
        if self.con is not None:
            try:
                self.con.deinit()
            except Exception:
                pass
        self.con = UART(
            self.uart_id,
            baudrate=baud,
            tx=Pin(self.tx_pin),
            rx=Pin(self.rx_pin),
            bits=8,
            parity=0,
            stop=1,
            timeout=100,
        )
        time.sleep_ms(30)
        self._clear_rx()

    def _clear_rx(self):
        while self.con.any():
            self.con.read()

    def read_krr_eeprom(self, sid=31):
        """KRR-5FHのEEPROM（6バイトフレーム）を読み出す"""
        self._clear_rx()
        target = sid & 0x1F
        self.con.write(bytearray([0xA0 | target, 0x00]))
        time.sleep_ms(30)

        res = self.con.read()
        if not res:
            return None

        # エコーバックなし(6B) / エコーバックあり(8B) の両方に対応
        expected_hdr = bytes([0x20 | target, 0x00])
        if len(res) == 6 and res[0:2] == expected_hdr:
            return bytearray(res)
        elif len(res) == 8 and res[2:4] == expected_hdr:
            return bytearray(res[2:8])
        return None

    def write_krr_eeprom(self, frame6, sid=31):
        """KRR-5FHのEEPROM（6バイトフレーム）を書き込む"""
        if len(frame6) != 6:
            return False

        self._clear_rx()
        target = sid & 0x1F
        frame6[0] = 0xC0 | target  # 0xDF (0xC0 | 31)
        frame6[1] = 0x00
        self.con.write(frame6)

        # EEPROM書き込み完了待ち
        time.sleep_ms(300)
        res = self.con.read()
        self._clear_rx()

        if not res:
            return False

        # ACK応答 [0x40|ID, 0x00] (= [0x5F, 0x00]) を検証
        expected_ack = bytes([0x40 | target, 0x00])
        if len(res) == 2 and res == expected_ack:
            return True
        if len(res) == 8 and res[6:8] == expected_ack:
            return True
        return False

    def scan_krr5fh(self):
        """全ボーレートをスキャンして現在のボーレートとEEPROM内容を検出する"""
        for baud in self.SCAN_BAUDS:
            self.init_uart(baud)

            # まずIDスキャン(0xFF)でIDを特定（通常は31）
            self.con.write(bytearray([0xFF, 0x00, 0x00, 0x00]))
            time.sleep_ms(20)
            res = self.con.read()

            sid = 31
            if res:
                if len(res) == 1:
                    sid = res[0] & 0x1F
                elif len(res) == 5 and res[0:4] == b'\xff\x00\x00\x00':
                    sid = res[4] & 0x1F

            # KRR-5FHの6バイトEEPROMを読み出して確定
            frame = self.read_krr_eeprom(sid)
            if frame is not None:
                return sid, baud, frame

        return None, None, None


def main():
    tool = KRR5FHBaudChanger(uart_id=1, tx_pin=8, rx_pin=9)

    print("=== KRR-5FH（受信機）ボーレート自動検出＆変更ツール ===")
    print("KRR-5FHをスキャンしています...")

    sid, current_baud, frame = tool.scan_krr5fh()
    if frame is None:
        print("エラー: KRR-5FHから応答がありません。配線(GP8/GP9/GND)と電源を確認してください。")
        return

    curr_code = ((frame[2] & 0x0F) << 4) | (frame[3] & 0x0F)
    ee_id = ((frame[4] & 0x0F) << 4) | (frame[5] & 0x0F)

    print(f"\n[検出成功] KRR-5FH (ID: {sid} / EEPROM内ID: {ee_id})")
    print(f"現在のボーレート: {current_baud} bps (設定コード: 0x{curr_code:02X})")
    print(f"現在の生データ  : {[hex(b) for b in frame]}")

    print("\n変更先のボーレートを番号で選択してください:")
    print("  1: 115200 bps (標準)")
    print("  2: 625000 bps (中速)")
    print("  3: 1250000 bps (高速)")
    print("  q: キャンセル")

    choice = input("選択 >> ").strip().lower()
    if choice == "q":
        print("キャンセルしました。")
        return
    if choice not in tool.BAUD_OPTIONS:
        print("無効な選択です。終了します。")
        return

    target_baud, target_code = tool.BAUD_OPTIONS[choice]
    if target_baud == current_baud:
        print(f"すでに {target_baud} bps に設定されています。")
        return

    # ID(frame[4], frame[5])はそのまま維持し、ボーレート設定(frame[2], frame[3])のみ変更
    frame[2] = 0x00
    frame[3] = target_code

    print(f"\n{current_baud} bps -> {target_baud} bps (0x{target_code:02X}) を書き込んでいます...")
    if not tool.write_krr_eeprom(frame, sid):
        print("エラー: 書き込み完了応答(ACK)が確認できませんでした。")
        return

    # 再起動前のEEPROM内容読み出し確認（再起動までは旧ボーレートで動作）
    verify_pre = tool.read_krr_eeprom(sid)
    if verify_pre:
        print(f"[書き込み完了] EEPROM内容: {[hex(b) for b in verify_pre]}")

    print(f"\n★ KRR-5FHの電源を一度OFFにしてからONにし直してください。")
    print(f"電源再投入後、{target_baud} bps での通信確認を行います（15秒間待機）...")

    tool.init_uart(target_baud)
    for i in range(15):
        time.sleep(1)
        verify_post = tool.read_krr_eeprom(sid)
        if verify_post is not None and verify_post[3] == target_code:
            print(f"\n【完了】{target_baud} bps への変更と再起動後の通信を確認しました！")
            return
        print(f"再起動待機中... ({i + 1}/15秒)")

    print("\nタイムアウト: 電源を入れ直した後に再度このスクリプトを実行すると、新しいボーレートで検出されます。")


if __name__ == "__main__":
    main()

```
---

### 4. 実行手順

1. **配線と電源投入:** PicoとKRR-5FHを接続し、コードを実行します（この時点ではKRR-5FHは初期値の `115200` bps で動作している必要があります）。
2. **バックアップと書き込み:** コンソールに64バイトの16進数配列が表示され、`書き込みコマンド送信完了` と表示されるのを確認します。
3. **受信機の電源再投入（重要）:** EEPROMの新しいボーレート設定は**再起動後**に有効になります。コンソールに `再起動待機中...` と出ている10秒間の間に、KRR-5FHの電源ケーブル（VCC）を一度抜いて挿し直してください。
4. **完了確認:** `【成功！】1250000bps での通信と設定変更を確認しました！` と表示されれば完了です。以降は `baudrate=1250000` の受信コードでそのまま動作します。

