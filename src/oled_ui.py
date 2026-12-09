"""OLED UI for a 1.3" SH1106 128x64 display (own driver: sh1106_i2c.py)."""
import config
from sh1106_i2c import SH1106_I2C


class OLEDUI:
    """High-level presentation layer for the 1.3" SH1106 128x64 OLED display.

    Wraps :class:`sh1106_i2c.SH1106_I2C`, auto-detects the display address
    (``0x3C`` or ``0x3D``) on :data:`config.OLED_I2C_ID`, and renders the
    4-line FM radio status screen via :meth:`render` or centered status alerts
    via :meth:`message`.

    Example::

        from oled_ui import OLEDUI

        ui = OLEDUI()
        ui.render(99.0, 5, 38, 'VOL', 'KISS')
    """

    def __init__(self, i2c=None):
        """Initialize the I2C bus (if not provided) and detect the OLED display.

        Scans the I2C bus for ``0x3C`` or ``0x3D`` and instantiates
        :class:`sh1106_i2c.SH1106_I2C` using :data:`config.OLED_WIDTH` and
        :data:`config.OLED_HEIGHT`.

        :param i2c: Optional pre-configured :class:`machine.I2C` instance.
            When ``None``, creates ``I2C1`` at 400 kHz using pins
            :data:`config.OLED_SDA` and :data:`config.OLED_SCL`.
        :type i2c: machine.I2C or None
        :raises OSError: If no OLED display responds at ``0x3C`` or ``0x3D``.
        """
        from machine import I2C, Pin
        if i2c is None:
            i2c = I2C(config.OLED_I2C_ID, sda=Pin(config.OLED_SDA),
                      scl=Pin(config.OLED_SCL), freq=400_000)
        addresses = i2c.scan()
        if 0x3C not in addresses and 0x3D not in addresses:
            raise OSError('OLED not found at 0x3C / 0x3D')
        address = 0x3C if 0x3C in addresses else 0x3D
        #: Underlying :class:`sh1106_i2c.SH1106_I2C` framebuffer driver instance.
        self.oled = SH1106_I2C(config.OLED_WIDTH, config.OLED_HEIGHT, i2c,
                               addr=address)

    def render(self, frequency, volume, rssi, mode, name=''):
        """Render the 4-line FM radio status screen and call :meth:`sh1106_i2c.SH1106_I2C.show`.

        Draws four lines at vertical positions ``y = 0, 18, 36, 52``:
        decoded RDS name (or ``'PICO FM RADIO'``), frequency in MHz, RSSI value,
        and current volume with active mode.

        :param frequency: Currently tuned FM frequency in MHz.
        :type frequency: float
        :param volume: Current audio volume level (``0``--``15``).
        :type volume: int
        :param rssi: Signal strength reading from :meth:`si4703.Si4703.signal_strength`,
            or ``-1`` if reading failed.
        :type rssi: int
        :param mode: Active encoder control mode (``'VOL'``, ``'STN'``, or ``'SEEK'``).
        :type mode: str
        :param name: Decoded RDS station name; falls back to ``'PICO FM RADIO'`` when empty.
        :type name: str
        """
        d = self.oled
        d.fill(0)
        d.text(name if name else 'PICO FM RADIO', 0, 0)   # RDS name if known
        d.text('{:.1f} MHz'.format(frequency), 0, 18)
        d.text('RSSI: {}'.format(rssi), 0, 36)
        d.text('Vol:{} Mode:{}'.format(volume, mode), 0, 52)
        d.show()

    def message(self, text):
        """Show a short centered status text (for example while seeking).

        Clears the framebuffer, writes ``text`` at ``(0, 28)``, and refreshes
        the screen via :meth:`sh1106_i2c.SH1106_I2C.show`.

        :param text: Short status message string (e.g., ``'SEEKING...'``).
        :type text: str
        """
        d = self.oled
        d.fill(0)
        d.text(text, 0, 28)
        d.show()
