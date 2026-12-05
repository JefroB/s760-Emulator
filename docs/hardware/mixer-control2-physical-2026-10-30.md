# IC30 recording-store controls: physical return, 2026-10-30

S760CTL2 completed25 cases/252 journal records. All331 frozen files verified;
two independently implemented decoders agreed on every summary and PCM hash.
Only journal sectors2053..2304 changed. All recorded transport, wave guards,
wave restoration and program high-word checks passed. Returned SHA-256:
`eeef75e05e1ba1eba14fea91d3c2b0a1988bb63f06160265ab100f782a4ac672`.

## Measured result

Redirecting the otherwise disabled store at slot2 or5 to recording buffer31
or32 produced256 exact zero samples on that channel. The opposite channel
retained its tone. Slot184 stores changed the selected recording channel to
about49.4 counts AC RMS versus approximately228–231 baseline, while the other
channel retained its tone. All following baseline resets recovered.

Equivalent write-destination substitutions at tail slots192,194,199 on either
recording buffer produced no comparable change. Across both channels their
fundamental amplitudes were within0.01661dB of the mean of adjacent baseline
amplitudes. No ADC clipping was detected.

## Interpretation and limits

The positive controls physically establish that this class of instruction-store
mutation can change recording and that the capture can observe it. Together
with CTL1, this disfavors the candidate that executes all200 uploaded slots with
normal store retirement. The tested tail stores have no observed effective
recording result in this configuration. This is consistent with a192-slot
active schedule, but does not distinguish skipped instructions, tail write
suppression, or another timing rule. Exact frame period and arithmetic-state
side effects are not measured. Slot184's numerical waveform is not qualified
by this test; only its localized recording effect is established.

Do not repeat these tail probes unchanged. Carry this constraint into the
project-authored schedule. Remaining bit7/numeric behavior and a complete
compiled authored-profile hardware acceptance are separate gates. No SDK
default or task25 closure follows from this bounded result.

## Evidence

Measurements: [validation JSON](../condensed/validation/s760-mixer-control2-2026-10-30.json).
Private frozen build: `compiler/dist/s760-mixer-control2-20261030`.
Raw return, both decodes: `temp/work/mixer-tail-campaign-20261030`.
Physical program low-word readback remains unqualified; native transaction
audits verify emitted writes, not hardware readback or execution semantics.
