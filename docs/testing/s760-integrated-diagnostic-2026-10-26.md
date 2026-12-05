# Combined diagnostic candidate — 2026-10-26

Task 25.1.5.2 combines the five CPU/language/RAM/bank cases, three IRQ/timer
cases, and three controller/display/MIDI cases in one authored disk, one cold
boot and one journal run. The hardware image is
`compiler/dist/s760-integrated-20261026/S760INT1.IMG`.

This is a bounded integration candidate. Native qualification and its exact
identities are recorded in the [validation record](../condensed/validation/s760-integrated-native-2026-10-26.json).
The [returned combined image](../hardware/integrated-physical-qualification-2026-10-26.md)
passes all eleven cases on physical hardware on 2026-10-26, completing 25.4.1.
Independent checks validate all 233 numeric words, pointer/MIDI evidence,
operator display confirmation and ownership of all 22 changed log sectors.
This qualifies the bounded combination; the full subsystem matrix remains open.

## Hardware procedure

1. Select the fresh writable `S760INT1.IMG` on the Gotek and cold boot with the
   existing GB-6-selectable IC15 ROM, GB-6 + CRT selected. Keep a pristine copy.
2. Connect MIDI OUT to MIDI IN with the standard MIDI cable. No audio cable is
   needed. At `S760 COMBINED TESTS`, press and release F1 or GB-6 button 1.
   F2 or button 2 cancels before journal access or writes.
3. Keep this image selected. Preparing the journal and saving results can take
   several minutes. The eight automatic cases run before the guided inputs.
4. Follow the four direction prompts, then press and release each GB-6 button.
   Confirm the observed directions. The front-panel F2 key skips the pointer
   test if it cannot be completed; this records Not tested.
5. Answer the screen-readability prompt and the MIDI-cable prompt on either
   display. Move the ball vertically or turn Value to choose an answer, press
   F1/button 1, then explicitly select Confirm and press again. Dialogs start
   on Not tested and confirmation starts on Cancel. Repeated F1 presses alone
   therefore do not record a Pass. Retry preserves the previous attempt.
6. At the saved result screen, wait for Gotek activity to stop, photograph both
   screens, power off and return the used image. Return a failed or interrupted
   image too: a start record can locate the interrupted case. Save-unconfirmed
   screens do not establish persistence.

Use the package README's build-ID-pinned extraction command. Extraction is
read-only. Preserve the returned image and its hash before analysis, and compare
all sectors with the pristine package. A single successful run without retries
has 22 records in sectors 2053 through 2074; every other sector is unchanged.

## Integrated behavior

| IDs | Checks |
| --- | --- |
| 130–134 | Mixed assembly/C/C++, independent arithmetic vectors, owned CPU RAM with guards/restoration, bounded C++ runtime operations, nested bank calls |
| 140–142 | Nested IRQ state, public one-shot timers, masked/deferred timer delivery |
| 1 | Four signed pointer movements and two button press/release sequences, plus operator observation |
| 2 | Mirrored LCD/CRT readability observation |
| 3 | Exact six-byte MIDI loopback after explicit equipment confirmation |

The existing core and IRQ modules expose a sequenced entry point while retaining
their standalone entry points. The combined caller owns the console, media and
journal lifetime. An automatic core/IRQ failure saves its raw evidence and stops
successors. Interactive failures remain failures; later answers cannot overwrite
their records. The independent PC decoders recompute core and IRQ expectations,
validate pointer/MIDI evidence and reject incomplete or contradictory Pass claims.

The program uses the public boot-selected console and its batched display default.
No new compiler-wide optimization policy is introduced. The explicit combined
link layout separates the larger resident veneer pool, near data, initialization
bytes, banked code, IRQ session and C++ unwind helper. The linker checks physical
overlaps; a deliberately overlapping reservation is rejected by regression tests.

## Native evidence and limits

Qualification boots through the real stock and GB-6 boot ROMs, drives external
panel/pointer/MIDI inputs and inspects actual display memory, pixels and exported
media. Read-only taps check caller state, actual bank visits, IRQ frames, HSO
commands/time commits and floppy/DMA completion. The observer does not force
guest registers, memory, interrupts or timers. Original firmware inputs and the
identified native executable remain unchanged.

Failure controls cover cancellation, write protection, missing/wrong MIDI,
operator Fail/Retry/Not tested and absent cable. Separate deliberately faulty
guest builds check arithmetic and callback failures. Host fault controls reject
CRC-valid false Pass values, missing interrupt evidence and incomplete runs.

The complete 25.1.4/25.1.5 hardware matrix remains open. This candidate does not
include the separate CRT pattern/performance or wave-overlay probes, full panel
matrix, floppy scratch suite, SCSI, wave capacity/aliasing/DMA, audio playback,
sampling or cross-subsystem concurrency/configuration coverage. It cannot
establish arbitrary software compatibility or calibrated physical timing.

Task 25.2 now records the ten completed physical rounds. Their original remaining
full-matrix obligation is retained under unchecked task 25.4; parent 25 is open.

Qualification completed: ten exact-image workflows; 15 final combined tests and 50 retained core/IRQ/journal regressions pass. The initial protected-media observer timeout is retained as BUG-280 and its passing rerun is recorded. Independent disassembly covers 34,738 instructions in 371 code sections. A successful native run performs 840 checked reads and 22 writes; retry adds two records. Cancel performs no transfers; write protection performs 797 reads, refuses the first write before DMA and preserves every image byte.
