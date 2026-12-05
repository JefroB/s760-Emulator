# S760BND2: original-OS recording endpoint candidate

This is a focused hardware candidate, not a fully qualified shared SDK release.
It changes only recording's two upper endpoints in its copied media.c:
parameter5/6 becomes `(start+frames-1)<<8`; parameter0/1 becomes
`start+frames-2`. Playback setup and the shared production BSP are unchanged.
The source, descriptor sets and independent instruction anchors match the
identified original OS convention.

Disconnect both sampling inputs. Cold boot **S760BND2.IMG** and press F1 once.
After **CAPTURE BOUNDS LOG SAVED**, wait for Gotek activity to stop and return
the image. No synth or source switching is needed. It retains fast startup and
the complete704-word expected/actual memory witness. Do not discard a failure
screen or repeat just to obtain Pass; the raw memory evidence is required.

Hardware acceptance:256 reported frames, zero remaining capture markers, zero
changed guard words, successful restoration and valid immutable/journal checks.
No analog waveform qualification is claimed by this disconnected-input test.

## Explicit native limitation

The unchanged native ADC uses parameter0/1 as an inclusive stop and does not
model the observed hardware overrun/wrap. Accordingly, this candidate's normal
and GB-6 native runs correctly expose error7/255 frames and two remaining
markers, with unchanged guards and restored memory. These are **not native
capture passes**. Protected/cancel paths leave the disk unchanged. The tests
verify that known model discrepancy and the actual emitted endpoint values;
they do not substitute a fabricated model or lower hardware acceptance.
BUG-288 and task25's native/physical recording gates remain open.

Twenty host/data tests pass; full byte decoding covers216 sections/42,276
instructions, plus helper/control checks. Two captured original descriptor sets
and independent original-instruction anchors are rechecked. The locally
provisioned board profile remains private. Source and model identity are frozen.

Image SHA-256:
`05a04e9b014800dfbe207fd297079fbb82589e012bfc286f487220a27450cc90`.
Frozen package: `compiler/dist/s760-capture-bounds2-20261028/`.
Private work: `temp/work/capture-bounds2-20261028/`.
Physical status: bounded pass2026-10-28, with256 written words/channel, no
markers/guard changes and successful restoration. [Returned evidence](../hardware/capture-bounds2-pass-2026-10-28.md).
Basis: [exact guard return](../hardware/capture-bounds1-return-2026-10-28.md).
