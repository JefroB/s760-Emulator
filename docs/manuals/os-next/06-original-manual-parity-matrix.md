# Chapter 6 — Original S-760 Owner's Manual Parity Matrix

[Previous: Chapter 5 — Mixer and System](05-mixer-and-system-utilities.md) | [Index](README.md)

---

## 1. Overview

This chapter maps every workflow in the original Roland S-760 Owner's Manual (`S-760_OM.pdf`, Chapters 1 to 6) to S-760 OS Next. Each row links to a native MAME UI test for Original OS 2.24 (`tests/test_original_os_manual_ui_coverage.py`). Each row also links to a 1:1 native MAME UI test for S-760 OS Next (`tests/test_os_next_manual_ui_coverage.py`).

---

## 2. One-to-One Feature and MAME UI Test Matrix

| Test ID | Original S-760 Owner's Manual Section | S-760 OS Next Screen and Control | OS Next Manual Chapter |
| :--- | :--- | :--- | :--- |
| `OM-01` | Ch.1 (`1-2`..`1-10`) Boot, Controller Mode, CRT/LCD Output | Auto-detect `GB-6`/`Mouse`/`Panel-Only`; simultaneous CRT + 160x64 LCD | [Index — Overview and Boot](README.md) |
| `OM-02` | Ch.3 (`3-2`) Performance Play: Parts 1–8, Level, Pan, Out | `PERFORM P1/4` (`UP`/`DOWN`, `VALUE`, `F1`, `F2`) | [Chapter 2 — Performance](02-performance-and-eq.md) |
| `OM-03` | Ch.3 (`3-4`, `3-100`) 4-Bus Semi-Parametric EQ and MIDI EQ | `PERFORM P4/4` (`CC 16`/`CC 17` on Control Channel) | [Chapter 2 — 4-Bus EQ](02-performance-and-eq.md) |
| `OM-04` | Ch.3 (`3-5`) MIDI Filter Display (Prog/Bend/Mod/AT/Hold/Vol) | `PERFORM P3/4` (`F1` toggles each flag `ON`/`OFF`) | [Chapter 2 — MIDI Filters](02-performance-and-eq.md) |
| `OM-05` | Ch.3 (`3-7`) Module Monitor and Live MIDI Monitor | `MIXER` (8-ch meters) and `SYSTEM P1/2` (Live MIDI Monitor) | [Chapter 5 — Mixer and System](05-mixer-and-system-utilities.md) |
| `OM-06` | Ch.3 (`3-8`..`3-11`, `6-2`) Quick Load, Quick Edit, Setlists | `PERFORM P2/4` (Setlist Slots `1..4`) and `BROWSER` | [Chapter 2 — Setlists](02-performance-and-eq.md) |
| `OM-07` | Ch.3 (`3-10`, `3-21`, `3-41`) Quick Sampling | `Shift + F1` from any screen (`QSAMP` capture + auto-slice) | [Chapter 3 — Quick Sampling](03-patch-and-partial-editing.md) |
| `OM-08` | Ch.3 (`3-13`, `3-18`, `7-21`) Patch Common, Control, and Templates `A`–`J` | `PATCH P1/4` (`P1`+Sample selector, `TMPL:A-J`), `P2/4` (`Key Assign`, `Coarse`/`Fine Tune`, `Choke`), `P4/4` (`Bend Range`, `Analog Feel`) | [Chapter 3 — Patch Control](03-patch-and-partial-editing.md) |
| `OM-09` | Ch.3 (`3-16`, `6-21`, `6-24`) Key/Velocity Splits and Crossfade | `PATCH P2/5` (`Key Low/High`), `P4/5` (`Vel Crossfade`), `P5/5` (`SMT VelHi`), `SAMPLE P4/4` (`Key Low/High`, `Set Group`) | [Chapter 3 — Splits and Velocity Layers](03-patch-and-partial-editing.md) |
| `OM-10` | Ch.3 (`3-24`, `6-15`) Partial 4-Layer SMT | `PATCH P3/5` & `P5/5` (4-layer SMT sample/set sources + custom `VelHi` windows) | [Chapter 3 — 4-Layer SMT](03-patch-and-partial-editing.md) |
| `OM-11` | Ch.3 (`3-28`) Partial TVF (LPF/BPF/HPF/OFF, Cutoff, Reso, Env, KF, Atk) | `PATCH P1/4` (live CRT/LCD curve, `CC 74`/`71`) & `P4/4` (`TVF KeyFollow`, `TVF Attack`) | [Chapter 3 — TVF](03-patch-and-partial-editing.md) |
| `OM-12` | Ch.3 (`3-34`) Partial TVA (ADSR Envelope, Sustain, Decay) | `PATCH P1/4` (`ATK`/`REL`), `P2/4` (`TVA Decay`), `P4/4` (`TVA Sustain`) | [Chapter 3 — TVA](03-patch-and-partial-editing.md) |
| `OM-13` | Ch.3 (`3-39`) Partial LFO (Wave, Rate, Pitch/TVF Depths, Aftertouch) | `PATCH P3/4` (8-shape LFO, Rate, TVF Depth) & `P4/4` (`LFO Pitch Dep`, `Aftertouch Tgt`) | [Chapter 3 — LFO](03-patch-and-partial-editing.md) |
| `OM-14` | Ch.3 (`3-42`..`3-47`) Sample Mode: ADC Stereo Sampling & Trigger Gate | `SAMPLE P1/3` (`REC` + `F1`) & `P2/3` (`Rate`, `Stereo/Len`, `TRIG:`/`VU:`) | [Chapter 4 — Recording](04-sample-recording-and-dsp.md) |
| `OM-15` | Ch.3 (`3-48`..`3-50`, `3-68`) Root Key, 7 Loop Modes, `LP:`/`LE:`, Crossfade | `SAMPLE P1/3` (`KEY:`, `LOOP:`, `LP:`, `LE:`, `SNAP`), `P2/3` (`XFADE`), `P3/3` (`SCRUB`) | [Chapter 4 — Loop and Scrub](04-sample-recording-and-dsp.md) |
| `OM-16` | Ch.3 (`3-50`, `3-57`, `3-66`) Auto-Truncate, Normalize, Wave | `SAMPLE P1/4` (`NORM`, `SLICE`), `P2/4` (`Auto-Trim`), `P4/4` (`Slice Sens`, `Slice->Keys`, `Keymap`) | [Chapter 4 — Waveform & Slice-to-Keys](04-sample-recording-and-dsp.md) |
| `OM-17` | Ch.3 (`3-51`..`3-56`) Time Stretch, Digital Filter, Compress/Expand, Rate, Bit Convert | `SAMPLE P2/3` (`Bit`, `Rate`, `Stretch`, `Compress`) and `PATCH P1/4` (TVF) | [Chapter 4 — DSP Suite](04-sample-recording-and-dsp.md) |
| `OM-18` | Ch.3 (`3-58`..`3-64`) Cut/Splice, Area Erase, Insert, Combine, Reverse, Mixing | `SAMPLE P3/3` (`Splice Cut`, `Area Erase`, `Reverse`, `Mix`, `RENAME:`, `Defrag`) | [Chapter 4 — Sample Editing](04-sample-recording-and-dsp.md) |
| `OM-19` | Ch.3 (`3-70`, `3-88`) Disk Load and Convert Load (Akai `PRG`/WAV) | `BROWSER` (`HD0`–`FDD`, `PG-`/`PG+`, BlueSCSI, Roland Volume, Akai S1000 `PRG`, WAV) | [Chapter 1 — Disk Browser](01-disk-browser-and-media.md) |
| `OM-20` | Ch.3 (`3-72`..`3-86`, `3-104`) Save, Copy, Delete, Format, Save System, Defrag | `SAMPLE P1/3` (`SAVE` Roland/WAV), `SYSTEM P1/3` (`SAVE EEPROM`), `P2/3` (`Format`, `Defrag`), `P3/3` (`Save Roland Ptch`, `Disk Del Sample`) | [Chapter 5 — Utilities](05-mixer-and-system-utilities.md) |
| `OM-21` | Ch.3 (`3-91`..`3-95`, `3-103`) System Parameter, Master Clock, Digital Boost, SCSI | `SYSTEM P1/3` (`Tune`, `OutLvl`, `Preamp Gain`, `LCD Contrast`) & `P3/3` (`Master Freq`, `Digital Boost`, `Initial Drive`, `Output Focus`) | [Chapter 5 — System](05-mixer-and-system-utilities.md) |
| `OM-22` | Ch.3 (`3-96`..`3-99`, `6-6`..`6-13`) MIDI Control, Thru, CC Learn, DT1/SDS Dump | `SYSTEM P1/3` (`CC Learn`, `Control Ch`, `SysEx ID`), `P2/3` (`SYSEX DUMP`), `P3/3` (`MIDI Thru`), plus Full CC `1..109` & 2-Way `DT1`/`RQ1` Companion Sync | [Chapter 5 — MIDI CC & 2-Way SysEx](05-mixer-and-system-utilities.md) |
| `OM-23` | Ch.5 (`5-2`..`5-15`, `6-26`) Commands, List Displays, Drive Scan, Stereo/Mono, Preview | `BROWSER` (`F3` Audition), `PATCH P3/4` + `SYSTEM P3/3` (`Preview Mode: SINGLE/CHORD`), `SYSTEM P2/3` (`Init`, `Delete Last`) | [Chapter 1 — Audition](01-disk-browser-and-media.md) |
| `OM-24` | Ch.1 / Service: Mark/Jump, MIDI Panic, Service Self-Test | `SYSTEM P2/2` (`Mark`/`Jump`), `Shift + F2` (Panic), `Shift + MODE` (Diag) | [Chapter 5 — Diagnostics](05-mixer-and-system-utilities.md) |
| `OM-25` | Ch.2 (`2-2`..`2-5`) Sound Data Compatibility (S-770/750/SP-700, 32 MB RAM, Rates) | `BROWSER` (Roland S-series, Akai S1000, FAT16 WAV, 32 MB Wave RAM) | [Chapter 1 — Compatibility](01-disk-browser-and-media.md) |
| `OM-26` | Ch.4 (`4-2`..`4-10`) Output Assignments (4 Stereo Buses), Pan, Level, Pitch | `PERFORM P1/4`, `P2/4`, `P4/4` (`Out 1/2`..`7/8`, Pan, Level, Tune) | [Chapter 2 — Output Routing](02-performance-and-eq.md) |
| `OM-27` | Ch.7 (`7-2`..`7-26`) Appendices: SCSI, Troubleshooting, Errors, MIDI Chart, Specs | Section 4 below + `Shift + MODE` Service Self-Test | [Section 4 — Appendices](#4-appendices-scsi-troubleshooting-and-midi-implementation) |

---

## 3. Run the Parity and Gap-Closure Test Suites

Run the native MAME parity suites, granular UI tests, and dual Mouse/GB-6 + Rack Panel-Only gap-closure E2E tests from the repository root:

```powershell
python -m pytest tests/test_original_os_manual_ui_coverage.py tests/test_os_next_manual_ui_coverage.py tests/test_os_next_gap_closure_ui.py tests/test_e2e_os_next_gap_closure.py -v
```

This runs all 54 manual parity tests (`27` Original OS 2.24 and `27` S-760 OS Next) in live 16 MHz MAME. It also runs the granular UI suite and all 22 dual Mouse/GB-6 and Rack Panel-Only E2E tests.

---

## 4. Appendices: SCSI, Troubleshooting, and MIDI Implementation

### 4.1 SCSI Chain and Termination (Original Manual 7-2 to 7-6)

- **SCSI IDs:** Assign unique IDs `0` to `6` to external drives (`HD0`–`CD4`). The S-760 uses ID 7.
- **Termination:** Enable SCSI termination on the last device on the bus. BlueSCSI devices supply built-in termination.
- **Startup Order:** Power on external SCSI drives before you turn on the S-760 unit.

### 4.2 Troubleshooting and Error Messages (Original Manual 7-8 to 7-15)

| Symptom or Error | Cause | Corrective Action |
| :--- | :--- | :--- |
| No audio output | Part muted, level at `0`, or wrong MIDI channel | Check `MIXER` (`M`/`S` flags), `PERFORM P1/4` channel, and `SYSTEM P1/2` `OutLvl`. |
| Drive not detected | Wrong SCSI ID, missing termination, or bad cable | Verify unique SCSI IDs, check termination, and press `LEFT`/`RIGHT` in `BROWSER` to rescan. |
| `Write Protect` error | Disk write protection is `ON` | Open `SYSTEM P2/2`, highlight `4: Write Protect`, and press `F1` to set `OFF`. |
| Wave RAM full | All 16 sample slots or 32 MB RAM are full | Open `SYSTEM P2/2` and run `5: Delete Last Sample` or `2: Defrag Wave RAM`. |
| Stuck MIDI notes | Missing Note-Off from external keyboard | Press `Shift + F2` from any screen to run All-Notes-Off MIDI Panic. |
| Hardware fault suspected | RAM, SCSI, or synth anomaly | Press `Shift + MODE` to run the Service Self-Test and confirm `Service Diag: OK`. |

### 4.3 MIDI Implementation and Hardware Specifications (Original Manual 7-22 to 7-25)

| Function | Specification / MIDI Message |
| :--- | :--- |
| Polyphony and Parts | 16 active voices (`00/16` meter, 24-ch hardware DSP), 8 parts, 4-layer SMT |
| Sampling and Wave RAM | 16-bit linear PCM, 44.1/48/32/22.05/24 kHz, up to 32 MB Wave RAM |
| Displays | 320x200 16-color OP-760 CRT (RF5C16A) + 160x64 graphical LCD (SED1335) |
| Note and Velocity | Note On (`9n`), Note Off (`8n`), Velocity (`1..127`), Key Range (`0..127`) |
| Continuous Controllers | `CC 1` Mod, `CC 7` Volume, `CC 10` Pan, `CC 16`/`17` EQ Gain, `CC 64` Hold, `CC 71` Reso, `CC 74` Cutoff |
| Pitch, Aftertouch, SysEx | Pitch Bend (`En`), Channel/Poly Aftertouch, Program Change (`Cn`), Roland SysEx (`ID 17..32`) |
