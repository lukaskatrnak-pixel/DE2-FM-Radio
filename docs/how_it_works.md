# How the FM Radio Works: Step-by-Step Guide

## 1. High-Level Principle

The receiver consists of three peripheral modules coordinated by a **Raspberry Pi Pico W**:

* **Si4703 FM tuner** — performs RF reception, demodulation, stereo decoding, volume amplification, and RDS decoding.
* **KY-040 rotary encoder** — provides single-knob rotation and push-button control.
* **SH1106 OLED display** — renders the station name (RDS), frequency, signal strength (RSSI), volume, and mode.

The Pico W **does not process audio signals**. It only sends short control commands to the Si4703 over I2C (tune frequency, change volume, start seek) and reads back status registers (RSSI, tuned channel, RDS groups). Analog audio travels directly from the Si4703 3.5 mm jack to headphones or a powered speaker.

## 2. Hardware & Bus Architecture

* **Power:** All modules run on 3.3 V supplied by the Pico W `3V3(OUT)` pin (USB-powered) and share a common `GND`.
* **Antenna:** The Si4703 breakout uses the attached 3.5 mm headphone/AUX cable as the FM antenna; keep the cable connected and extended.
* **Tuner bus (`I2C0`):** `SDIO` on `GP4`, `SCLK` on `GP5`, `RST` on `GP18`, address `0x10`, clock `100 kHz`.
* **Display bus (`I2C1`):** `SDA` on `GP2`, `SCL` on `GP3`, address `0x3C`, clock `400 kHz`. Using two separate hardware I2C buses isolates the Si4703 2-wire reset sequence from the display and allows faster OLED updates.
* **Encoder:** `CLK` (`GP14`), `DT` (`GP15`), and `SW` (`GP16`) configured as digital inputs with internal `PULL_UP` resistors.

## 3. Startup Sequence

1. `main.py` initializes `Si4703`, `RotaryEncoder`, and `OLEDUI`. If either I2C device is missing, the driver raises `OSError` (`Si4703 not found at I2C address 0x10` or `OLED not found at 0x3C / 0x3D`).
2. **Si4703 2-wire I2C boot:** The Pico holds `RST` and `SDIO` low, then releases `RST` while `SDIO` is still low so the chip selects 2-wire I2C mode. It then starts `I2C0` and verifies address `0x10`.
3. **Oscillator & configuration:** The driver enables the internal crystal oscillator (500 ms stabilization), powers up and unmutes the chip, configures **50 µs de-emphasis** (European standard), sets the **87.5–108.0 MHz** band with **100 kHz** channel spacing, sets initial volume (`5`) and `SEEK_THRESHOLD` (`20`), enables RDS reception, and tunes `START_FREQUENCY`.
4. `main.py` tunes to the first preset (`88.3 MHz`), draws the initial screen, and enters the main loop.

## 4. Register Communication with Si4703

The Si4703 exposes sixteen 16-bit registers without using a register-address byte:
* **Reads** always start at register `0x0A` and wrap through `0x0F`, `0x00`, ..., `0x09` (32 bytes total).
* **Writes** always start at register `0x02` and write configuration registers `0x02` through `0x07` (12 bytes total).

The `Si4703` class maintains a local shadow array `self.registers`, modifying only the target bit fields before writing registers `0x02`–`0x07` back.

## 5. Manual Tuning & Hardware Auto-Seek

* **Tuning (`set_frequency`):** Converts frequency to a channel index `(MHz - 87.5) / 0.1`, sets the `TUNE` bit in register `0x03`, waits for the `STC` (Seek/Tune Complete) flag (1.5 s timeout), clears `TUNE`, and waits for `STC` to clear.
* **Auto-Seek (`seek`):** Sets the `SEEK` and `SEEKUP` bits in register `0x02`. The Si4703 autonomously scans channels, wrapping around the band edges, and stops at the first channel with `RSSI >= SEEK_THRESHOLD` (`20` by default). After `STC` asserts (10 s timeout), the driver checks the `SF/BL` (Seek Fail / Band Limit) flag and reads the resulting channel from `READCHAN` (`0x0B`).

## 6. RDS Station Name Decoding

FM stations transmit an 8-character Program Service (PS) name split across four 2-character segments inside RDS group types **0A/0B**. Every 25 ms, `read_rds()` checks the `RDSR` flag, discards groups with uncorrectable block B or D errors, and places valid ASCII characters into the 8-byte `self.ps` buffer. Tuning or seeking clears the buffer so stale names are never shown.

## 7. Main Loop Timing

The main loop runs approximately every 5 ms:
1. Polls the rotary encoder (`CLK`/`DT` falling edge, 200 ms button debounce).
2. On button press, cycles modes: `VOL` → `STN` → `SEEK`.
3. On rotation, adjusts volume (`0–15`), switches presets, or runs auto-seek (showing `SEEKING...`).
4. Every 25 ms, polls RDS and triggers a redraw if the station name changed.
5. Redraws the OLED immediately on any state change, and at least every 1000 ms to keep `RSSI` current (`-1` on an I2C read error).
