FM Tuner Component (Si4703)
===========================

The :class:`si4703.Si4703` class encapsulates all communication with the Silicon Labs
Si4703 FM receiver breakout over ``I2C0`` (100 kHz, address ``0x10``) and ``RST`` (GP18).
It handles the 2-wire I2C startup sequence, shadow register caching (registers ``0x00``–``0x0F``),
European FM band tuning (87.5–108.0 MHz, 100 kHz spacing, 50 us de-emphasis), volume
control, RSSI signal readout, hardware auto-seek, and RDS Program Service decoding.

Public Interface Summary
------------------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Method
     - Responsibility
   * - :meth:`si4703.Si4703.__init__`
     - Performs 2-wire I2C reset, starts the internal oscillator, configures European FM + RDS, and tunes to :data:`config.START_FREQUENCY`.
   * - :meth:`si4703.Si4703.set_frequency`
     - Clamps frequency to 87.5–108.0 MHz, clears cached RDS name, sets ``TUNE`` in register ``0x03``, and waits for ``STC``.
   * - :meth:`si4703.Si4703.signal_strength`
     - Reads the current RSSI value (0–75 typical) from the low byte of status register ``0x0A``.
   * - :meth:`si4703.Si4703.set_volume`
     - Clamps volume to 0–15 and updates bits ``3:0`` of register ``0x05``.
   * - :meth:`si4703.Si4703.seek`
     - Runs hardware band-wrapping auto-seek up or down using :data:`config.SEEK_THRESHOLD` and returns ``(frequency_mhz, found)``.
   * - :meth:`si4703.Si4703.read_rds`
     - Polls ``RDSR``, validates block B/D error counts, and decodes 2-character Program Service segments (groups 0A/0B).
   * - :meth:`si4703.Si4703.station_name`
     - Returns the trimmed 8-character RDS station name (or ``''`` until decoded).

Class & Methods Reference
-------------------------

.. autoclass:: si4703.Si4703
   :members: ADDRESS, set_frequency, signal_strength, set_volume, seek, read_rds, station_name
   :private-members: _reset_into_i2c, _read, _write, _initialize, _wait_stc
   :show-inheritance:
