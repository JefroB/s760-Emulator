# S760DUP1: final isolated duplex guard check

Image K:/S760DUP1.IMG; SHA256 d3f64dcb748a2b7bf900e7673b896aca1cedbaf1f286813d338488e68b590885.
Build 3fc6e3e47d90e415bd13cddf5f4054ad. Existing physical DMA/MIDI/core/system qualifications are retained.

Connect output1 to inputL and output2 to inputR. Disconnect the external source.
Keep the recording/output levels used in the successful output1/2 tone run.
Cold boot this image and press F1 or GB-6 button1 when ready. It runs the same
three-second duplex exposure, then saves256 raw stereo frames and separate
guard/ownership, restoration, raw crossing and stable crossing fields.
No DMA, MIDI, SCSI or CRT pattern tests run. The console still initializes both
screens. There is no several-minute empty-journal scan. After the final result,
wait for Gotek activity to stop, power off and return this same image on K:.
Do not switch to outputs3/4; that pair was a useful noise control but this
program routes its tones to1/2.

This remaining physical check is necessary because the old aggregate Fail flag
combined zero-crossing failures with guard/ownership errors. Matching tones
cannot independently reveal the hidden guard result. The new summary schema4
logs the earlier flag separately at word53, and hysteretic counts at54/55 while
retaining all raw samples and the original raw counts. Host decoding checks the
fields and rejects a declared guard failure even when both spectra pass.

Native qualification:12 checks pass with no skips: stock/GB-6, silence, swapped
channels, wrong frequency, cancel, protection and five corrupted/incomplete
result controls. Independent SLEIGH decoding: 217 code sections / 42330 instructions.
The exact image and effective sources/runtime/qualification are frozen under
compiler/dist/s760-duplex-guard-20261029/. This remains a private compatibility
profile; authored distributable audio setup25.3.5.6 is a separate open gate.

Decode a preserved returned image using compiler.s760_audio_diagnostic.decode
with this build ID; compare it against the packaged pristine baseline and
require changes only in occupied journal sectors. Normal completion contains
10 records, tests160..164. Earlier runs must remain retained.

## Physical return: Pass,2026-10-29

Separate guard/ownership0, restored1, capture error0,256frames, stable16/32
and wanted spectra pass. See [physical acceptance](../hardware/duplex-guard-physical-pass-2026-10-29.md).
No identical loopback rerun is needed; authored-profile integration remains open.
