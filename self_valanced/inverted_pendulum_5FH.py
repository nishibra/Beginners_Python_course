#!/usr/bin/env micropython
# Kondo KRS servo control program (Standalone main.py with KRC-5FH & Pitch Trim)
# 2026.12
# by T.Nishimura of AiRRC
#

from machine import Pin, I2C
import time
import rp2
from krs_driver_v2_1 import *
from bno055_gm import *

# ==============================================================================
# オンボードLEDの初期化
# ==============================================================================
led = Pin("LED", Pin.OUT)
led.off()

# 電源投入直後の安定化処理 (PC切り離し時の起動対策)
time.sleep(1.0)

# BNO055 (IMU) 設定
i2c = I2C(0, sda=Pin(20), scl=Pin(21)) 
imu = BNO055(i2c)
time.sleep(0.5)

# サーボモーター設定
id_r = 1
id_l = 2
ct = 7500  # 基準位置（速度ゼロ点）

krs = KRSdriver()

# ------------------------------------------------------------------------------
# 基本制御関数
# ------------------------------------------------------------------------------
def free():
    """サーボを脱力（フリー）状態にする"""
    krs.read_position_set_free(id_r)
    krs.read_position_set_free(id_l)

def drive(r_sp, l_sp):
    """車輪サーボの出力制御 (±4000制限)"""
    if r_sp > 4000: r_sp = 4000
    elif r_sp < -4000: r_sp = -4000
    if l_sp > 4000: l_sp = 4000
    elif l_sp < -4000: l_sp = -4000                     
    
    krs.set_position_ret(id_r, ct - r_sp)
    krs.set_position_ret(id_l, ct + l_sp)

def is_bootsel_pressed():
    """BOOTSELボタンの状態を取得"""
    return rp2.bootsel_button()

# ------------------------------------------------------------------------------
# PIDコントローラー Class
# ------------------------------------------------------------------------------
class PIDController:
    def __init__(self, kp, ki, kd, setpoint):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.setpoint = setpoint
        self.previous_error = 0
        self.integral = 0

    def update(self, current_value, dt):
        if dt <= 0:
            return 0
        
        error = self.setpoint - current_value
        
        self.integral += error * dt
        if self.integral > 500: self.integral = 500
        elif self.integral < -500: self.integral = -500

        derivative = (error - self.previous_error) / dt
        output = self.kp * error + self.ki * self.integral + self.kd * derivative
        self.previous_error = error
        return output

    def reset(self):
        self.integral = 0
        self.previous_error = 0

# ==============================================================================
# メイン初期化処理
# ==============================================================================
print("Slowly rotating Right Motor (id_r) to 7500...")
led.on()

slow_speed = 10
timeout_start = time.ticks_ms()
initial_pos = krs.read_position(id_r)

if initial_pos is not None and initial_pos > 0:
    if initial_pos < ct:
        search_speed = slow_speed
    else:
        search_speed = -slow_speed

    drive(-search_speed, 0)

    while True:
        try:
            current_pos = krs.read_position(id_r)
            if current_pos is not None and current_pos > 0:
                if (search_speed > 0 and current_pos >= ct) or (search_speed < 0 and current_pos <= ct):
                    drive(0, 0)
                    print("Reached 7500! Stopped.")
                    break
        except Exception:
            pass

        if time.ticks_diff(time.ticks_ms(), timeout_start) > 5000:
            drive(0, 0)
            print("Alignment timeout! Stopped.")
            break

        time.sleep(0.01)

drive(0, 0)
free()
led.off()
time.sleep(0.5)

print("Waiting for KRC-5FH button press...")

# ------------------------------------------------------------------------------
# 【状態1】待機中: ゆっくり点滅 (0.5s周期)
# ------------------------------------------------------------------------------
pitch = 0.0
last_blink = time.ticks_ms()
a, b = krs.get_5fh()

while b == 0:    
    a, b = krs.get_5fh()
    if time.ticks_diff(time.ticks_ms(), last_blink) > 500:
        led.toggle()
        last_blink = time.ticks_ms()

    time.sleep(0.02)
    try:
        eu = imu.euler()
        if eu[1] is not None:
            pitch = -eu[1]
    except Exception:
        pass

