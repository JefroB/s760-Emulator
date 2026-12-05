# S760PLAY playback isolation

Boot **S760PLAY.IMG**. Listen through outputs1/2 or the headphone socket. Start
with the volume low and adjust it until a tone would be audible. Input loopback,
MIDI and SCSI connections are not needed for this test.

Press F1 to start. The disk asks about left and right tones for three setups:

1. **BASELINE OUTPUT SETUP** uses the current standalone SDK setup.
2. **GLOBAL OUTPUT SETUP** adds the original observed global TVF/MEQ startup,
   then reapplies the current channel setup.
3. **ORIGINAL MIXER CONTROL** adds the observed original mixer program,
   configuration and note-start operations, including live read/modify/commit.

For each screen, use Value or the GB-6 ball to choose **HEARD TONE**, **SILENT**,
**RETRY** or **NOT TESTED**. Press F1 to select it, change CANCEL to CONFIRM with
Value/the ball, then press F1 again. F2 returns to the choices. The tone stops
after approximately20 seconds; the answer dialog remains available afterward.
Each side normally needs its own answer. Retry preserves the previous attempt.

After PLAYBACK ANSWERS SAVED, wait for Gotek activity to stop, power off and
return the used image on K:. Tell us if a tone was heard from another output
instead of the named one. The expected tone is about1.38kHz, using a nominal
44.1kHz playback clock. No physical frequency calibration is claimed.

## Scope and reference data

This is a private local reference experiment for task25.3.5.6/25.4.3 and BUG-289.
It does not complete the compiler's standalone audio driver. Original OS command
resources are confined to this private disk and package; they are not added as
SDK defaults or published as a replacement mixer implementation.

The original OS and IC15 remain immutable. A new read-only original-OS trace
captures startup plus one ordinary MIDI note through the existing sample-disk
fixture. The replay uses2,398 startup transactions and76 note transactions,
including seven mixer reads. Dedicated scratch sectors2848..2863 store the
bounded reference records; every block is checked before use. They are outside
both the boot-loaded program and journal2053..2847. Normal journal operations
cannot overwrite these reference sectors.

At original002D:AFB1/AFB6/AFB9 the high byte is replaced with80; AFD2/AFD7/AFDA
replaces the low byte with the selected routing value; AFF3/AFF8/AFFB replaces
the high byte with that routing value. The other byte must survive. The native
mixer read returnsFFFF, so a literal replay of native write values could clobber
real hardware bits. This diagnostic instead reads the hardware value and applies
the independently decoded byte updates. Six generated-code checks use non-FFFF
seed values to check preservation. The first comparison read is retained, and
the same routing is explicitly applied even when already selected.

The application checks its wave writes and restores its160-word scratch area
after the listening cases. Stop clears wave enables and the activity bitmap;
owned analog/clock controls use the shared cleanup. The reference mixer state
persists until power-off. This is an isolated boot diagnostic, not a claim of
transparent mixer ownership or arbitrary-application coexistence.

## Qualification

Nine exact-image native workflows cover heard/silent/not-tested answers, retry,
cancel, write protection, automatic shutoff, corrupt reference data and GB-6.
The independent auditor verifies journal/build/CRC/payload consistency, immutable
nonjournal/reference sectors, actual wave restoration, tone frequency/channel
content, and silence after stopping. Each complete non-retry workflow checks
6,412 reference transactions. Nine corrupted bus/journal/resource controls are
rejected. Timeout stops the tone after20.2 native seconds.

All authored sections are independently decoded by the existing fixture builder.
The native mixer remains provisional and does not execute the custom program;
native sound cannot qualify real output. Automated native operator answers are
explicitly synthetic. Real listening answers are the purpose of this disk.
Task25.3.5.5/25.3.5.6/25.4.3 remain open.

The first oversized near-data layout was correctly rejected by the linker.
Subsequent qualification caught an odd-address disk buffer and a27-character
console string; both were corrected before this image. Superseded builds/runs
remain in private scratch. Native raw screen dumps include appended dimension
text from a Lua multiple-return call; their pixel payload and exact suffix were
checked separately when rendering the reviewed PNGs. Image pixels were unchanged.

[Independent auditor](../firmware/os/observers/audit-playback-control.py).
