"""Minimal SH1106 128x64 I2C driver (MicroPython, framebuf based)."""
import framebuf


class SH1106_I2C(framebuf.FrameBuffer):
    """Low-level I2C driver for 1.3" SH1106 monochrome OLED displays.

    Subclasses :class:`framebuf.FrameBuffer` using ``MONO_VLSB`` page layout
    and sends display pages with the 2-column horizontal offset required by the
    132-column SH1106 internal RAM.

    Example::

        from machine import I2C, Pin
        from sh1106_i2c import SH1106_I2C

        i2c = I2C(1, sda=Pin(2), scl=Pin(3), freq=400_000)
        oled = SH1106_I2C(128, 64, i2c, addr=0x3C)
        oled.text('Hello FM', 0, 0)
        oled.show()
    """

    def __init__(self, width, height, i2c, addr=0x3C, flip=False):
        """Allocate the framebuffer and initialize the SH1106 controller.

        :param width: Display width in pixels (typically ``128``).
        :type width: int
        :param height: Display height in pixels (typically ``64``).
        :type height: int
        :param i2c: Initialized :class:`machine.I2C` peripheral instance.
        :type i2c: machine.I2C
        :param addr: 7-bit I2C slave address of the display (default ``0x3C``).
        :type addr: int
        :param flip: If ``True``, rotate the display output by 180 degrees.
        :type flip: bool
        """
        self.i2c = i2c
        self.addr = addr
        self.width = width
        self.height = height
        self.pages = height // 8
        self.buffer = bytearray(self.pages * width)
        super().__init__(self.buffer, width, height, framebuf.MONO_VLSB)
        self._init_display(flip)

    def _cmd(self, cmd):
        self.i2c.writeto(self.addr, bytes([0x80, cmd]))

    def _init_display(self, flip):
        seg, com = (0xA0, 0xC0) if flip else (0xA1, 0xC8)
        for c in (0xAE, 0xD5, 0x80, 0xA8, self.height - 1, 0xD3, 0x00,
                  0x40, 0xAD, 0x8B, seg, com, 0xDA, 0x12, 0x81, 0x80,
                  0xD9, 0x1F, 0xDB, 0x40, 0xA4, 0xA6, 0xAF):
            self._cmd(c)
        self.fill(0)
        self.show()

    def show(self):
        """Transfer the internal framebuffer to the SH1106 display RAM.

        Writes all horizontal 8-pixel pages sequentially over I2C with the
        2-column SH1106 column offset applied.

        :raises OSError: If an I2C write transaction fails.
        """
        w = self.width
        for page in range(self.pages):
            self._cmd(0xB0 + page)   # page address
            self._cmd(0x02)          # column offset: SH1106 RAM is 132 wide
            self._cmd(0x10)
            self.i2c.writeto(self.addr,
                             b'\x40' + self.buffer[page * w:(page + 1) * w])
