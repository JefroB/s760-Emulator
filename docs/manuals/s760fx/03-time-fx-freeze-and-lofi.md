# Chapter 3 — Stereo Delay, Chorus, Granular Freeze, and Lo-Fi Crusher

[Previous: Chapter 2 — Modulation and Envelopes](02-modulation-and-envelopes.md) | [Index](README.md) | [Next: Chapter 4 — Presets and MIDI](04-presets-user-bank-and-midi.md)

---

## 1. Page 3 Overview (`3:FX`)

Page 3 controls stereo ring-buffer delay, hardware stereo chorus/flanger, granular micro-loop freeze, physical converter clock switching, IC20 rate decimation, and Wave-RAM bit/drive crushing. Both CRT and graphical LCD show the live Lo-Fi transfer curve.

| CRT Display — Page 3 FX (44.1 kHz / 16-Bit) | Graphical LCD — Page 3 FX |
| :---: | :---: |
| ![S-760FX Page 3 FX CRT](../screenshots/s760fx-page3-fx-crt.png) | ![S-760FX Page 3 FX LCD](../screenshots/s760fx-page3-fx-lcd.png) |

---

## 2. FX and Lo-Fi Parameter Reference

| Parameter | Range / Values | Function |
| :--- | :--- | :--- |
| `DLY MS` | `1..44 ms` | Sets hardware Wave-RAM ring lag. |
| `DLYMX` | `0..127` | Sets wet delay output mix level. |
| `CHORUS` / `CHR RT` | `0..127` | Sets stereo chorus/flanger pitch depth and modulation speed. |
| `FREEZE` | `OFF`, `16F`, `32F`, `64F`, `128F`, `256F`, `512F` | Locks playback into a granular micro-loop of 16 to 512 frames. |
| `HW CLK` | `44.1K`, `48.0K`, `32.0K` | Switches the physical S-760 converter clock. |
| `IC20` | `1X..16X` | Sets hardware IC20 sample-rate decimation divisor. |
| `BITS` | `2B..16B` | Quantizes Wave-RAM audio down to 2-bit resolution. |
| `DRIVE` | `0..127` | Adds pre-quantization saturation and soft clipping. |

---

## 3. Converter Clock Switching and Lo-Fi Crushing

Switching `HW CLK` to `32.0K`, increasing `IC20` decimation, or lowering `BITS` gives authentic vintage aliasing and staircase quantization.

| CRT Display — 32.0 kHz Clock + Lo-Fi Scope | Graphical LCD — Lo-Fi Curve |
| :---: | :---: |
| ![S-760FX Page 3 Lo-Fi CRT](../screenshots/s760fx-page3-fx-lofi-crt.png) | ![S-760FX Page 3 Lo-Fi LCD](../screenshots/s760fx-page3-fx-lofi-lcd.png) |

### Dial In a Lo-Fi Texture

1. Press `F3` to open Page 3 (`3:FX`).
2. Highlight `HW CLK` and press `RIGHT` to switch from `44.1K` to `32.0K`.
3. Highlight `IC20` and increase the divisor to hear hardware sample-rate decimation.
4. Highlight `BITS` and press `LEFT` to crush bit depth toward `8B` or `4B`.
5. Highlight `DRIVE` and increase saturation while watching the Lo-Fi scope update.
6. Highlight `FREEZE` and choose `64F` or `128F` to freeze the incoming audio buffer.
