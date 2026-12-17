# Chapter 2 — LFO and ADSR Modulation

[Previous: Chapter 1 — Filter and Meters](01-filter-and-meters.md) | [Index](README.md) | [Next: Chapter 3 — Time FX and Lo-Fi](03-time-fx-freeze-and-lofi.md)

---

## 1. Page 2 Overview (`2:MOD`)

Page 2 controls the tempo-sync LFO and the dual TVF/TVA ADSR envelopes. The modulation engine updates at 250 Hz for smooth filter and level sweeps. Both the OP-760 CRT and the 160x64 graphical LCD show the ADSR curve and the LFO phase indicator.

| CRT Display — Page 2 (`2:MOD`) | Graphical LCD — Page 2 (`2:MOD`) |
| :---: | :---: |
| ![S-760FX Page 2 MOD CRT](../screenshots/s760fx-page2-mod-crt.png) | ![S-760FX Page 2 MOD LCD](../screenshots/s760fx-page2-mod-lcd.png) |

---

## 2. LFO and Envelope Parameters

| Parameter | Range / Values | Function |
| :--- | :--- | :--- |
| `WAVE` | `TRI`, `SAW+`, `SAW-`, `SQR`, `RND` | Selects the LFO waveform. |
| `RATE` | `0..127` | Sets the free-running LFO speed. |
| `SYNC` | `FREE`, `1/1`, `1/2`, `1/4`, `1/8`, `1/16` | Locks LFO speed to incoming MIDI Clock (`0xF8`). |
| `->CUT` (LFO) | `-63..+63` | Routes LFO output to TVF cutoff. |
| `->RES` (LFO) | `-63..+63` | Routes LFO output to TVF resonance. |
| `->LVL` (LFO) | `-63..+63` | Routes LFO output to VCA output level (tremolo). |
| `ATK` / `DEC` / `SUS` / `REL` | `0..127` | Sets ADSR attack, decay, sustain, and release values. |
| `->CUT` / `->RES` (ENV) | `-63..+63` | Routes ADSR output to TVF cutoff and resonance. |

---

## 3. Trigger the Envelope Manually (`F5:TRG`)

You can test envelope sweeps without a MIDI keyboard.

1. Press `F2` to open Page 2 (`2:MOD`).
2. Select `WAVE` and press `RIGHT` to choose an LFO waveform.
3. Adjust `ATK`, `DEC`, `SUS`, and `REL` to shape the ADSR curve.
4. Press `F5` (`TRG`) or right-click to trigger the envelope.
