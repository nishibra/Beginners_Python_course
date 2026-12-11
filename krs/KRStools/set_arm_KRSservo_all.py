#!/usr/bin/env micropython
from machine import Pin, UART
import time

# ==============================================================================
# 設定したい全パラメータ（ここを編集して実行してください）
# ==============================================================================
SERVO_CONFIG = {
    # --- 1. 通信・基本動作モード ---
    "servo_id":    None,     # 変更後のID (0〜31 / 現在のIDを維持する場合は None)
    "baudrate":    1250000,  # 通信速度 (1250000 / 1152000 / 625000 / 115200)
    "serial_mode": True,     # True: シリアルモード(0x0E) / False: PWMモード(0x06)
    "wheel_mode":  False,     # True: 回転モード(Wheel) / False: 角度モード(Angle)
    "reverse":     False,    # True: 回転方向反転(Reverse) / False: 正転
    "free_brake":  False,    # True: フリー(0)指令時にブレーキ保持 / False: 脱力

    # --- 2. モーター制御特性 ---
    "stretch":     64,       # ストレッチ / 保持力ゲイン (1〜127)
    "speed":       127,      # スピード / 最高速度制限 (1〜127)
    "punch":       1,       # パンチ / 起動時最小トルク (0〜10)
    "deadband":    2,        # デッドバンド / 不感帯幅 (0〜127)
    "damping":     30,       # ダンピング / 制動・オーバーシュート抑制 (1〜255)
    "response":    2,        # レスポンス / 応答速度レベル (1〜5)

    # --- 3. 保護リミット・タイマー ---
    "temp_limit":  63,      # 温度リミット / 過熱保護しきい値 (1〜127 ※標準80前後)
    "curr_limit":  63,       # 電流リミット / 過電流保護しきい値 (1〜63 ※最大63)
    "safe_timer":  250,      # セーフティタイマー (10〜250 [×10ms] / 0=無効)

    # --- 4. 可動範囲リミット（角度モード時に有効） ---
    "cw_limit":    11500,    # 時計回り上限リミット (7500〜11500)
    "ccw_limit":   3500,     # 反時計回り下限リミット (3500〜7500)
}


class ProtectedEEPROMFrame:
    """
    以下の保護領域への書き込み・改変を物理的に禁止するバッファ:
      - idx 2〜3   : システム識別コード (0x05, 0x0A)
      - idx 26〜27 : ユーザーオフセット領域
      - idx 34〜51 : 内部制御定数領域
      - idx 54〜65 : 工場出荷ポテンショメータ補正領域
    """
    LOCKED_INDICES = frozenset(
        (2, 3, 26, 27) + tuple(range(34, 52)) + tuple(range(54, 66))
    )

    def __init__(self, raw_bytes):
        if len(raw_bytes) != 66:
            raise ValueError("フレーム長は66バイトである必要があります。")
        if raw_bytes[2] != 0x05 or raw_bytes[3] != 0x0A:
            raise ValueError(f"システム識別コード異常: 0x{raw_bytes[2]:02X}, 0x{raw_bytes[3]:02X}")
        self._buf = bytearray(raw_bytes)
        self._snapshot = bytes(raw_bytes)

    def __getitem__(self, idx):
        return self._buf[idx]

    def __setitem__(self, idx, val):
        if isinstance(idx, slice):
            for i in range(len(self._buf))[idx]:
                if i in self.LOCKED_INDICES:
                    raise PermissionError(f"保護領域 idx {i} への書き込みは禁止されています。")
        elif idx in self.LOCKED_INDICES:
            raise PermissionError(f"保護領域 idx {idx} への書き込みは禁止されています。")
        self._buf[idx] = val

    def __len__(self):
        return len(self._buf)

    def verify_locked_regions(self):
        """保護対象インデックスが読み出し時の元データと完全一致しているか検証"""
        for i in self.LOCKED_INDICES:
            if self._buf[i] != self._snapshot[i]:
                return False, i
        return True, None

    def build_write_packet(self, sid):
        """書き込み直前に保護領域全体が無傷であることを最終検証し、送信用66バイトを生成"""
        ok, bad_idx = self.verify_locked_regions()
        if not ok:
            raise PermissionError(f"保護領域 idx {bad_idx} が改変されているため送信を中止しました。")
        pkt = bytearray(self._buf)
        pkt[0] = 0xC0 | (sid & 0x1F)
        pkt[1] = 0x00
        return pkt