# ------------------------------------------------------------------------------
# 【状態2】キャリブレーション & 手放しブレ吸収中: 高速点滅 (0.1s周期)
# ------------------------------------------------------------------------------
print("Button Pressed! Hold stable...")

for _ in range(5):
    led.on()
    time.sleep(0.1)
    led.off()
    time.sleep(0.1)

try:
    eu = imu.euler()
    if eu[1] is not None:
        pitch = -eu[1]
except Exception:
    pass

target_angle = 3.4
print("Target Angle Set:", target_angle)

# PIDパラメータ設定
kp = 2.0
ki = 16.0
kd = 0.04

# 位置決め制御用のパラメータ設定
pos_kp = 0.0
r_pos = ct

# 旋回・トリム調整パラメータ
TURN_POWER = 150
TRIM_STEP = 0.1        # 1回の調整で動かす角度 (度)
TRIM_INTERVAL_MS = 150 # 押しっぱなし時の連続調整間隔 (ms)

pid_controller = PIDController(kp, ki, kd, target_angle)

# ==============================================================================
# 制御メインループ
# 【状態3】制御実行中: LED常時点灯（トリム調整時のみ一瞬消灯して合図）
# ==============================================================================
if __name__ == "__main__":
    pid_controller.reset()
    last_time = time.ticks_ms()
    last_valid_pitch = target_angle
    last_trim_time = 0
    
    led.on()
    loop_count = 0
    
    while True:
        current_time = time.ticks_ms()
        
        try:
            eu = imu.euler()
            if eu[1] is None:
                pitch = last_valid_pitch
            else:
                pitch = -eu[1]
                last_valid_pitch = pitch
        except Exception:
            pitch = last_valid_pitch

        # KRC-5FH コントローラー入力取得
        a, b = krs.get_5fh()

        # ----------------------------------------------------------------------
        # 転倒ガード & 緊急停止（a=8, 256 はトリム用に使用するためそれ以外で停止）
        # ----------------------------------------------------------------------
        if not ((-15 < pitch < 15) and (a in (0, 8, 256))):
            print("Fallen or Stop button detected! Final Target Angle:", round(target_angle, 2))
            free()
            led.off()
            break

        # ----------------------------------------------------------------------
        # 手動ピッチトリム調整 (a == 8 で +0.1度, a == 256 で -0.1度)
        # ----------------------------------------------------------------------
        if a in (8, 256) and time.ticks_diff(current_time, last_trim_time) > TRIM_INTERVAL_MS:
            if a == 8:
                target_angle += TRIM_STEP
            elif a == 256:
                target_angle -= TRIM_STEP
                
            pid_controller.setpoint = target_angle
            last_trim_time = current_time
            led.off()  # 調整受付の合図として一瞬消灯
            print("Trim Adjusted -> Target Angle:", round(target_angle, 2))
        elif a == 0:
            led.on()   # 通常制御中は常時点灯を維持

        # ----------------------------------------------------------------------
        # 前後進・旋回指令の計算
        # ----------------------------------------------------------------------
        ff = 0.0
        turn_speed = 0

        # 前後進（目標ピッチ角のオフセット）
        if b == 1:
            pos_kp = 0.0
            ff = -2.9
        elif b == 2:
            pos_kp = 0.0
            ff = 2.9
        else:
            pos_kp = 0.0

        # 左右旋回（前回と符号を反転）
        if b == 4:
            turn_speed = -TURN_POWER
        elif b == 8:
            turn_speed = TURN_POWER

        # 右モータ（id_r）の現在位置を取得して位置補正量を計算
        loop_count += 1
        if loop_count % 5 == 0:
            try:
                val = krs.read_position(id_r)
                if val is not None and val > 0:
                    r_pos = val
            except Exception:
                pass

        pos_error = r_pos - ct
        d_pos = pos_error * pos_kp

        dt = time.ticks_diff(current_time, last_time) / 1000.0
        
        if dt <= 0:
            time.sleep_ms(1)
            continue
            
        last_time = current_time

        # PIDバランス制御出力
        control_output = pid_controller.update(pitch + ff + d_pos, dt)        
        factor = 10
        base_speed = control_output * factor
        
        left_speed = int(base_speed + turn_speed)
        right_speed = int(base_speed - turn_speed)
        
        drive(right_speed, left_speed)
        time.sleep_ms(2)

    free()
    led.off()