"""Minimal SH1106 128x64 I2C driver (MicroPython, framebuf based)."""
import framebuf


class SH1106_I2C(framebuf.FrameBuffer):
    def __init__(self, width, height, i2c, addr=0x3C, flip=False):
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
        w = self.width
        for page in range(self.pages):
            self._cmd(0xB0 + page)   # page address
            self._cmd(0x02)          # column offset: SH1106 RAM is 132 wide
            self._cmd(0x10)
            self.i2c.writeto(self.addr,
                             b'\x40' + self.buffer[page * w:(page + 1) * w])
