# NUM2 corrected numeric campaign

Return SHA256 `1245cb3aa3b800c2ffb191354ebbc7cec6098071da8b7710a1cb8abd406b4a1b`;
build `5fca28affb48ec17340c254921379615`. The returned image is preserved unchanged.
All690 frozen package files verify. Two independent decoders agree on every
summary and PCM block:25 cases,252 records, only journal sectors2053..2304
changed. All transport, guards and restoration checks pass; no ADC rail clipping.

This replaces NUM1's invalid stimulus interpretation (BUG-301). The corrected
compiled target's actual uploaded waveforms were independently checked before
delivery. The physical baseline now places99.66% and98.73% of AC energy in the
expected left/right fundamentals, respectively, rather than NUM1's square-like
capture. No new evidence of a compiler-codegen or mixer overflow defect remains.

## Bounded physical outcomes

|Comparison|Maximum absolute error/difference|
|---|---:|
|Four authored low/high shelves, eight fundamental gains vs prediction|0.030523 dB|
|Four matched-output headroom pairs, both tones on both outputs|0.051653 dB|
|Four coefficient-bit15 pairs|0.019011 dB|
|Four baseline reset repeats|0.021759 dB|

All generated EQ and headroom comparisons meet the existing0.1dB gain gate.
The shelves use a1kHz design corner,±6dB,44100Hz design rate and periods32/16.
Headroom cases use source peaks256/512/1024/4096, comparing unity voice/output
gain against8x voice and1/8 output gain. Both tones intentionally reach both
outputs in those cases. These are measured bounded settings, not all possible
signals or coefficients.

No bit15 gain effect is resolved beyond baseline repeat variation. Preserve its
existing setting; do not infer that it is universally ignored. The headroom
results do not exercise a demonstrated overflow boundary and therefore cannot
choose saturation versus wrap, accumulator width or rounding location. They
remove the erroneous nonlinear constraint derived from NUM1.

The authored coefficient generator is now physically supported for these shelf
settings in the private mixer program. The complete authored instruction
program, remaining instruction semantics and ordinary SDK integration remain
open. Do not repeat the successful campaign to recover arithmetic precision
that these data cannot identify.

Reproduce with `python docs/firmware/os/observers/audit-mixer-numeric-return.py
<NUM2-return> <new-output-json>`. The observer rejects NUM1 as an invalid stimulus.
[Compact evidence](../condensed/validation/s760-mixer-numeric2-physical-2026-10-29.json).
