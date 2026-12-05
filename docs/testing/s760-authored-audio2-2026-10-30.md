# AUT2: scalar note-lifecycle comparison

**Physical return: failed, silent.** Ten records and256 stereo frames validate;
guards and restoration pass. Both channels range from−22 to+4, with only2/2
stable crossings. The user independently reports silence. Restoring the scalar
lifecycle was not sufficient to restore playback. See the
[return comparison](../hardware/authored-aut1-failure-2026-10-30.md#aut2-return).

Delivered `K:/S760AUT2.IMG`, SHA256
`2cd3ad0d9b8230cc8fd92f78a002eb5d71227f637a6320dc238836ca4eb221da`.
Build ID: `7a92e90fde97783afac4bd5d4c71661e`.

This tests the missing scalar filter/amplitude lifecycle identified after
[AUT1's silent return](../hardware/authored-aut1-failure-2026-10-30.md).
The generated mixer upload and mapped gain writes are identical to AUT1.
Only the experimental note policy changes: it now performs the complete
observed scalar preparation/command/target sequence rather than the minimal
target writes. It contains no original mixer program or coefficient resource.
Activity masks remain owned by the shared media implementation.

Use the same successful loopback arrangement: output1 to inputL, output2 to
inputR, with unchanged levels and no external source. Cold boot AUT2; press
F1 or GB-6 button1 when ready. Listen during the three-second tone interval.
After completion, wait for Gotek activity to stop, power off and return this
same image. Report whether steady tones were audible, even if capture fails.
No multi-minute preparation scan is added. F2 cancels.

Success would support the complete scalar lifecycle as a required dependency;
it would not isolate a single D018 command's meaning. Silence would leave the
generated mixer and other physical prerequisites under investigation. Audible
tones with failed capture would separate playback progress from recording.
Neither outcome should be waived on the basis of a native pass.

## Verification

- Stock and GB-6 normal boots pass; silence, channel swap and wrong frequency
  are rejected; cancellation and protected-media behavior pass.
- Independent captured-reference comparison matches40 scalar writes per note
  for channels1/13. Actual adjacent writes are at least90microseconds apart,
  exceeding the conservative12microsecond audit bound. This bound is not a
  decoded silicon timing specification; original46C2 is14NOPs followed byRET.
- Mixer bus projection is identical to frozen AUT1. Six negative controls
  reject AUT1's missing sequence, a removed command, wrong value, partial write,
  shortened spacing and reordered transactions.
-36 focused mixer/analyzer tests pass.219 code sections and29,884 instructions
  independently decode.626 frozen file hashes verify.
- New image copied to K: without replacing older results; destination hash
  matches the frozen build.

Native playback remains a candidate model, and native capture bypasses IC30.
Physical task25.3.5.6/BUG-305 acceptance failed and remains open. No SDK default changed.

Frozen build, sources, runtime and seven native scenarios:
`compiler/dist/s760-authored-audio2-20261030/`. Use
`compiler.s760_audio_diagnostic.decode` with the build ID above to read a
preserved return. Expect ten records for tests160..164, separate guards and raw
PCM; only occupied journal sectors may change.

[Compact verification](../condensed/validation/s760-authored-aut2-2026-10-30.json).
