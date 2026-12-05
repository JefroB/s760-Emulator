# S760AUD3 stereo playback and recording test

This candidate adds board controls missing from AUD2: ADC calibration,
internal VCO selection, paired analog output enable and sample-memory access
throughout recording. These are shared BSP defaults for normal applications.
AUD1/AUD2 returned unchanged capture markers; physical audio acceptance is open.

Use `compiler/dist/s760-audio3-20261027/S760AUD3.IMG`. Its screen identifies
**S760 AUD3 LOOP TEST**. The frozen package contains exact source, runtime,
observers, test results and `SHA256SUMS`. Do not substitute an old AUD image.

1. Keep output1 connected to sampling input1/L and output2 to input2/R.
   These are the first stereo output pair among the four analog output jacks.
   No MIDI or BlueSCSI connection is needed for this focused test.
2. Use a writable copy on the Gotek. Start from power-off with the same GB-6
   selectable boot ROM,32MB RAM and S-video/converter arrangement already tested.
3. Set the recording level around its midpoint and monitoring volume low.
   Press and release F1 or GB-6 button1 when ready. F2/button2 cancels without
   journal writes. The test plays two quiet, brief tones; hearing them is not
   required to acknowledge the result.
4. Allow journal preparation and saving to finish. After the final screen and
   stopped Gotek activity, power off and return the used **S760AUD3.IMG**.
   Photograph both screens if saving is unconfirmed.

The test owns a704-word scratch interval at sample word10000, uses disjoint
playback/capture channels and restores that interval. It captures256 stereo
frames, saves all512 raw words even on failure, and records control values
before/during/after acquisition. First-run disk writes are restricted to the
ten journal sectors2053..2062. Existing used images are preserved separately.

Summary test160 now has schema2/32 words: the existing23-word measurement block
followed by three PORT1/PORT2/IC20-PA snapshots. Tests161..164 remain raw data
chunks, not additional subsystem passes. The decoder accepts historical schema1.

Expected acceptance requires valid journal identity/CRC, both distinct captured
tones, complete capture, guard/scratch restoration and expected control cleanup.
A displayed success still needs PC raw-PCM verification. An unchanged5AA5 marker
is not silence and does not diagnose patchbay routing.

Native qualification and hashes are recorded in
[AUD3 validation](../condensed/validation/s760-audio3-native-2026-10-27.json).
The [AUD2 return/context audit](../hardware/audio2-physical-return-2026-10-27.md)
documents the reason for this new image. Native ADC injection and speaker
measurement are separate streams, not a physical analog loopback. Other output
pairs/rates, long capture, DMA, concurrency and absolute analog calibration
remain outside this bounded test.
