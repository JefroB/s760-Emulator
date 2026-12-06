# Chapter 3 — Patch, TVF, TVA/LFO, and SMT Editing

[Previous: Chapter 2 — Performance and EQ](02-performance-and-eq.md) | [Index](README.md) | [Next: Chapter 4 — Sample Recording and DSP](04-sample-recording-and-dsp.md)

---

## 1. Overview

The `PATCH` screen edits the sound-shaping engine for the active part. It has three subpages (`P1/3` TVF/TVA, `P2/3` Key/Velocity Splits and Patch Control, and `P3/3` SMT, LFO, and 88-Key Audition). Every subpage renders matching live graphs on both the OP-760 CRT and the 160x64 graphical LCD.

---

## 2. Subpage P1/3 — Time Variant Filter (TVF)

Subpage `P1/3` shows the live TVF frequency response curve and TVA envelope summary. On the graphical LCD, the right 70x41 pixel box draws the live resonant filter curve.

| CRT Display — Patch P1/3 (TVF) | Graphical LCD — Patch P1/3 (TVF) |
| :---: | :---: |
| ![OS Next Patch P1 CRT](../screenshots/osnext-patch-crt.png) | ![OS Next Patch P1 LCD](../screenshots/osnext-patch-lcd.png) |

### Select Active Part, Assigned Sample, TVF Parameters, and Factory Templates

1. **Row 3 Part & Sample Selector:** Row 3 shows the active Part (`P1`–`P8`) and its currently assigned sample name (for example `P1` `PNO:A/D A2`). Click `P1` to step to the next/previous Part without leaving `PATCH`, or click the sample pill to cycle through all samples loaded in Wave RAM.
2. **Exact 1-Step TVF/TVA Editing:** Focus `MODE`, `CUT`, `RES`, `ENV`, `ATK`, or `REL` with `UP`/`DOWN` (or click a parameter box). Turn `VALUE` — or use classic Roland pointer editing: **Left-click = `-1`**, **Right-click = `+1`**, **Left-drag = continuous sweep** — across the full `0..127` range. The live TVF frequency curve and TVA ADSR envelope redraw cleanly as you finish sweeping.
3. **Factory Patch Templates (`TMPL:A-J`):** Click `TMPL:A-J` on row 20 (or press `DOWN` to focus `TMPL` and turn `VALUE`) to apply the 10 Roland Factory Patch Templates (`A: Piano`, `B: Brass`, `C: Strings`, `D: Bass`, `E: Lead`, `F: Pad`, `G: Pluck`, `H: Drums`, `I: Synth`, `J: FX` — matching Original Owner's Manual `7-21`).
4. **Live Hardware DSP Playback & MIDI CC:** Every voice triggered on `PATCH` drives the real IC18/IC19 S-760 hardware DSP (including Akai `PRG` key-zone lookup). Send MIDI `CC 74` for live Cutoff sweeps and `CC 71` for live Resonance control.

### Band-Pass (`BPF`) and High-Pass (`HPF`) Filter Views

| CRT — TVF BPF Mode | Graphical LCD — TVF BPF Curve |
| :---: | :---: |
| ![OS Next Patch BPF CRT](../screenshots/osnext-patch-bpf-crt.png) | ![OS Next Patch BPF LCD](../screenshots/osnext-patch-bpf-lcd.png) |

| CRT — TVF HPF Mode | Graphical LCD — TVF HPF Curve |
| :---: | :---: |
| ![OS Next Patch HPF CRT](../screenshots/osnext-patch-hpf-crt.png) | ![OS Next Patch HPF LCD](../screenshots/osnext-patch-hpf-lcd.png) |

---

## 3. Subpage P2/3 — Key/Velocity Splits and Patch Control

Subpage `P2/3` edits Key Split (`0..127`), Velocity Split (`1..127`), Key Assign (`POLY`/`MONO`/`LEGATO`), Coarse Tune (`-24..+24`), and Bend Range (`0..12`). On the graphical LCD, the right box draws the live ADSR envelope polyline.

| CRT Display — Patch P2/3 (Splits / Control) | Graphical LCD — Patch P2/3 (ADSR Curve) |
| :---: | :---: |
| ![OS Next Patch P2 CRT](../screenshots/osnext-patch-p2-crt.png) | ![OS Next Patch P2 LCD](../screenshots/osnext-patch-p2-lcd.png) |

### Configure Key Splits, Velocity Splits, and Patch Control

1. Press `F3` until the badge shows `P2/3`.
2. Select `Key Low` or `Key High` and turn `VALUE` to set the active MIDI note range (`0..127`) for keyboard splits.
3. Select `Vel Low` or `Vel High` to configure velocity switching and positional crossfade between adjacent parts.
4. Set `Key Assign` (`POLY`, `MONO`, `LEGATO`), `Coarse Tune` (`-24..+24`), and `Bend Range` (`0..12`).

---

## 4. Subpage P3/3 — 4-Layer SMT, LFO, Aftertouch, and 88-Key Audition

Subpage `P3/3` assigns SMT velocity layers, LFO Waveform (`5` shapes), LFO Rate (`1..127`), LFO TVF Depth (`-63..+63`), Aftertouch Target, and 88-Key Audition (`21..108`). On the graphical LCD, two full-width bars draw the active key range and velocity window.

| CRT Display — Patch P3/3 (SMT / LFO) | Graphical LCD — Patch P3/3 (Split Bars) |
| :---: | :---: |
| ![OS Next Patch P3 CRT](../screenshots/osnext-patch-p3-crt.png) | ![OS Next Patch P3 LCD](../screenshots/osnext-patch-p3-lcd.png) |

### Configure SMT Layers, LFO, and Quick Sampling

1. Press `F3` until the badge shows `P3/3`.
2. Assign loaded sample slots (`0..15`) to SMT velocity layers.
3. Highlight `LFO Wave`, `LFO Rate`, `LFO TVF Depth`, or `Aftertouch Target` and turn `VALUE` to shape modulation.
4. Highlight `Audition Note` (`21..108`), turn `VALUE` to pick a key, and press `F1` to trigger an audition note.
5. Press `Shift + F1` from `PERFORM` or `PATCH` to run **Quick Sampling**. OS Next records `QSAMP` into Wave RAM, assigns it to the active part, and builds slices.
