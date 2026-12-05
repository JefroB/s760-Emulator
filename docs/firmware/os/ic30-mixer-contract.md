# IC30 mixer understanding and remaining proof

2026-10-30 scope correction: the active investigation follows the complete
audio interface path, including IC20/IC29 channel identity, IC30 scheduling,
clocks and output ownership. A conditional four-voice input-order discrepancy
and context-safe decompiler annotations are recorded in
[audio interface research](audio-interface-contracts-2026-10-30.md). ISO1's
matching high-word upload does not close these interface contracts.

The current SDK's working audio profile still relies on privately extracted
Roland mixer resources. Task25 cannot close on a project-authored audio profile
until their necessary behavior is understood and independently implemented.
Successful native PCM does not establish that: the current native monitor
recognizes selected pan tags rather than executing the uploaded IC30 program.

This is a CPU-side static contract reviewed2026-10-29. It builds on
[startup](os-startup-audio-control.md),
[routing refresh](os-controller-and-routing-decoding.md), and the
[resource boundary audit](authored-audio-profile-boundaries.md). It does not
claim a recovered IC30 instruction set.

## What is established

| Layer | Evidence | Meaning and limit |
|---|---|---|
| Startup protocol |0166:9C1E/9CF3/9D14/9D3D/9D63| Data page02A6;128 zero state submissions,200 paired words,200 low-word coefficients, then control/configuration. Full chip execution remains unknown. |
| Routing field mutation |002D:AF69..B013| Four program-entry tags per channel; live DC04 selection/DC02 readback and DC06 commits. This changes uploaded words, not only coefficient registers. |
| Pan |002D:B1EF..B246| Signed index clamped to-32..32 selects65 words on each side. Right table reverses left. Endpoint codes2047/0; center1430/1430. These are codes, not a measured gain law. |
| Global coefficient updates |002D:B247/B489| Eight and two tagged low-word writes respectively, with high word zero; configuration-index producers remain to be bounded. |
| Three-word coefficient paths |002D:B299..B488| IDs0..7 and16..23 select two branches, each submitting three adjacent source words to three tagged coefficient entries. Parameter semantics and physical transfer need proof. |

The24 routing groups contain96 distinct program tags within0..191, all within
the200-entry startup upload. Each group's first and third tags also index the
left/right coefficient tables. Shared numeric indices are a proven CPU protocol
relationship; they do not by themselves define the chip's storage architecture.

For each side, the routing helper first changes the secondary entry's high-word
high byte to80, then changes the primary entry's high-word low byte to the
requested output index, then changes the secondary high byte to that same
index. Each operation preserves the other byte using a live read. The index
increments for the second side and wraps8 to0. The early-out comparison masks
the primary low byte with7F. The meanings of bit7 and value80, the permitted
upstream output indices, and the physical interpretation of the remaining
instruction fields are unresolved. Calling80 a NOP or a universal disable
instruction would go beyond this evidence.

## Parameter producers and MIDI execution

The initial System Parameter1 descriptor0121 binds0299:8F98 to Master Frequency
(0..2),8FB8 to output assignment(0..1),8FB9 to Digital Booster(0..3), and8FC7
to Analog Input Monitor(0..127). These ranges come from their02DB numeric
metadata and the normal01EC numeric clamp. Initial screen003A (Perform EQ)
contains32 EQ parameter bindings whose signed bounds are-12..12. Alternate
writers, runtime descriptor mutation and postprocessing remain separate checks.

The0..127 input-monitor field is **not** the CC7 destination of the fixed
control-channel handler.000F:2A33 checks0299:8F96; matching CC7 writes8FB5,
the Master Level parameter. The part-volume path2C53 preserves bit7 of its
assignment4040 byte and replaces the low7 bits with the CC7 value. CC10 maps
0/64/127 to pan codes-32/0/+32. The disabled control-channel value observed
after a normal boot isFF, independently of initial-image defaults.

