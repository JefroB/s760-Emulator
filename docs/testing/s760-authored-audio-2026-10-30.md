# S760AUT1: authored mixer hardware candidate

**Physical return: failed.** Capture/restoration and log integrity pass, but both
expected tones are absent from the captured signal. See
[AUT1 failure analysis](../hardware/authored-aut1-failure-2026-10-30.md).

Delivered and hash-verified at K:/S760AUT1.IMG.
SHA256: `02cd5c9bbf9673d6237a4afe9a57cf4e3104af89682e1cd1ed6e5555ed31ba51`.
Build: `c81474c94594fd89a6c2581262489f8d`.

This replaces the private mixer program with the generated authored program
and uses its parameter map for runtime gains. It tests the new dependency for
25.3.5.6; earlier private-profile hardware passes do not qualify this replacement.

Connect output 1 to sampling input L and output 2 to sampling input R. Disconnect
external sound sources. Use the same recording/output levels as the successful
duplex run. Cold boot S760AUT1 and press F1 or GB-6 button 1 when ready. F2 cancels.
The test runs a three-second stereo tone interval, captures 256 frames per
channel, checks guards and ownership, restores its scratch area, and saves the
raw samples and separate results. There is no multi-minute preparation scan.
After the result appears, wait for Gotek activity to stop, power off, and return
this same image. Photograph both screens if saving fails.

The intended result is DUPLEX CAPTURE PASSED with saved records. A failure is
useful evidence: do not change cables to outputs 3/4 or waive guard failures.

## Evidence and gates

| Gate | Evidence | Status |
|---|---|---|
| Authored upload and mapped gains | 532 exact commits; independent stereo PCM expectations | Native pass |
| Stock and GB-6 startup | Both normal runs complete | Native pass |
| Invalid audio/result rejection | Silence, swap, wrong frequency; five corrupt/incomplete journal controls | Native pass |
| Cancel and protected media | Phases 98/99, unchanged disk | Native pass |
| Emitted instruction coverage | 219 sections, 29,715 independently decoded instructions | Pass |
| Frozen candidate | 620 file hashes verified | Pass |
| Full repository regressions | 5058 initial passes; exact15 failures pass corrected runner setup | Reconciled |
| Authored mixer physical output/capture | Returned AUT1 has no expected tones; operator confirms silence | Failed |
| Supported-profile final integration/task 25 | Requires remaining spec acceptance | Pending |

The native program-aware mixer is an explicit playback candidate with silent
serial inputs; native ADC capture bypasses it. Native capture results therefore
do not establish authored IC30 recording behavior or silicon arithmetic accuracy.
No SDK default is promoted by this delivery.

The frozen build, effective sources, runtime and native evidence are under
`compiler/dist/s760-authored-audio-20261030/`, with `SHA256SUMS.json`.
Decode a preserved returned image with `compiler.s760_audio_diagnostic.decode`
and the build ID above. Normal completion has ten records for tests 160–164;
only occupied journal sectors may differ from the pristine image. Require raw
spectral/channel checks, separate guards, restoration and decoder agreement.
