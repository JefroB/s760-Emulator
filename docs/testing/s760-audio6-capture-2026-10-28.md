# AUD6: shared duplex setup and saved raw recording

Task25.3.5.5 /25.3.5.6 /25.4.3; BUG-287/288/289 remain open.

AUD6 combines the complete local compatibility board profile with public SDK
duplex calls and bounded accumulated recording progress. The prior hardware
AUD5 cursor moved backward repeatedly, while its wait loop considered only the
current offset. The new loop accumulates forward distance separately for both
channels, accounts for an in-range wrap, caps progress at the requested extent,
requires both channels, and rejects out-of-range positions as I/O errors.
A stalled timer still has a finite poll budget. Stop and board cleanup run on
success, timeout and invalid-position failure.

The progress policy does not reconstruct whole unobserved laps. A backward
cursor is treated as an in-range wrap; hardware capture, not scripted input,
must qualify that policy. Endpoint programming is unchanged. The difference
between original allocator descriptors and the SDK's requested-frame interval
remains under25.3.5.5; this candidate's full raw-buffer/guard checks provide the
next physical evidence rather than declaring that difference resolved.

The test plays different left/right tones through slots5/21 and records input
through4/20. It saves all256 stereo pairs, even on failure, with summary/error,
cursor first/last/min/max/backward counts, paired poll count and board-state
snapshots. Capture markers, guards and original-memory restoration are checked.
Host analysis requires the correct distinct spectral content on both channels,
sufficient range, no clipping, complete recording and restoration. Cursor
completion or a guest Pass alone cannot qualify analog audio.

Native qualification uses injected input PCM and cannot establish analog
loopback. It checks exact speaker output, recorded content, guards, restoration,
complete output/mixer setup, live routing-byte preservation and cleanup.
The board profile includes locally generated original resources and remains
private; it does not qualify an independently authored mixer replacement.

## Run on hardware

Use **S760AUD6.IMG**. Connect output1 to sampling input1/L and output2 to
sampling input2/R. Confirm the patchbay reaches that pair. Set recording level
around the middle and start with low output volume. Cold boot, then press F1
once when ready; F2 cancels before writes. No listening-answer dialogs follow.

Wait for AUDIO MEASURED LOG SAVED or AUDIO FAILED LOG SAVED, then wait for
Gotek activity to stop. Return this same image for raw-data analysis. For
STOPPED SAVE UNCONFIRMED, photograph IO TEST and STAGE FRAMES before switching
off. Keep the used image even if the test fails.

Image SHA-256:
`7a21d4dfb4f0ea8778296bdadf73d41837cdbd5771f6a4431e48e2f03246def7`.
Private build and checks: `temp/work/audio6-20261028/`.
Frozen package: `compiler/dist/s760-audio6-20261028/`.
Physical status: failed2026-10-28. Complete log/progress/restoration, but no
expected input tones; see [returned evidence](../hardware/audio6-physical-return-2026-10-28.md).

Qualification:39 focused regressions pass, plus eight exact-image workflows
(normal, swapped, silence, wrong-frequency, cancel, protected, GB-6, timeout).
Four board-sequence omission controls are rejected; independent decoding covers
212 sections/41,947 instructions. Compact evidence:
`docs/condensed/validation/s760-audio6-native-2026-10-28.json`.
Delivered as a new K: filename with matching SHA-256; prior images preserved.