The configurable EQ path000F:298A..29F2 scans **all32** assignments beginning
0299:8FD4. Each matching controller writes
`floor(24*value/123)-12` to the corresponding performance parameter, then
refreshes002D:B299. The original default assignments are:

| EQ1..8 parameter | CC numbers | Parameter offsets |
|---|---|---|
| High gain |24..31|4000..4007|
| High frequency |78..85|4008..400F|
| Low gain |16..23|4010..4017|
| Low frequency |70..77|4018..401F|

Roland's [MIDI Implementation, version1.00](../../../Manuals/S-760_MI.pdf),
printed pages1–2, independently documents the control-channel gate, default
EQ assignments and25 gain/frequency bins. Gain spans-12..+12dB; the high
frequency choices span750Hz..18kHz and low choices16..600Hz. The integer
conversion agrees with the manual's bins, including123..127 selecting the
final bin. These are documented parameter meanings, not a recovered IC30
arithmetic law.

Fresh unchanged-OS2.24 native runs verify the disabled channel, normal UI
enablement to channel1, all128 CC16 values, endpoint cases for other controls,
wrong-channel rejection and a shared-CC assignment edited through the ordinary
UI. The independent reducer compares the actual low-word/selector sequence
against the addressed original tables and rejects wrong conversion/coefficient
controls. [Execution evidence](../../condensed/validation/s760-mixer-midi-execution-2026-10-29.json).
No firmware, CPU state, guest parameter or emulator implementation was forced.

One version/behavior discrepancy is retained: the1993 MIDI manual says a
control-channel CC7 affects only master level; the decoded OS2.24 path returns
to the ordinary part handler, and this native setup records both master and
part writes when their channels coincide. This is a static/native observation,
not a physical parity conclusion or a reason to alter the emulator to match
the manual without further evidence.

The two three-word paths use byte additions followed by **unsigned byte
multiplication**. The disassembler prints immediate96hex as negative106decimal;
MULUB still multiplies by unsigned150. Their address formula is
`base + 150*((a+12)&255) + 6*((b+12)&255)`, with16-bit address wrap. A150-byte
stride alone did not prove parameter bounds. The UI/MIDI producers above now
establish25x25 records, six bytes each, for those normal inputs. Branch one
selects low-band tags at02A6:85DC plus3*(id&15); branch two selects high-band
tags at85BE. Configuration0299:8F98 selects three pairs of3750-byte tables:

| Master-frequency selector | Data page | High-band source | Low-band source |
|---|---|---|---|
|0|02AF|8000..8EA5|8EA6..9D4B|
|1|02A6|85FA..949F|94A0..A345|
|2|02AF|9D4C..ABF1|ABF2..BA97|

The compact audit retains extents and hashes, not the six coefficient arrays.
The mixer transfer equation, coefficient encoding and use of high bits remain
unresolved. Likewise, the Digital Booster display maps its four indices to
-6/0/+6/+12dB; its code words must not be interpreted as ordinary linear Q11
values without establishing the applicable chip operation/format.

## What full understanding requires

| Open contract | Required proof |
|---|---|
| Host interface | DC04 read selection, read latency, DC06 commit behavior, update atomicity, control-word bits and safe state lifecycle. |
| Program format | Every used field/opcode, operand address space, routing/serial I/O assignments, ordering and pipeline latency. |
| Arithmetic | Coefficient representation, multiplication/accumulation widths, rounding, saturation, sign and overflow behavior. In particular1400 must not be assumed to mean the same gain as07FF. |
| State and timing | Meaning of0400 state-clear selectors, feedback/delay storage, reset, run/stop and clock dependence. |
| Firmware parameters | Bound configuration/table producers; map pan, output assignment, level and EQ writes to actual consumers. |
| Independent replacement | Authored program and parameter generators with explicit supported scope, ordinary C/C++ integration, negative controls and physical PCM/routing/restoration acceptance. |

