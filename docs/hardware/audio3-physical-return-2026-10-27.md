# S760AUD3 physical return: constant near-zero data and timeout

Both returned runs fail audio acceptance. Each of the 256 saved stereo frames
contains `FFF0/FFF0`, or signed PCM16 `-16/-16`. This is a flat, near-zero signal
with no test tones. It replaces the old `5AA5` prefill, but does not establish
that the ADC recorded valid input or that physical playback worked. The API
times out with error7 and reports86 positions in both runs. That position count
is not independent evidence of86 correctly recorded frames.

Leave the output1-to-input1 and output2-to-input2 connections unchanged while
the software omissions below are corrected. Actual patchbay routing remains
unverified, but this result does not establish a wiring fault or justify
selecting the other output pair. A constant offset is effectively silence as
audio data; it cannot distinguish silent output, bad capture setup or a stale
readback value.

## Preserved evidence

The original K:/S760AUD3.IMG was copied read-only, with equal hashes before and
after copying, to `temp/work/audio3-physical-20261027/S760AUD3-returned.IMG`.
Its SHA256 is
`8d2bca70b9708e7a3f746b255430e0c7158d70a1dc7442b7d626793a2b28b8b8`.
The unchanged program matches build `69fac120a5bba12c5139f55421c30216` and fresh
image SHA256 `5dcf473fc45e5c313d7cc53521981ef06ff5a1966e79036bee55ee2b47f9b627`.

Twenty records preserve both complete attempts. The independent parser checks
descriptor and record CRCs, build, sequence, test identities, summary and all
raw PCM. Only journal sectors2053..2072 change (2,814 bytes). Seven deliberately
corrupted results are rejected, and all1,264 frozen package files verify.
Guest-reported scratch restoration is successful in both runs; there is no
independent physical wave-RAM snapshot. No photographs were supplied for AUD3.

| Control snapshot | Run1 before/during/after | Run2 before/during/after |
| --- | --- | --- |
| PORT1 | 08 / 18 / 08 | 08 / 18 / 08 |
| PORT2 | E1 / C0 / C1 | C1 / E0 / E1 |
| IC20 PA | D9 / D5 / D9 | D9 / D5 / D9 |

Owned control bits restore. PORT2 bit5 changes in the input snapshot and is not
an owned output bit. These snapshots establish selected levels, not the actual
physical calibration pulse duration or the effectiveness of those controls.

[Independent audit and all raw summaries](../condensed/validation/s760-audio3-physical-return-2026-10-27.json)
and [replayable auditor](../firmware/os/observers/audit-audio3-return.py).

## Playback prerequisites also need repair

The separate [original-OS playback comparison](../firmware/os/original-playback-contract.md)
finds missing filter/bypass setup, amplitude start/companion writes, nonzero
channel-activity writes, and mixer program/routing commands in the unchanged
AUD3 image. The native audio approximation does not enforce these requirements.
These are concrete software discrepancies, not a proved individual cause of
the physical timeout. Recording progress and downstream playback require
separate acceptance; fixing playback alone must not turn a timed-out capture
into a Pass.

BUG-287 and physical task25.4.3 remain open. BUG-289/task25.3.5.6 track shared
playback initialization and the missing qualification checks. BUG-288 remains
open for native ADC fidelity. The next candidate must first pass independent
downstream and recording lifecycle checks. It must preserve both earlier
failures and keep valid raw-PCM acceptance separate from native injected input.
