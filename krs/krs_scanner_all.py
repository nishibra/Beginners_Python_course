from machine import Pin, UART
import time

# 探索するボーレート一覧
BAUD_LIST = [1250000, 1152000, 625000, 115200]

# EEPROM設定コードとボーレートの対応表
CODE_TO_BAUD = {
    0x00: 1250000,
    0x01: 625000,
    0x02: 1152000,
    0x0A: 115200,
}

class KRSScanner:
    def __init__(self, uart_id=1, tx_pin=8, rx_pin=9):
        self.uart_id = uart_id
        self.tx_pin = tx_pin
        self.rx_pin = rx_pin
        self.uart = None

    def init_uart(self, baud):
        """指定のボーレートでUART1を再初期化する"""
        if self.uart is not None:
            try:
                self.uart.deinit()
            except Exception:
                pass
        self.uart = UART(
            self.uart_id,
            baudrate=baud,
            tx=Pin(self.tx_pin),
            rx=Pin(self.rx_pin),
            bits=8,
            parity=0,
            stop=1,
            timeout=50,
        )
        time.sleep_ms(20)
        self._clear_rx()

    def _clear_rx(self):
        while self.uart.any():
            self.uart.read()

    def read_eeprom_66(self, sid, baud):
        """指定IDのEEPROM（66バイトフレーム）を読み出す"""
        self._clear_rx()
        self.uart.write(bytearray([0xA0 | (sid & 0x1F), 0x00]))

        # 応答開始までの初動待機（115200bpsは転送時間が長いため余裕を持たせる）
        time.sleep_ms(12 if baud <= 115200 else 6)

        # 未接続IDはエコーバック(2B)または無応答(0B)のみなので即スキップ
        if self.uart.any() <= 2:
            self._clear_rx()
            return None

        buf = bytearray()
        deadline = time.ticks_add(time.ticks_ms(), 30)
        while time.ticks_diff(deadline, time.ticks_ms()) > 0:
            if self.uart.any():
                chunk = self.uart.read()
                if chunk:
                    buf.extend(chunk)
                if len(buf) >= 68:
                    break
            time.sleep_ms(1)

        # エコーバックなし(66B) / エコーバックあり(68B) の両方に対応
        if len(buf) == 66:
            frame = buf
        elif len(buf) >= 68:
            frame = buf[-66:]
        else:
            return None

        # システム識別コード (0x05, 0x0A) で正常なEEPROMフレームか判定
        if frame[2] != 0x05 or frame[3] != 0x0A:
            return None
        return frame

    def scan_all(self):
        print("=== KRS-3301 全ボーレート・全ID 自動スキャン ===")
        print(f"{'通信速度':<12} | {'ID':<4} | {'EEPROM速度設定':<15} | {'動作モード':<18} | {'通信I/F'}")
        print("-" * 74)

        total_found = 0

        for baud in BAUD_LIST:
            self.init_uart(baud)

            for sid in range(32):  # ID 0 〜 31
                frame = self.read_eeprom_66(sid, baud)
                if frame is None:
                    continue

                total_found += 1

                # EEPROM内のボーレート設定値 (idx 28:上位4bit, idx 29:下位4bit)
                baud_code = ((frame[28] & 0x0F) << 4) | (frame[29] & 0x0F)
                eeprom_baud = CODE_TO_BAUD.get(baud_code, f"不明(0x{baud_code:02X})")
                eeprom_baud_str = f"{eeprom_baud} bps" if isinstance(eeprom_baud, int) else eeprom_baud

                # 動作モード (idx 16 の bit0: 1=回転モード, 0=角度モード)
                is_wheel = bool(frame[16] & 0x01)
                mode_str = "回転モード (Wheel)" if is_wheel else "角度モード (Angle)"

                # 通信I/F (idx 17: 0x0E=シリアル, 0x06=PWM)
                if_code = frame[17]
                if_str = "シリアル" if if_code == 0x0E else (f"PWM(0x{if_code:02X})" if if_code == 0x06 else f"0x{if_code:02X}")

                print(f"{baud:<12} | {sid:<4} | {eeprom_baud_str:<15} | {mode_str:<18} | {if_str}")

        print("-" * 74)
        print(f"合計検出台数: {total_found} 台")

if __name__ == "__main__":
    scanner = KRSScanner(uart_id=1, tx_pin=8, rx_pin=9)
    scanner.scan_all()