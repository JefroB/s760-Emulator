# S-760FX — Realtime Filter & Modulation Processor OS

A standalone bootable Roland S-760 OS (`S760FX.IMG`) built with the S-760 C/C++ SDK.

## Features
- **Live Full-Duplex Hardware Signal Path:** ADC -> IC20 Record Slots 4/20 Wave RAM ring buffer -> IC20 Play Slots 5/21 (~1.1 ms lag, 44.1 kHz clock-locked) -> IC29 Hardware TVF (LPF/BPF/HPF/Bypass) & TVA -> IC30 Mixer -> Outputs 1/2.
- **Modulation Engine:**
  - 5-waveform LFO (`TRI`, `SAW+`, `SAW-`, `SQR`, `RND`) -> Cutoff, Resonance, Level (Tremolo).
  - MIDI-triggered ADSR Envelope -> Cutoff, Resonance, and optional VCA Gate (`THRU` vs `MIDI` mode) with Sustain (CC 64), Key-Tracking, and Velocity scaling.
  - Audio Envelope Follower (Auto-Wah) -> Cutoff.
  - Live MIDI CC control (`CC 74` Cutoff, `CC 71` Resonance, `CC 1` LFO Depth, `CC 7` Level, `CC 10` Pan).
- **40x25 Color CRT + Synchronized 26x8 LCD UI:**
  - Live dynamic filter frequency-response curve, modulated output bars, moving LFO needle, MIDI activity indicator, and softkey footer (`F1:MODE`, `F2:GATE`, `F3:PRST`, `F4:TRIG`).

## Building `S760FX.IMG`

```powershell
python -m compiler.s760_fx_build --output temp/work/s760fx/S760FX.IMG
```
