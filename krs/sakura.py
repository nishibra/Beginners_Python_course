from machine import Pin, UART
import time

# 指定のUART設定 (UART1, TX=GP8, RX=GP9, 1.25Mbps, 8bit, Even Parity=0, Stop 1bit)
uart = UART(1, baudrate=1250000, tx=Pin(8), rx=Pin(9), bits=8, parity=0, stop=1)
uart.init(bits=8, parity=0, stop=1, timeout=50)

SERVO_ID = 1
NEUTRAL_POS = 7500   # 停止（中立）値
AMPLITUDE = 400      # リニア領域の最大速度オフセット (7500 + 400 = 7900)
MAX_SPEED_LIMIT = 7900

# --- 1. EEPROM 読み書き・モード設定関数 ---
def clear_rx():
    while uart.any():
        uart.read()

def read_memory(sid):
    """EEPROMメモリ（66バイト）を読み出す"""
    clear_rx()
    uart.write(bytearray([0xA0 | (sid & 0x1F), 0x00]))
    time.sleep_ms(10)
    res = uart.read()
    if res and len(res) >= 68:
        return res[-66:]
    elif res and len(res) == 66:
        return res
    return None

def write_memory(sid, mem_buf):
    """EEPROMメモリへ書き込む"""
    clear_rx()
    cmd = bytearray([0xC0 | (sid & 0x1F), 0x00]) + mem_buf
    uart.write(cmd)
    time.sleep_ms(100)
    clear_rx()

def set_serial_and_wheel_mode(sid):
    """ID=2を「シリアルモード(0x0E)」「回転モード(0x01)」に設定"""
    mem = read_memory(sid)
    if mem is None:
        print(f"エラー: ID={sid} からメモリを読み出せません。")
        return False

    write_buf = bytearray(mem)
    if write_buf[16] != 0x01 or write_buf[17] != 0x0E:
        print(f"ID={sid} をシリアルモード(14)・回転モード(1)へ書き換えます...")
        write_buf[16] = 0x01  # 回転モード
        write_buf[17] = 0x0E  # シリアルモード
        write_memory(sid, write_buf)
        print("モード書き換え完了！")
    else:
        print(f"ID={sid} は既にシリアルモード・回転モードです。")
    return True

# --- 2. 音階定義と回転スピード指令 ---
NOTE = {
    'B3': 246.94, 'C4': 261.63, 'E4': 329.63, 'F4': 349.23,
    'A4': 440.00, 'B4': 493.88, 'C5': 523.25, 'REST': 0
}
MAX_FREQ = max(NOTE.values())  # 最高音 C5 (523.25 Hz) を基準にスケーリング

def set_speed(sid, speed):
    """一方向の連続回転スピード指令を送信（7500〜7900）"""
    if speed != 0:
        speed = max(NEUTRAL_POS, min(MAX_SPEED_LIMIT, speed))
    cmd = 0x80 | (sid & 0x1F)
    pos_h = (speed >> 7) & 0x7F
    pos_l = speed & 0x7F
    uart.write(bytearray([cmd, pos_h, pos_l]))
    clear_rx()

def set_free(sid):
    """サーボを脱力（フリー）にする"""
    set_speed(sid, 0)
    time.sleep_ms(10)

def play_note_by_speed(freq, duration_ms):
    """往復振動はせず、周波数に比例した一定の回転スピードのみで音程を作る"""
    if freq <= 0:
        # 休符は停止（7500）
        set_speed(SERVO_ID, NEUTRAL_POS)
        time.sleep_ms(duration_ms)
        return

    # 周波数に比例して回転速度オフセットを計算 (0〜400)
    speed_offset = int(AMPLITUDE * (freq / MAX_FREQ))
    target_speed = NEUTRAL_POS + speed_offset

    # 音符の長さのあいだ、一定の回転スピード指令を維持
    set_speed(SERVO_ID, target_speed)
    time.sleep_ms(duration_ms)

# --- 3. 「さくらさくら」楽譜データ ---
Q = 450      # 4分音符 (ms)
H = Q * 2    # 2分音符
E = Q // 2   # 8分音符

sakura_melody = [
    ('A4', Q), ('A4', Q), ('B4', H),
    ('A4', Q), ('A4', Q), ('B4', H),
    ('A4', Q), ('B4', Q), ('C5', Q), ('B4', Q),
    ('A4', Q), ('B4', E), ('A4', E), ('F4', H),
    ('E4', Q), ('C4', Q), ('E4', Q), ('F4', Q),
    ('E4', Q), ('E4', E), ('C4', E), ('B3', H),
    ('A4', Q), ('B4', Q), ('C5', Q), ('B4', Q),
    ('A4', Q), ('B4', E), ('A4', E), ('F4', H),
    ('E4', Q), ('C4', Q), ('E4', Q), ('F4', Q),
    ('E4', Q), ('E4', E), ('C4', E), ('B3', H),
    ('A4', Q), ('A4', Q), ('B4', H),
    ('A4', Q), ('A4', Q), ('B4', H),
    ('E4', Q), ('F4', Q), ('B4', E), ('A4', E), ('F4', Q),
    ('E4', H * 2)
]

# --- メイン処理 ---
def main():
   # if not set_serial_and_wheel_mode(SERVO_ID):
   #     return

    set_speed(SERVO_ID, NEUTRAL_POS)
    time.sleep(0.3)

    print("「さくらさくら」演奏開始（一方向・回転スピード変化のみ）...")
    try:
        for note_name, duration in sakura_melody:
            freq = NOTE[note_name]
            # 同じ音が連続したときに区切りがわかるよう、末尾10%だけ停止(7500)を入れる
            play_note_by_speed(freq, int(duration * 0.9))
            play_note_by_speed(0, int(duration * 0.1))
        print("演奏終了！")
    except KeyboardInterrupt:
        print("中断しました。")
    finally:
        set_free(SERVO_ID)

if __name__ == '__main__':
    main()