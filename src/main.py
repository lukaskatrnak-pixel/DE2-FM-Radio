"""Pico FM radio main application.

Press the rotary encoder knob to cycle modes: ``VOL`` (volume) -> ``STN``
(presets) -> ``SEEK`` (auto search). The decoded RDS station name is shown on
the OLED whenever broadcast by the tuned station.
"""
import sys
from time import sleep_ms, ticks_ms, ticks_diff
import config
from si4703 import Si4703
from rotary_encoder import RotaryEncoder
from oled_ui import OLEDUI

#: Preconfigured Brno FM station presets in MHz (verified by RSSI).
PRESETS = [88.3, 96.8, 99.0, 103.0, 105.5, 89.5, 100.2]
#: Available encoder operating modes cycled by the push-button.
MODES = ('VOL', 'STN', 'SEEK')

#: Minimum supported Si4703 audio volume level (mute).
VOL_MIN = 0
#: Maximum supported Si4703 audio volume level.
VOL_MAX = 15
#: Periodic OLED / RSSI refresh interval in milliseconds.
REFRESH_MS = 1000
#: RDS polling interval in milliseconds.
RDS_POLL_MS = 25


def main():
    """Initialize peripherals and run the 5 ms FM radio control loop.

    Instantiates :class:`si4703.Si4703`, :class:`rotary_encoder.RotaryEncoder`,
    and :class:`oled_ui.OLEDUI`, tunes to the first entry in :data:`PRESETS`
    (``88.3 MHz``), sets :data:`config.START_VOLUME`, and runs the main loop:

    * Polls :meth:`rotary_encoder.RotaryEncoder.read` every 5 ms.
    * Cycles :data:`MODES` on button press; adjusts volume, steps through
      :data:`PRESETS`, or invokes :meth:`si4703.Si4703.seek` on rotation.
    * Polls :meth:`si4703.Si4703.read_rds` every :data:`RDS_POLL_MS` (25 ms).
    * Calls :meth:`oled_ui.OLEDUI.render` immediately on state/RDS changes and
      at least every :data:`REFRESH_MS` (1000 ms) to keep RSSI current.
    """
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


if 'sphinx' not in sys.modules:
    main()
