Application Logic & Configuration
=================================

This section documents the main control loop in :mod:`main` and the centralized
hardware pinout and radio constants in :mod:`config`.

Main Application (:mod:`main`)
------------------------------

The :func:`main.main` function instantiates :class:`si4703.Si4703`,
:class:`rotary_encoder.RotaryEncoder`, and :class:`oled_ui.OLEDUI`, tunes to the
first Brno preset (``88.3 MHz``), and runs a 5 ms periodic superloop:

* **Every 5 ms:** Calls :meth:`rotary_encoder.RotaryEncoder.read` to handle mode
  switching (``VOL`` -> ``STN`` -> ``SEEK``) and knob rotation.
* **Every 25 ms (:data:`main.RDS_POLL_MS`):** Polls :meth:`si4703.Si4703.read_rds`
  and triggers an immediate redraw if :meth:`si4703.Si4703.station_name` changed.
* **Every 1000 ms (:data:`main.REFRESH_MS`) or on change:** Reads RSSI (falling
  back to ``-1`` on ``OSError``) and redraws the OLED via :meth:`oled_ui.OLEDUI.render`.

.. autofunction:: main.main

Application Constants
^^^^^^^^^^^^^^^^^^^^^

.. autodata:: main.PRESETS
.. autodata:: main.MODES
.. autodata:: main.VOL_MIN
.. autodata:: main.VOL_MAX
.. autodata:: main.REFRESH_MS
.. autodata:: main.RDS_POLL_MS

Hardware Configuration (:mod:`config`)
--------------------------------------

.. automodule:: config
   :members:
   :undoc-members:
