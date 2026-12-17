# Chapter 3 — Stereo Delay, Chorus, Granular Freeze, and Lo-Fi

[Previous: Chapter 2 — Modulation and Envelopes](02-modulation-and-envelopes.md) | [Index](README.md) | [Next: Chapter 4 — Presets and MIDI](04-presets-user-bank-and-midi.md)

---

## 1. Page 3 Overview (`3:FX`)

Page 3 controls stereo ring-buffer delay, stereo chorus, granular micro-loop freeze, and physical converter clock switching (`IC51`). Both the OP-760 CRT and the 160x64 graphical LCD show the live **Chorus Phase** scope (dry reference wave overlaid with the pitch-modulated chorus wave) and effective sample rate (`EFF SR`).

| CRT Display — Page 3 (`3:FX`) | Graphical LCD — Page 3 (`3:FX`) |
| :---: | :---: |
| ![S-760FX Page 3 FX CRT](../screenshots/s760fx-page3-fx-crt.png) | ![S-760FX Page 3 FX LCD](../screenshots/s760fx-page3-fx-lcd.png) |

---

## 2. FX and Lo-Fi Parameters

| Parameter | Range / Values | Function |
| :--- | :--- | :--- |
| `DLY MS` | `0..127` (`4 ms` steps) | Sets the hardware Wave-RAM delay time. |
| `DLYMX` | `0..127` | Sets the wet delay mix level. |
| `CHORUS` | `0..63` | Sets the stereo chorus pitch modulation depth. |
| `CHR RT` | `1..127` | Sets the stereo chorus modulation speed. |
| `FREEZE` | `OFF`, `16F`, `32F`, `64F`, `128F`, `256F`, `512F` | Locks playback into a granular micro-loop of 16 to 512 frames. |
| `HW CLK` | `44.1K`, `48.0K`, `32.0K` | Switches the physical `CS5339-K` A/D and `AK4328` D/A clock via `IC51`. |
| `IC20` | `1X..16X` | Sets the `IC20` hardware sample-rate decimation divisor. |

---

## 3. Configure Hardware Lo-Fi and Freeze

> **Note:** Sample rates below `32.0 kHz` are not supported in realtime. The S-760 `IC51` clock selector only provides three physical converter clocks (`48.0 kHz`, `44.1 kHz`, and `32.0 kHz`). In addition, the `IC20` audio chip ignores live CPU Wave-RAM writes and live playback-position updates while audio DMA is active. Lower rates in Roland OS 2.24 (`24.0`, `22.05`, and `16.0 kHz`) use offline 2:1 sample decimation after recording and cannot run in realtime pass-through mode.

1. Press `F3` to open Page 3 (`3:FX`).
2. Select `HW CLK` and press `RIGHT` to switch the physical converters from `44.1K` to `32.0K`.
3. Select `IC20` and press `RIGHT` to increase the hardware decimation divisor (`1X..16X`).
4. Confirm that `EFF SR` and the Lo-Fi scope update on the CRT and LCD.
5. Select `FREEZE` and choose `64F` or `128F` to hold the incoming audio buffer.
