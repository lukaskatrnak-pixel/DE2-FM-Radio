OLED Display Component (SH1106)
===============================

Display output is split into two classes on dedicated bus ``I2C1`` (GP2/GP3, 400 kHz):

* :class:`sh1106_i2c.SH1106_I2C` — low-level framebuffer driver subclassing
  :class:`framebuf.FrameBuffer` (``MONO_VLSB``) with the 2-column horizontal offset
  required by the 132-column SH1106 controller RAM.
* :class:`oled_ui.OLEDUI` — high-level UI wrapper that detects the OLED at address
  ``0x3C`` or ``0x3D`` and renders the 4-line radio screen or status messages.

Public Interface Summary
------------------------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - Method
     - Responsibility
   * - :meth:`sh1106_i2c.SH1106_I2C.__init__`
     - Allocates the 1024-byte ``MONO_VLSB`` framebuffer and runs the 23-command SH1106 init sequence.
   * - :meth:`sh1106_i2c.SH1106_I2C.show`
     - Transfers all 8 horizontal pages over I2C with the 2-column SH1106 RAM offset.
   * - :meth:`oled_ui.OLEDUI.__init__`
     - Initializes ``I2C1`` at 400 kHz, scans for ``0x3C``/``0x3D``, and creates :attr:`oled_ui.OLEDUI.oled`.
   * - :meth:`oled_ui.OLEDUI.render`
     - Renders line 1 (RDS name), line 2 (frequency), line 3 (RSSI), and line 4 (volume + mode).
   * - :meth:`oled_ui.OLEDUI.message`
     - Clears the screen and displays a centered single-line status message (e.g., ``SEEKING...``).

SH1106 Low-Level Driver
-----------------------

.. autoclass:: sh1106_i2c.SH1106_I2C
   :members: show
   :private-members: _cmd, _init_display
   :show-inheritance:

OLED User Interface Wrapper
---------------------------

.. autoclass:: oled_ui.OLEDUI
   :members: render, message
   :show-inheritance:
