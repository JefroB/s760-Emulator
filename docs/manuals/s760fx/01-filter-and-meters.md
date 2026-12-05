# Chapter 1 — TVF Filter Topologies and Live Meters

[Back to S-760FX Manual Index](README.md) | [Next: Chapter 2 — Modulation and Envelopes](02-modulation-and-envelopes.md)

---

## 1. Page 1 Overview (`1:FLT`)

Page 1 controls the hardware IC29 Time Variant Filter (TVF), VCA audio gate, and Auto-Wah envelope follower. Both the OP-760 CRT and the 160x64 graphical LCD show a live resonant filter response curve and realtime meters (`MOD CUT`, `MOD RES`, `OUT LVL`, `IN PEAK`).

| Parameter | Range | Function |
| :--- | :--- | :--- |
| `MODE` | `LPF`, `BPF`, `HPF`, `BYP` | Selects hardware IC29 filter topology or bypass. |
| `CUTOFF` | `0..127` | Sets base filter cutoff frequency. |
| `RESO` | `0..127` | Sets filter resonance peak height. |
| `LEVEL` | `0..127` | Sets main stereo output level. |
| `GATE` | `THRU`, `MIDI` | `THRU` passes continuous audio; `MIDI` opens VCA on MIDI Note-On. |
| `A-WAH` | `-63..+63` | Routes audio input peak level to filter cutoff. |

---

## 2. All Four Hardware Filter Modes (CRT and Graphical LCD)

### Low-Pass Filter (`LPF`)

Removes high frequencies above the cutoff point with a resonant peak.

| CRT Display — LPF Mode | Graphical LCD — LPF Mode |
| :---: | :---: |
| ![S-760FX LPF CRT](../screenshots/s760fx-page1-flt-crt.png) | ![S-760FX LPF LCD](../screenshots/s760fx-page1-flt-lcd.png) |

### Band-Pass Filter (`BPF`)

Passes a narrow resonant frequency band around the cutoff point.

| CRT Display — BPF Mode | Graphical LCD — BPF Mode |
| :---: | :---: |
| ![S-760FX BPF CRT](../screenshots/s760fx-page1-bpf-crt.png) | ![S-760FX BPF LCD](../screenshots/s760fx-page1-bpf-lcd.png) |

### High-Pass Filter (`HPF`)

Removes low frequencies below the cutoff point with a resonant peak.

| CRT Display — HPF Mode | Graphical LCD — HPF Mode |
| :---: | :---: |
| ![S-760FX HPF CRT](../screenshots/s760fx-page1-hpf-crt.png) | ![S-760FX HPF LCD](../screenshots/s760fx-page1-hpf-lcd.png) |

### Filter Bypass (`BYP`)

Bypasses the TVF curve for flat frequency response while keeping delay, chorus, and lo-fi active.

| CRT Display — BYP Mode | Graphical LCD — BYP Mode |
| :---: | :---: |
| ![S-760FX BYP CRT](../screenshots/s760fx-page1-byp-crt.png) | ![S-760FX BYP LCD](../screenshots/s760fx-page1-byp-lcd.png) |

### Change the Filter Mode

1. Press `F1` to open Page 1 (`1:FLT`).
2. Press `UP` or `DOWN` to highlight `MODE`.
3. Press `LEFT` or `RIGHT` (or turn `VALUE`) to step through `LPF`, `BPF`, `HPF`, and `BYP`.
4. Watch the frequency response curve update on both CRT and LCD.
