# S-760FX Owner's Manual

**Bootable Disk Image:** `S760FX.IMG` (1,474,560 bytes, 1.44 MB HD Floppy / Gotek)

---

## Table of Contents

1. [Chapter 1 — TVF Filter Topologies and Live Meters](01-filter-and-meters.md)
2. [Chapter 2 — LFO and ADSR Modulation](02-modulation-and-envelopes.md)
3. [Chapter 3 — Stereo Delay, Chorus, Granular Freeze, and Lo-Fi Crusher](03-time-fx-freeze-and-lofi.md)
4. [Chapter 4 — Factory Presets, User Bank U01–U16, and MIDI Map](04-presets-user-bank-and-midi.md)

---

## 1. Overview

S-760FX turns the Roland S-760 into a standalone realtime audio processor. It boots directly from the IC15 Boot EPROM without original OS 2.24. It runs DSP modulation at 250 Hz and renders a 4-page studio UI on both the OP-760 CRT and the 160x64 graphical LCD. Units without an OP-760 display board get full graphical curves, meters, and menus on the front-panel LCD.

### Audio Signal Path

```
AUDIO IN -> [CS5339-K ADC @ 44.1/48/32 kHz] -> [IC20 Rate Decimation] -> [IC29 TVF FILTER + TVA GATE] -> [DELAY / CHORUS / FREEZE] -> [IC30 2-BAND EQ] -> [AK4328 DAC @ 44.1/48/32 kHz] -> 4-BUS OUT 1/2..7/8
```

### Hardware Architecture Highlights

- **Duplex Wave-RAM Ring:** Uses a 2,048-frame stereo ring buffer with `__s760_wave_words` assembly transfers for continuous processing.
- **IC30 2-Band EQ & 4-Bus Multi-Out:** Routes TVF and Delay/Chorus pairs to `Out 1/2`–`7/8` with `-12..+12 dB` IC30 shelving EQ.
- **93C46 EEPROM Auto-Recall:** Saves preset, MIDI channel, Output Bus, and EQ in `0x28..0x2C` alongside 16 CRC32 User Slots (`U01–U16`).
- **Physical Converter Clock:** Switches hardware clock between `44.1 kHz`, `48.0 kHz`, and `32.0 kHz` with IC20 rate decimation.
- **16 MHz Hardware Optimization:** Dirty-caches CRT meters and 8 LCD bands so idle frames do zero bus writes.

---

## 2. Boot and Control Reference

### Boot S-760FX

1. Copy `S760FX.IMG` onto a 1.44 MB floppy disk, Gotek USB drive, or MAME floppy path.
2. Connect your audio source to the S-760 stereo analog inputs and connect stereo outputs to your mixer.
3. Turn on the S-760 unit and wait for Page 1 (`1:FLT`) to appear on the CRT and LCD.
4. If floppy slot `U01` holds a valid CRC32 preset, S-760FX loads `U01` at boot.

### Front-Panel, Mouse, and GB-6 Controls

| Control | Function |
| :--- | :--- |
| `F1` | Opens Page 1 (`1:FLT` — TVF Filter and Live Meters). |
| `F2` | Opens Page 2 (`2:MOD` — LFO and ADSR Envelopes). |
| `F3` | Opens Page 3 (`3:FX` — Delay, Chorus, Freeze, and Lo-Fi). |
| `F4` | Opens Page 4 (`4:SYS` — Presets, User Bank `U01–U16`, and MIDI). |
| `F5` | Triggers the ADSR envelope (`TRG`) on Pages 1–3, or saves (`SAV`) on Page 4. |
| `UP` / `DOWN` | Moves focus to the previous or next parameter. |
| `LEFT` / `RIGHT` or `VALUE` | Decreases or increases the focused parameter value. |
| Mouse / GB-6 Pointer | Click tabs or parameters; hold Left Click and drag vertically to change values. |

---

## 3. Live Hardware Audio Demos

Recorded directly from a physical Roland S-760 running `S760FX.IMG` (stereo analog input -> S-760 Mix Out 1/2, 44.1 kHz / 16-bit WAV, captured via `scripts/record_s760fx_demos.py`):

| Recording | Effect / Settings |
| :--- | :--- |
| [00_dry_unaffected.wav](audio/00_dry_unaffected.wav) | Clean stereo thru (unaffected reference) |
| [01_tvf_lpf_resonant.wav](audio/01_tvf_lpf_resonant.wav) | TVF Low-Pass Filter (`Cutoff=42`, `Reso=95`) |
| [02_tvf_bpf.wav](audio/02_tvf_bpf.wav) | TVF Band-Pass Filter (`Cutoff=58`, `Reso=85`) |
| [03_tvf_hpf.wav](audio/03_tvf_hpf.wav) | TVF High-Pass Filter (`Cutoff=68`, `Reso=65`) |
| [04_lfo_filter_sweep.wav](audio/04_lfo_filter_sweep.wav) | LFO Triangle sweeping TVF Cutoff (`LPF`, `LFO->Cut=+55`) |
| [05_autowah_env_follower.wav](audio/05_autowah_env_follower.wav) | Auto-Wah audio envelope follower (`LPF`, `AutoWah=+60`) |
| [06_stereo_delay.wav](audio/06_stereo_delay.wav) | Hardware Wave-RAM Stereo Delay (`44 ms`, `Mix=105`) |
| [07_stereo_chorus.wav](audio/07_stereo_chorus.wav) | Hardware Stereo Chorus (`Depth=52`, `Rate=48`) |
| [08_granular_freeze.wav](audio/08_granular_freeze.wav) | Hardware Granular Micro-Loop Freeze (`128 frames`, engaged mid-phrase) |
| [09_lofi_hw_clock_32k_ic20.wav](audio/09_lofi_hw_clock_32k_ic20.wav) | Lo-Fi Physical A/D & D/A `32.0 kHz` Clock (`IC51`) + `IC20` `4x` Decimation |
| [10_ic30_shelving_eq.wav](audio/10_ic30_shelving_eq.wav) | IC30 Hardware 2-Band Shelving EQ (`Low=+9 dB`, `High=-10 dB`) |