Use original firmware traces to establish CPU behavior. Use controlled physical
measurements where the silicon behavior cannot be recovered from its callers.
Preserve a complete known-good baseline and restoration path; do not replace
unknown words with guessed NOPs. The emulator may later implement the recovered
contract, but agreeing with that same implementation will not be independent
silicon evidence.

## Reproduction and next operation

Run `python docs/firmware/os/observers/audit-mixer-cpu-contract.py` from the
checkout with the identified private original OS. The read-only auditor pins
the full input SHA, validates16 mixer and18 MIDI instruction anchors, cross-checks all24 routing
groups against both coefficient tables and checks the complete bounded pan
table relation. It exports derived counts/relationships, not the original
program or coefficient arrays.
[Compact result](../../condensed/validation/s760-mixer-cpu-contract-2026-10-29.json).

Physical settled high-word readback for tags0..199 now matches200/200 expected
words after startup and both same-assignment channel setups, with identical
repeat reads. [Physical evidence](../../hardware/ic30-readback-physical-2026-10-29.md).
Native returnsFFFF instead (BUG-299). The subsequent25-case physical campaign
qualifies the tested changed high-word routing fields and their restoration,
with frequency swapping and output1/2 suppression observed in captured PCM.
Low-word reads and exact latency remain unqualified. See
[batched physical results](../../hardware/mixer-campaign-physical-2026-10-29.md).
Pan/isolation, booster amplitude doubling, selected EQ responses and reset
repeatability are measured; universal coefficient encoding/ISA remain open.
The immediate capture is near-silent while settled captures contain tones;
this does not distinguish playback startup from ADC readiness or establish
the minimum settling time.

Next: establish coefficient encoding, update-high bits and execution pipeline. Pair actual readback and captured audio with
one-field routing/coefficient changes. Keep Analog Input Monitor separate from
playback gain: turning input monitoring up with outputs looped to inputs can
introduce a feedback path. These are open acceptance
conditions underOS-010 and compiler25.3.5.6, not reasons to repeat the already
passing private-profile loopback test.

## Bounded arithmetic follow-up (2026-10-29)

The [coefficient analysis](ic30-coefficient-arithmetic.md) now supports signed12
mantissas with selectable shifts0/1/2/4 and a first-order shelving transfer
model. It predicts all16 saved EQ tone ratios within0.025dB. This narrows the
arithmetic row above; instruction meanings, bit15, rounding/saturation and
pipeline remain open. An authored experimental coefficient generator is
available, but no complete authored program or SDK promotion is claimed.


Program-structure follow-up2026-10-29: [routing schedule, interleaved EQ and global output-mode selection](ic30-program-structure.md) are now audited. All48 routing pairs differ by two modulo192; this is a structural constraint, not a decoded pipeline. The startup output-mode latch selects the MIX template independently of per-voice routing. Nineteen combined arithmetic/structure checks pass; authored IC30 program semantics remain open.


Expanded producer review2026-10-29: [Gemini's inventory and candidate map](ic30-isa-and-producers.md)
adds input gain/EQ, preview, input monitor and analog/digital switching paths.
All89 counted indexed accesses in the specified512KB interval independently
decode at valid instruction boundaries; all10 EQ structures satisfy the
reported field relationships. This does not exclude indirect accesses or
code elsewhere in the payload. Partial-word update sequences establish CPU
usage, not a unique full-word hardware latch implementation. The proposed
IRAM roles and pipeline timing remain hypotheses; see the
[independent review](ic30-gemini-review-2026-10-29.md). The completed Gemini
structure/arithmetic run passes22 tests. Authored program acceptance stays open.


Whole-frame candidate follow-up: [execution constraints](ic30-execution-model-constraints.md) now explain the separate RAM latches, two deferred voices, three output templates and booster retirement relationships.110 checks pass under explicit external inputs. Numeric widths/control flags and electrical I/O remain unqualified; this does not close the authored profile gate.
