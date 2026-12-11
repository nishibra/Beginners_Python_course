from machine import Pin, UART
import time

class KRS3301LinearGearPlayer:
    # KRS-3301 メカニカル仕様定数
    GEAR_RATIO = 292.15          # 減速比 (292.15 : 1)
    HARMONIC_ORDER = 3           # 3極DCモーターの整流子基本次数

    # 有効リニア領域の定義（不感帯抜け 〜 PWM飽和直前）
    NEUTRAL_POS = 7500
    MIN_LINEAR_OFFSET = 60       # 不感帯を抜けて回り始める最小オフセット (7560)
    MAX_LINEAR_OFFSET = 400      # 回転数が飽和する上限オフセット (7900)

    def __init__(self, servo_id=1, uart_id=1, tx_pin=8, rx_pin=9, baudrate=1250000):
        self.servo_id = servo_id
        self.uart = UART(uart_id, baudrate=baudrate, tx=Pin(tx_pin), rx=Pin(rx_pin), bits=8, parity=0, stop=1)
        self.uart.init(bits=8, parity=0, stop=1, timeout=50)
        self._clear_rx()

    def _clear_rx(self):
        while self.uart.any():
            self.uart.read()

    @classmethod
    def freq_to_linear_command(cls, target_freq_hz, min_freq_hz, max_freq_hz):
        """減速比換算したモーター回転数を、有効リニア領域(7560〜7900)へマッピング"""
        if target_freq_hz <= 0:
            return cls.NEUTRAL_POS

        # 1. 減速比から各周波数の必要出力軸回転数 (rps) を算出
        out_rps = (target_freq_hz / cls.HARMONIC_ORDER) / cls.GEAR_RATIO
        min_rps = (min_freq_hz / cls.HARMONIC_ORDER) / cls.GEAR_RATIO
        max_rps = (max_freq_hz / cls.HARMONIC_ORDER) / cls.GEAR_RATIO

        # 2. 回転数比率 (0.0 〜 1.0) を計算
        if max_rps <= min_rps:
            ratio = 0.5
        else:
            ratio = (out_rps - min_rps) / (max_rps - min_rps)
            ratio = max(0.0, min(1.0, ratio))

        # 3. 不感帯(60)〜飽和上限(400)の有効リニア領域に割り当て
        offset = int(round(cls.MIN_LINEAR_OFFSET + ratio * (cls.MAX_LINEAR_OFFSET - cls.MIN_LINEAR_OFFSET)))
        return cls.NEUTRAL_POS + offset

    def set_speed(self, speed):
        """回転スピード指令を送信"""
        if speed != 0:
            speed = max(self.NEUTRAL_POS, min(self.NEUTRAL_POS + self.MAX_LINEAR_OFFSET, speed))
        cmd = 0x80 | (self.servo_id & 0x1F)
        pos_h = (speed >> 7) & 0x7F
        pos_l = speed & 0x7F
        self.uart.write(bytearray([cmd, pos_h, pos_l]))
        self._clear_rx()

    def set_free(self):
        """サーボを脱力（フリー）にする"""
        self.set_speed(0)
        time.sleep_ms(10)

    def play_note(self, freq_hz, min_freq_hz, max_freq_hz, duration_ms):
        """リニア領域内の指令値で音符を演奏"""
        cmd_val = self.freq_to_linear_command(freq_hz, min_freq_hz, max_freq_hz)
        self.set_speed(cmd_val)
        time.sleep_ms(duration_ms)


# 平均律の音階周波数 (Hz)
NOTE = {
    'B3':  246.94,
    'D4':  293.66,
    'E4':  329.63,
    'Fs4': 369.99,
    'G4':  392.00,
    'A4':  440.00,
    'B4':  493.88,
    'C5':  523.25,
    'D5':  587.33,
    'E5':  659.25,
    'REST': 0
}

ACTIVE_FREQS = [f for f in NOTE.values() if f > 0]
MIN_FREQ = min(ACTIVE_FREQS)  # B3 (246.94 Hz)
MAX_FREQ = max(ACTIVE_FREQS)  # E5 (659.25 Hz)

# テンポ設定 (BPM ≒ 157)
Q = 380
E = Q // 2
S = Q // 4
DQ = Q + E

bbbb_melody = [
    ('B4', E), ('B4', E), ('E5', Q),
    ('B4', E), ('B4', E), ('E5', Q),
    ('B4', E), ('B4', E), ('E5', E), ('D5', E),
    ('B4', E), ('A4', E), ('G4', E), ('E4', E),

    ('B4', E), ('B4', E), ('E5', Q),
    ('B4', E), ('B4', E), ('E5', Q),
    ('B4', E), ('B4', E), ('E5', E), ('D5', E),
    ('B4', E), ('G4', E), ('E4', Q),

    ('G4', E), ('A4', E), ('B4', E), ('D5', E),
    ('E5', E), ('D5', E), ('B4', Q),
    ('A4', E), ('G4', E), ('Fs4', E), ('D4', E),
    ('E4', DQ), ('REST', E),

    ('E4', S), ('G4', S), ('A4', S), ('B4', S), ('D5', E), ('B4', E),
    ('E5', Q), ('E4', Q)
]

def main():
    # ※接続中のサーボIDに合わせて servo_id を指定してください（先ほどのログでは ID=1）
    player = KRS3301LinearGearPlayer(servo_id=1, uart_id=1, tx_pin=8, rx_pin=9, baudrate=1250000)

    print("=== 有効リニア領域 (7560〜7900) 音階マッピング ===")
    for name in ['B3', 'D4', 'E4', 'Fs4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5']:
        f = NOTE[name]
        cmd = player.freq_to_linear_command(f, MIN_FREQ, MAX_FREQ)
        print(f"{name:3s} ({f:6.2f} Hz) -> 指令値: {cmd}")

    player.set_speed(player.NEUTRAL_POS)
    time.sleep(0.3)

    print("\n演奏開始...")
    try:
        for _ in range(2):
            for note_name, duration in bbbb_melody:
                freq = NOTE[note_name]
                # 回転数が立ち上がる時間を確保するため、発音92%・区切り8%に設定
                player.play_note(freq, MIN_FREQ, MAX_FREQ, int(duration * 0.92))
                player.play_note(0, MIN_FREQ, MAX_FREQ, int(duration * 0.08))
        print("演奏終了！")
    except KeyboardInterrupt:
        print("中断しました。")
    finally:
        player.set_free()

if __name__ == '__main__':
    main()