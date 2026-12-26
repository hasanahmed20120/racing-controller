<p align="center">
  <img src="logo.png" width="180" alt="Racing Controller logo">
</p>

<h1 align="center">Racing Controller</h1>
<p align="center">DIY 12-button game controller built with an ESP32 WROOM-32.<br>Works over USB (serial) and Bluetooth — plug in or go wireless.</p>

---

## What is this

A custom racing controller I built for PC and mobile games. 12 buttons wired to an ESP32, runs through a Python companion app on PC (serial mode) or connects straight to your phone via Bluetooth.

All buttons are hold-type — press and they stay pressed, just like a real keyboard. Debounced and noise-filtered so nothing double-presses or sticks.

## Features

- 12 programmable buttons (WASD + 8 extra)
- USB wired mode via Python companion app
- Bluetooth mode (BLE keyboard) for phone/tablet
- Toggle between USB and BT with one button
- GUI config tool to remap keys
- Proper debounce — no ghost presses

## Wiring

Each button goes between its GPIO pin and GND. INPUT_PULLUP is enabled so no resistors needed.

| Button | GPIO | Default Key |
|--------|------|-------------|
| W | 16 | w |
| S | 17 | s |
| A | 18 | a |
| D | 19 | d |
| L | 21 | l |
| F | 22 | f |
| H | 23 | r |
| G | 25 | e |
| E | 26 | p |
| Q | 27 | h |
| R | 33 | q |
| SPC | 13 | n |
| MODE | 32 | *(toggle BT)* |
| LED | 2 | *(BT indicator)* |

## Setup

### What you need

- ESP32 WROOM-32 board
- 13 push buttons + wires
- USB cable
- Arduino IDE

### Step 1 — Flash the ESP32

1. Open Arduino IDE
2. Go to **File > Preferences**, paste this in "Additional Board Manager URLs":
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
3. Go to **Tools > Board > Board Manager**, search `esp32`, install it
4. Go to **Sketch > Include Library > Manage Libraries**, search `ESP32 BLE Keyboard` by T-vK, install it
5. Open `racing_controller.ino`, select your board and port, hit Upload

### Step 2 — PC companion setup

Open PowerShell and paste this whole block:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force; $p = "$env:USERPROFILE\Documents\racing_controller"; if (Test-Path "$p\setup.ps1") { & "$p\setup.ps1" } else { Write-Host "Put the project files in $p first" -ForegroundColor Red }
```

This installs Python + libraries and creates a desktop shortcut.

### Step 3 — Use it

1. Plug in the ESP32
2. Double-click **Racing Controller** on your desktop
3. It auto-detects the ESP32 and starts translating button presses to keyboard input
4. Press the **MODE** button on the controller to switch to Bluetooth

## Config GUI

Run `controller_gui.py` to open the config tool. You can:

- See all button mappings
- Remap any button to a different key
- Scan buttons by pressing them on the controller
- Save and load config

## Files

| File | What it does |
|------|-------------|
| `racing_controller.ino` | ESP32 firmware |
| `companion.py` | PC serial bridge — turns serial data into keypresses |
| `controller_gui.py` | Tkinter config GUI |
| `setup.ps1` | Auto-installer script |
| `start_controller.bat` | Launcher for companion |
| `config.json` | Saved button mappings |

## License

Do whatever you want with it. MIT.
