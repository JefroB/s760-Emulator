# NUM1 physical return

**Superseded stimulus interpretation — BUG-301:** subsequent sample-level
analysis found unsigned division in the NUM1 stimulus producer. Negative
samples are corrupted for divisors greater than one. Native uploaded-wave
witnesses independently reproduce the defect. Journal/restoration and the
measured spectral ratios below remain observations, but this is not valid
clean-sine EQ or headroom qualification. The apparent nonlinear headroom
behavior must not be attributed to IC30 overflow. NUM2 corrects signed division
and requires an independent check of every actual uploaded waveform.


Returned S760NUM1 image SHA256:
`ac8a1e38d2f2b2a1a51a97974d959c0e65f246b24e71efd510d0afe92978ecbe`.
Fresh build identity: `3a23e3763964ec2909ac35e69310d27d`.
The raw image is preserved unchanged locally. The frozen 851-file package
verified. Both journal decoders agree on summaries and raw PCM: one complete
25-case run, 252 records, all transport/guard/restoration checks passed.

The authored 1 kHz low/high shelves at -6/+6 dB match their predicted fundamental
gains at the two test frequencies within **0.002717 dB**, versus the existing
0.1 dB comparison gate. This measures the fundamental response of these generated coefficients in the
private program on this hardware setup, not an independently authored program
or all possible filter settings.

Four clear/set bit15 coefficient pairs differ by at most **0.001718 dB** in
fundamental gain. Four reset repeats differ from baseline by at most
**0.003182 dB**. No gain effect is resolved for bit15 in these settled tests;
do not conclude that the flag is universally unused or safe to remove.

Matched-output headroom pairs produce these fundamental changes when moving
gain upstream (8x voice gain, 1/8 final gain), relative to unity at both points:

|Source peak, sample units|Left output, period32|Right output, period16|
|---|---:|---:|
|256|+0.008 dB|+0.056 dB|
|512|-8.019 dB|-4.816 dB|
|1024|-15.181 dB|-12.363 dB|
|4096|+0.019 dB|+0.013 dB|

These are not four clean linear passes. The highest-level unity result itself
has lower RMS than the 1024-level unity result, despite four times the source
amplitude. The arithmetic path is level-dependent. No captured sample reached
the ADC rail criterion, but upstream analog distortion is not excluded. A wrap
or limiting hypothesis needs sample-level prediction, not inference from RMS.
The headroom cases intentionally route both tones to both sides; the compact
JSON retains both tone measurements on each output.

Baseline fundamental energy fractions are about 0.79 and 0.78, substantially
below a pure-tone capture. EQ comparisons therefore isolate the fundamental;
these results do not qualify overall waveform fidelity. Exact rounding,
accumulator width, bit7 and the overflow mechanism remain unproven.

Reproduce with `python docs/firmware/os/observers/audit-mixer-numeric-return.py
<returned-image> <new-output-json>`. The observer verifies the frozen package
and both decoders before calculating comparisons.

[Compact measurements](../condensed/validation/s760-mixer-numeric-physical-2026-10-29.json).
Next: repeat the corrected paired stimuli with NUM2; preserve NUM1 as invalid
stimulus evidence, not a silicon overflow discriminator.
