"""
Racing Controller - Configuration GUI
Shows button mappings, allows remapping via keyboard or scanning from ESP32.
"""

import os
import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

SPECIAL_KEYS = {
    "space": "space",
    " ": "space",
    "Return": "enter",
    "Escape": "esc",
    "Shift_L": "left shift",
    "Shift_R": "right shift",
    "Control_L": "left ctrl",
    "Control_R": "right ctrl",
    "Alt_L": "left alt",
    "Alt_R": "right alt",
    "Tab": "tab",
    "BackSpace": "backspace",
    "Up": "up",
    "Down": "down",
    "Left": "left",
    "Right": "right",
}


class ControllerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Racing Controller Config")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        ico_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.ico")
        if os.path.exists(ico_path):
            self.root.iconbitmap(ico_path)

        self.config = self.load_config()
        self.remap = self.config.get("remap", {})
        self.buttons = self.config.get("buttons", [])
        self.hold_keys = self.config.get("hold_keys", [])

        self.scanning = False
        self.scan_serial = None
        self.scan_thread = None
        self.waiting_for_key = None  # index of button waiting for keyboard input
        self.key_labels = []
        self.action_labels = []
        self.type_labels = []
        self.remap_buttons = []

        self.build_ui()

    def load_config(self):
        try:
            with open(CONFIG_PATH, "r") as f:
                return json.load(f)
        except Exception:
            return {
                "remap": {},
                "hold_keys": ["w", "a", "s", "d", "e"],
                "buttons": [
                    {"pin": 16, "esp_key": "w", "label": "W"},
                    {"pin": 17, "esp_key": "s", "label": "S"},
                    {"pin": 18, "esp_key": "a", "label": "A"},
                    {"pin": 19, "esp_key": "d", "label": "D"},
                    {"pin": 21, "esp_key": "l", "label": "L"},
                    {"pin": 22, "esp_key": "f", "label": "F"},
                    {"pin": 23, "esp_key": "h", "label": "H"},
                    {"pin": 25, "esp_key": "g", "label": "G"},
                    {"pin": 26, "esp_key": "e", "label": "E"},
                    {"pin": 27, "esp_key": "q", "label": "Q"},
                    {"pin": 33, "esp_key": "r", "label": "R"},
                    {"pin": 4,  "esp_key": " ", "label": "SPACE"},
                ]
            }

    def save_config(self):
        self.config["remap"] = self.remap
        self.config["hold_keys"] = self.hold_keys
        with open(CONFIG_PATH, "w") as f:
            json.dump(self.config, f, indent=2)

    def get_pc_key(self, esp_key):
        mapped = self.remap.get(esp_key, esp_key)
        if mapped == " ":
            return "SPACE"
        return mapped.upper()

    def build_ui(self):
        bg = "#1e1e2e"
        fg = "#cdd6f4"
        accent = "#89b4fa"
        green = "#a6e3a1"
        yellow = "#f9e2af"
        surface = "#313244"
        red = "#f38ba8"

        # Title
        title = tk.Label(self.root, text="Racing Controller", font=("Segoe UI", 18, "bold"),
                         bg=bg, fg=accent)
        title.pack(pady=(15, 5))

        subtitle = tk.Label(self.root, text="Button Mapping Configuration", font=("Segoe UI", 10),
                            bg=bg, fg="#6c7086")
        subtitle.pack(pady=(0, 15))

        # Table header
        header_frame = tk.Frame(self.root, bg=surface)
        header_frame.pack(fill="x", padx=20)

        headers = [("Pin", 6), ("ESP Key", 8), ("PC Key", 10), ("Type", 8), ("", 10)]
        for text, w in headers:
            tk.Label(header_frame, text=text, font=("Segoe UI", 9, "bold"),
                     bg=surface, fg="#6c7086", width=w, anchor="center").pack(side="left", padx=5, pady=6)

        # Scrollable button list
        list_frame = tk.Frame(self.root, bg=bg)
        list_frame.pack(fill="both", padx=20, pady=(0, 10))

        for i, btn in enumerate(self.buttons):
            row_bg = surface if i % 2 == 0 else "#2a2a3c"
            row = tk.Frame(list_frame, bg=row_bg)
            row.pack(fill="x", pady=1)

            # Pin
            tk.Label(row, text=str(btn["pin"]), font=("Consolas", 11),
                     bg=row_bg, fg="#6c7086", width=6, anchor="center").pack(side="left", padx=5, pady=4)

            # ESP Key
            esp_display = "SPC" if btn["esp_key"] == " " else btn["esp_key"].upper()
            tk.Label(row, text=esp_display, font=("Consolas", 11, "bold"),
                     bg=row_bg, fg=fg, width=8, anchor="center").pack(side="left", padx=5, pady=4)

            # PC Key (action)
            pc_key = self.get_pc_key(btn["esp_key"])
            action_lbl = tk.Label(row, text=pc_key, font=("Consolas", 12, "bold"),
                                  bg=row_bg, fg=green, width=10, anchor="center")
            action_lbl.pack(side="left", padx=5, pady=4)
            self.action_labels.append(action_lbl)

            # Type (hold/tap)
            is_hold = btn["esp_key"] in self.hold_keys
            type_text = "HOLD" if is_hold else "TAP"
            type_color = yellow if is_hold else accent
            type_lbl = tk.Label(row, text=type_text, font=("Segoe UI", 9, "bold"),
                                bg=row_bg, fg=type_color, width=8, anchor="center")
            type_lbl.pack(side="left", padx=5, pady=4)
            self.type_labels.append(type_lbl)

            # Remap button
            remap_btn = tk.Button(row, text="Remap", font=("Segoe UI", 9),
                                  bg=accent, fg="#1e1e2e", relief="flat", cursor="hand2",
                                  width=8, command=lambda idx=i: self.start_remap(idx))
            remap_btn.pack(side="left", padx=5, pady=4)
            self.remap_buttons.append(remap_btn)

        # Bottom buttons
        btn_frame = tk.Frame(self.root, bg=bg)
        btn_frame.pack(fill="x", padx=20, pady=(5, 15))

        self.scan_btn = tk.Button(btn_frame, text="Scan Button", font=("Segoe UI", 11, "bold"),
                                  bg=yellow, fg="#1e1e2e", relief="flat", cursor="hand2",
                                  width=14, height=1, command=self.toggle_scan)
        self.scan_btn.pack(side="left", padx=5)

        save_btn = tk.Button(btn_frame, text="Save Config", font=("Segoe UI", 11, "bold"),
                             bg=green, fg="#1e1e2e", relief="flat", cursor="hand2",
                             width=14, height=1, command=self.on_save)
        save_btn.pack(side="left", padx=5)

        reset_btn = tk.Button(btn_frame, text="Reset All", font=("Segoe UI", 11, "bold"),
                              bg=red, fg="#1e1e2e", relief="flat", cursor="hand2",
                              width=14, height=1, command=self.reset_all)
        reset_btn.pack(side="left", padx=5)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status = tk.Label(self.root, textvariable=self.status_var, font=("Segoe UI", 9),
                          bg="#181825", fg="#6c7086", anchor="w", padx=10, pady=4)
        status.pack(fill="x", side="bottom")

        # Bind keyboard events
        self.root.bind("<Key>", self.on_key_press)
        self.root.bind("<Escape>", self.cancel_remap)

    def start_remap(self, idx):
        self.waiting_for_key = idx
        btn = self.buttons[idx]
        esp_display = "SPACE" if btn["esp_key"] == " " else btn["esp_key"].upper()
        self.status_var.set(f"Press a key on your KEYBOARD to assign to {esp_display}...")
        self.action_labels[idx].config(text="???", fg="#f38ba8")
        self.root.focus_set()

    def on_key_press(self, event):
        if self.waiting_for_key is None:
            return

        idx = self.waiting_for_key
        self.waiting_for_key = None
        btn = self.buttons[idx]
        esp_key = btn["esp_key"]

        # Get the key name
        if event.keysym in SPECIAL_KEYS:
            new_key = SPECIAL_KEYS[event.keysym]
        elif len(event.char) == 1 and event.char.isprintable():
            new_key = event.char.lower()
        else:
            new_key = event.keysym.lower()

        # Update remap
        if new_key == esp_key:
            if esp_key in self.remap:
                del self.remap[esp_key]
        else:
            self.remap[esp_key] = new_key

        # Update display
        display = new_key.upper() if new_key != " " else "SPACE"
        self.action_labels[idx].config(text=display, fg="#a6e3a1")
        self.status_var.set(f"Mapped {btn['label']} → {display}  (click Save to apply)")

    def cancel_remap(self, event=None):
        if self.waiting_for_key is not None:
            idx = self.waiting_for_key
            self.waiting_for_key = None
            pc_key = self.get_pc_key(self.buttons[idx]["esp_key"])
            self.action_labels[idx].config(text=pc_key, fg="#a6e3a1")
            self.status_var.set("Remap cancelled")

    def toggle_scan(self):
        if self.scanning:
            self.stop_scan()
        else:
            self.start_scan()

    def start_scan(self):
        if not HAS_SERIAL:
            messagebox.showerror("Error", "pyserial not installed.\nRun: pip install pyserial")
            return

        port = None
        for p in serial.tools.list_ports.comports():
            desc = p.description.lower()
            if any(x in desc for x in ["cp210", "ch340", "ch9102", "uart", "esp32", "silicon labs", "usb-enhanced"]):
                port = p.device
                break

        if not port:
            messagebox.showerror("Error", "ESP32 not found.\nMake sure it's plugged in and companion.py is NOT running.")
            return

        try:
            self.scan_serial = serial.Serial(port, 115200, timeout=0.5)
        except serial.SerialException as e:
            messagebox.showerror("Error", f"Can't open {port}:\n{e}\n\nClose Arduino IDE / companion.py first.")
            return

        self.scanning = True
        self.scan_btn.config(text="Stop Scan", bg="#f38ba8")
        self.status_var.set(f"Scanning on {port} — press a button on your controller...")

        self.scan_thread = threading.Thread(target=self.scan_loop, daemon=True)
        self.scan_thread.start()

    def stop_scan(self):
        self.scanning = False
        self.scan_btn.config(text="Scan Button", bg="#f9e2af")
        if self.scan_serial and self.scan_serial.is_open:
            self.scan_serial.close()
        self.status_var.set("Scan stopped")

    def scan_loop(self):
        while self.scanning:
            try:
                line = self.scan_serial.readline().decode("utf-8", errors="ignore").strip()
                if not line:
                    continue

                esp_key = None
                if line.startswith("T:") and len(line) == 3:
                    esp_key = line[2]
                elif line.startswith("P:") and len(line) == 3:
                    esp_key = line[2]

                if esp_key is not None:
                    self.root.after(0, self.on_scan_detect, esp_key)

            except Exception:
                if self.scanning:
                    self.root.after(0, self.stop_scan)
                break

    def on_scan_detect(self, esp_key):
        for i, btn in enumerate(self.buttons):
            if btn["esp_key"] == esp_key:
                display = "SPACE" if esp_key == " " else esp_key.upper()
                self.status_var.set(f"Detected: {btn['label']} (GPIO {btn['pin']}) — click Remap to change its key")

                # Flash the row
                self.action_labels[i].config(fg="#f9e2af")
                self.root.after(500, lambda idx=i: self.action_labels[idx].config(fg="#a6e3a1"))
                return

        self.status_var.set(f"Detected unknown key: '{esp_key}'")

    def on_save(self):
        self.save_config()
        self.status_var.set("Config saved! Restart companion.py to apply changes.")
        messagebox.showinfo("Saved", "Config saved to config.json\nRestart companion.py to apply.")

    def reset_all(self):
        if messagebox.askyesno("Reset", "Reset all remaps to default (no remapping)?"):
            self.remap = {}
            for i, btn in enumerate(self.buttons):
                display = "SPACE" if btn["esp_key"] == " " else btn["esp_key"].upper()
                self.action_labels[i].config(text=display, fg="#a6e3a1")
            self.status_var.set("All remaps cleared — click Save to apply")


def main():
    root = tk.Tk()
    app = ControllerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
