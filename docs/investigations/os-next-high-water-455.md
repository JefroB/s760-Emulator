# OS Next stack and bank-frame high-water (task #455)

The production image still reserves `0x1000..0x1fff` (4,096 bytes) for the
shared stack and 16 bank frames of 24 bytes each, plus the 2-byte cursor.
No reservation was reduced in this audit.

## Native MAME observations

The observer filled the free stack below the active SP with `0xa5` after the
production OS reached boot stage 4. It filled only bank frames above the
current cursor. Write taps captured transient stack writes and cursor/IRQ
depth updates; a final pattern scan checked retained writes. Each journey
ran with a fresh paired OS image and symbol map. The existing journey checks
confirmed the media operations and the SysEx dump UI status. They did not
capture the SysEx bytes on the MIDI output.

| Journey | Stack bytes used from `0x2000` | Bank frames used / 16 | IRQ depth peak |
| --- | ---: | ---: | ---: |
| Idle after cold boot, 1,200 frames | 234 | 3 | 0 |
| Roland sample load and auto-slice DSP | 1,220 | 10 | 0 |
| ADC record and SCSI save | 990 | 10 | 0 |
| Akai S1000 CD program import | **1,368** | 10 | 0 |
| System SysEx dump action | 454 | 6 | 0 |

No stack guard crossing was observed in these five journeys. The largest
observed production stack use left 2,728 bytes of the current reserve, and
the largest bank cursor reached 10 frames, leaving 6 frames. These are
observed peaks for the exercised paths, not bounds on all OS behavior.
The production probe starts at boot stage 4, so it does not measure the
earlier loader/startup stack. SysEx RX, confirmed MIDI TX bytes, and
long-running mixed MIDI/media activity remain outside this sample.

The separate startup diagnostic deliberately triggered a nested IRQ (depth
2), confirmed by its existing IRQ assertions. Arming on the first valid IRQ
depth transition measured 308 stack bytes from `0x2000`, with no guard
crossing. This fixture has no bank frames and does not combine nested IRQ
load with the production CD/DSP paths.

## Decision and reproduction

Keep the 4,096-byte stack and 16-frame bank state for now. A 2 KB stack or
12-frame bank state would fit the measured production journeys, but these
runs did not exercise nested IRQs during the heaviest production path, and
the observed peak is not a safe upper bound. Re-run the same probe with
overlapping IRQ activity, SysEx RX/TX byte capture, and additional
long-running media/MIDI workloads before proposing a smaller reservation.

The TDD cycle began with a failing import for the absent analyzer, then a
failing guard-inference case, and finally a failing bankless nested-IRQ case.
`tests/test_os_next_high_water.py` runs the native journeys and validates
the observations. `os/high_water_observer.lua` holds the pattern fill and
write taps; `compiler/s760_high_water.py` rejects invalid measurements.
The six raw observations are saved in
`docs/investigations/os-next-high-water-455-observations.json`. Replay
metadata is retained in task-owned `temp/work/highwater-455-*` directories.
The high-water file and nearby layout regression files each passed 12 tests.
The complete repository pytest suite then passed: 5,328 passed, 109 skipped,
0 failed in 7,919.69 seconds. Its console log and JUnit report are retained
under `temp/work/highwater-455-fullrun/`.
