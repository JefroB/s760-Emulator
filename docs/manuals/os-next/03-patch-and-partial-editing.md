# Chapter 3 — Patch, TVF, TVA/LFO, and SMT Editing

[Previous: Chapter 2 — Performance and EQ](02-performance-and-eq.md) | [Index](README.md) | [Next: Chapter 4 — Sample Recording and DSP](04-sample-recording-and-dsp.md)

---

## 1. Overview

The `PATCH` screen edits the sound-shaping engine for the active part. It has five subpages: `P1/5` TVF/TVA, `P2/5` Splits/Tune, `P3/5` SMT/LFO, `P4/5` Env/Mod, and `P5/5` SMT Velocity Layers. Every subpage renders matching live graphs on both the OP-760 CRT and the 160x64 graphical LCD.

---

## 2. Subpage P1/4 — Time Variant Filter (TVF)

Subpage `P1/4` shows the live TVF frequency response curve and TVA envelope summary. On the graphical LCD, the right 70x41 pixel box draws the live resonant filter curve.

| CRT Display — Patch P1/4 (TVF) | Graphical LCD — Patch P1/4 (TVF) |
| :---: | :---: |
| ![OS Next Patch P1 CRT](../screenshots/osnext-patch-crt.png) | ![OS Next Patch P1 LCD](../screenshots/osnext-patch-lcd.png) |

### Select Active Part, Assigned Sample, TVF Parameters, and Factory Templates

1. **Row 3 Part & Sample Selector:** Row 3 shows the active Part (`P1`–`P16`) and its assigned sample name. Click `P1` to step Parts, or click the sample pill to cycle loaded Wave RAM samples.
2. **Exact 1-Step TVF/TVA Editing:** Focus `MODE`, `CUT`, `RES`, `ENV`, `ATK`, or `REL` with `UP`/`DOWN` or a click. Turn `VALUE` or use Left-click (`-1`), Right-click (`+1`), and Left-drag across `0..127`. The live TVF curve and TVA envelope redraw cleanly.
3. **Factory Patch Templates (`TMPL:A-J`):** Click `TMPL:A-J` on row 20 (or focus `TMPL` and turn `VALUE`). Apply the 10 Roland templates (`A` Piano through `J` FX, Original Manual `7-21`).
4. **Live Hardware DSP & MIDI CC:** Every voice drives IC18/IC19 hardware DSP and Akai `PRG` key-zones. Send MIDI `CC 74` for Cutoff and `CC 71` for Resonance.

### Band-Pass (`BPF`) and High-Pass (`HPF`) Filter Views

| CRT — TVF BPF Mode | Graphical LCD — TVF BPF Curve |
| :---: | :---: |
| ![OS Next Patch BPF CRT](../screenshots/osnext-patch-bpf-crt.png) | ![OS Next Patch BPF LCD](../screenshots/osnext-patch-bpf-lcd.png) |

| CRT — TVF HPF Mode | Graphical LCD — TVF HPF Curve |
| :---: | :---: |
| ![OS Next Patch HPF CRT](../screenshots/osnext-patch-hpf-crt.png) | ![OS Next Patch HPF LCD](../screenshots/osnext-patch-hpf-lcd.png) |

---

## 3. Subpage P2/4 — Key Splits, Tune, TVA Decay, and Choke Groups

Subpage `P2/4` edits `Key Split Low`/`High` (`0..127`), `Key Assign` (`POLY`/`MONO`/`LEGATO`), `Coarse Tune`, and `Fine Tune` (`-50..+50` ct). It also edits `Octave Shift` (`-2..+2`), `TVA Decay` (`0..127`), and `Choke Group` (`OFF` / `EX01`..`EX16`). On the graphical LCD, the right box draws the live ADSR envelope polyline.

| CRT Display — Patch P2/4 (Splits / Tune / Choke) | Graphical LCD — Patch P2/4 (ADSR Curve) |
| :---: | :---: |
| ![OS Next Patch P2 CRT](../screenshots/osnext-patch-p2-crt.png) | ![OS Next Patch P2 LCD](../screenshots/osnext-patch-p2-lcd.png) |

### Configure Key Splits, Tuning, and Exclusive Choke Groups

1. Press `F3` until the badge shows `P2/4`.
2. Select `Key Split Low` or `Key Split High` and turn `VALUE` (or click) to set the active MIDI note range (`0..127`).
3. Set `Key Assign`, `Coarse Tune`, `Fine Tune (ct)`, `Octave Shift`, `TVA Decay`, and `Choke Group` (`EX01`–`EX16`). Parts that share a Choke Group silence each other on Note-On.

---

## 4. Subpage P3/4 — 4-Layer SMT, 8-Shape LFO, and 88-Key Audition

