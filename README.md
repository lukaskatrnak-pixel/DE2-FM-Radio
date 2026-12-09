# DE2-FM-Radio (Raspberry Pi Pico W)

[![MicroPython](https://img.shields.io/badge/MicroPython-v1.29.0-blue.svg)](https://micropython.org/)
[![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%20Pico%20W-red.svg)](https://www.raspberrypi.com/products/raspberry-pi-pico/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

FM Radio Receiver embedded systems term project for the **Digital Electronics 2 (DE2)** course at the **Faculty of Electrical Engineering and Communication (FEEC), Brno University of Technology (BUT)**.

### Presentation & Deliverables
* **Project Poster (A3):** [docs/poster.pdf](docs/poster.pdf) 
* **Demonstration Video:** [Watch Demo Video](https://youtu.be/GRgLFLtUM10)
* **Step-by-Step Guide:** [docs/how_it_works.md](docs/how_it_works.md)

---

## Team Members & Responsibilities

| Name | Role |
|---|---|
| **Lukáš Katrňák** | README, documentation, schematic |
| **Aitken Alisher** | Source code, drivers |
| **Murat Assiya** | Poster, design |

---

## 1. Project Overview

This project develops a compact FM receiver with digital tuning. A **Raspberry Pi Pico W** controls an **Si4703 FM tuner** over I2C, reads user input from a **KY-040** rotary encoder, and displays frequency, RDS station name, volume, mode, and signal strength (RSSI) on a **1.3" SH1106 OLED**.

### Problem Statement
Simple analog FM receivers lack precise digital frequency control, visual feedback about signal quality or station identity (RDS), and convenient preset switching. Building a compact digital receiver requires coordinating separate I2C buses, debouncing mechanical input, and updating status data (RSSI and RDS) without disrupting audio playback.

### Solution Summary
The receiver runs MicroPython on a **Raspberry Pi Pico W** and:
1. Tunes FM frequencies (87.5–108.0 MHz, 100 kHz European spacing, 50 µs de-emphasis) using an **Si4703** I2C tuner.
2. Displays frequency, decoded RDS station name, volume, mode (`VOL` / `STN` / `SEEK`), and RSSI on a **1.3" 128×64 SH1106 OLED**.
3. Controls volume, presets, and auto-seek using a **KY-040** rotary encoder with push-button.
4. Outputs analog stereo audio directly from the Si4703 3.5 mm jack to headphones or a powered speaker (never from a Pico GPIO); the audio cable acts as the FM antenna.

---

## 2. Features, Assumptions & Limitations

### Implemented Scope
* Single-knob control (`KY-040`) switching between `VOL` (0–15), `STN` (7 Brno presets), and `SEEK` (auto-seek up/down).
* Live RDS Program Service (0A/0B) station name decoding and periodic RSSI readout.
* Startup I2C device checks (`OSError` if Si4703 or OLED is missing) and runtime `OSError` handling during tuning, seeking, RDS, and RSSI reads (`RSSI: -1` on error).

### Assumptions & Limitations
* **Antenna:** Headphones or an AUX cable must remain plugged into the Si4703 3.5 mm jack to serve as the FM antenna.
* **Indoor reception:** Weak indoor signals lower RSSI and cause RDS bit errors, which can prevent station names from decoding or cause `SEEK` to skip stations below `SEEK_THRESHOLD = 20`.
* **Polling & seek wait:** Very fast encoder rotation can occasionally miss steps at 5 ms polling; hardware `SEEK` waits for the `STC` flag (up to 10 s timeout) while displaying `SEEKING...`.
* **Presets:** Stored in `src/main.py` rather than non-volatile flash.
* **No station saving or persistent state:** `SEEK` mode only tunes to the next strong station up or down and does not store found stations anywhere. Switching back to `STN` returns to the hardcoded Brno presets, and power-cycling the Pico W always resets the receiver to `88.3 MHz`, volume `5`, mode `VOL`.

---

## 3. Hardware, Wiring & Pinout

### Hardware Inventory

| Component | Description / Specifications | Interface / Protocol |
|---|---|---|
| [**Raspberry Pi Pico W**](https://datasheets.raspberrypi.com/picow/pico-w-datasheet.pdf) | RP2040 microcontroller, 3.3 V logic | Core controller |
| [**DFRobot Gravity: Expansion Board**](https://www.dfrobot.com/product-2393.html) | IO expansion board for Raspberry Pi Pico W | 3.3 V / GND distribution & headers |
| [**FM Module**](https://cdn.sparkfun.com/assets/f/0/9/0/1/Si4702-03-C19-1.pdf) | Silicon Labs Si4703 FM Tuner breakout (`HW-322`, `0x10`) | `I2C0` (100 kHz) + `RST` |
| [**Display**](https://cdn.velleman.eu/downloads/29/infosheets/sh1106_datasheet.pdf) | 1.3" OLED 128×64 px, SH1106 (`0x3C`) | `I2C1` (400 kHz) |
| [**Rotary Encoder**](https://www.handsontec.com/dataspecs/module/Rotary%20Encoder.pdf) | KY-040 with push-button | Digital GPIO (`PULL_UP`) |
| **Audio Output** | Headphones / powered speaker (3.5 mm jack) | Analog audio from Si4703 |

### System Block Diagram

![System Block Diagram](images/block_diagram.svg)

### Wiring Schematic

![Wiring Schematic](images/schema.svg)

### Pin Mapping (matches `src/config.py` and `docs/pin_mapping.md`)

All modules use **3.3 V logic** powered from Pico `3V3(OUT)` (Pin 36) and share a **common GND**. Never connect a speaker directly to a Pico GPIO pin.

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

*Bus note:* Keeping the Si4703 on `I2C0` (100 kHz) and OLED on `I2C1` (400 kHz) separates the tuner's 2-wire reset sequence (`SDIO` held low while releasing `RST`) from display traffic and allows faster screen updates (see `docs/pin_mapping.md`).

---

## 4. Repository Layout

```text
DE2-FM-Radio/
├── README.md
├── LICENSE
├── .gitignore
├── docs/
│   ├── application.rst       # Sphinx docs: main loop and configuration
│   ├── conf.py               # Sphinx configuration (with MicroPython mocks)
│   ├── display.rst           # Sphinx docs: SH1106_I2C and OLEDUI
│   ├── encoder.rst           # Sphinx docs: KY-040 RotaryEncoder
│   ├── how_it_works.md       # Step-by-step technical explanation
│   ├── index.rst             # Sphinx root document
│   ├── pin_mapping.md        # GPIO pinout and power notes
│   ├── requirements.txt      # Sphinx build dependencies
│   └── tuner.rst             # Sphinx docs: Si4703 FM tuner
├── images/
│   ├── block_diagram.svg
│   ├── display.jpg
│   ├── prototype.jpg
│   ├── schema.svg
│   ├── test_console.png
│   ├── test_1.png
│   └── test_2.png
├── src/
│   ├── config.py             # GPIO pinout and radio constants
│   ├── main.py               # Main application loop
│   ├── oled_ui.py            # OLEDUI wrapper class
│   ├── rotary_encoder.py     # RotaryEncoder class
│   ├── sh1106_i2c.py         # SH1106_I2C OLED driver
│   └── si4703.py             # Si4703 FM tuner driver
└── tests/
    ├── test_display.py
    ├── test_encoder.py
    ├── test_i2c_scan.py
    ├── test_radio.py
    └── test_seek_rds.py
```

---

## 5. Software Architecture, Timing & Libraries

### Software Modules & Classes
* `src/config.py` — GPIO pin numbers, I2C parameters, FM band limits, default volume, and `SEEK_THRESHOLD`.
* `src/si4703.py` — `Si4703` driver class (2-wire I2C init, register shadow buffer, tuning, volume, RSSI, auto-seek, RDS).
* `src/sh1106_i2c.py` — `SH1106_I2C` driver subclassing `framebuf.FrameBuffer` with SH1106 2-column offset.
* `src/oled_ui.py` — `OLEDUI` class for display detection (`0x3C`/`0x3D`), 4-line status layout, and status messages.
* `src/rotary_encoder.py` — `RotaryEncoder` class for polled quadrature decoding and 200 ms button debounce.
* `src/main.py` — main loop integrating all peripherals in `VOL` / `STN` / `SEEK` modes.

### Timing & Concurrency
`src/main.py` runs a periodic superloop timed via `time.ticks_ms()` and `time.ticks_diff()` so all I2C calls remain sequential and responsive without IRQ heap allocations:

| Activity | Mechanism | Interval / Timeout | Responsibility |
|---|---|---|---|
| **Encoder scan** | Main loop (`sleep_ms(5)`) | `5 ms` (~200 Hz) | Reads `CLK`/`DT` steps and `SW` press (`200 ms` debounce). |
| **RDS polling** | `ticks_diff()` check | `25 ms` (~40 Hz) | Polls `RDSR` and updates the 8-char station name on change. |
| **RSSI & OLED refresh** | `ticks_diff()` + `changed` flag | `1000 ms` (or immediate on change) | Reads RSSI and redraws OLED over `I2C1` (400 kHz). |
| **Tune / Seek wait** | `_wait_stc()` poll (`10 ms`) | Max `1.5 s` (`TUNE`) / `10 s` (`SEEK`) | Waits for Si4703 `STC` flag; shows `SEEKING...` during seek. |

### MicroPython & Used Libraries

| Library / Module | Type | Purpose | Source / License |
|---|---|---|---|
| **MicroPython v1.29.0** | Firmware | RP2040 runtime *(verify exact build on Pico)* | [micropython.org](https://micropython.org/) (MIT) |
| `machine` (`Pin`, `I2C`) | Built-in | GPIO, `I2C0` / `I2C1` | MicroPython stdlib (MIT) |
| `time` (`sleep_ms`, `ticks_ms`, `ticks_diff`) | Built-in | Reset delays, periodic timers, debounce | MicroPython stdlib (MIT) |
| `framebuf` (`FrameBuffer`, `MONO_VLSB`) | Built-in | Graphics framebuffer for `SH1106_I2C` | MicroPython stdlib (MIT) |
| `src/sh1106_i2c.py` | Custom driver | 1.3" SH1106 I2C OLED driver | Original project code (MIT) |
| `src/si4703.py` | Custom driver | Si4703 FM tuner, seek, and RDS driver | Original project code (MIT), based on Silicon Labs AN230 & SparkFun guide |

---

## 6. Setup & Operating Instructions

### Setup on Pico W
1. Flash MicroPython onto the Raspberry Pi Pico W (no external packages needed).
2. Connect the hardware according to the pin mapping (3.3 V logic, common `GND`) and plug headphones or a powered speaker into the Si4703 3.5 mm jack.
3. Upload all files from `src/` to the Pico W root directory and run `main.py`. The radio starts at `88.3 MHz`, volume `5`, mode **`VOL`**.

### Controls & Display
* **Press knob:** cycle modes **`VOL` → `STN` → `SEEK`**.
* **Rotate knob:** change volume (`0–15`) in `VOL`, switch Brno presets (`88.3`, `96.8`, `99.0`, `103.0`, `105.5`, `89.5`, `100.2 MHz`) in `STN`, or auto-seek up/down in `SEEK`.
* **OLED lines:** 1) RDS name (or `PICO FM RADIO`), 2) frequency (`MHz`), 3) `RSSI`, 4) `Vol` and `Mode`.

---

## 7. Building Sphinx Documentation

API documentation uses standard reST docstrings in `src/` and Sphinx files in `docs/` (MicroPython hardware modules are mocked in `docs/conf.py`):

```bash
pip install -r docs/requirements.txt
sphinx-build -b html docs docs/_build/html
```

Open `docs/_build/html/index.html` in a browser to inspect the generated HTML docs.

---

## 8. Testing & Verified Results

Each hardware component was tested independently using scripts in `tests/` prior to full integration.

### Observed Test Results (Serial Console & On-Device Verification)

| Test / Script | Verified Result |
|---|---|
| **I2C Bus Scan** (`test_i2c_scan.py`) | Detected `I2C0 (radio): ['0x10']` and `I2C1 (OLED): ['0x3c']` |
| **OLED Display** (`test_display.py`) | `OLED test drawn` — SH1106 initialized and rendered text cleanly |
| **Rotary Encoder** (`test_encoder.py`) | Confirmed CW (`step: 1`), CCW (`step: -1`), and debounced button (`press: True`) |
| **Manual Tuning** (`test_radio.py`) | Tuned to `99.5 MHz` (`RSSI: 19–26` across test runs) |
| **Auto-Seek & RDS** (`test_seek_rds.py`) | `102.0 MHz` (`RSSI 33`, RDS: `R-DVOJKA`), `103.0 MHz` (`RSSI 26`, RDS: `KROKODYL`), `103.4 MHz` (`RSSI 32`, RDS: `BLANIK`) |

### Test Output & Prototype Photos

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
  <tr>
    <th colspan="2">Complete Serial Console Output (I2C, OLED, Encoder, Tuning, Seek &amp; RDS)</th>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <img src="images/test_console.png" alt="Serial Console Test Output" height="360">
    </td>
  </tr>
</table>

---

## 9. Project Progress & Checklist

- [x] **Hardware:** Breadboard assembly on DFRobot Gravity Expansion Board and verified wiring.
- [x] **Drivers:** Reusable MicroPython classes (`Si4703`, `SH1106_I2C`, `OLEDUI`, `RotaryEncoder`).
- [x] **Component Testing:** Standalone tests (`test_i2c_scan.py`, `test_encoder.py`, `test_display.py`, `test_radio.py`, `test_seek_rds.py`).
- [x] **Integration:** Working application in `main.py` (`VOL`, `STN`, `SEEK` modes).
- [x] **Extensions:** Station presets, auto-seek (`SEEK`), and live RDS decoding.
- [x] **Design:** Block diagram, schematic (`images/schema.svg`), and pin mapping.
- [x] **Documentation:** Verify local Sphinx HTML build (`docs/_build/html`) and finalize README.
- [x] **Deliverables:** A3 poster (`docs/poster.pdf`) and demonstration video link.

---

## 10. AI Tools Disclosure

Generative AI tools were used as assistive aids during development and documentation:
* **Google Gemini (Gemini 4 Neon)** — project review, README & Sphinx reST documentation, defense preparation.
* **Anthropic Claude** — code review, MicroPython driver troubleshooting, technical explanations.

All hardware wiring, testing, and final verification on the Raspberry Pi Pico W were carried out by the team.
