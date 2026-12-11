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