# S760AUD2 physical return: recording still leaves the marker intact

The returned S760AUD2 image fails physical audio acceptance. All 512 captured
words are still `5AA5`, the diagnostic's prefill. They are not a recording of
silence. The driver times out with error7 and reports87 frames, but those87 are
a position-register calculation, not independently verified captured samples.
This result does not diagnose the patchbay or establish that playback worked.

The K: image was copied before analysis and remained unchanged. Its SHA256 is
`7863ea62d59113b15f7ba5d4b67a396d1006634f035729e7c17f0386e7c548c7`.
Build `87e4147bf7daf1923a978c2653fad870` matches the frozen AUD2 package.
Only sectors2053..2062 changed; all ten records pass CRC, identity, sequence and
raw-data checks. The guest reports scratch restoration. Six independently
corrupted images are rejected, and all1,180 frozen package checksums still match.

The [independent audit](../condensed/validation/s760-audio2-physical-return-2026-10-27.json)
contains the exact summary, hashes, mutation outcomes, original firmware anchors
and selected port traces. The [reducer](../firmware/os/observers/audit-audio2-return.py)
does not import the compiler's journal decoder.

## Broader original-OS context

The previous recording comparison covered the local recording helpers but
missed their startup and memory-ownership prerequisites. An additional unchanged
OS2.24/IC15 run observes internal CPU ports as well as the peripheral bus:

| Obligation | Original firmware evidence | AUD2 omission |
| --- | --- | --- |
| Sample-memory access during recording | F000 PA3 stays low across recording; acquisition003B:6F90, release0000:C8FC | Gate acquired only during PIO transfers |
| Analog output controls | 0166:A3DD sets PORT1 bit4 and F000 bit2 together | PORT1 remains08 instead of original18 |
| ADC calibration | 0166:A42C drives PORT2 bit0 low/high/low, at boot and Sampling entry | No calibration; inherited bit0 stays high |
| Internal clock source | 0166:A411 clears PORT1 bit5 | Clock helper changed only bits7:6 |

The two delays within each observed calibration sequence are approximately
138.72–138.77ms in the native execution timebase. The original routine uses
bounded nested255-count loops. This is firmware timing evidence, not an
oscilloscope measurement of the physical board.

Service notes printed page18 identify P1.4 as ANALOG MUTE, P1.5 as VCO_SELECT,
P2.0 as A/D_CAL (through reset logic to A/D_PWD), P2.6 as PLL_PLUS, IC20 PA2 as
D/A_INT, and PA3 as RAS_CNT. These names plus observed firmware levels justify
the next bounded driver profile; they do not isolate which omission caused the
physical failure or establish every electrical timing requirement.

Task25.3.5.5 was reopened to include these prerequisites. Physical25.4.3,
BUG-287 and native-model BUG-288 remain open. The follow-up AUD3 candidate makes
these controls implicit in the shared API and logs their before/during/after
values. Original AUD1/AUD2 packages and returned images remain preserved.
