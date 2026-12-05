# IC30 coefficient arithmetic supported by MIX1

The saved 25-case campaign supports a bounded numerical model without another
hardware swap. This is an inferred transfer-function model, not an IC30
instruction decoder or a bit-exact DSP emulator.

For the observed coefficient words, bits 0–11 behave as a signed 12-bit
mantissa. Bits 12–13 select shifts **0, 1, 2, 4**, respectively:

`value = signed12(word & 0x0fff) * 2^shift / 2048`

The tested booster words decode to relative gains 1, 2, 4 and 8. The physical
labels are −6, 0, +6 and +12 dB; this numerical unity is not a claim of unity
voltage through the sampler. The pan endpoint 07FF is 2047/2048 and negative
0801 is −2047/2048. All 11,250 words in the six original EQ resources have
bit 15 set and bit 14 clear. Ignoring bit 15 for this numerical interpretation
works; its execution meaning is **not** established. Bit 14 is rejected by the
authored model rather than assigned a guessed meaning.

The three EQ values behave as `b0`, `b1`, and positive-feedback coefficient `c`:

`H(z) = (b0 + b1*z^-1) / (1 - c*z^-1)`

All 3,750 original sections have poles inside the unit circle. All 150 neutral
sections have b0 exactly one; b1+c differs from zero by at most one mantissa
LSB (1/2048). The audit does not claim exact neutral cancellation where that
quantization residue exists.

For the eight MIX1 EQ cases, the model uses the exact programmed 44.1 kHz
table entries and normalized test frequencies 1/32 and 1/16. It predicts all
16 measured fundamental gain ratios to within **0.024835 dB**. Measurement
uses RMS multiplied by the square root of the recorded expected-tone energy
fraction, divided by the corresponding baseline amplitude. This excludes
measured nonfundamental noise; total RMS alone overstates the last high-band
case's gain. These are short, low-amplitude steady-state captures, not proof
of transient response, internal rounding, saturation or every frequency.

## Authored implementation and checks

`compiler/s760_mixer_math.py` contains an authored encoder/decoder and bilinear
first-order low/high shelf generator. No original arrays are embedded. The
generator defines frequency as the midpoint-gain frequency, accepts gain
−12..+12 dB and checks stability after quantization. Host nearest-even
quantization is an explicit project choice, not reverse-engineered Roland
rounding. Its settings are not yet qualified for hardware and are not wired
into normal SDK initialization. It cannot replace the opaque instruction
program by itself.

Ten focused checks pass: exhaustive representable-word numeric round trips,
invalid-range/stability rejection, 120 authored shelf designs against 360
analytic endpoint/midpoint expectations, pinned original tables, physical
tone predictions and changed-input rejection. Four wrong interpretations
(linear exponent, unsigned mantissa, fixed Q11 and reversed feedback sign)
are rejected by table/booster/physical evidence. These are numeric tests;
no native emulator execution is counted as silicon arithmetic proof.

Reproduce from the repository root:

```powershell
python docs/firmware/os/observers/audit-mixer-coefficient-math.py
python -m pytest tests/toolchain/test_mixer_math.py -q
```

The auditor pins OS SHA
`3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd`
and physical return SHA
`32e8fa8bc95a9dc913a16dcf5f87a50a8dc483e8ae7376418cdde1870ac8d1e7`.
Its compact output contains relationships/errors, not firmware arrays.
See [compact evidence](../../condensed/validation/s760-mixer-math-2026-10-29.json)
and [physical campaign](../../hardware/mixer-campaign-physical-2026-10-29.md).

## Remaining boundary

This closes the bounded arithmetic analysis child of 25.3.5.6.3. It does not
close the mixer execution contract, authored program, ordinary SDK defaults
or final hardware acceptance. Required next work is the used instruction
fields and state/I/O ordering needed to author that program. Preserve the
known-good private baseline; do not invent a NOP or silently copy its program
into a distributable profile. Newly generated coefficients and the authored
program must eventually be compared with that baseline in one batched
hardware qualification, not another identical characterization campaign.
