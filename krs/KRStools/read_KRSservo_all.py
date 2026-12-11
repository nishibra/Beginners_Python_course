#!/usr/bin/env micropython
from machine import Pin, UART
import time
try:
    import ujson as json
except ImportError:
    import json


class KRSDataBackup:
    # 66バイトフレーム（ヘッダ2B + EEPROM 64B）の確定済みインデックス位置
    IDX_MAGIC_H      = 2   # システム識別コード上位 (0x05 固定)
    IDX_MAGIC_L      = 3   # システム識別コード下位 (0x0A 固定)
    IDX_STRETCH_H    = 4   # ストレッチ (1〜127)
    IDX_STRETCH_L    = 5
    IDX_SPEED_H      = 6   # スピード (1〜127)
    IDX_SPEED_L      = 7
    IDX_PUNCH_H      = 8   # パンチ (0〜10)
    IDX_PUNCH_L      = 9
    IDX_DEADBAND_H   = 10  # デッドバンド (0〜127)
    IDX_DEADBAND_L   = 11
    IDX_DAMPING_H    = 12  # ダンピング (1〜255)
    IDX_DAMPING_L    = 13
    IDX_SAFETIMER_H  = 14  # セーフティタイマー (0, 10〜250 [×10ms])
    IDX_SAFETIMER_L  = 15
    IDX_FLAG         = 16  # 動作フラグ (bit0:回転, bit2:反転, bit3:フリー時ブレーキ)
    IDX_IF_SEL       = 17  # 通信モード (0x0E=14:シリアル / 0x06=6:PWM)
    IDX_CW_LIMIT     = 18  # 上限角度リミット (18〜21: ビッグエンディアン4ニブル16bit)
    IDX_CCW_LIMIT    = 22  # 下限角度リミット (22〜25: ビッグエンディアン4ニブル16bit)
    # 26, 27 はユーザーオフセット領域
    IDX_BAUD_H       = 28  # ボーレート上位 (0x00)
    IDX_BAUD_L       = 29  # ボーレート下位 (0x00:1250000, 0x01:625000, 0x02:1152000, 0x0A:115200)
    IDX_TEMPLIMIT_H  = 30  # 温度リミット (1〜127)
    IDX_TEMPLIMIT_L  = 31
    IDX_CURRLIMIT_H  = 32  # 電流リミット (1〜63)
    IDX_CURRLIMIT_L  = 33
    # 34〜51 は内部制御定数領域
    IDX_RESPONSE_H   = 52  # レスポンス (1〜5)
    IDX_RESPONSE_L   = 53
    # 54〜65 は工場出荷ポテンショメータ補正領域

    BAUD_LIST = [1250000, 1152000, 625000, 115200]
    CODE_TO_BAUD = {0x00: 1250000, 0x01: 625000, 0x02: 1152000, 0x0A: 115200}

    def __init__(self, uart_id=1, tx_pin=8, rx_pin=9):
        self.uart_id = uart_id
        self.tx_pin = tx_pin
        self.rx_pin = rx_pin
        self.con = None

    def init_uart(self, baud):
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
            rxbuf=256,
        )
        time.sleep_ms(30)
        self._clear_rx()

    def _clear_rx(self):
        while self.con.any():
            self.con.read()

    def scan_servo(self):
        """全ボーレートをスキャンして接続中のサーボIDを検出"""
        for baud in self.BAUD_LIST:
            self.init_uart(baud)
            self.con.write(bytearray([0xFF, 0x00, 0x00, 0x00]))
            time.sleep_ms(25)
            res = self.con.read()
            if not res:
                continue
            if len(res) == 1:
                return res[0] & 0x1F, baud
            elif len(res) >= 5 and res[-5:-1] == b'\xff\x00\x00\x00':
                return res[-1] & 0x1F, baud
        return None, None

    def read_all_eeprom(self, sid):
        """EEPROMの全66バイトフレームを読み出す"""
        self._clear_rx()
        self.con.write(bytearray([0xA0 | (sid & 0x1F), 0x00]))

        buf = bytearray()
        deadline = time.ticks_add(time.ticks_ms(), 100)
        while time.ticks_diff(deadline, time.ticks_ms()) > 0:
            if self.con.any():
                chunk = self.con.read()
                if chunk:
                    buf.extend(chunk)
                if len(buf) >= 68:
                    break
            time.sleep_ms(2)

        if len(buf) == 66:
            frame = buf
        elif len(buf) >= 68:
            frame = buf[-66:]
        else:
            print(f"読み出しバイト数不足: {len(buf)} bytes")
            return None

        if frame[self.IDX_MAGIC_H] != 0x05 or frame[self.IDX_MAGIC_L] != 0x0A:
            print(f"警告: 識別コード異常 (0x{frame[2]:02X}, 0x{frame[3]:02X})")
            return None

        return frame

    @staticmethod
    def _get_u8(frame, idx_h, idx_l):
        return ((frame[idx_h] & 0x0F) << 4) | (frame[idx_l] & 0x0F)

    @staticmethod
    def _get_u16_be(frame, idx_start):
        return (
            ((frame[idx_start]     & 0x0F) << 12) |
            ((frame[idx_start + 1] & 0x0F) << 8)  |
            ((frame[idx_start + 2] & 0x0F) << 4)  |
            (frame[idx_start + 3]  & 0x0F)
        )

    def decode_verified_fields(self, sid, baud, frame):
        """確定済み番地をすべて正確にデコード"""
        flag = frame[self.IDX_FLAG]
        baud_code = self._get_u8(frame, self.IDX_BAUD_H, self.IDX_BAUD_L)

        return {
            "servo_id": sid,
            "baudrate": self.CODE_TO_BAUD.get(baud_code, baud),
            "baudrate_code": baud_code,
            "serial_mode": (frame[self.IDX_IF_SEL] == 0x0E),
            "interface_code": frame[self.IDX_IF_SEL],
            "wheel_mode": bool(flag & 0x01),
            "reverse": bool(flag & 0x04),
            "free_brake": bool(flag & 0x08),
            "flag_raw": flag,
            "stretch": self._get_u8(frame, self.IDX_STRETCH_H, self.IDX_STRETCH_L),
            "speed": self._get_u8(frame, self.IDX_SPEED_H, self.IDX_SPEED_L),
            "punch": self._get_u8(frame, self.IDX_PUNCH_H, self.IDX_PUNCH_L),
            "deadband": self._get_u8(frame, self.IDX_DEADBAND_H, self.IDX_DEADBAND_L),
            "damping": self._get_u8(frame, self.IDX_DAMPING_H, self.IDX_DAMPING_L),
            "response": self._get_u8(frame, self.IDX_RESPONSE_H, self.IDX_RESPONSE_L),
            "temp_limit": self._get_u8(frame, self.IDX_TEMPLIMIT_H, self.IDX_TEMPLIMIT_L),
            "curr_limit": self._get_u8(frame, self.IDX_CURRLIMIT_H, self.IDX_CURRLIMIT_L),
            "safe_timer": self._get_u8(frame, self.IDX_SAFETIMER_H, self.IDX_SAFETIMER_L),
            "cw_limit": self._get_u16_be(frame, self.IDX_CW_LIMIT),
            "ccw_limit": self._get_u16_be(frame, self.IDX_CCW_LIMIT),
            "user_offset_26_27": list(frame[26:28]),
            "internal_bytes_34_51": list(frame[34:52]),
            "factory_calib_54_65": list(frame[54:66]),
        }

    def save_to_files(self, sid, baud, frame):
        """生バイナリ(.bin)と構造化データ(.json)をPico内に保存"""
        bin_filename = f"krs_id{sid}_eeprom.bin"
        json_filename = f"krs_id{sid}_eeprom.json"

        with open(bin_filename, "wb") as f:
            f.write(frame)

        decoded = self.decode_verified_fields(sid, baud, frame)
        export_obj = {
            "decoded_settings": decoded,
            "raw_frame_66_str": " ".join(f"{b:02X}" for b in frame),
            "raw_frame_66_hex": [f"0x{b:02X}" for b in frame],
            "raw_frame_66_int": list(frame),
        }
        with open(json_filename, "w") as f:
            json.dump(export_obj, f)

        return bin_filename, json_filename, decoded


