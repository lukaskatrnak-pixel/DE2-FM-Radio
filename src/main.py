"""Pico FM radio.

Press the knob to change mode: VOL (volume) -> STN (presets) -> SEEK (auto search).
The RDS station name is shown on the OLED when the station broadcasts it.
"""
from time import sleep_ms, ticks_ms, ticks_diff
import config
from si4703 import Si4703
from rotary_encoder import RotaryEncoder
from oled_ui import OLEDUI

# Station presets (MHz): strong Brno stations (checked by RSSI).
PRESETS = [88.3, 96.8, 99.0, 103.0, 105.5, 89.5, 100.2]
MODES = ('VOL', 'STN', 'SEEK')

VOL_MIN, VOL_MAX = 0, 15
REFRESH_MS = 1000
RDS_POLL_MS = 25


def main():
    radio = Si4703()
    enc = RotaryEncoder()
    display = OLEDUI()

    volume = config.START_VOLUME
    preset = 0
    mode = 0                     # index in MODES
    frequency = radio.set_frequency(PRESETS[preset])
    radio.set_volume(volume)

    def draw():
        try:
            rssi = radio.signal_strength()
        except OSError:
            rssi = -1
        display.render(frequency, volume, rssi, MODES[mode], radio.station_name())

    draw()
    last_draw = ticks_ms()
    last_rds = ticks_ms()

    while True:
        step, pressed = enc.read()
        changed = False

        if pressed:
            mode = (mode + 1) % len(MODES)
            changed = True

        if step:
            if MODES[mode] == 'VOL':
                volume = max(VOL_MIN, min(VOL_MAX, volume + step))
                radio.set_volume(volume)
            elif MODES[mode] == 'STN':
                preset = (preset + step) % len(PRESETS)
                try:
                    frequency = radio.set_frequency(PRESETS[preset])
                except OSError:
                    pass         # tuning timeout: keep running, show old frequency
            else:                # SEEK: turn right = search up, left = search down
                display.message('SEEKING...')
                try:
                    frequency, _found = radio.seek(up=(step > 0))
                except OSError:
                    pass
            changed = True

        now = ticks_ms()
        if ticks_diff(now, last_rds) > RDS_POLL_MS:
            last_rds = now
            try:
                before = radio.station_name()
                radio.read_rds()
                if radio.station_name() != before:
                    changed = True
            except OSError:
                pass

        if changed or ticks_diff(now, last_draw) > REFRESH_MS:
            draw()
            last_draw = ticks_ms()

        sleep_ms(5)


main()
