# S760TWO1: duplex and wave DMA only

This focused follow-up preserves earlier qualifications. It runs no MIDI,
core, IRQ, SCSI, controller exercise or CRT-pattern tests. The shared console
still initializes the LCD/CRT and accepts panel F1/F2 or GB-6 buttons1/2.

Image: `K:/S760TWO1.IMG`.
SHA256: `badb7dbe3da1f9b558e00d9315e0c1ec77195c7f9d40d65a28d7e6af48f2b744`.
Build: `a37f0fb8abf0ea3ed73034b59bb81a07`.
Frozen local package: `compiler/dist/s760-two-20261028/`.

## Hardware procedure

1. Connect S-760 output1 to sampling inputL and output2 to sampling inputR.
   Remove the external synthesizer/source. Set recording level near the middle
   and start with modest output volume. BlueSCSI and MIDI loopback are not
   required for these two tests.
2. Cold boot S760TWO1.IMG. Press F1 or GB-6 button1 when ready.
3. Duplex playback runs for three seconds before the capture is collected.
   Listen for a steady stereo tone. The journal saves the raw256-frame stereo
   capture and its result before proceeding to DMA.
4. At EXPERIMENTAL WAVE DMA, F1/button1 runs the128-byte scratch transfer.
   F2/button2 opens an explicit skip confirmation; a second fresh F2 skips,
   while F1 returns to the DMA prompt. Ball motion cannot select or confirm
   this readiness action.
5. DMA saves progress before the write direction, after it, before the read
   direction, after it, and after PIO restoration. The onscreen DMA WRITE TO
   WAVE / DMA READ FROM WAVE labels distinguish the directions. A working
   transfer should finish within a few seconds including journal activity.
6. On the final saved-results screen, wait for Gotek activity to stop, power
   off and return the same image to the PC. If it remains stuck for30seconds
   without Gotek activity, photograph both screens, power off, and preserve
   the image. The duplex result and earlier DMA checkpoints remain reviewable.
   Report whether the three-second tone was audible, especially if capture
   fails; this helps distinguish output from loopback/capture failures.

Extract without overwriting a previous report:

```powershell
python scripts/extract_s760_two.py K:/S760TWO1.IMG --package compiler/dist/s760-two-20261028/build --output temp/work/s760-two-return.json
```

## What changed and what is established

FIN1 collected only256frames (about5.8ms) immediately after duplex enable. The
new three-second exposure tests whether startup latency hid the signal and
makes output audible; it does not establish latency as the cause or introduce
a three-second delay into the public SDK API.

The experimental DMA API now acquires first-use wave initialization and the
RAS gate, writes complete low/high address words, waits sixteen NOPs, programs
the physical CPU buffer/count and uses the original005A status-read sequence.
A single assembly transaction preserves selector/IRQ state. The added timeout
abort disables and clears the shared channel. Physical abort/recovery and DMA
remain unqualified until the return is reviewed (BUG-273/296).

Native checks:11 focused checks and16 shared-media regressions pass, with no
failures/skips. Both stock and GB-6 boots retain22 valid records. Independent
speaker data verifies132638 frames per channel, raw PCM/guard/restoration
checks pass, both DMA directions move128bytes with RAS acquired, and a forced
no-request mutation times out while retaining the successful audio result and
saving the DMA failure. Silent/swapped ingress and altered result/media bytes
are rejected. Independent SLEIGH decoding covers217 code sections and43558
instructions and verifies the emitted DMA status/settling sequence. Injected
native input is not physical analog qualification.

Task25 remains open. Existing physical MIDI qualification remains valid; the
FIN1 readiness defect BUG-297 is recorded separately and is outside this disk.
