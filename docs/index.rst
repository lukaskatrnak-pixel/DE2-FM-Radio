DE2-FM-Radio Documentation
==========================

Digital FM radio receiver built on **Raspberry Pi Pico W** running MicroPython
for the **Digital Electronics 2 (DE2)** course at FEEC, Brno University of Technology.

System Overview
---------------

* **Tuner:** Silicon Labs Si4703 FM receiver breakout on ``I2C0`` (GP4/GP5, 100 kHz, address ``0x10``) + ``RST`` (GP18).
* **Display:** 1.3" 128x64 OLED (SH1106) on ``I2C1`` (GP2/GP3, 400 kHz, address ``0x3C``).
* **Input:** KY-040 rotary encoder with push-button on GP14 (``CLK``), GP15 (``DT``), and GP16 (``SW``).
* **Audio:** Analog stereo output routed directly from the Si4703 3.5 mm jack to headphones or a powered speaker (the audio cable serves as the FM antenna).

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   api

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
