# IC30 control campaign: physical return, 2026-10-30

S760CTL1 completed all25 cases and252 journal records. All328 frozen files
verified. Independent journal decoders agreed on every summary and PCM hash.
Only journal sectors2053..2304 changed; all recorded transport, wave-memory
guard/restoration and program high-word checks passed. No ADC clipping occurred.
Returned image SHA-256:
`7bb97ebbba4c8c257b569e786307b10d5a97e7f75d650a43506f134c3f320608`.

## Observations

At the baseline stimulus level, the largest bit7-variant fundamental change
relative to the initial baseline was0.02936dB. Tail variants changed fundamental
level by at most0.04002dB. Repeated baseline spans were0.03803dB left and
0.01886dB right. These are small changes, not evidence of identical operation.
The lower-level bit7 cases differed by at most0.06027dB after compensating for
the fourfold stimulus reduction; there was no unmodified baseline at that level,
so this cannot isolate a bit7 effect from level-dependent behavior.

This experiment detected no large settled two-tone effect from these mutations.
It does not decode bit7 or prove a192-slot hardware frame. Follow-up candidate
analysis below resolves the initially suspected overwrite ambiguity for these probes. Physical program low-word readback
remains unqualified. No complete authored mixer or SDK default is qualified.

## Evidence and next gate

Compact measurements: `../condensed/validation/s760-mixer-control1-2026-10-30.json`.
Frozen private package: `compiler/dist/s760-mixer-control1-20261030`.
Raw return and independent decoded records are preserved locally under
`temp/work/mixer-control-campaign-20261030` (not required to read this finding).

Before another hardware disk, establish that each proposed probe distinguishes
competing models at the actual recording-consumption time, and provide a matched
unmodified baseline for each stimulus level. An unchanged final capture cannot
qualify an instruction whose intermediate result is overwritten. Task25 remains
open; this is a completed characterization run, not closure of its authored
program acceptance gate.


## Follow-up: tail observability checked

The original program writes recording buffers31/32 at slots118/119 and reads
those buffers at30/94 of the following frame. None of the nine tested tail
stores has an intervening overwrite before that read. Under the existing
pipelined-operand candidate, all nine mutations change the corresponding
record output when200 slots execute, and none changes it when192 slots execute.
The opposite channel is unchanged in this bounded synthetic-input comparison.

Thus the physical lack of a large signal change disfavors the tested200-slot
candidate, conditional on its write and recording-consumption timing. It is
stronger evidence than an unobservable test, but does not distinguish skipped
tail execution from writes being disabled or another hardware timing rule.
The earlier overwrite concern is not supported for these exact probes under
this model. No new physical run is needed to repeat them.

Reproduction: `python -m pytest tests/toolchain/test_mixer_probe_observability.py
 tests/toolchain/test_mixer_execution_candidate.py` (101 passed).
Predictions are in `../condensed/validation/s760-mixer-tail-observability-2026-10-30.json`.
Before a further disk, include a within-active-frame positive control for the
same recording write path, alongside tail probes and matched stimulus baselines.

The proposed active-frame positive control has now been completed: see [CTL2 physical results](mixer-control2-physical-2026-10-30.md). It changes recording as predicted qualitatively; tested tail stores do not.
