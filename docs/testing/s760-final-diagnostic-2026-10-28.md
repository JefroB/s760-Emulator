# S760FIN1 combined hardware diagnostic

This disk brings the verified subsystem tests into one cold boot and one
append-only journal, then adds the remaining wave-DMA and simultaneous
playback/capture checks. Native qualification is complete; final combined
physical acceptance requires the returned image. A passing return does not
complete the separate authored replacement for the private audio profile.

Image: **S760FIN1.IMG**, 1,474,560 bytes.
SHA-256: `2865d2ca1ff14f7e13569a0f6f5b76a4fa06479fb9fe02274db7b3f43df0f6c4`.
Frozen package: `compiler/dist/s760-final-20261028/`.

## Before booting

- Put the BlueSCSI SD card back into BlueSCSI if it is still in the PC as L:.
  Leave the usual devices mounted. Only the disposable **ID5** HDD is offered
  a write test, with explicit confirmation. Do not approve it for valuable media.
- Connect MIDI OUT to MIDI IN; leave MIDI THRU unused.
- Connect the GB-6 and the CRT through the normal S-video converter. This
  candidate targets the declared patched-IC15/32 MB/GB-6 configuration; the
  exact disk also boots under the stock ROM in native qualification.
- Have headphones, the external steady audio source used for S760IN4, and
  cables available. Start with the sampler's two sampling inputs disconnected.
  The screens identify the later audio connections before each capture.
- Select S760FIN1 on the Gotek and cold boot. Keep this image selected throughout.

## Guided sequence

Press/release F1 or GB-6 button1 at the start screen. F2 cancels before logging.
Follow the displayed controls. Observation dialogs use Value/trackball to choose
Pass, Fail, Retry or Not tested. F1 selects the answer; the separate confirmation
starts at Cancel, so select Confirm and press/release F1 again. Automatic
failures remain failures regardless of a manual answer.

| Group | Action and result evidence |
| --- | --- |
| CPU, C/C++, banking and interrupts | Automatic raw-value, bank/context, nested interrupt and timer checks |
| GB-6, displays and MIDI | Guided axes/buttons, readable mirrored text and confirmed exact OUT-to-IN byte loopback |
| Panel | Press each named switch and turn Value in both directions |
| Floppy | Two patterns across the 32 reserved scratch sectors; restore/readback each original sector |
| Sample RAM | Save/write/check/restore 26 address-line probes across the installed 32 MB |
| SCSI | Discover/read targets; approve ID5 writes only if disposable. Four owned block tests restore their original bytes |
| Playback | Listen to the three-second left-only and right-only tones and confirm each observation |
| CRT | Review text/border, colours, geometry and fine grid; raw readback and a slow/batched timing comparison are logged |
| Wave program storage | Store/retrieve an authored routine, execute its CPU-RAM copy four times and restore wave scratch |
| Experimental wave DMA | Explicit approval runs a bounded 128-byte scratch comparison and restoration. Skip is recorded; it is not a pass |
| External recording | Quiet, L-only and R-only rounds, using the same controlled procedure as S760IN4 |
| Duplex | Remove the external source. Connect S-760 output1 to sampling1/L and output2 to sampling2/R. Press F1 when ready; raw simultaneous playback/capture is saved |

For the quiet recording round, disconnect both inputs. For L-only, connect one
external source output to input1/L, leave R disconnected, hold a steady note
and press F1. For R-only, move that same cable to input2/R and leave L
disconnected. Keep levels moderate and avoid clipping. The final duplex round
requires the sampler's own outputs, not the external source. F2 at a capture
ready screen skips the remaining audio section and produces a partial result.

The journal uses fast prefix validation and remains open between sections.
The floppy scratch tests still perform actual reads/writes; Gotek activity
during them is expected. There is no repeated multi-minute empty-journal scan.

## After the run

Wait for **COMBINED TESTS PASSED**, **SUITE FAILED LOG SAVED**, or
**SUITE PARTIAL LOG SAVED**, then wait for Gotek activity to stop. Power off and
return the same image on K:. A failure or skip still contains useful results.
For **STOPPED SAVE UNCONFIRMED**, photograph both screens and preserve the image.
Do not delete earlier records or replace it with the pristine file.

The normal run saves102 records: 30 core/control/media/playback/CRT/wave cases,
four audio groups with complete raw samples, and a final summary. Raw-data
chunks are evidence, not separate pass claims. A rerun appends a new attempt;
the extractor preserves earlier failures and evaluates the latest group separately.

To extract on the PC:

```powershell
python scripts/extract_s760_final.py K:/S760FIN1.IMG --package compiler/dist/s760-final-20261028/build --output temp/work/s760-final-return.json
```

The output file must be new. Review verifies the delivered baseline hash,
program/build identity, CRCs, record pairing, raw results and unchanged bytes
outside the used journal. Image bytes alone do not establish physical origin.
If the SCSI test ran, retain the BlueSCSI card/log so whole scratch-image
restoration can also be checked against the existing baseline.

## Native evidence and limits

Twenty checks pass across two pytest runs: stock and GB-6 boots; cancel,
protection, wrong MIDI, swapped/silent input and audio skip; nine corrupt or
incomplete journal controls; retained failed/successful history; scratch-region
corruption rejection; and fixed buffer/bank placement. The normal exact-image
run has zero failures/skips and102 records. The independent observers check
SCSI bytes/restoration, floppy completion/write bounds, core/IRQ caller state,
bank execution, all four16000-word CRT patterns and inherited font, sustained
speaker samples, four CPU-RAM execution entries, per-capture board/control
transactions and scratch restoration. Independent disassembly covers442 code
sections/65,483 instructions. Screens were rendered and reviewed on both displays.

The combined program uses a shared scratch pool only between sequential groups
after their evidence is saved. CPU-RAM execution and CRT batching have distinct
fixed-near buffers; the bank tests use banks outside automatic code placement.
The linker retains overlap and reservation checks. The audio setup remains the
locally provisioned compatibility profile. DMA and duplex native success are
not physical qualification; their hardware results are intentionally retained
as distinct gates. No calibrated sample-clock, full-memory sweep or additional
hardware configuration is claimed.