class KRSFullConfigurator:
    # ICS 3.6 66バイトフレーム（ヘッダ2B + EEPROM 64B）の確定インデックス定義
    IDX_MAGIC_H      = 2   # システム識別コード上位 (0x05 固定・書き込み禁止)
    IDX_MAGIC_L      = 3   # システム識別コード下位 (0x0A 固定・書き込み禁止)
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
    IDX_SAFETIMER_H  = 14  # セーフティタイマー (0, 10〜250)
    IDX_SAFETIMER_L  = 15
    IDX_FLAG         = 16  # bit0:回転, bit1:スレーブ(温存), bit2:反転, bit3:フリー時ブレーキ
    IDX_IF_SEL       = 17  # 0x0E(14):シリアルモード / 0x06(6):PWMモード
    IDX_CW_LIMIT     = 18  # 上限角度リミット (18〜21: ビッグエンディアン4ニブル16bit)
    IDX_CCW_LIMIT    = 22  # 下限角度リミット (22〜25: ビッグエンディアン4ニブル16bit)
    # 26, 27 はユーザーオフセット領域（書き込み禁止）
    IDX_BAUD_H       = 28  # ボーレート (0x00:1250000, 0x01:625000, 0x02:1152000, 0x0A:115200)
    IDX_BAUD_L       = 29
    IDX_TEMPLIMIT_H  = 30  # 温度リミット (1〜127)
    IDX_TEMPLIMIT_L  = 31
    IDX_CURRLIMIT_H  = 32  # 電流リミット (1〜63)
    IDX_CURRLIMIT_L  = 33
    # 34〜51 は内部制御定数領域（書き込み禁止）
    IDX_RESPONSE_H   = 52  # レスポンス (1〜5)
    IDX_RESPONSE_L   = 53
    # 54〜65 は工場出荷ポテンショメータ補正領域（書き込み禁止）

    BAUD_TO_CODE = {1250000: 0x00, 625000: 0x01, 1152000: 0x02, 115200: 0x0A}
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
        """全ボーレートをスキャンして接続中のサーボIDを検出する（ICS 3.6準拠）"""
        for baud in [1250000, 1152000, 625000, 115200]:
            self.init_uart(baud)
            self.con.write(bytearray([0xFF, 0x00, 0x00, 0x00]))
            time.sleep_ms(25)
            res = self.con.read()
            if not res:
                continue
            if len(res) == 1 and (res[0] & 0xE0) == 0xE0:
                return res[0] & 0x1F, baud
            elif len(res) >= 5 and res[-5:-1] == b'\xff\x00\x00\x00' and (res[-1] & 0xE0) == 0xE0:
                return res[-1] & 0x1F, baud
        return None, None

    def read_memory_66(self, sid):
        """EEPROMを66バイト読み出し、保護領域書き込み禁止付きフレームとして返す"""
        self._clear_rx()
        self.con.write(bytearray([0xA0 | (sid & 0x1F), 0x00]))
        time.sleep_ms(35)
        res = self.con.read()
        if not res:
            return None
        if len(res) == 66:
            return ProtectedEEPROMFrame(res)
        elif len(res) >= 68:
            return ProtectedEEPROMFrame(res[-66:])
        return None

    def write_memory_66(self, sid, protected_frame):
        """保護領域検証・ACK確認付きでEEPROMへ書き込む"""
        if not isinstance(protected_frame, ProtectedEEPROMFrame):
            print("安全停止: 保護されていないフレームは書き込めません。")
            return False

        pkt = protected_frame.build_write_packet(sid)
        self._clear_rx()
        self.con.write(pkt)
        time.sleep(1.0)  # EEPROM物理書き込み完了待ち

        res = self.con.read()
        self._clear_rx()
        if not res:
            return False

        target = sid & 0x1F
        expected_ack = bytes([0x40 | target, 0x00])
        if len(res) == 68 and res[-2:] == expected_ack:
            return True
        if len(res) == 2 and res == expected_ack:
            return True
        if len(res) == 68 and (res[-2] & 0xE0) == 0x40:
            return True
        return False

    def change_id_cmd(self, new_sid):
        """専用コマンド(0xE0)でサーボIDを変更し、ICS 3.6の応答ヘッダ(0xE0|ID)を厳密検証"""
        self._clear_rx()
        target = new_sid & 0x1F
        tx = bytearray([0xE0 | target, 0x01, 0x01, 0x01])
        self.con.write(tx)
        time.sleep_ms(300)
        res = self.con.read()
        self._clear_rx()
        if not res:
            return False
        if len(res) == 1 and res[0] == (0xE0 | target):
            return True
        if len(res) >= 5 and res[-5:-1] == bytes(tx) and res[-1] == (0xE0 | target):
            return True
        return False

    @staticmethod
    def _set_u8(frame, idx_h, idx_l, value):
        value = max(0, min(255, int(value)))
        frame[idx_h] = (value >> 4) & 0x0F
        frame[idx_l] = value & 0x0F

    @staticmethod
    def _get_u8(frame, idx_h, idx_l):
        return ((frame[idx_h] & 0x0F) << 4) | (frame[idx_l] & 0x0F)

    @staticmethod
    def _set_u16(frame, idx_start, value):
        """16bit値をICS EEPROM形式（ビッグエンディアン・4ニブル分割）で格納"""
        value = max(0, min(65535, int(value)))
        frame[idx_start]     = (value >> 12) & 0x0F
        frame[idx_start + 1] = (value >> 8)  & 0x0F
        frame[idx_start + 2] = (value >> 4)  & 0x0F
        frame[idx_start + 3] = value         & 0x0F

    @staticmethod
    def _get_u16(frame, idx_start):
        """ICS EEPROM形式（ビッグエンディアン・4ニブル分割）から16bit値を復元"""
        return (
            ((frame[idx_start]     & 0x0F) << 12) |
            ((frame[idx_start + 1] & 0x0F) << 8)  |
            ((frame[idx_start + 2] & 0x0F) << 4)  |
            (frame[idx_start + 3]  & 0x0F)
        )

    def apply_config(self, frame, cfg):
        """SERVO_CONFIGの内容を許可されたインデックス（4〜25, 28〜33, 52〜53）のみへ反映"""
        if cfg["baudrate"] not in self.BAUD_TO_CODE:
            raise ValueError(f"未対応のボーレートです: {cfg['baudrate']}")

        cw  = max(7500, min(11500, int(cfg["cw_limit"])))
        ccw = max(3500, min(7500,  int(cfg["ccw_limit"])))
        if ccw >= cw:
            raise ValueError(f"角度リミットが不正です (ccw={ccw} が cw={cw} 以上)")

        safe_timer = int(cfg["safe_timer"])
        if 0 < safe_timer < 10:
            safe_timer = 10
        safe_timer = max(0, min(250, safe_timer))

        self._set_u8(frame, self.IDX_STRETCH_H,   self.IDX_STRETCH_L,   max(1, min(127, cfg["stretch"])))
        self._set_u8(frame, self.IDX_SPEED_H,     self.IDX_SPEED_L,     max(1, min(127, cfg["speed"])))
        self._set_u8(frame, self.IDX_PUNCH_H,     self.IDX_PUNCH_L,     max(0, min(10,  cfg["punch"])))
        self._set_u8(frame, self.IDX_DEADBAND_H,  self.IDX_DEADBAND_L,  max(0, min(127, cfg["deadband"])))
        self._set_u8(frame, self.IDX_DAMPING_H,   self.IDX_DAMPING_L,   max(1, min(255, cfg["damping"])))
        self._set_u8(frame, self.IDX_SAFETIMER_H, self.IDX_SAFETIMER_L, safe_timer)
        self._set_u8(frame, self.IDX_TEMPLIMIT_H, self.IDX_TEMPLIMIT_L, max(1, min(127, cfg["temp_limit"])))
        self._set_u8(frame, self.IDX_CURRLIMIT_H, self.IDX_CURRLIMIT_L, max(1, min(63,  cfg["curr_limit"])))
        self._set_u8(frame, self.IDX_RESPONSE_H,  self.IDX_RESPONSE_L,  max(1, min(5,   cfg["response"])))

        # 動作フラグ (bit0:回転, bit2:反転, bit3:フリー時ブレーキ / bit1:スレーブは温存)
        flag = frame[self.IDX_FLAG] & ~0x0D
        if cfg["wheel_mode"]:
            flag |= 0x01
        if cfg["reverse"]:
            flag |= 0x04
        if cfg["free_brake"]:
            flag |= 0x08
        frame[self.IDX_FLAG] = flag

        # 通信インターフェース (0x0E=シリアル, 0x06=PWM)
        frame[self.IDX_IF_SEL] = 0x0E if cfg["serial_mode"] else 0x06

        # ボーレート
        baud_code = self.BAUD_TO_CODE[cfg["baudrate"]]
        self._set_u8(frame, self.IDX_BAUD_H, self.IDX_BAUD_L, baud_code)

        # 上下限リミット（idx 18〜25 / ビッグエンディアン格納）
        self._set_u16(frame, self.IDX_CW_LIMIT,  cw)
        self._set_u16(frame, self.IDX_CCW_LIMIT, ccw)

    def dump_settings(self, title, sid, frame):
        """全設定項目を読みやすく一覧表示"""
        flag = frame[self.IDX_FLAG]
        baud_code = self._get_u8(frame, self.IDX_BAUD_H, self.IDX_BAUD_L)
        print(f"\n=== {title} ===")
        print(f"サーボ ID         : {sid}")
        print(f"ボーレート        : {self.CODE_TO_BAUD.get(baud_code, '不明')} bps (code=0x{baud_code:02X})")
        print(f"通信モード        : {'シリアル (0x0E)' if frame[self.IDX_IF_SEL] == 0x0E else f'PWM/その他 (0x{frame[self.IDX_IF_SEL]:02X})'}")
        print(f"動作モード        : {'回転モード (Wheel)' if (flag & 0x01) else '角度モード (Angle)'}")
        print(f"スレーブ(bit1)    : {'有効 (ON)' if (flag & 0x02) else '無効 (OFF)'}")
        print(f"回転方向(Reverse) : {'反転 (ON)' if (flag & 0x04) else '正転 (OFF)'}")
        print(f"フリー時ブレーキ  : {'有効 (ON)' if (flag & 0x08) else '脱力 (OFF)'}")
        print(f"ストレッチ        : {self._get_u8(frame, self.IDX_STRETCH_H, self.IDX_STRETCH_L)}")
        print(f"スピード          : {self._get_u8(frame, self.IDX_SPEED_H, self.IDX_SPEED_L)}")
        print(f"パンチ            : {self._get_u8(frame, self.IDX_PUNCH_H, self.IDX_PUNCH_L)}")
        print(f"デッドバンド      : {self._get_u8(frame, self.IDX_DEADBAND_H, self.IDX_DEADBAND_L)}")
        print(f"ダンピング        : {self._get_u8(frame, self.IDX_DAMPING_H, self.IDX_DAMPING_L)}")
        print(f"レスポンス        : {self._get_u8(frame, self.IDX_RESPONSE_H, self.IDX_RESPONSE_L)}")
        print(f"温度リミット      : {self._get_u8(frame, self.IDX_TEMPLIMIT_H, self.IDX_TEMPLIMIT_L)}")
        print(f"電流リミット      : {self._get_u8(frame, self.IDX_CURRLIMIT_H, self.IDX_CURRLIMIT_L)}")
        print(f"セーフティタイマー: {self._get_u8(frame, self.IDX_SAFETIMER_H, self.IDX_SAFETIMER_L)} (×10ms)")
        print(f"上限リミット(CW)  : {self._get_u16(frame, self.IDX_CW_LIMIT)}")
        print(f"下限リミット(CCW) : {self._get_u16(frame, self.IDX_CCW_LIMIT)}")


