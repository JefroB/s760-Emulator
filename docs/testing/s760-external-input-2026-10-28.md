# S760IN1: independent external-source capture

This disk isolates sampling from unqualified simultaneous S-760 playback. It
uses public capture calls on original-record slots4/20, complete local board
setup, saved raw data, guarded memory and restoration. It does not start output
voices. The source may be an RS-09 or another synthesizer; no fixed sine-wave
frequency is assumed.

## Hardware procedure

Cold boot **S760IN1.IMG**. Use one synthesizer audio output and one cable, with
the synthesizer's volume at a moderate level and the S-760 recording level
around the middle. The sampler's own outputs are not used.

1. At **DISCONNECT BOTH INPUTS**, leave both sampling inputs disconnected and
   press/release F1. This records the noise baseline.
2. At **SYNTH OUTPUT TO INPUT L**, connect the synth to input1/L. Leave input2/R
   disconnected. Hold a steady note, then press/release F1 while holding it.
3. At **SYNTH OUTPUT TO INPUT R**, move that same cable to input2/R and leave
   input1/L disconnected. Hold a steady note and press/release F1 again.

After **INPUT TEST LOG SAVED**, wait for Gotek activity to stop, then return
the same image. The PC review decides the overall result from all three rounds.
If SAVE UNCONFIRMED appears, photograph its error/stage values. Keep the image.

There are no listening-answer dialogs. The short capture is not a sustained
headphone test. F2 cancels the remaining workflow; completed prior rounds remain
on the disk and must be distinguished from a complete run.

## Acceptance and limits

Each round saves256 stereo pairs and cursor/board/guard/restoration evidence.
The independent host review requires both active channels, a clear rise above
their disconnected baseline, expected channel mapping, no marker residue and
no clipping. The initial bounded thresholds require active span>=256, AC RMS
>=max(16,10 times baseline), and inactive RMS<=max(16,active RMS/10).
The quiet spans must remain<=256. These are declared diagnostic thresholds,
not calibrated analog specifications or a replacement for known-PCM/timing
qualification. An RS-09 capture can isolate basic input/channel behavior;
simultaneous duplex and exact tone/clock acceptance remain separate gates.

Guest summaries describe each round. Native tests use explicit injected PCM;
they do not qualify analog hardware. Six workflows (normal, swapped inputs,
silent source, cancel, protected disk, GB-6) have their expected outcomes.
Sixteen focused tests cover the generator and source-independent verdict,
including harmonic-rich waves and rejected silence/swaps/clipping/crosstalk/
markers. Register checks verify all three rounds for four completed scenarios,
source-preserving live setup and cleanup, plus three omission controls.
Independent decode covers212 sections/42,048 instructions.

Image SHA-256:
`9e1e7edc53b0d52b5bb15b161763c48f7d42e3dadf68db68e64f8d93b7851c64`.
Private work: `temp/work/input1-20261028/`.
Frozen package: `compiler/dist/s760-input1-20261028/`.
Physical results pending. Original-OS basis:
[Sampling/MIDI trace](../firmware/os/original-sampling-midi-2026-10-28.md).

Delivery attempt: K: was unavailable when copying the new image. The frozen
local image is ready; no USB copy was made and no prior result was modified.
