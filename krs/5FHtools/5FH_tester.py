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