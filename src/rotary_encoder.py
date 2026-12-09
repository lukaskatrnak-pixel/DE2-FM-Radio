"""Simple polled KY-040 rotary encoder (no IRQ allocations)."""
from machine import Pin
from time import ticks_ms, ticks_diff
import config


class RotaryEncoder:
    """Polled driver for a KY-040 rotary encoder with integrated push-button.

    Configures :data:`config.ENC_CLK`, :data:`config.ENC_DT`, and
    :data:`config.ENC_SW` as digital inputs with internal ``Pin.PULL_UP``
    resistors. Intended to be sampled periodically from the main loop via
    :meth:`read` without GPIO interrupt heap allocations.

    Example::

        from rotary_encoder import RotaryEncoder

        enc = RotaryEncoder()
        step, pressed = enc.read()
    """

    def __init__(self):
        """Initialize the encoder GPIO pins and reference state variables.

        Reads initial logic levels on ``CLK`` and ``SW`` and records the initial
        debounce timestamp via :func:`time.ticks_ms`.
        """
        self.clk = Pin(config.ENC_CLK, Pin.IN, Pin.PULL_UP)
        self.dt = Pin(config.ENC_DT, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(config.ENC_SW, Pin.IN, Pin.PULL_UP)
        self.last_clk = self.clk.value()
        self.last_button = self.sw.value()
        self.last_press_ms = ticks_ms()

    def read(self):
        """Sample rotation steps and debounced push-button clicks.

        Detects falling edges on ``CLK`` (1 -> 0) and compares ``DT`` against
        ``CLK`` to determine clockwise (``+1``) or counter-clockwise (``-1``)
        rotation. Applies a 200 ms software debounce window using
        :func:`time.ticks_diff` to falling edges on ``SW``.

        :return: Tuple ``(step, pressed)``, where ``step`` is ``-1``, ``0``, or
            ``+1``, and ``pressed`` is ``True`` on a debounced button press.
        :rtype: tuple[int, bool]
        """
        step = 0
        current = self.clk.value()
        if current != self.last_clk and current == 0:
            step = 1 if self.dt.value() != current else -1
        self.last_clk = current

        pressed = False
        now = ticks_ms()
        button = self.sw.value()
        if button == 0 and self.last_button == 1 and ticks_diff(now, self.last_press_ms) > 200:
            pressed = True
            self.last_press_ms = now
        self.last_button = button
        return step, pressed
