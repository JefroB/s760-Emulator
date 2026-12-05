# Chapter 2 — LFO and ADSR Modulation

[Previous: Chapter 1 — Filter and Meters](01-filter-and-meters.md) | [Index](README.md) | [Next: Chapter 3 — Time FX and Lo-Fi](03-time-fx-freeze-and-lofi.md)

---

## 1. Page 2 Overview (`2:MOD`)

Page 2 configures the tempo-sync LFO and dual TVF/TVA ADSR envelopes. Both the OP-760 CRT and the 160x64 graphical LCD show the live ADSR envelope curve and a moving LFO phase needle.

| CRT Display — Page 2 MOD | Graphical LCD — Page 2 MOD |
| :---: | :---: |
| ![S-760FX Page 2 MOD CRT](../screenshots/s760fx-page2-mod-crt.png) | ![S-760FX Page 2 MOD LCD](../screenshots/s760fx-page2-mod-lcd.png) |

---

## 2. LFO and Envelope Parameters

| Parameter | Range / Values | Function |
| :--- | :--- | :--- |
| `WAVE` | `TRI`, `SAW+`, `SAW-`, `SQR`, `RND` | Selects LFO modulation waveform. |
| `RATE` | `0..127` | Sets free-running LFO speed. |
| `SYNC` | `FREE`, `1/1`, `1/2`, `1/4`, `1/8`, `1/16` | Locks LFO speed to incoming MIDI Clock (`0xF8`). |
| `LFO->CUT` | `-63..+63` | Routes LFO output to TVF cutoff. |
| `LFO->RES` | `-63..+63` | Routes LFO output to TVF resonance. |
| `LFO->LVL` | `-63..+63` | Routes LFO output to VCA output level (tremolo). |
| `ATK` / `DEC` / `SUS` / `REL` | `0..127` | Sets ADSR envelope timing and sustain level. |
| `ENV->CUT` / `ENV->RES` | `-63..+63` | Routes envelope output to cutoff and resonance. |

---

## 3. Manual Envelope Trigger (`F5:TRG`)

You can audition envelope sweeps without a MIDI keyboard by pressing `F5` (`TRG`).

| CRT Display — Sawtooth LFO + Triggered Envelope | Graphical LCD — Triggered State |
| :---: | :---: |
| ![S-760FX Page 2 Trigger CRT](../screenshots/s760fx-page2-mod-trg-crt.png) | ![S-760FX Page 2 Trigger LCD](../screenshots/s760fx-page2-mod-trg-lcd.png) |

1. Press `F2` to open Page 2 (`2:MOD`).
2. Select `WAVE` and press `RIGHT` to choose `SAW+`, `SAW-`, `SQR`, or `RND`.
3. Adjust `ATK`, `DEC`, `SUS`, and `REL` to shape the ADSR graph.
4. Press `F5` (`TRG`) to fire the envelope and hear the live filter sweep.
