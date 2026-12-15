# Tasks: waveform-parity

- [x] **T001 [cloud]** Add streaming 288-bin reducer and compact Wave RAM cache layout (`os/include/os_waveform.h`); verify isolated impulse, quiet, short, and max-length cases (FR-001, FR-004, FR-006; SC-001).
- [x] **T002 [cloud]** Feed reducer on Roland/Akai/WAV load, assign stable cache slots, write/read packed derived cache in bounded bursts (`os/include/os_storage.h`, `os/src/os_storage.c`, `os/src/os_editor.c`); verify cache write errors do not alter PCM (FR-001, FR-002, FR-006, FR-007).
- [x] **T003 [cloud]** Add distributed bounded fallback and edit invalidation (`os/src/os_editor.c`); verify no more than 16 read words per 144-bin fallback, cache selection identity, and edit invalidation (FR-002, FR-005, FR-007; SC-001).
- [x] **T004 [cloud]** Draw contiguous 288-column CRT envelope and 144-column LCD projection (`os/include/os_editor.h`, `os/src/os_ui.c`, `os/src/os_lcd.c`); verify pixel coverage, extrema, and existing markers (FR-003, FR-004; SC-003).
- [x] **T005 [cloud]** Build OS Next, run focused regressions/native capture and measure waveform transfer IRQ-off intervals (`tests/`, `docs/investigations/waveform-442/`); record test identities and remaining native/physical limits (SC-002, SC-003, SC-004).
- [x] **T006 [cloud]** Update BUG-325 summary/detail and OS Next manual with verified behavior and limitations (`docs/project/bug-backlog.md`, `docs/manuals/os-next/04-sample-recording-and-dsp.md`); keep status truthful (FR-001–FR-007).
- [ ] **T007 [hardware]** On a physical S-760, capture original OS and OS Next waveforms for the same impulse fixture, inspect OS Next CRT/LCD peak retention, and test MIDI input during loading; record firmware/fixture hashes, media path, observations, and any timing instrumentation (SC-005).
  - [x] Physical OS Next load/MIDI check: verified eight-byte SCSI image, two 40/40 CD2 load runs, no late ISR entries or UART status error; recorded an impulse stimulus into Wave RAM.
  - [ ] Mount the controlled fixture and capture original OS and OS Next CRT plus OS Next graphical LCD on the physical unit.

The [acceptance record](../../docs/investigations/waveform-442/os-next-acceptance.md) supports T001-T006: the image builds, native CRT shows all eight controlled spikes, every measured transfer stays below 320 microseconds in MAME, and concurrent 40-message MIDI load check has zero drops. T007 now has physical MIDI and recording evidence but still awaits the same-fixture CRT/LCD photos. The separate saturated idle receiver overflow is BUG-335.
