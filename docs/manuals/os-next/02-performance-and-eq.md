# Chapter 2 — Performance, MIDI Filters, and 4-Bus EQ

[Previous: Chapter 1 — Disk Browser](01-disk-browser-and-media.md) | [Index](README.md) | [Next: Chapter 3 — Patch Editing](03-patch-and-partial-editing.md)

---

## 1. Overview

The `PERFORM` screen manages 16 multi-timbral parts (`Bank 1–8`: `P1`–`P8`, `Bank 9–16`: `P9`–`P16` via the `BNK:1-8`/`BNK:9-16` bank toggle on row 3), performance parameters, MIDI filters, and 4 stereo output bus equalizers. Press `F3` (`PAGE`) to cycle through subpages `P1/4`, `P2/4`, `P3/4`, and `P4/4`.

---

## 2. Subpage P1/4 — Parts 1 to 8

Subpage `P1/4` shows all 8 parts with their live level bars, active status (`ACTV`/`MUTE`), and MIDI channel assignment. On the 160x64 graphical LCD, the right panel shows 8 vertical mini level meters with an inverted cursor under the active part.

| CRT Display — Perform P1/4 | Graphical LCD — Perform P1/4 |
| :---: | :---: |
| ![OS Next Perform P1 CRT](../screenshots/osnext-perform-crt.png) | ![OS Next Perform P1 LCD](../screenshots/osnext-perform-lcd.png) |

### Edit a Part and Assign Samples on Subpage P1/4

1. Press `UP` or `DOWN` to highlight a part (`P1` to `P8`). Each row shows the currently assigned sample name (for example `P1:PNO:A/D`).
2. **Assign a Sample:** Left-click the sample name column on a part row (or press `F1` when samples are loaded) to cycle through all samples loaded in Wave RAM and assign any sound directly to that part.
3. **Adjust Level, Mute, and MIDI Channel:** Turn the `VALUE` encoder to adjust part output level (`0..127`), or click/Right-click the level bar, `ACTV`/`MUTE` badge, or `CH01`–`CH16` column directly on CRT.

### Output Assignments, Pan, Level, and Pitch

- **IC30 Hardware Stereo Output Buses:** Route each part on `P2/4` (or `MIXER` `BUS` row) to `Out 1/2` (`B1`), `Out 3/4` (`B2`), `Out 5/6` (`B3`), or `Out 7/8` (`B4`). OS Next dynamically rewrites the voice's IC30 (`TC24SC220AF-007`) Program RAM routing words and stereo pan Coefficient RAM gains in real time, and each stereo pair feeds its own hardware `P4/4` shelving EQ bus.
- **Pan and Level:** Set per-part pan (`-64` Left to `+63` Right) on `P2/4` and level (`0..127`) on `P1/4`. Master Output Level is set on `SYSTEM P1/2`.
- **Pitch Hierarchy:** Combine Master Tune (`SYSTEM P1/2`), Part Transpose (`PERFORM P3/4`), and Patch Coarse Tune (`PATCH P2/3`).

---

## 3. Subpage P2/4 — Part Setup, Part Delete, and Setlists

Subpage `P2/4` edits MIDI channel (`1..16`), Pan (`-64..+63`), Output Bus (`1/2`..`7/8`), and Solo (`ON`/`OFF`). It also runs Init Performance, Delete Part, Save Setlist Slot 1, and Recall Setlist Slot 1. The 160x64 LCD keeps the 8-channel level meters visible across all four `PERFORM` subpages.

![OS Next Perform P2 CRT](../screenshots/osnext-perform-p2-crt.png)

### Edit Part Setup or Save/Recall a Setlist

1. Press `F3` until the top-right badge shows `P2/4`.
2. Press `UP` or `DOWN` to highlight `MIDI Ch`, `Pan`, `Out Bus`, `Solo`, `Init Perf`, `Delete Part`, `Save Setlist`, or `Recall Setlist`.
3. Turn `VALUE` or press `F1` to change the parameter or run the focused command.

---

## 4. Subpage P3/4 — MIDI Filters, Transpose, and Velocity Curve

Subpage `P3/4` toggles incoming MIDI message filters for the selected part: Program Change, Pitch Bend, Modulation, Aftertouch, Hold Pedal, and Volume (`CC 7`). It also sets Part Transpose (`-24..+24` semitones) and Velocity Curve (`Linear`, `Soft`, `Hard`).

![OS Next Perform P3 CRT](../screenshots/osnext-perform-p3-crt.png)

1. Press `F3` until the badge shows `P3/4`.
2. Highlight a MIDI filter flag (`Program`, `Bend`, `Mod`, `Aftertouch`, `Hold`, `Volume`), `Transpose`, or `Vel Curve`.
3. Press `F1` to toggle a filter flag (`ON`/`OFF`), or turn `VALUE` to adjust `Transpose` and `Vel Curve`.

---

## 5. Subpage P4/4 — 4-Bus Semi-Parametric EQ

Subpage `P4/4` configures a real-time **IC30 (`TC24SC220AF-007`) hardware 2-band shelving EQ** for each stereo output bus (`Out 1/2`, `Out 3/4`, `Out 5/6`, `Out 7/8`). Adjusting Low Gain, High Gain, or EQ Bypass commits all 12 IC30 Coefficient RAM filter words (Left + Right High/Low shelves) live to hardware silicon.

![OS Next Perform P4 CRT](../screenshots/osnext-perform-p4-crt.png)

### EQ Parameters and Live MIDI Modulation

| Parameter | Range | Live MIDI Control |
| :--- | :--- | :--- |
| Low Frequency | `50 Hz` to `800 Hz` | Front panel / VALUE |
| Low Gain | `-12 dB` to `+12 dB` | `CC 16` on Control Channel |
| High Frequency | `1,000 Hz` to `12,000 Hz` | Front panel / VALUE |
| High Gain | `-12 dB` to `+12 dB` | `CC 17` on Control Channel |
| Q-Factor | `1` to `16` | Front panel / VALUE |
| EQ Bypass | `ON` / `OFF` | Press `F1` on Bypass row |