Subpage `P3/4` assigns all **4 SMT velocity layers** (`SMT Layer 1`–`4`, slots `0..15`) and **8 Roland LFO Waveforms** (`SIN`..`BDW`). It also sets `LFO Rate` (`1..127`), `LFO TVF Depth` (`-63..+63`), and `Audition Key` (`21..108`). On the graphical LCD, two full-width bars draw the active key range and velocity window.

| CRT Display — Patch P3/4 (SMT / LFO) | Graphical LCD — Patch P3/4 (Split Bars) |
| :---: | :---: |
| ![OS Next Patch P3 CRT](../screenshots/osnext-patch-p3-crt.png) | ![OS Next Patch P3 LCD](../screenshots/osnext-patch-p3-lcd.png) |

### Configure SMT Layers, LFO, Single/Chord Preview, and Quick Sampling

1. Press `F3` until the badge shows `P3/4`.
2. Assign loaded sample slots (`0..15`) to SMT velocity layers.
3. Highlight `LFO Wave`, `LFO Rate`, or `LFO TVF Depth` and turn `VALUE` to shape modulation.
4. Highlight `Audition Note` (`21..108`), turn `VALUE` to pick a key, and press `F1`. `Preview Mode` on `SYSTEM P3/3` selects a single note or a 3-note chord.
5. Press `Shift + F1` from `PERFORM` or `PATCH` to run **Quick Sampling**. OS Next records `QSAMP` into Wave RAM, assigns it to the active part, and builds slices.

---

## 5. Subpage P4/4 — Deep Envelope, Analog Feel, Bend, Aftertouch, and Crossfade

Subpage `P4/4` edits `TVA Sustain` (`0..127`), `TVF KeyFollow` (`-100..+100`), `TVF Attack` (`0..127`), and `Analog Feel` (`0..127`). It also edits `Bend Range` (`0..24`), `Aftertouch Tgt` (`OFF`/`CUT`/`VOL`/`LFO`), `LFO Pitch Dep` (`-63..+63`), and `Vel Crossfade` (`0..127`).

| CRT Display — Patch P4/4 (Env / Mod) | Graphical LCD — Patch P4/4 |
| :---: | :---: |
| ![OS Next Patch P4 CRT](../screenshots/osnext-patch-p4-crt.png) | ![OS Next Patch P4 LCD](../screenshots/osnext-patch-p4-lcd.png) |

### Shape Deep Modulation and Analog Feel

1. Press `F3` until the badge shows `P4/5`.
2. Use `UP`/`DOWN` and `VALUE` (or Left/Right mouse clicks) to adjust `TVA Sustain`, `TVF KeyFollow`, `TVF Attack`, and `Analog Feel`.
3. Set `Bend Range`, `Aftertouch Tgt`, `LFO Pitch Dep`, and `Vel Crossfade` for expressive MIDI performance.

---

## 6. Subpage P5/5 — 4-Layer SMT Velocity Splits and Sample Sets

Subpage `P5/5` (`SMT VEL`) assigns either individual loaded samples (`S01`–`S16`) or entire multi-sample **Sample Sets** (`G01(S01)`–`G16`) to all four SMT velocity layers (`SMT L1 Src`–`SMT L4 Src`) with editable upper velocity boundaries (`SMT L1 VelHi`–`SMT L4 VelHi`, `OFF` or `1..127`). Lower velocity bounds auto-chain cleanly from the previous active layer so velocity windows never overlap or leave dead gaps. On the 160x64 graphical LCD, four stacked horizontal bars (`L1`–`L4`) visualize each active velocity window across `1..127`.

| CRT Display — Patch P5/5 (SMT Velocity Layers) | Graphical LCD — Patch P5/5 (4-Layer Velocity Bars) |
| :---: | :---: |
| ![OS Next Patch P5 CRT](../screenshots/osnext-patch-p5-crt.png) | ![OS Next Patch P5 LCD](../screenshots/osnext-patch-p5-lcd.png) |

### Assign Samples or Multi-Sample Sets to Custom Velocity Layers

1. Press `F3` until the badge shows `P5/5 SMT VEL`.
2. Highlight `SMT L1 Src`–`SMT L4 Src` and turn `VALUE` (or click) to choose a single sample (`S01`–`S16`) or any sample belonging to a multi-sample group (`G01(S01)`). When a layer points to a `Gxx` Sample Set, incoming MIDI notes resolve **both** the velocity layer and the set's per-key zones (`low_key`..`high_key`).
3. Highlight `SMT L1 VelHi`–`SMT L4 VelHi` and turn `VALUE` to set each layer's upper velocity threshold (`1..127`), or dial down to `0` (`OFF`) to disable unused layers.
4. For example, assign Soft Piano set `G01` to `L1` (`1-60`), Hard Piano set `G02` to `L2` (`61-127`), and leave `L3`/`L4` set to `OFF`.
