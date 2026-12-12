#!/usr/bin/env micropython
from machine import Pin
import time
import math
from krs_driver_v2_1 import KRSdriver

# ==============================================================================
# 1. ロボット・サーボ基本設定（PWS仕様準拠）
# ==============================================================================
ID_R = 1          # 右車輪サーボID
ID_L = 2          # 左車輪サーボID
CT = 7500         # 回転モード停止（中立）値
LINEAR_MAX = 100  # リニア速度領域の目安 (7500 ± 400 -> 7100〜7900)
ABS_MAX = 4000    # サーボ指令値の絶対上限

krs = KRSdriver()

def free():
    """両車輪を脱力（フリー）状態にする（急ブレーキ発熱防止）"""
    krs.read_position_set_free(ID_R)
    krs.read_position_set_free(ID_L)

def drive(r_sp, l_sp, limit=LINEAR_MAX):
    """
    PWS差動ドライブ関数
    r_sp, l_sp: 正の値で前進、負の値で後退
    """
    r_sp = max(-limit, min(limit, int(r_sp)))
    l_sp = max(-limit, min(limit, int(l_sp)))

    # 左右サーボの取り付け向きに合わせた極性指令
    krs.set_position_ret(ID_R, CT + r_sp)
    krs.set_position_ret(ID_L, CT - l_sp)

# ==============================================================================
# 2. スムーズ加減速（0.5秒 S字プロファイル）制御関数
# ==============================================================================
def smooth_ramp(start_r, start_l, target_r, target_l, duration_ms=500, step_ms=10):
    """
    現在速度から目標速度まで、指定時間(デフォルト500ms=0.5秒)かけて
    S字カーブ（コサイン補間）で滑らかに速度を変化させる。
    左右の速度比率を維持するため、旋回中でも軌道を崩さずに加減速できる。
    """
    start_time = time.ticks_ms()

    while True:
        elapsed = time.ticks_diff(time.ticks_ms(), start_time)
        if elapsed >= duration_ms:
            break

        # 経過割合 t (0.0 -> 1.0)
        t = elapsed / duration_ms
        # S字補間係数 (0.0 -> 1.0): 発進直後と到達直前の速度変化を緩やかにする
        ease = 0.5 * (1.0 - math.cos(math.pi * t))

        cur_r = start_r + (target_r - start_r) * ease
        cur_l = start_l + (target_l - start_l) * ease

        drive(cur_r, cur_l, limit=ABS_MAX)
        time.sleep_ms(step_ms)

    # 最終目標値を確実にセット
    drive(target_r, target_l, limit=ABS_MAX)

def run_smooth_cycle(target_r, target_l, accel_ms=500, cruise_ms=1000, decel_ms=500, release_on_stop=True):
    """
    停止状態から「0.5秒でスムーズ加速 -> 定速走行 -> 0.5秒でスムーズ減速停止」を行う。
    ※定速走行を入れず「加速してすぐ減速停止」したい場合は cruise_ms=0 を指定。
    """
    # 1. スムーズ加速 (0 -> 目標速度 : 0.5秒)
    smooth_ramp(0, 0, target_r, target_l, duration_ms=accel_ms)

    # 2. 定速走行 (指定時間だけ目標速度を維持)
    if cruise_ms > 0:
        time.sleep_ms(cruise_ms)

    # 3. スムーズ減速 (目標速度 -> 0 : 0.5秒)
    smooth_ramp(target_r, target_l, 0, 0, duration_ms=decel_ms)

    # 4. 完全停止後にサーボを脱力して発熱・過電流を防止
    if release_on_stop:
        time.sleep_ms(50)
        free()

# ==============================================================================
# 3. 動作テスト
# ==============================================================================
if __name__ == "__main__":
    try:
        # パターン1: 直進 (速度350) を 0.5秒加速 -> 1.0秒定速 -> 0.5秒減速停止
        print("1. 直進: 0.5秒加速 -> 1.0秒定速 -> 0.5秒減速停止")
        run_smooth_cycle(target_r=350, target_l=350, accel_ms=500, cruise_ms=100, decel_ms=500)
        time.sleep(1.0)

        # パターン2: 定速区間なし（0.5秒で加速し、すぐ0.5秒で減速停止）
        print("2. ショート移動: 0.5秒加速 -> 0.5秒減速停止")
        run_smooth_cycle(target_r=300, target_l=300, accel_ms=500, cruise_ms=0, decel_ms=500)
        time.sleep(1.0)

        # パターン3: 右カーブ走行 (左:360, 右:180) も左右比を保ったまま0.5秒で加減速停止
        print("3. カーブ走行: 0.5秒加速 -> 0.5秒定速 -> 0.5秒減速停止")
        run_smooth_cycle(target_r=180, target_l=360, accel_ms=500, cruise_ms=500, decel_ms=500)
        print("全動作完了")

    except KeyboardInterrupt:
        free()
    finally:
        free()