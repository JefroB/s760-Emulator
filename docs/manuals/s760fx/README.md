# S-760FX Owner's Manual

**Bootable Disk Image:** `S760FX.IMG` (1,474,560 bytes, 1.44 MB HD Floppy / Gotek)

---

## Table of Contents

1. [Chapter 1 — TVF Filter Topologies and Live Meters](01-filter-and-meters.md)
2. [Chapter 2 — LFO and ADSR Modulation](02-modulation-and-envelopes.md)
3. [Chapter 3 — Stereo Delay, Chorus, Granular Freeze, and Lo-Fi](03-time-fx-freeze-and-lofi.md)
4. [Chapter 4 — Factory Presets, User Bank U01–U16, and MIDI Map](04-presets-user-bank-and-midi.md)

---

## 1. Overview

S-760FX turns the Roland S-760 into a standalone realtime audio processor. It boots from the IC15 Boot EPROM without OS 2.24. The modulation engine runs at 250 Hz. The user interface updates at 15 Hz on both the OP-760 CRT and the 160x64 graphical LCD. Units without an OP-760 display board show all curves, meters, and menus on the front-panel LCD.

### Audio Signal Path

```
AUDIO IN -> [CS5339-K ADC @ 44.1/48/32 kHz] -> [IC20 Rate Decimation] -> [IC29 TVF FILTER + TVA GATE] -> [DELAY / CHORUS / FREEZE] -> [IC30 2-BAND EQ] -> [AK4328 DAC @ 44.1/48/32 kHz] -> 4-BUS OUT 1/2..7/8
```

### Hardware Architecture

- **Duplex Wave-RAM Ring:** S-760FX uses a 2,048-frame stereo ring buffer for continuous audio processing.
- **250 Hz Modulation Loop:** LFO, Chorus, and ADSR updates run at 250 Hz on a separate timer from CRT and LCD redraws.
- **IC30 2-Band EQ and 4-Bus Multi-Out:** S-760FX routes audio to `Out 1/2` through `Out 7/8` with `-12..+12 dB` shelving EQ.
- **93C46 EEPROM Auto-Recall:** S-760FX stores the active preset, MIDI channel, output bus, and EQ in EEPROM (`0x28..0x2C`).
- **Physical Converter Clock:** S-760FX switches the hardware clock between `44.1 kHz`, `48.0 kHz`, and `32.0 kHz`.

---

## 2. Boot and Control Reference

### Boot S-760FX

1. Copy `S760FX.IMG` to a 1.44 MB floppy disk, a Gotek USB drive, or a MAME floppy path.
2. Connect the audio source to the S-760 stereo analog inputs.
3. Connect the S-760 stereo outputs to your mixer.
4. Set the S-760 power switch to ON.
5. Wait until Page 1 (`1:FLT`) appears on the CRT and LCD.

> **Note:** If floppy slot `U01` contains a valid CRC32 preset, S-760FX loads `U01` at boot.

### Front-Panel, Mouse, and GB-6 Controls

| Control | Function |
| :--- | :--- |
| `F1` | Opens Page 1 (`1:FLT` — TVF Filter and Live Meters). |
| `F2` | Opens Page 2 (`2:MOD` — LFO and ADSR Envelopes). |
| `F3` | Opens Page 3 (`3:FX` — Delay, Chorus, Freeze, and Lo-Fi). |
| `F4` | Opens Page 4 (`4:SYS` — Presets, User Bank `U01–U16`, and MIDI). |
| `F5` | Triggers the ADSR envelope (`TRG`) on Pages 1–3, or saves (`SAV`) on Page 4. |
| `UP` / `DOWN` | Moves the cursor to the previous or next parameter. |
| `LEFT` / `RIGHT` or `VALUE` | Decreases or increases the selected parameter value. |
| Mouse / GB-6 Pointer | Clicks tabs or parameters. Hold the left button and drag up or down to change values. |

---

## 3. Live Hardware Audio Demos

All audio files below were recorded from a physical Roland S-760 running `S760FX.IMG` (44.1 kHz, 16-bit stereo WAV, captured with `scripts/record_s760fx_demos.py`):

| Recording | Effect and Settings |
| :--- | :--- |
| [00_dry_unaffected.wav](audio/00_dry_unaffected.wav) | Clean stereo thru (reference signal). |
| [01_tvf_lpf_resonant.wav](audio/01_tvf_lpf_resonant.wav) | TVF Low-Pass Filter (`Cutoff=42`, `Reso=95`). |
| [02_tvf_bpf.wav](audio/02_tvf_bpf.wav) | TVF Band-Pass Filter (`Cutoff=58`, `Reso=85`). |
| [03_tvf_hpf.wav](audio/03_tvf_hpf.wav) | TVF High-Pass Filter (`Cutoff=68`, `Reso=65`). |
| [04_lfo_filter_sweep.wav](audio/04_lfo_filter_sweep.wav) | LFO Triangle filter sweep (`LPF`, `Cutoff=16`, `Reso=115`, `Rate=127`, `LFO->Cut=+14`). |
| [05_midi_env_wah.wav](audio/05_midi_env_wah.wav) | MIDI Envelope Wah (`LPF`, `Cutoff=28`, `Reso=115`, `ENV->Cut=+56`). |
| [06_stereo_delay.wav](audio/06_stereo_delay.wav) | Hardware Wave-RAM Stereo Delay (`252 ms`, `Mix=127`). |
| [07_stereo_chorus.wav](audio/07_stereo_chorus.wav) | Hardware Stereo Chorus (`Depth=63`, `Rate=55`, `Mix=127`). |
| [08_granular_freeze.wav](audio/08_granular_freeze.wav) | Hardware Granular Micro-Loop Freeze (`128 frames`, enabled mid-phrase). |
| [09_lofi_hw_clock_32k_ic20.wav](audio/09_lofi_hw_clock_32k_ic20.wav) | Physical `32.0 kHz` A/D and D/A clock (`IC51`). |
| [10_ic30_shelving_eq.wav](audio/10_ic30_shelving_eq.wav) | IC30 Hardware 2-Band Shelving EQ (`Low=+9 dB`, `High=-10 dB`). |
| [11_midi_env_wah_whitenoise.wav](audio/11_midi_env_wah_whitenoise.wav) | MIDI Envelope Wah on white noise. |
| [12_tvf_lpf_whitenoise.wav](audio/12_tvf_lpf_whitenoise.wav) | TVF Low-Pass Filter on white noise. |
| [13_tvf_bpf_whitenoise.wav](audio/13_tvf_bpf_whitenoise.wav) | TVF Band-Pass Filter on white noise. |
| [14_tvf_hpf_whitenoise.wav](audio/14_tvf_hpf_whitenoise.wav) | TVF High-Pass Filter on white noise. |
| [15_lfo_filter_sweep_whitenoise.wav](audio/15_lfo_filter_sweep_whitenoise.wav) | LFO Triangle filter sweep on white noise (250 Hz modulation rate). |
| [16_lofi_ic20_8x_crusher.wav](audio/16_lofi_ic20_8x_crusher.wav) | Lo-Fi `32.0 kHz` physical clock (`IC51`) + `IC20` `8X` micro-loop crusher. |
