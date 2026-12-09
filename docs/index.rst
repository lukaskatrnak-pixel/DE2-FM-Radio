DE2-FM-Radio Documentation
==========================

Digital FM radio receiver built on **Raspberry Pi Pico W** running MicroPython
for the **Digital Electronics 2 (DE2)** course at FEEC, Brno University of Technology.

System Components
-----------------

The firmware is organized into reusable hardware component classes and a periodic
control loop:

* :doc:`tuner` — :class:`si4703.Si4703` driver for the Si4703 FM tuner on ``I2C0``
  (GP4/GP5, 100 kHz, address ``0x10``) + ``RST`` (GP18).
* :doc:`display` — :class:`sh1106_i2c.SH1106_I2C` low-level driver and
  :class:`oled_ui.OLEDUI` presentation layer on ``I2C1`` (GP2/GP3, 400 kHz, address ``0x3C``).
* :doc:`encoder` — :class:`rotary_encoder.RotaryEncoder` polled quadrature and
  debounced push-button driver on GP14 (``CLK``), GP15 (``DT``), and GP16 (``SW``).
* :doc:`application` — :func:`main.main` application loop (``VOL`` / ``STN`` / ``SEEK``)
  and hardware constants in :mod:`config`.

.. toctree::
   :maxdepth: 3
   :caption: Component API Reference:

   tuner
   display
   encoder
   application

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
