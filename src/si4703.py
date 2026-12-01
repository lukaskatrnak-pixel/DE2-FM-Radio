"""Basic Si4703 I2C FM receiver driver for MicroPython / RP2040.

Based on the Si4703 programming sequence described by Silicon Labs AN230
and the SparkFun Si4703 hookup guide; implementation is original for this project.
"""
from machine import Pin, I2C
from time import sleep_ms, ticks_ms, ticks_diff
import config


class Si4703:
    ADDRESS = config.RADIO_ADDRESS

    def __init__(self):
        self.registers = [0] * 16
        self.i2c = None
        self.ps = [32] * 8            # RDS program service name (8 ASCII chars)
        self._reset_into_i2c()
        self._initialize()

    def _reset_into_i2c(self):
        # Pull SDIO low while reset is released: selects 2-wire mode.
        # On this breakout, SEN is already pulled up on the PCB.
        reset = Pin(config.RADIO_RST, Pin.OUT, value=0)
        sdio = Pin(config.I2C_SDA, Pin.OUT, value=0)
        sleep_ms(2)
        reset.value(1)
        sleep_ms(2)
        sdio.init(Pin.IN, Pin.PULL_UP)
        self.i2c = I2C(config.I2C_ID,
                       sda=Pin(config.I2C_SDA),
                       scl=Pin(config.I2C_SCL),
                       freq=config.I2C_FREQ)
        sleep_ms(10)
        if self.ADDRESS not in self.i2c.scan():
            raise OSError('Si4703 not found at I2C address 0x10')

    def _read(self):
        # Read 0x0A...0x0F then 0x00...0x09 (no register address byte).
        data = self.i2c.readfrom(self.ADDRESS, 32)
        for n in range(16):
            index = (0x0A + n) & 0x0F
            self.registers[index] = (data[2*n] << 8) | data[2*n+1]

    def _write(self):
        # Writes always begin at register 0x02, continuing through 0x07.
        data = bytearray(12)
        for i, reg in enumerate(range(0x02, 0x08)):
            value = self.registers[reg]
            data[2*i] = (value >> 8) & 0xFF
            data[2*i + 1] = value & 0xFF
        self.i2c.writeto(self.ADDRESS, data)

    def _initialize(self):
        self._read()
        # Enable internal oscillator, then wait for stabilization.
        self.registers[0x07] = 0x8100
        self._write()
        sleep_ms(500)
        self._read()
        self.registers[0x02] = 0x4001     # DMUTE + ENABLE
        self.registers[0x04] |= 0x0800    # DE = 50us (Europe)
        self.registers[0x04] |= 0x1000    # RDS enable
        self.registers[0x05] &= ~0x00F0   # clear BAND and SPACE bits
        self.registers[0x05] |= 0x0010    # 87.5-108MHz, 100kHz spacing
        self.registers[0x05] = (self.registers[0x05] & ~0x000F) | config.START_VOLUME
        self.registers[0x05] = (self.registers[0x05] & 0x00FF) | (config.SEEK_THRESHOLD << 8)  # SEEKTH
        self._write()
        sleep_ms(120)
        self.set_frequency(config.START_FREQUENCY)

    def _wait_stc(self, required, timeout_ms=1500):
        start = ticks_ms()
        while ticks_diff(ticks_ms(), start) < timeout_ms:
            self._read()
            if bool(self.registers[0x0A] & 0x4000) == required:
                return
            sleep_ms(10)
        raise OSError('Si4703 tuning timeout; check wiring and antenna')

    def set_frequency(self, mhz):
        mhz = round(max(config.FREQ_MIN, min(config.FREQ_MAX, mhz)), 1)
        self.ps = [32] * 8                # new station: forget the old RDS name
        channel = int(round((mhz - 87.5) * 10))
        self._read()
        self.registers[0x03] = 0x8000 | (channel & 0x03FF)
        self._write()
        try:
            self._wait_stc(True)
        finally:
            self.registers[0x03] &= ~0x8000
            self._write()
        self._wait_stc(False)
        return mhz

    def signal_strength(self):
        self._read()
        return self.registers[0x0A] & 0xFF

    def set_volume(self, value):
        value = max(0, min(15, int(value)))
        self._read()
        self.registers[0x05] = (self.registers[0x05] & ~0x000F) | value
        self._write()
        return value

    def seek(self, up=True):
        """Seek the next station above (up=True) or below the current frequency.

        Wraps around the band. Returns (frequency_mhz, found).
        """
        self.ps = [32] * 8
        self._read()
        reg = self.registers[0x02] & ~0x0400          # SKMODE=0: wrap at band edge
        reg = (reg | 0x0200) if up else (reg & ~0x0200)   # SEEKUP
        self.registers[0x02] = reg | 0x0100               # SEEK
        self._write()
        try:
            self._wait_stc(True, timeout_ms=10000)
            found = not (self.registers[0x0A] & 0x2000)   # SF/BL set = seek failed
        finally:
            self.registers[0x02] &= ~0x0100
            self._write()
        self._wait_stc(False)
        self._read()
        channel = self.registers[0x0B] & 0x03FF           # READCHAN
        return round(87.5 + channel * 0.1, 1), found

    def read_rds(self):
        """Poll RDS; collect the 8-character station name (group types 0A/0B)."""
        self._read()
        r = self.registers
        if not (r[0x0A] & 0x8000):                        # RDSR: no new group yet
            return
        if ((r[0x0B] >> 14) & 3) > 1 or ((r[0x0B] >> 10) & 3) > 1:
            return                                        # too many errors in block B or D
        if (r[0x0D] >> 11) > 1:                           # not group 0A / 0B
            return
        addr = r[0x0D] & 0x03
        for i, char in enumerate((r[0x0F] >> 8, r[0x0F] & 0xFF)):
            if 32 <= char <= 126:
                self.ps[addr * 2 + i] = char

    def station_name(self):
        """Return the RDS station name, or '' if nothing was decoded yet."""
        return ''.join(chr(c) for c in self.ps).strip()
