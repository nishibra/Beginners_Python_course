#!/usr/bin/env micropython
from machine import Pin, UART
import math
import time


class KRS_CleanVelocityTracker:
    """実測レンジ(2573〜12423)に対応した速度・距離トラッカー"""
    PUL_MIN_GUARD = 2900     # 下端の折り返し余裕
    PUL_MAX_GUARD = 12100    # 上端の折り返し余裕
    PULSE_PER_REV = 13133.0  # 有効幅9850(270度分) × 4/3 (360度換算)

    def __init__(self, wheel_dia_mm=60.0):
        self.wheel_circumference = wheel_dia_mm * math.pi
        self.ppul = None
        self.vel_buf = [0.0] * 5
        self.distance_mm = 0.0
        self.deadzone = 0

    def update(self, cmd_pulse, npul, dt_sec):
        if dt_sec <= 0.0:
            dt_sec = 0.02

        r_sp = 7500 - cmd_pulse  # cmd < 7500 で正転(+)

        if self.ppul is None:
            self.ppul = npul
            return 0.0, 0.0, 0

        # この個体は r_sp > 0 で npul が減少するため、符号を反転して正転を(+)に統一
        raw_d_pul = -(npul - self.ppul)
        self.ppul = npul

        # 折り返し境界付近、またはジャンプ・逆行ノイズを検知
        is_edge = (npul <= self.PUL_MIN_GUARD) or (npul >= self.PUL_MAX_GUARD)
        is_jump = abs(raw_d_pul) > 600
        is_reverse_noise = (r_sp > 20 and raw_d_pul < -10) or (r_sp < -20 and raw_d_pul > 10)

        if is_edge or is_jump or is_reverse_noise:
            self.deadzone = 1
            # スパイクを防ぎ、直前の有効速度を維持
            current_speed = self.vel_buf[0]
        else:
            self.deadzone = 0
            if abs(r_sp) <= 15:
                current_speed = 0.0
            else:
                rev_per_sec = (raw_d_pul / self.PULSE_PER_REV) / dt_sec
                current_speed = rev_per_sec * self.wheel_circumference

        # 5点移動平均フィルタ
        self.vel_buf.pop()
        self.vel_buf.insert(0, current_speed)
        smooth_speed = sum(self.vel_buf) / len(self.vel_buf)

        self.distance_mm += abs(smooth_speed) * dt_sec
        return smooth_speed, self.distance_mm, self.deadzone


class KRSDriver:
    """KRSシリアルサーボ通信ドライバ (ICS 3.5 / 3.6)"""
    def __init__(self, uart_id=1, tx_pin=8, rx_pin=9, baudrate=1250000):
        self.uart = UART(
            uart_id,
            baudrate=baudrate,
            tx=Pin(tx_pin),
            rx=Pin(rx_pin),
            bits=8,
            parity=0,
            stop=1,
            timeout=20,
        )
        time.sleep_ms(30)
        self._clear_rx()

    def _clear_rx(self):
        while self.uart.any():
            self.uart.read()

    def detect_id(self):
        """接続中のサーボID (0〜31) を自動検出"""
        for sid in range(32):
            pos = self.set_position(sid, 7500)
            if pos is not None:
                return sid
        return 0  # 応答がない場合のデフォルトID

    def set_position(self, sid, pos):
        """位置指令(3500〜11500)を送信し、現在位置(npul)を取得"""
        pos = max(3500, min(11500, int(pos)))
        cmd = bytearray([
            0x80 | (sid & 0x1F),
            (pos >> 7) & 0x7F,
            pos & 0x7F,
        ])
        self._clear_rx()
        self.uart.write(cmd)

        # 1線式エコーバックあり(6B) / なし(3B) の受信待機
        deadline = time.ticks_add(time.ticks_ms(), 8)
        buf = bytearray()
        while time.ticks_diff(deadline, time.ticks_ms()) > 0:
            if self.uart.any():
                chunk = self.uart.read()
                if chunk:
                    buf.extend(chunk)
                if len(buf) >= 6:
                    break
            time.sleep_us(200)

        if len(buf) >= 3:
            # 末尾3バイトがサーボからの返信パケット [0x00|ID, pos_h, pos_l]
            pos_h = buf[-2] & 0x7F
            pos_l = buf[-1] & 0x7F
            return (pos_h << 7) | pos_l
        return None


def main():
    # --- 計測パラメータ設定 ---
    CENTER_PULSE = 7500      # 停止中心パルス
    AMPLITUDE = 400          # リニア領域振幅 (±400 -> 7100〜7900)
    FREQ_HZ = 0.2            # 正弦波周波数 (0.2Hz = 1周期 5.0秒)
    CYCLES = 2               # 計測周期数 (2周期 = 10.0秒)
    DT_TARGET_MS = 20        # 制御周期 (20ms = 50Hz)
    WHEEL_DIA_MM = 60.0      # ホイール直径 [mm] (実機に合わせて調整)

    driver = KRSDriver(uart_id=1, tx_pin=8, rx_pin=9, baudrate=1250000)
    sid = driver.detect_id()
    tracker = KRS_CleanVelocityTracker(wheel_dia_mm=WHEEL_DIA_MM)

    # 初期位置取得のために1回ニュートラル指令を送信
    init_npul = driver.set_position(sid, CENTER_PULSE)
    if init_npul is not None:
        tracker.update(CENTER_PULSE, init_npul, 0.02)
    time.sleep(10)

    # CSVヘッダ出力
    print("cmd_pulse,r_sp,speed_mm_s,distance_mm,deadzone,npul")

    total_duration_s = CYCLES / FREQ_HZ
    start_us = time.ticks_us()
    prev_us = start_us
    last_npul = init_npul if init_npul is not None else 7500

    while True:
        loop_start_us = time.ticks_us()
        elapsed_s = time.ticks_diff(loop_start_us, start_us) / 1_000_000.0
        if elapsed_s > total_duration_s:
            break

        dt_sec = time.ticks_diff(loop_start_us, prev_us) / 1_000_000.0
        prev_us = loop_start_us

        # 正弦波指令値の生成 (7500 ± 400)
        r_sp = int(round(AMPLITUDE * math.sin(2.0 * math.pi * FREQ_HZ * elapsed_s)))
        cmd_pulse = CENTER_PULSE - r_sp

        # サーボ指令送信＆現在位置(npul)取得
        npul = driver.set_position(sid, cmd_pulse)
        if npul is None:
            npul = last_npul
        else:
            last_npul = npul

        # 速度・距離計算
        speed_mm_s, distance_mm, deadzone = tracker.update(cmd_pulse, npul, dt_sec)

        # USBシリアルへCSV出力
        print(f"{cmd_pulse},{r_sp},{speed_mm_s:.2f},{distance_mm:.2f},{deadzone},{npul}")

        # 制御周期(20ms)の維持
        elapsed_loop_ms = time.ticks_diff(time.ticks_us(), loop_start_us) // 1000
        wait_ms = DT_TARGET_MS - elapsed_loop_ms
        if wait_ms > 0:
            time.sleep_ms(wait_ms)

    # 計測終了後、サーボを確実に停止(7500)させる
    for _ in range(5):
        driver.set_position(sid, CENTER_PULSE)
        time.sleep_ms(20)

    print("Measurement Finished.")


if __name__ == "__main__":
    main()