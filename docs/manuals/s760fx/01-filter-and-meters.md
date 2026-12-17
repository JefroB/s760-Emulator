# Chapter 1 — TVF Filter Topologies and Live Meters

[Back to S-760FX Manual Index](README.md) | [Next: Chapter 2 — Modulation and Envelopes](02-modulation-and-envelopes.md)

---

## 1. Page 1 Overview (`1:FLT`)

Page 1 controls the hardware IC29 Time Variant Filter (TVF) and the VCA audio gate. Both the OP-760 CRT and the 160x64 graphical LCD show the filter response curve and live meters (`MOD CUT`, `MOD RES`, `OUT LVL`, and `IN PEAK`).

| CRT Display — Page 1 (`1:FLT`) | Graphical LCD — Page 1 (`1:FLT`) |
| :---: | :---: |
| ![S-760FX Page 1 CRT](../screenshots/s760fx-page1-flt-crt.png) | ![S-760FX Page 1 LCD](../screenshots/s760fx-page1-flt-lcd.png) |

---

## 2. Filter and Gate Parameters

| Parameter | Range | Function |
| :--- | :--- | :--- |
| `MODE` | `LPF`, `BPF`, `HPF`, `BYP` | Selects the IC29 filter topology or bypass. |
| `CUTOFF` | `0..127` | Sets the base filter cutoff frequency. |
| `RESO` | `0..127` | Sets the filter resonance peak. |
| `LEVEL` | `0..127` | Sets the main stereo output level. |
| `GATE` | `THRU`, `MIDI` | `THRU` passes audio continuously. `MIDI` opens the VCA on MIDI Note-On. |
| `INIT` | `0..127` | Sets the minimum VCA floor when `GATE` is set to `MIDI`. |

---

## 3. Hardware Filter Modes

- **Low-Pass Filter (`LPF`):** Attenuates frequencies above the cutoff point and adds a resonant peak.
- **Band-Pass Filter (`BPF`):** Passes a narrow frequency band around the cutoff point.
- **High-Pass Filter (`HPF`):** Attenuates frequencies below the cutoff point and adds a resonant peak.
- **Filter Bypass (`BYP`):** Disables the TVF curve for a flat response. Delay, chorus, freeze, and lo-fi remain active.

### Change the Filter Mode

1. Press `F1` to open Page 1 (`1:FLT`).
2. Press `UP` or `DOWN` to select `MODE`.
3. Press `LEFT` or `RIGHT` (or turn `VALUE`) to choose `LPF`, `BPF`, `HPF`, or `BYP`.
4. Confirm that the filter scope updates on the CRT and LCD.