def main():
    backup = KRSDataBackup(uart_id=1, tx_pin=8, rx_pin=9)

    print("=== KRSサーボ EEPROM全データ読み出し＆保存ツール（修正版） ===")
    sid, baud = backup.scan_servo()
    if sid is None:
        print("エラー: サーボが見つかりません。")
        return

    print(f"[検出成功] ID: {sid}, ボーレート: {baud} bps")

    frame = backup.read_all_eeprom(sid)
    if frame is None:
        print("エラー: EEPROM全データの読み出しに失敗しました。")
        return

    bin_file, json_file, settings = backup.save_to_files(sid, baud, frame)

    print("\n=== 正確なデコード結果 ===")
    for key in [
        "servo_id", "baudrate", "serial_mode",
        "wheel_mode", "reverse", "free_brake",
        "stretch", "speed", "punch",
        "deadband", "damping", "response",
        "temp_limit", "curr_limit", "safe_timer",
        "cw_limit", "ccw_limit"
    ]:
        print(f"  {key:<18}: {settings[key]}")

    print("\n=== 66バイト生データ (HEXダンプ) ===")
    for row in range(0, 66, 16):
        chunk = " ".join(f"{b:02X}" for b in frame[row:row + 16])
        print(f"  [{row:02d}..{min(row + 15, 65):02d}] {chunk}")

    print(f"\n[保存完了] '{bin_file}' (66 bytes) と '{json_file}' を保存しました。")


if __name__ == "__main__":
    main()