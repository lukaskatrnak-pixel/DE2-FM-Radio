"""Step 5: auto seek and RDS station name (run after test_radio.py works)."""
from time import sleep, ticks_ms, ticks_diff
from si4703 import Si4703
radio = Si4703()
for _ in range(3):
    freq, found = radio.seek(up=True)
    print('Seek up ->', freq, 'MHz', 'found' if found else 'NOT found', 'RSSI', radio.signal_strength())
    start = ticks_ms()
    while ticks_diff(ticks_ms(), start) < 6000:      # listen to RDS for 6 s
        radio.read_rds()
        sleep(0.025)
    print('  RDS name:', repr(radio.station_name()))
