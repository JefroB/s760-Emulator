# Chapter 3 — Patch, TVF, TVA/LFO, and SMT Editing

[Previous: Chapter 2 — Performance and EQ](02-performance-and-eq.md) | [Index](README.md) | [Next: Chapter 4 — Sample Recording and DSP](04-sample-recording-and-dsp.md)

---

## 1. Overview

The `PATCH` screen edits the sound-shaping engine for the active part. It has four subpages (`P1/4` TVF/TVA, `P2/4` Key/Velocity Splits and Patch Control, `P3/4` SMT, LFO, and 88-Key Audition, and `P4/4` Deep Envelope, Analog Feel, Bend, Aftertouch, and Velocity Crossfade). Every subpage renders matching live graphs on both the OP-760 CRT and the 160x64 graphical LCD.

---

## 2. Subpage P1/4 — Time Variant Filter (TVF)

Subpage `P1/4` shows the live TVF frequency response curve and TVA envelope summary. On the graphical LCD, the right 70x41 pixel box draws the live resonant filter curve.

| CRT Display — Patch P1/4 (TVF) | Graphical LCD — Patch P1/4 (TVF) |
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

## 3. Subpage P2/4 — Key Splits, Tune, TVA Decay, and Choke Groups

Subpage `P2/4` edits `Key Split Low`/`High` (`0..127`), `Key Assign` (`POLY`/`MONO`/`LEGATO`), `Coarse Tune` (`-24..+24`), `Fine Tune` (`-50..+50` cents, wired directly to IC18 pitch), `Octave Shift` (`-2..+2`), `TVA Decay` (`0..127`), and `Choke Group` (`OFF` / `EX01`..`EX16` exclusive hi-hat/drum choke groups). On the graphical LCD, the right box draws the live ADSR envelope polyline.

| CRT Display — Patch P2/4 (Splits / Tune / Choke) | Graphical LCD — Patch P2/4 (ADSR Curve) |
| :---: | :---: |
| ![OS Next Patch P2 CRT](../screenshots/osnext-patch-p2-crt.png) | ![OS Next Patch P2 LCD](../screenshots/osnext-patch-p2-lcd.png) |

### Configure Key Splits, Tuning, and Exclusive Choke Groups

1. Press `F3` until the badge shows `P2/4`.
2. Select `Key Split Low` or `Key Split High` and turn `VALUE` (or click) to set the active MIDI note range (`0..127`).
3. Set `Key Assign`, `Coarse Tune`, `Fine Tune (ct)`, `Octave Shift`, `TVA Decay`, and `Choke Group` (`EX01`–`EX16`). Any two parts sharing a Choke Group automatically silence each other on Note-On.

---

## 4. Subpage P3/4 — 4-Layer SMT, 8-Shape LFO, and 88-Key Audition

Subpage `P3/4` assigns all **4 SMT velocity layers** (`SMT Layer 1`–`4`, slots `0..15`), **8 Roland LFO Waveforms** (`SIN`, `TRI`, `SUP`, `SDW`, `SQU`, `RND`, `BUP`, `BDW`), `LFO Rate` (`1..127`), `LFO TVF Depth` (`-63..+63`), and `Audition Key` (`21..108`). On the graphical LCD, two full-width bars draw the active key range and velocity window.

| CRT Display — Patch P3/4 (SMT / LFO) | Graphical LCD — Patch P3/4 (Split Bars) |
| :---: | :---: |
| ![OS Next Patch P3 CRT](../screenshots/osnext-patch-p3-crt.png) | ![OS Next Patch P3 LCD](../screenshots/osnext-patch-p3-lcd.png) |

### Configure SMT Layers, LFO, Single/Chord Preview, and Quick Sampling

1. Press `F3` until the badge shows `P3/4`.
2. Assign loaded sample slots (`0..15`) to SMT velocity layers.
3. Highlight `LFO Wave`, `LFO Rate`, or `LFO TVF Depth` and turn `VALUE` to shape modulation.
4. Highlight `Audition Note` (`21..108`), turn `VALUE` to pick a key, and press `F1` to trigger either a single note or a 3-note major triad chord (controlled by `Preview Mode` on `SYSTEM P3/3`).
5. Press `Shift + F1` from `PERFORM` or `PATCH` to run **Quick Sampling**. OS Next records `QSAMP` into Wave RAM, assigns it to the active part, and builds slices.

---

## 5. Subpage P4/4 — Deep Envelope, Analog Feel, Bend, Aftertouch, and Crossfade

Subpage `P4/4` exposes the deep Roland Partial/Patch synthesis parameters: `TVA Sustain` (`0..127`), `TVF KeyFollow` (`-100..+100`), `TVF Attack` (`0..127`), `Analog Feel` (`0..127` organic per-voice pitch drift), `Bend Range` (`0..24` semitones), `Aftertouch Tgt` (`OFF`/`CUT`/`VOL`/`LFO`), `LFO Pitch Dep` (`-63..+63`), and `Vel Crossfade` (`0..127`).

| CRT Display — Patch P4/4 (Env / Mod) | Graphical LCD — Patch P4/4 |
| :---: | :---: |
| ![OS Next Patch P4 CRT](../screenshots/osnext-patch-p4-crt.png) | ![OS Next Patch P4 LCD](../screenshots/osnext-patch-p4-lcd.png) |

### Shape Deep Modulation and Analog Feel

1. Press `F3` until the badge shows `P4/4`.
2. Use `UP`/`DOWN` and `VALUE` (or Left/Right mouse clicks) to adjust `TVA Sustain`, `TVF KeyFollow`, `TVF Attack`, and `Analog Feel`.
3. Set `Bend Range`, `Aftertouch Tgt`, `LFO Pitch Dep`, and `Vel Crossfade` for expressive MIDI performance.
