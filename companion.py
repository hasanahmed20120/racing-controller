"""
Racing Controller - PC Companion
Reads ESP32 serial data and converts to real keypresses.
Run as Administrator (keyboard library needs it on Windows).
"""

import sys
import os
import json
import time
import serial
import serial.tools.list_ports
import keyboard

BAUD = 115200
TAP_COOLDOWN = 0.5
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

def load_remap():
    try:
        with open(CONFIG_PATH, "r") as f:
            return json.load(f).get("remap", {})
    except Exception:
        return {}

def find_esp32_port():
    for p in serial.tools.list_ports.comports():
        desc = p.description.lower()
        if any(x in desc for x in ["cp210", "ch340", "ch9102", "uart", "esp32", "silicon labs", "usb-enhanced"]):
            return p.device
    return None

def main():
    print(r"""
  ____
 |  _ \ ___ ___ ___
 | |_) / __/ __/ _ \
 |  _ < (__\__ \  __/
 |_| \_\___|___/\___|  CTRL
  Racing Controller v1.0
""")
    remap = load_remap()
    print(f"Loaded remap: {remap}")

    port = find_esp32_port()
    if not port:
        print("ESP32 not found automatically. Available ports:")
        for p in serial.tools.list_ports.comports():
            print(f"  {p.device} -- {p.description}")
        port = input("Enter your COM port (e.g. COM3): ").strip()

    print(f"Connecting to {port}...")
    try:
        ser = serial.Serial(port, BAUD, timeout=1)
    except serial.SerialException as e:
        print(f"Error: {e}")
        input("Press Enter to exit.")
        sys.exit(1)

    print(f"Connected on {port}! Racing controller is active.")
    print("Press MODE button on ESP32 to toggle Bluetooth.")
    print("Ctrl+C to quit.\n")

    held_keys = set()
    last_tap = {}
    last_release = {}
    RELEASE_COOLDOWN = 0.5

    try:
        while True:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            if line == "READY":
                print("Controller ready.")

            elif line == "BT_ON":
                print("[BT mode ON - serial paused]")
                for k in list(held_keys):
                    keyboard.release(k)
                held_keys.clear()

            elif line == "BT_OFF":
                print("[BT mode OFF - serial active]")

            elif line.startswith("T:") and len(line) == 3:
                key = remap.get(line[2], line[2])
                now = time.time()
                if key in last_tap and (now - last_tap[key]) < TAP_COOLDOWN:
                    continue
                last_tap[key] = now
                keyboard.press_and_release(key)

            elif line.startswith("P:") and len(line) == 3:
                key = remap.get(line[2], line[2])
                now = time.time()
                if key in last_release and (now - last_release[key]) < RELEASE_COOLDOWN:
                    continue
                keyboard.press(key)
                held_keys.add(key)

            elif line.startswith("R:") and len(line) == 3:
                key = remap.get(line[2], line[2])
                keyboard.release(key)
                held_keys.discard(key)
                last_release[key] = time.time()

    except KeyboardInterrupt:
        print("\nStopping...")
        for k in held_keys:
            keyboard.release(k)
        ser.close()

if __name__ == "__main__":
    main()