def main():
    tool = KRSFullConfigurator(uart_id=1, tx_pin=8, rx_pin=9)

    print("=== KRSサーボ 全項目一括設定ツール（ICS 3.6対応・保護領域ロック版） ===")
    if not SERVO_CONFIG["serial_mode"]:
        ans = input("警告: serial_mode=False にするとPWMモードになります。続行しますか？ (y/N): ")
        if ans.strip().lower() != "y":
            print("中止しました。")
            return

    sid, current_baud = tool.scan_servo()
    if sid is None:
        print("エラー: サーボが検出できません。1台のみ接続されているか配線・電源を確認してください。")
        return

    print(f"[接続成功] 検出ID: {sid}, 現在のボーレート: {current_baud} bps")

    # 1. 現在のEEPROMを読み出してバックアップ表示（保護領域は不変ロック）
    frame = tool.read_memory_66(sid)
    if frame is None:
        print("エラー: EEPROMの読み出しに失敗しました。")
        return

    print(f"[BACKUP HEX] {' '.join(f'{b:02X}' for b in frame[:])}")
    tool.dump_settings("変更前の全設定値", sid, frame)

    # 2. EEPROMパラメータの書き込み（保護領域には一切書き込まない）
    tool.apply_config(frame, SERVO_CONFIG)
    print("\nEEPROMへ設定パラメータを書き込んでいます（保護領域は不変保持）...")
    if not tool.write_memory_66(sid, frame):
        print("エラー: EEPROM書き込み後のACK応答を確認できませんでした。配線を確認してください。")
        return
    print("[書き込み完了] サーボからのACK応答を確認しました。")

    # 3. ID変更が指定されている場合は専用コマンド(0xE0)で更新（旧ボーレートのまま実行）
    final_id = sid
    if SERVO_CONFIG["servo_id"] is not None:
        target_id = max(0, min(31, int(SERVO_CONFIG["servo_id"])))
        if target_id != sid:
            print(f"サーボIDを {sid} -> {target_id} に変更しています...")
            if tool.change_id_cmd(target_id):
                final_id = target_id
                print(f"[ID変更完了] 新しいID: {final_id}")
            else:
                print("[警告] ID変更コマンドの応答を確認できませんでした。")

    # 4. 検証（再起動前は旧ボーレートで応答するため、current_baudのまま検証）
    verify = tool.read_memory_66(final_id)
    if verify:
        tool.dump_settings("書き込み直後のEEPROM検証結果", final_id, verify)
        if verify[2:] == frame[2:]:
            print("\n[OK] 全64バイトが一致しました（保護領域 idx 2〜3, 26〜27, 34〜51, 54〜65 は完全に不変保持）。")
        else:
            print("\n[警告] 一部のバイトが一致しませんでした。再実行を推奨します。")
    else:
        print("\n[情報] 再読み出しをスキップしました。")

    print("※すべての設定（特にボーレート・動作モード）を有効化するため、必ずサーボの電源をOFF→ONしてください。")


if __name__ == '__main__':
    main()