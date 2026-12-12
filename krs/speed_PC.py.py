import csv
import time
import serial
import numpy as np
import matplotlib.pyplot as plt

# --- 通信・保存設定 ---
COM_PORT = "COM4"
BAUDRATE = 115200
GRAPH_FILENAME = "sine_cmd_vs_speed_fixed.png"
CSV_FILENAME = "sine_measurement_data.csv"


def main():
    print(f"Connecting to {COM_PORT}...")
    records = []

    with serial.Serial(COM_PORT, BAUDRATE, timeout=1.0) as ser:
        time.sleep(0.2)
        # Picoのmain.pyを先頭から確実に開始させる (Ctrl-C -> Ctrl-D)
      #  ser.write(b"\x03")
      #  time.sleep(0.1)
      #  ser.reset_input_buffer()
      #  ser.write(b"\x04")

        print("Receiving data from Pico...")
        header_found = False

        while True:
            raw_line = ser.readline()
            if not raw_line:
                continue

            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line:
                continue

            # ソフトリブート時のシステムメッセージ等はスキップ
            if line.startswith("MPY:") or line.startswith("MicroPython") or line.startswith("Type "):
                continue

            print(line)

            if line == "Measurement Finished.":
                break

            if line.startswith("cmd_pulse,"):
                header_found = True
                continue

            if header_found:
                parts = line.split(",")
                if len(parts) == 6:
                    try:
                        records.append({
                            "cmd_pulse": int(parts[0]),
                            "r_sp": int(parts[1]),
                            "speed_mm_s": float(parts[2]),
                            "distance_mm": float(parts[3]),
                            "deadzone": int(parts[4]),
                            "npul": int(parts[5]),
                        })
                    except ValueError:
                        pass

    if not records:
        print("エラー: 有効なデータを受信できませんでした。")
        return

    # 受信データをCSVにも保存
    with open(CSV_FILENAME, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["cmd_pulse", "r_sp", "speed_mm_s", "distance_mm", "deadzone", "npul"]
        )
        writer.writeheader()
        writer.writerows(records)

    # --- グラフ描画 ---
    cmd = np.array([r["cmd_pulse"] for r in records])
    r_sp = np.array([r["r_sp"] for r in records])
    speed = np.array([r["speed_mm_s"] for r in records])
    dz = np.array([r["deadzone"] for r in records])
    t_sec = np.arange(len(records)) * 0.02  # 50Hz (20ms間隔)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))
    plt.subplots_adjust(hspace=0.35)

    # 上段: 指令値(cmd_pulse) vs 実測速度(speed_mm_s) のリニア性確認
    normal_mask = (dz == 0)
    dz_mask = (dz == 1)

    ax1.scatter(
        cmd[normal_mask], speed[normal_mask],
        c="tab:blue", alpha=0.7, s=22, label="Normal Zone (deadzone=0)"
    )
    if np.any(dz_mask):
        ax1.scatter(
            cmd[dz_mask], speed[dz_mask],
            c="tab:orange", alpha=0.8, s=28, marker="x", label="Wrap-around Hold (deadzone=1)"
        )

    # 線形近似直線の描画 (有効区間)
    if np.sum(normal_mask) > 2:
        coef = np.polyfit(cmd[normal_mask], speed[normal_mask], 1)
        x_line = np.linspace(7100, 7900, 100)
        y_line = np.polyval(coef, x_line)
        ax1.plot(
            x_line, y_line, "r--", linewidth=1.8,
            label=f"Linear Fit (slope={coef[0]:.3f} mm/s per pulse)"
        )

    ax1.axvline(7500, color="gray", linestyle=":", linewidth=1)
    ax1.axhline(0, color="gray", linestyle=":", linewidth=1)
    ax1.set_xlim(7050, 7950)
    ax1.set_title("Command Pulse vs Speed (Linearity Check: 7500 +/- 400)")
    ax1.set_xlabel("cmd_pulse (7100 - 7900)")
    ax1.set_ylabel("speed_mm_s [mm/s]")
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc="upper right")

    # 下段: 時系列波形 (r_sp と speed_mm_s の追従性)
    ax2.plot(t_sec, r_sp, color="tab:green", linestyle="--", linewidth=1.5, label="r_sp (7500 - cmd_pulse)")
    ax2.plot(t_sec, speed, color="tab:blue", linewidth=1.8, label="speed_mm_s [mm/s]")
    ax2.axhline(0, color="gray", linestyle=":", linewidth=1)
    ax2.set_title("Time Series: Command Offset (r_sp) & Measured Speed")
    ax2.set_xlabel("Time [s]")
    ax2.set_ylabel("Value (pulse / mm/s)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="upper right")

    plt.savefig(GRAPH_FILENAME, dpi=150, bbox_inches="tight")
    print(f"Graph saved as '{GRAPH_FILENAME}'.")


if __name__ == "__main__":
    main()
