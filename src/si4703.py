"""Basic Si4703 I2C FM receiver driver for MicroPython / RP2040.

Based on the Si4703 programming sequence described by Silicon Labs AN230
and the SparkFun Si4703 hookup guide; implementation is original for this project.
"""
from machine import Pin, I2C
from time import sleep_ms, ticks_ms, ticks_diff
import config


class Si4703:
    """Driver for the Silicon Labs Si4703 I2C FM tuner breakout.

    Handles 2-wire I2C initialization, frequency tuning (87.5--108.0 MHz,
    100 kHz European spacing, 50 us de-emphasis), volume control, RSSI readout,
    hardware auto-seek, and RDS Program Service (PS) station name decoding.

    Pin assignments and default radio parameters are read from :mod:`config`.

    Example::

        from si4703 import Si4703

        radio = Si4703()
        radio.set_frequency(99.0)
        radio.set_volume(6)
        rssi = radio.signal_strength()
    """

    #: 7-bit I2C address of the Si4703 tuner (defaults to :data:`config.RADIO_ADDRESS`).
    ADDRESS = config.RADIO_ADDRESS

    def __init__(self):
        """Reset the Si4703 into 2-wire I2C mode and initialize FM reception.

        Calls :meth:`_reset_into_i2c` followed by :meth:`_initialize`, configuring
        the internal oscillator, 50 us European de-emphasis, RDS decoding,
        87.5--108.0 MHz band with 100 kHz spacing, initial volume
        (:data:`config.START_VOLUME`), seek threshold (:data:`config.SEEK_THRESHOLD`),
        and tuning to :data:`config.START_FREQUENCY`.

        :raises OSError: If the Si4703 does not acknowledge at :attr:`ADDRESS`
            or if initial tuning times out.
        """
        #: Local shadow copy of the sixteen 16-bit Si4703 registers (``0x00``--``0x0F``).
        self.registers = [0] * 16
        #: Configured :class:`machine.I2C` bus instance on :data:`config.I2C_ID`.
        self.i2c = None
        #: 8-byte ASCII buffer holding the decoded RDS Program Service station name.
        self.ps = [32] * 8            # RDS program service name (8 ASCII chars)
        self._reset_into_i2c()
        self._initialize()

    def _reset_into_i2c(self):
        """Place the Si4703 into 2-wire I2C mode and verify bus presence.

        Holds ``SDIO`` (:data:`config.I2C_SDA`) low while releasing ``RST``
        (:data:`config.RADIO_RST`) so the chip selects 2-wire I2C mode (with
        ``SEN`` pulled high on the breakout PCB), then initializes ``I2C0`` at
        :data:`config.I2C_FREQ` and scans for :attr:`ADDRESS`.

        :raises OSError: If ``0x10`` is not found during ``i2c.scan()``.
        """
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
        """Read all sixteen 16-bit registers from the Si4703 into :attr:`registers`.

        The Si4703 does not use a register address byte; reads always return
        32 big-endian bytes starting at register ``0x0A`` through ``0x0F`` and
        wrapping around ``0x00`` through ``0x09``.

        :raises OSError: If the I2C read transaction fails.
        """
        # Read 0x0A...0x0F then 0x00...0x09 (no register address byte).
        data = self.i2c.readfrom(self.ADDRESS, 32)
        for n in range(16):
            index = (0x0A + n) & 0x0F
            self.registers[index] = (data[2*n] << 8) | data[2*n+1]

    def _write(self):
        """Write configuration registers ``0x02`` through ``0x07`` to the Si4703.

        Writes to the Si4703 always begin implicitly at register ``0x02`` and
        transmit 12 big-endian bytes covering ``0x02``--``0x07`` from the local
        shadow array :attr:`registers`.

        :raises OSError: If the I2C write transaction fails.
        """
        # Writes always begin at register 0x02, continuing through 0x07.
        data = bytearray(12)
        for i, reg in enumerate(range(0x02, 0x08)):
            value = self.registers[reg]
            data[2*i] = (value >> 8) & 0xFF
            data[2*i + 1] = value & 0xFF
        self.i2c.writeto(self.ADDRESS, data)

    def _initialize(self):
        """Configure oscillator, European FM parameters, volume, seek threshold, and RDS.

        Enables the internal crystal oscillator (``0x07 = 0x8100``, 500 ms settle),
        powers up and unmutes the receiver (``0x02 = 0x4001``), selects 50 us
        de-emphasis and RDS (``0x04``), configures the 87.5--108.0 MHz band with
        100 kHz spacing, initial volume, and ``SEEKTH`` (``0x05``), then tunes to
        :data:`config.START_FREQUENCY`.

        :raises OSError: If I2C communication or initial tuning fails.
        """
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
        """Poll the ``STC`` (Seek/Tune Complete) flag until it matches ``required``.

        Reads status register ``0x0A`` every 10 ms and inspects bit 14 (``0x4000``)
        using overflow-safe :func:`time.ticks_diff`.

        :param required: Expected boolean state of the ``STC`` flag (``True`` to
            wait for completion, ``False`` to wait for reset after clearing ``TUNE``/``SEEK``).
        :type required: bool
        :param timeout_ms: Maximum wait duration in milliseconds (default ``1500``).
        :type timeout_ms: int
        :raises OSError: If ``STC`` does not reach ``required`` before ``timeout_ms``.
        """
        start = ticks_ms()
        while ticks_diff(ticks_ms(), start) < timeout_ms:
            self._read()
            if bool(self.registers[0x0A] & 0x4000) == required:
                return
            sleep_ms(10)
        raise OSError('Si4703 tuning timeout; check wiring and antenna')

    def set_frequency(self, mhz):
        """Tune the receiver to a specific FM frequency.

        Clamps ``mhz`` to the configured band limits (:data:`config.FREQ_MIN`
        to :data:`config.FREQ_MAX`), resets the cached RDS buffer :attr:`ps`,
        computes the 10-bit channel index ``(mhz - 87.5) * 10``, sets the ``TUNE``
        bit (``0x8000``) in register ``0x03``, waits for ``STC``, and clears ``TUNE``
        inside a ``finally`` block.

        :param mhz: Target FM frequency in MHz (e.g., ``99.0``).
        :type mhz: float
        :return: Clamped and rounded tuned frequency in MHz.
        :rtype: float
        :raises OSError: If tuning does not complete within the 1.5 s timeout.
        """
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
        """Read the Received Signal Strength Indicator (RSSI).

        Refreshes the shadow registers via :meth:`_read` and masks the low byte
        (bits ``7:0``) of status register ``0x0A``.

        :return: Current RSSI value from register ``0x0A`` (typical range ``0``--``75``).
        :rtype: int
        :raises OSError: If the I2C read transaction fails.
        """
        self._read()
        return self.registers[0x0A] & 0xFF

    def set_volume(self, value):
        """Set the internal audio amplifier volume level.

        Clamps ``value`` into ``0``--``15`` and updates bits ``3:0`` of register
        ``0x05`` without altering band, spacing, or seek threshold bits.

        :param value: Desired volume level clamped to ``0`` (mute) through ``15`` (maximum).
        :type value: int
        :return: Clamped volume level written to register ``0x05``.
        :rtype: int
        :raises OSError: If the I2C register update fails.
        """
        value = max(0, min(15, int(value)))
        self._read()
        self.registers[0x05] = (self.registers[0x05] & ~0x000F) | value
        self._write()
        return value

    def seek(self, up=True):
        """Seek the next valid FM station above or below the current frequency.

        Clears :attr:`ps`, configures band wrap-around (``SKMODE=0``), direction
        (``SEEKUP``), and starts hardware seeking (``SEEK`` bit in register ``0x02``).
        Stops on the first channel exceeding :data:`config.SEEK_THRESHOLD`, checks
        the ``SF/BL`` flag (bit 13 of ``0x0A``), clears ``SEEK`` in ``finally``,
        and decodes the resulting frequency from ``READCHAN`` (bits ``9:0`` of ``0x0B``).

        :param up: ``True`` to seek upward in frequency, ``False`` to seek downward.
        :type up: bool
        :return: Tuple ``(frequency_mhz, found)``, where ``found`` is ``False``
            if the ``SF/BL`` (seek fail / band limit) flag was asserted.
        :rtype: tuple[float, bool]
        :raises OSError: If seeking does not complete within the 10 s timeout.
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
        """Poll RDS registers and collect the 8-character station name.

        Checks the ``RDSR`` ready flag (bit 15 of ``0x0A``), rejects groups with
        more than 1 error in block B or D (``BLERB``/``BLERD`` in ``0x0B``), filters
        for group types ``0A``/``0B`` in ``RDSB`` (``0x0D``), and stores printable
        ASCII pairs from ``RDSD`` (``0x0F``) at segment offset ``addr * 2`` in
        :attr:`ps`. Call :meth:`station_name` to retrieve the assembled string.

        :raises OSError: If the I2C read transaction fails.
        """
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
        """Return the currently decoded RDS station name.

        Converts the 8-byte ASCII buffer :attr:`ps` into a string and strips
        leading and trailing spaces.

        :return: Trimmed RDS Program Service name (up to 8 ASCII characters),
            or ``''`` if no valid characters have been decoded yet.
        :rtype: str
        """
        return ''.join(chr(c) for c in self.ps).strip()
