"""GPIO configuration and radio constants for the Pico FM radio.

All pin numbers match the physical breadboard wiring documented in
``docs/pin_mapping.md`` and are imported by :mod:`si4703`, :mod:`oled_ui`,
:mod:`rotary_encoder`, and :mod:`main`.
"""

#: Hardware I2C peripheral ID used by the Si4703 tuner (``I2C0``).
I2C_ID = 0
#: GPIO number for Si4703 ``SDIO`` / I2C data line (GP4, physical pin 6).
I2C_SDA = 4          # GP4, physical pin 6
#: GPIO number for Si4703 ``SCLK`` / I2C clock line (GP5, physical pin 7).
I2C_SCL = 5          # GP5, physical pin 7
#: Clock frequency in Hz for the Si4703 I2C bus (100 kHz).
I2C_FREQ = 100_000
#: GPIO number for the active-low Si4703 ``RST`` pin (GP18, physical pin 24).
RADIO_RST = 18       # GP18, physical pin 24
#: 7-bit I2C slave address of the Si4703 FM tuner.
RADIO_ADDRESS = 0x10

#: Hardware I2C peripheral ID dedicated to the SH1106 OLED display (``I2C1``).
OLED_I2C_ID = 1
#: GPIO number for OLED ``SDA`` line (GP2, physical pin 4).
OLED_SDA = 2         # GP2, physical pin 4
#: GPIO number for OLED ``SCL`` / ``SCK`` line (GP3, physical pin 5).
OLED_SCL = 3         # GP3, physical pin 5
#: Horizontal resolution of the OLED display in pixels.
OLED_WIDTH = 128
#: Vertical resolution of the OLED display in pixels.
OLED_HEIGHT = 64

#: GPIO number for the KY-040 rotary encoder ``CLK`` signal (GP14, physical pin 19).
ENC_CLK = 14
#: GPIO number for the KY-040 rotary encoder ``DT`` signal (GP15, physical pin 20).
ENC_DT = 15
#: GPIO number for the KY-040 push-button ``SW`` signal (GP16, physical pin 21).
ENC_SW = 16

#: Default FM frequency in MHz tuned during :class:`si4703.Si4703` initialization.
START_FREQUENCY = 99.5
#: Lower European FM broadcast band limit in MHz.
FREQ_MIN = 87.5
#: Upper European FM broadcast band limit in MHz.
FREQ_MAX = 108.0
#: Channel spacing step in MHz (100 kHz European standard).
STEP = 0.1
#: Initial Si4703 internal amplifier volume level (range ``0`` to ``15``).
START_VOLUME = 5

#: Minimum RSSI threshold required for hardware auto-seek to stop on a station.
SEEK_THRESHOLD = 20
