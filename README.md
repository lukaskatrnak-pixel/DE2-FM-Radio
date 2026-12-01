# DE2-FM-Radio (Raspberry Pi Pico W)

[![MicroPython](https://img.shields.io/badge/MicroPython-v1.XX.X-blue.svg)](https://micropython.org/)
[![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%20Pico%20W-red.svg)](https://www.raspberrypi.com/products/raspberry-pi-pico/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

FM Radio Receiver embedded systems term project for the **Digital Electronics 2 (DE2)** course at the **Faculty of Electrical Engineering and Communication (FEEC), Brno University of Technology (BUT)**.

---

## Team Members & Responsibilities

| Name | Role |
|---|---|
| **Lukáš Katrňák** | README, documentation, schematic |
| **Aitken Alisher** | Source code, drivers |
| **Murat Assiya** | Poster, Design |

---

## 1. Project Overview

This project develops a compact FM receiver with digital tuning. A **Raspberry Pi Pico W** controls an **Si4703 FM tuner** through I2C. A rotary encoder provides volume, preset, and seek control, while an OLED display presents frequency, RDS station name, volume, mode, and signal strength (RSSI).

### Problem Statement
Simple analog FM receivers lack precise digital frequency control, visual feedback about signal quality or station identity (RDS), and convenient switching between preset stations. Designing a compact digital FM receiver on a microcontroller requires coordinating separate communication buses, handling mechanical user input reliably without contact bounce, and updating status information (RSSI and RDS) continuously without disrupting audio playback or interface responsiveness.

### Solution Summary
The **FM Radio Receiver** is based on the **Raspberry Pi Pico W** running MicroPython. It:
1. Tunes FM frequencies (87.5–108.0 MHz, 100 kHz European spacing) using an **Si4703** I2C tuner module.
2. Displays the current frequency, RDS station name, volume, mode (`VOL` / `STN` / `SEEK`), and RSSI on a **1.3" 128x64 OLED (SH1106)** display.
3. Allows volume control, preset switching, and automatic station seeking using a **KY-040** rotary encoder with push-button.

---

## 2. Features and Scope

### Minimum Working Scope
- Control the receiver using a KY-040 rotary encoder.
- Switch between `VOL` (volume), `STN` (station presets), and `SEEK` (auto-seek) modes using the encoder push-button.
- Display the selected frequency, RDS station name (when broadcast), volume, mode, and RSSI on a 1.3" SH1106 OLED screen.
- Route audio from the Si4703 3.5 mm headphone jack to headphones or a powered amplifier (the headphone cable also serves as the FM antenna).

### Planned Extensions
- Manual 0.1 MHz step tuning mode (`TUNE`) and moving preset definitions into `src/presets.py` with persistence.
- Non-blocking multitasking using `uasyncio` and GPIO interrupts.
- Optional secondary 4-digit display.

*These extensions are project goals, not claims of completed or tested functionality.*

---

## 3. Hardware, Wiring & Pinout

### Hardware Components

| Component | Description / Specifications | Interface / Protocol |
|---|---|---|
| [**Raspberry Pi Pico W**](https://datasheets.raspberrypi.com/picow/pico-w-datasheet.pdf) | RP2040 microcontroller, 3.3 V logic | Core controller |
| [**DFRobot Gravity: Expansion Board**](https://www.dfrobot.com/product-2393.html) | IO expansion board for Raspberry Pi Pico W | 3.3 V / GND distribution & pin headers |
| [**FM Module**](https://cdn.sparkfun.com/assets/f/0/9/0/1/Si4702-03-C19-1.pdf) | Silicon Labs Si4703 FM Tuner breakout (`HW-322`, `0x10`) | I2C0 (100 kHz) + RST |
| [**Display**](https://cdn.velleman.eu/downloads/29/infosheets/sh1106_datasheet.pdf) | 1.3" OLED 128x64 px, SH1106 (`0x3C`) | I2C1 (400 kHz) |
| [**Rotary Encoder**](https://www.handsontec.com/dataspecs/module/Rotary%20Encoder.pdf) | KY-040 with push-button | Digital GPIO (`PULL_UP`) |
| **Audio Output** | Headphones / powered speaker (3.5 mm jack) | Analog audio from Si4703 |


### Block & Wiring Diagram

![System Block Diagram](images/block_diagram.svg)

### Wiring Schematic


![Wiring Schematic](images/schema.svg)

### Pin Mapping (matches `src/config.py`)

All modules operate on **3.3 V logic** powered from Pico pin `3V3(OUT)` (Pin 36) via the expansion shield and share a **common GND**. Never connect a speaker directly to a Pico GPIO pin.

| Module | Signal | Pico GPIO | Physical Pin | Bus / Mode |
|---|---|---|---|---|
| **Si4703** | SDIO (SDA) | `GP4` | Pin 6 | `I2C0` (100 kHz) |
| **Si4703** | SCLK (SCL) | `GP5` | Pin 7 | `I2C0` (100 kHz) |
| **Si4703** | RST | `GP18` | Pin 24 | Digital OUT |
| **OLED 1.3" (SH1106)** | SDA | `GP2` | Pin 4 | `I2C1` (400 kHz) |
| **OLED 1.3" (SH1106)** | SCK (SCL) | `GP3` | Pin 5 | `I2C1` (400 kHz) |
| **KY-040** | CLK | `GP14` | Pin 19 | Digital IN (`PULL_UP`) |
| **KY-040** | DT | `GP15` | Pin 20 | Digital IN (`PULL_UP`) |
| **KY-040** | SW | `GP16` | Pin 21 | Digital IN (`PULL_UP`) |

---

## 4. Repository Layout

```text
DE2-FM-Radio/
├── README.md
├── LICENSE
├── .gitignore
├── docs/
│   └── pin_mapping.md        # TODO: doplnit Sphinx soubory (conf.py, index.rst)
├── images/
│   └── schema.svg
├── src/
│   ├── config.py             # GPIO pinout and radio constants
│   ├── main.py               # Main application loop
│   ├── si4703.py             # Si4703 I2C FM tuner driver class (tuning, seek, RDS)
│   ├── sh1106_i2c.py         # Custom SH1106 I2C OLED display driver
│   ├── oled_ui.py            # OLED display UI wrapper class
│   ├── rotary_encoder.py     # KY-040 rotary encoder class
│   └── presets.py            # Station presets (placeholder)
└── tests/
    ├── test_i2c_scan.py
    ├── test_encoder.py
    ├── test_display.py
    └── test_radio.py
```

---

## 5. Software Architecture, Timing & Libraries

### Software Modules
- `src/config.py` — centralized GPIO configuration, I2C parameters, FM band limits, and seek threshold.
- `src/si4703.py` — `Si4703` driver class (2-wire I2C init sequence, tuning, volume, RSSI readout, auto-seek, and RDS station name decoding).
- `src/sh1106_i2c.py` — custom minimal `SH1106_I2C` low-level I2C driver built on MicroPython's `framebuf`.
- `src/oled_ui.py` — `OLEDUI` class for rendering frequency, RDS station name, RSSI, volume, active mode, and status messages.
- `src/rotary_encoder.py` — `RotaryEncoder` class for polled reading of rotation steps and debounced button presses.
- `src/presets.py` — placeholder preset list *(not yet imported; `main.py` currently defines Brno station presets directly)*.
- `src/main.py` — main application integrating tuner, encoder, and display (`VOL` / `STN` / `SEEK` modes).

### Task Timing & Concurrency
- **Current prototype (`src/main.py`):** Polls the encoder every **5 ms**, polls RDS every **25 ms**, applies volume/preset/seek changes on input, and refreshes RSSI + OLED display every **1000 ms** (or immediately on change).
- **Planned non-blocking design (`uasyncio` + IRQ):** *(TODO: přepsat `rotary_encoder.py` a `main.py` podle této tabulky)*

| Task / Handler | Mechanism | Interval / Trigger | Responsibility |
|---|---|---|---|
| **Encoder IRQ** | `Pin.irq` (falling edge) | Asynchronous (event) | Only updates step counter `delta` or `btn_pressed` flag (200 ms debounce); no I2C calls in IRQ. |
| **`control_task`** | `uasyncio` coroutine | 20 ms | Reads encoder flags, switches `VOL`/`STN`/`SEEK` mode, updates `Si4703`, sets `ui_dirty`. |
| **`rssi_task`** | `uasyncio` coroutine | 1000 ms | Reads RSSI from Si4703 register `0x0A` and marks UI for refresh. |
| **`ui_task`** | `uasyncio` coroutine | 50 ms (on `ui_dirty`) | Redraws OLED only when state or RSSI changes. |

### MicroPython & Used Libraries

| Library / Module | Type | Purpose | Source / License |
|---|---|---|---|
| **MicroPython v1.XX.X** *(TODO: doplnit přesnou verzi z `os.uname()`)* | Firmware | Runtime for Raspberry Pi Pico W (RP2040) | micropython.org (MIT) |
| `machine` (`Pin`, `I2C`) | Built-in | GPIO, hardware I2C0/I2C1 | MicroPython stdlib |
| `time` (`sleep_ms`, `ticks_ms`, `ticks_diff`) | Built-in | Reset timing, polling intervals, and button debouncing | MicroPython stdlib |
| `framebuf` (`FrameBuffer`, `MONO_VLSB`) | Built-in | Graphics framebuffer used by `SH1106_I2C` | MicroPython stdlib |
| `uasyncio` | Built-in | Cooperative multitasking *(planned, not yet used in current code)* | MicroPython stdlib |
| `src/sh1106_i2c.py` | Custom driver | Low-level I2C driver for 1.3" SH1106 128x64 OLED display | Original project code (MIT) |
| `src/si4703.py` | Custom driver | Si4703 FM tuner, auto-seek, and RDS driver | Original project code (MIT), based on Silicon Labs AN230 & SparkFun hookup guide |

---
## 6. Operating Instructions

Before powering the Pico W, plug 3.5 mm headphones (or an AUX cable to a powered speaker) into the Si4703 jack, as the cable acts as the FM antenna. After running `src/main.py`, the receiver tunes to the first preset (`88.3 MHz`), sets the volume to `5`, and starts in **`VOL`** mode.

### Controls (KY-040 Rotary Encoder)
- **Press the encoder button** to cycle through operating modes: **`VOL` → `STN` → `SEEK`**.
  - **`VOL` (Volume):** Rotate clockwise/counter-clockwise to adjust audio volume (`0`–`15`).
  - **`STN` (Station Presets):** Rotate to switch between preconfigured Brno FM stations (`88.3`, `96.8`, `99.0`, `103.0`, `105.5`, `89.5`, `100.2 MHz`).
  - **`SEEK` (Auto-Seek):** Rotate clockwise to automatically search for the next station up, or counter-clockwise to search down (the display shows `SEEKING...` during the search).

### OLED Display
The 1.3" SH1106 screen displays:
- **Line 1:** Decoded RDS station name (or `PICO FM RADIO` until RDS data is received).
- **Line 2:** Currently tuned frequency in MHz.
- **Line 3:** Signal strength (`RSSI`), refreshed automatically every second.
- **Line 4:** Current volume level (`0`–`15`) and active control mode (`VOL`, `STN`, or `SEEK`).


## 7. Testing Plan

1. Verify 3.3 V power and common ground wiring.
2. Scan both I2C buses (`tests/test_i2c_scan.py`); confirm `0x10` (Si4703) on I2C0 and `0x3C` (OLED SH1106) on I2C1.
3. Test the rotary encoder and button independently (`tests/test_encoder.py`).
4. Test OLED text output (`tests/test_display.py`).
5. Initialize the Si4703 and tune a known local FM station (`tests/test_radio.py`).
6. Check audio quality, RSSI updates, and user-interface responsiveness.

### Test Results & Prototype Photos

<table>
  <tr>
    <th width="50%">I2C, OLED &amp; FM Radio Test Output</th>
    <th width="50%">Rotary Encoder Test Output</th>
  </tr>
  <tr>
    <td align="center">
      <img src="images/test_1.png" alt="I2C, OLED and Radio Test" height="260">
    </td>
    <td align="center">
      <img src="images/test_2.png" alt="Rotary Encoder Test" height="260">
    </td>
  </tr>
  <tr>
    <th width="50%">OLED Display Output</th>
    <th width="50%">Complete Breadboard Prototype</th>
  </tr>
  <tr>
    <td align="center">
      <img src="images/display.jpg" alt="OLED Display" height="280">
    </td>
    <td align="center">
      <img src="images/prototype.jpg" alt="Breadboard Prototype" height="280">
    </td>
  </tr>
</table>

## 8. Project Progress & Checklist

- [x] **Hardware:** Breadboard assembly on DFRobot Gravity Expansion Board and verified wiring.
- [x] **Drivers:** Reusable MicroPython classes (`Si4703`, `SH1106_I2C`, `OLEDUI`, `RotaryEncoder`).
- [x] **Component Testing:** Standalone verification scripts (`test_i2c_scan.py`, `test_encoder.py`, `test_display.py`, `test_radio.py`, `test_seek_rds.py`).
- [x] **Integration:** Complete working application in `main.py` with `VOL`, `STN`, and `SEEK` modes and `ticks_ms()` periodic polling.
- [x] **Extensions:** Station presets, automatic station seek (`SEEK`), and live RDS station name decoding.
- [x] **Design:** Block diagram, finalized schematic (`images/schema.svg`), and unified pin mapping.
- [ ] **Documentation:** Sphinx API docs setup (`docs/conf.py`, `docs/index.rst`) and final README polish.
- [ ] **Deliverables:** A3 poster and 1–2 min demonstration video.
