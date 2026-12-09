Rotary Encoder Component (KY-040)
=================================

The :class:`rotary_encoder.RotaryEncoder` class provides polled quadrature step
detection and debounced push-button handling for the KY-040 module wired to
GP14 (``CLK``), GP15 (``DT``), and GP16 (``SW``) with internal ``Pin.PULL_UP`` resistors.

Polling from the 5 ms main loop avoids GPIO interrupt heap allocations and keeps
all state transitions synchronous with I2C calls.

Public Interface Summary
------------------------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - Method
     - Responsibility
   * - :meth:`rotary_encoder.RotaryEncoder.__init__`
     - Configures ``CLK``, ``DT``, and ``SW`` pins as ``Pin.IN`` with ``Pin.PULL_UP`` and records initial states.
   * - :meth:`rotary_encoder.RotaryEncoder.read`
     - Detects falling edges on ``CLK`` for direction (``+1`` / ``-1`` / ``0``) and applies a 200 ms debounce window to ``SW``.

Class & Methods Reference
-------------------------

.. autoclass:: rotary_encoder.RotaryEncoder
   :members: read
   :show-inheritance:
