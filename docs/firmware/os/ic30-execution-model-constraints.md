# IC30 execution-model constraints

This is step 1 of task 25 closure: explain the required execution contract
before implementing and promoting an authored program. No SDK defaults or
physical images change here.

## Parallel voice input, separate serial interfaces

The original S-760 service notes, printed page 19, draw parallel connections
between IC29 WO pins and IC30 WB pins. IC30 separately exposes SDI/SDO and
SCK pins. Therefore calling IC29-to-IC30 voice transfer a serial sample stream
is incorrect. The schematic does not establish the internal capture control,
operand width, or a mapping from instruction bit 1 to these bus wires.
The source identity is retained in the evidence JSON.

## Rejected single-latch interpretation

Assume a circular 192-slot schedule; bit-1 positions update one held voice
sample; an operation uses the latest strobe at or before its slot minus a
fixed delay. Each voice must use one sample on both sides, distinct from the
other 23 voices. Searching all 192 delays yields **no solution**. Only delays
1 and 97 keep all stereo pairs together, but each assigns only 22 distinct
samples to the 24 voices. This rejects this particular model, not the
candidate schedule period or every possible bit-1 role.

A broader variant allows instruction bit 2 to select between two fixed taps
of a circular 24-sample FIFO. All 4,608 combinations of delay and relative
tap offset likewise yield no solution. Multiple independently controlled
latches, other selector fields, different issue alignment and other meanings
of bit 1 remain possible. Do not expand a failed hypothesis into guessed
hardware opcodes.

The implementation checks synthetic valid single-latch and two-tap examples,
wraparound, and a duplicate-voice negative control before rejecting the pinned
original schedule. Together with existing math/pan/structure checks, **32 tests
pass**. These are constraints on a proposed execution model, not new hardware
observations.

Reproduce:

```powershell
python -m pytest tests/toolchain/test_mixer_schedule_constraints.py tests/toolchain/test_mixer_pan.py tests/toolchain/test_mixer_math.py tests/toolchain/test_mixer_program_contract.py -q
```

[Compact evidence](../../condensed/validation/s760-mixer-schedule-constraints-2026-10-29.json).

## Remaining step-1 gate

Recover separate multiplier and accumulator source selection and their timing;
explain the repeated EQ sequence with its independently established coefficient
bindings; identify state updates and necessary precision/limiting behavior.
The parallel input and failed latch models are constraints for that work.
Do not advance to SDK promotion or final acceptance merely because a static
program can be regenerated. The five closure steps remain ordered.


## Alternative control search across output modes

An independent bounded search examines each polarity of low-word bits 0-8
as a possible latch enable, with all 192 fixed delays, in all three original
output-assignment templates. Three predicates survive every template:
bit 0 clear, bit 5 set, and bit 6 set; each permits delay 0 or 1.
These are alternative hypotheses, not three decoded instructions. The
proposed bit-1 strobe remains rejected by this model.

At delay zero they predict different capture slots for 15 voices. For example,
voice 14's left operation is slot154: bit0-clear predicts capture at152,
whereas bit5-set and bit6-set predict153. Voice1 at46 distinguishes bit6:
the first two predict45 and bit6 predicts44. This identifies concrete
observations needed to distinguish the hypotheses. No such input-bus timing
measurement has been made. Successful playback and steady-state gain alone
do not select among these schedules.

Reproduce with `python docs/firmware/os/observers/audit-mixer-input-hypotheses.py`.
[Evidence](../../condensed/validation/s760-mixer-input-hypotheses-2026-10-29.json).
The six schedule-constraint tests pass, including source corruption rejection.
The search is intentionally bounded to single-bit predicates and a held-input
model; it neither proves that a survivor is real nor excludes other datapaths.


## Arithmetic candidate: independent equations and negative controls

The experimental `compiler/s760_mixer_execution_candidate.py` now explains
all ten EQ schedules, both DC-blocking schedules, eight bus copies/clears and
48 voice accumulation pairs with a caller-supplied parallel operand.
This is a bounded arithmetic hypothesis, not a qualified IC30 emulator.

The candidate uses a retained RAM operand, two accumulators A/B, and a
writeback queue two slots long. Bits 5–6 select the addend (RAM, B, old A,
zero); bit 8 saves old A into B; bit 3 forwards old A into the retained
operand. Bit 0 selects the explicitly supplied parallel operand. These
assignments explain the checked schedules but are not independently observed
silicon opcodes. Bits 1, 2, 4, 7 and 9–15 remain uninterpreted, as do coefficient
bit 15, numeric precision, rounding, saturation and external I/O timing.

For each EQ section the three state cells behave as previous raw input X,
previous high-shelf output H, and previous final output Y. The independent
oracle is:

```
H = high_b0 * X + high_b1 * previous_X + high_c * previous_H
Y = low_b0 * H + low_b1 * previous_H + low_c * previous_Y
```

The interleaved instruction schedule reproduces these equations for 300
arbitrary signed rational input/state/coefficient combinations across ten
sections. A 64-sample impulse/silence/step/alternating sequence checks persistent
state. Removing the B save or A forwarding, changing the add source, or using
one-/three-slot writeback all cause the independent oracle to disagree.
Ten additional complex frequency-response comparisons use authored non-neutral
shelf coefficients and check both phase and magnitude after settling. They
agree within 1e-10 with the independent analytic cascade. This does not qualify
those newly authored settings on physical hardware.

Both DC sections reproduce
`Y = (2047/2048)*(X-previous_X) + (2046/2048)*previous_Y`.
All eight copy/clear sequences fit a coefficient acting on the preceding
retained RAM read; this explains the apparently nonzero first clear coefficient.
Voice tests deliberately supply the external operand: they establish no capture
strobe or sample-hold timing.

Combined arithmetic, scheduling, coefficient, pan and structure suite: **63
passed**, no skips. Reproduce by adding
`tests/toolchain/test_mixer_execution_candidate.py` to the command above.
[Source identities and scope](../../condensed/validation/s760-mixer-execution-candidate-2026-10-29.json).

The next gate is a whole-frame model with independently constrained input/output
selection and numeric limits. No SDK defaults, physical disk images or task
completion checkboxes changed for this candidate.


## Whole-frame review: operand issue and deferred voices

The original candidate is insufficient for a whole frame: with parallel input
zero, changing monitor coefficients at118/122 has no effect despite nonzero
input filter states. The retained historical candidate and its reproducible
counterexample are in the
[execution comparison](../../condensed/validation/s760-mixer-execution-physical-comparison-2026-10-29.json).
That same audit executes the EQ slices against the sixteen saved MIX1 physical
gain observations: maximum residual0.024835dB. This reuses the earlier capture,
not a new hardware pass, and cannot establish fixed-point precision.

A separate `PipelinedOperandCandidate` selects the next multiplier operand at
the preceding slot: selector0 uses the caller-supplied parallel bus, selector1
the retained RAM read, selector3 old A. This intermediate version rejected selector2 and bit4; the subsequent whole-frame refinement below supersedes that limitation. The proposed RAM-read latch still gates on
bit0 clear; it is not a complete decoded rule. This candidate retains all ten
EQ, both DC, bus-copy, transient and frequency-response checks. It additionally
models monitor output as main EQ output plus level times DC-filtered input,
while keeping the separate recording gain outputs unchanged. That monitor
relationship is a static candidate, not a new physical measurement.

Four voice operations reveal deferred inputs:

| Zero-based voice | Primary slots | Scratch cell | Store slot | Parallel issue slot |
|---|---|---|---|---|
|12|163,164|1C|139|136|
|13|172,173|1D|148|145|

The unity copies into these cells and the later retained reads are checked
separately with changing external inputs. Other44 operations select the
parallel bus at the preceding slot. All48 primary products fit; this does
not claim full execution of intervening unresolved output operations.
The old description of1C/1D as auxiliary bus sums is superseded by this
better-fitting deferred-voice hypothesis.

With those two storage paths included, the bit1 held-input hypothesis can
assign24 distinct samples and preserve all stereo pairs. The exhaustive
192-delay search leaves delays0 and96 at operand issue time; absolute
half-frame phase remains unresolved. A duplicate scratch-source mutation
fails. This does not invalidate the previous rejection of the simpler model:
that model omitted the two storage paths. See
[deferred-voice audit](../../condensed/validation/s760-mixer-deferred-voices-2026-10-29.json).

The combined suite now has100 passing tests, no skips. Remaining step1 work:
resolve selector2, serial input/output and numeric limits; then test the whole
output-assignment matrix. Neither candidate is suitable for SDK promotion yet.


## Whole-frame refinement: separate RAM latches and output assignment

Further testing separates two RAM read latches. Bit0 selects which receives
the current read: clear updates the multiply-read latch; set updates the
add-read latch. Add source0 uses the latter retained value. This distinction
was invisible in the initial EQ slices but is required by the output matrix.
Next-operand selector2 uses old B (before the current bit8 save); selector3
uses old A. The monitor and deferred-voice results remain intact.

With output EQ bus amplitudes1,2,4,8,16,32,64,128, the three original templates
produce pre-booster cells12..19 as follows:

|Template|Eight candidate outputs|
|---|---|
|C/D (0)|1,2,4,8,16,32,64,128|
|A/B (1)|17,34,68,136,17,34,68,136|
|MIX (2)|85,170,4,8,0,0,64,128|

These are internal-cell transfer relationships, not a new physical jack test.
The bit4 serial-input operation now requires an explicit caller-supplied value
keyed by source selector; omitted values fail before state mutation. Electrical
serial decoding and analog/digital pin selection are not supplied by the model.

Whole-frame tests run eight192-slot frames with24 distinct small input values,
per-voice left/right gains1/4 and3/4, routing across all four stereo buses and
silent explicit serial inputs. The independent expected results sum voice
amplitudes by destination, then apply the matrix above. All three modes agree
exactly. Disabling a deferred store or delaying bus changes one slot causes
all three modes to disagree. This validates the candidate under the declared
bus phase, not the actual IC29 bus phase.

Nonzero low-word bits9..10 coincide with candidate retired products at the
following slots:190/95 main L/R,191/96 second L/R,31/128 third L/R,
32/129 fourth L/R,33/97 recording L/R. All eight playback paths reflect8x
booster coefficients in the complete-frame tests. This is a schedule
correlation; electrical serial-clock/pin behavior remains unmeasured.

Current combined suite:110 passed, no skips. The remaining numeric questions
are coefficient bit15, control bit7, widths, rounding and overflow/limiting.
MIX1 had no clipped samples, so its saved gains cannot establish clipping
behavior. No fixed-point chip model, authored SDK program, new disk or task25
closure is claimed. Preserve the physically passing baseline until a supported
authored implementation is independently qualified.

## Numeric identifiability check (2026-10-29)

The saved sixteen EQ gain observations cannot distinguish even widely different
numerical policies. Quantizing each first-order filter output/state to signed
Q15 or Q23, using floor or nearest-even rounding, gives maximum errors of
0.026937, 0.021010, 0.024840 and 0.024811 dB respectively. All fit the existing
0.1 dB gate. The assumed internal amplitude is 1/32; it is an experimental
choice, not a calibrated IC30 level. These alternatives are mathematical
counterexamples to identifiability, not recovered chip implementations.

Observer: `observers/audit-mixer-numeric-identifiability.py`; machine-readable
result: `docs/condensed/validation/s760-mixer-numeric-identifiability-2026-10-29.json`.
Independent signed-boundary tests distinguish saturation from wrap and floor
from nearest-even. The combined focused suite passes 116 tests, with no skips.

Do not repeat the saved low-level EQ gain campaign to choose these policies.
The next useful discriminator must vary internal headroom while attenuating
the output, so ADC clipping cannot masquerade as internal clipping. Compare a
direct attenuated reference with gain-then-attenuation at matched final level;
include multiple input levels and signed waveform samples. Control-bit7 and
coefficient-bit15 changes need paired baseline cases with all other settings
identical, complete restoration checks, and raw PCM. Exact accumulator width
must remain unknown unless those observations actually distinguish it.

Static inspection of the pinned initial coefficient image finds no bit15-set
words. This does not establish that runtime producers never set it. Before
adding a physical case, establish whether the supported authored controls need
that flag; unused silicon features are not new acceptance requirements.


2026-10-29 NUM1 physical return:25 cases/252 records; both decoders agree,
all preservation checks pass. Four authored shelves match eight fundamental
gains within0.002717dB. Bit15 pair differences <=0.001718dB are smaller than
baseline repeat variation. Matched-output headroom tests show nonlinear changes
at intermediate levels and nonmonotonic unity output: preserve raw PCM as an
arithmetic constraint, not a pass or proof of a particular overflow rule.
See docs/hardware/mixer-numeric-physical-2026-10-29.md. Next: sample-level
candidate comparison against this saved capture; no repeat disk needed for EQ.
Task25/step1 remain open; no SDK defaults promoted. Classified inventories not
regenerated:OS7.53%,ROM80.19%,both+0.00pp; overall completion unquantified.


2026-10-29 BUG-301 correction: NUM1 source_divisor returned unsigned, so C
converted negative sine words to unsigned before division. Actual native
wave-armed witnesses reproduce the corrupt stimuli; headroom/clean-sine
qualification from NUM1 is withdrawn. Signed divisor in NUM2 now passes all25
uploaded-wave comparisons and the same oracle rejects NUM1. Full native run252
records, guards/restoration, bus audit, cancel/write-protection pass. Frozen
compiler/dist/s760-mixer-numeric2-20261029; delivered K:/S760NUM2.IMG with hash
1cf7d7dbae5c320308459f739977131352845a1fe5a235e995e0ae580774f23d.
Next: corrected physical return. This is a diagnostic source defect, not a
compiler-codegen or established IC30 overflow defect. Task25 remains open.


2026-10-29 corrected NUM2 return, task25.3.5.6.3.4: all25 cases/252 records
verified by two decoders;690 frozen files match; only owned journal sectors
changed and all preservation checks pass. Four authored shelves/eight tone
gains differ from prediction by <=0.030523dB. Matched-output headroom pairs
agree within0.051653dB. Bit15 differences<=0.019011dB are below baseline repeat
variation0.021759dB.91 focused regression checks pass, including rejection of
NUM1 as invalid stimulus. Evidence:docs/hardware/mixer-numeric2-physical-2026-10-29.md.
Generated settings are bounded physically qualified in the private program;
no overflow boundary, exact rounding/width or universal bit15 meaning inferred.
NUM1 nonlinear interpretation withdrawn (BUG-301); no rerun needed. Next remains
supported authored instruction-program semantics/implementation, then ordinary
SDK defaults and combined acceptance. Parent25 remains open. Classified-byte
inventory unchanged:OS7.53%,ROM80.19%,both+0.00pp; overall completion unquantified.


### 2026-10-29 authored EQ kernel construction

Task25.3.5.6.3 now has a firmware-independent instruction builder in
`compiler/s760_mixer_program.py`. Explicit operand/addend selectors, IRAM bounds,
nonaliasing state, stable coefficient feedback and opaque-control field separation
are enforced. The authored ten-slot shelving kernel primes its operand latch and
schedules all three state stores for two-slot retirement. It uses no original
program or coefficient arrays. Bit7 retains the observed EQ operation-class
values without claiming a decoded arithmetic meaning; frame clocks and serial
IO are deliberately not supplied by this standalone kernel.

Independent persistent recurrences cover 200 samples at each of two unrelated
RAM layouts with poisoned incoming pipeline state and untouched-cell checks.
Four NUM2 coefficient settings also pass impulse recurrences. Wrong source,
missing B-latch and misplaced retirement stores are rejected with non-neutral
coefficients. The first negative-control draft used neutral coefficients that
masked the missing latch; that test was corrected before acceptance.

Verification: `python -m pytest tests/toolchain/test_mixer_program.py
 tests/toolchain/test_mixer_execution_candidate.py tests/toolchain/test_mixer_math.py
 tests/toolchain/test_mixer_numeric_campaign.py tests/toolchain/test_mixer_numeric_return.py
 -q --tb=short -o cache_dir=temp/work/mixer-program-cache`: **111 passed**, no skips.
This verifies generation against the bounded dataflow candidate and independent
filter equations, not the silicon interpretation of changed instruction words.
NUM2's physical coefficient qualification remains separate. No BSP default or
physical image changed. Next: integrate kernel scheduling with voice accumulation,
bus copy/clear and supported frame IO, preserving explicit unresolved control
constraints before hardware delivery. Parent25 and25.3.5.6.3 remain open.


### 2026-10-29 authored voice accumulation

Task25.3.5.6.3 continuation: `voice_accumulation_kernel` in
compiler/s760_mixer_program.py generates stereo accumulation for one to24
stored voice samples. Three issue slots per voice overlap delayed stores with
following reads; two drain slots complete the final writes (74 slots for24
voices). Sources cannot alias destination buses, stereo destinations must
be distinct, and invalid IRAM/coefficient fields are rejected. Existing bus
contents accumulate rather than being implicitly cleared.

Independent matrix tests exercise1/2/24 voices, four stereo bus pairs, crossed
routing, nonuniform gains, signed samples, repeated accumulation and preservation
of every unrelated IRAM cell. Wrong-bus, lost-source and missing-store mutations
are rejected. Combined authored/candidate/math/numeric regression command:
`python -m pytest tests/toolchain/test_mixer_program.py
 tests/toolchain/test_mixer_execution_candidate.py tests/toolchain/test_mixer_math.py
 tests/toolchain/test_mixer_numeric_campaign.py tests/toolchain/test_mixer_numeric_return.py
 -q --tb=short -o cache_dir=temp/work/mixer-program-cache`:126 passed, no skips.

This is a generated arithmetic kernel, not a complete192-slot frame. It assumes
voice samples already reside in IRAM and does not establish incoming parallel
bus phase or allocate acquisition slots. The74-slot result must not be counted
as the complete voice-I/O cost. Next required integration is acquisition timing,
bus copy/clear and EQ/output scheduling within the frame; no SDK-default change
or physical test image is qualified by these model checks. Task25 remains open.


### 2026-10-29 combined authored arithmetic schedule

Task25.3.5.6.3: `copy_clear_kernel` snapshots eight accumulation buses and
clears them in19 slots, including retirement drains. `shelving_bank` merges
the next section's priming read into the previous section's final-store slot:
ten independent sections use91 rather than100 slots. No store is discarded;
source/state aliasing is rejected. Both generators have no firmware dependency.

A persistent combined run executes24 independently routed/gained signed voices,
bus snapshot/clear and all ten non-neutral two-shelf sections against separate
matrix/filter equations. It verifies all30 filter states and cleared/snapshotted
buses over20 iterations. Separate tests check40 iterations of relocated fused
sections, complete unrelated-RAM preservation, and rejected lost-prime/lost-clear
mutations. Combined regression command:
`python -m pytest tests/toolchain/test_mixer_program.py
 tests/toolchain/test_mixer_execution_candidate.py tests/toolchain/test_mixer_math.py
 tests/toolchain/test_mixer_numeric_campaign.py tests/toolchain/test_mixer_numeric_return.py
 -q --tb=short -o cache_dir=temp/work/mixer-program-cache`:134 passed, no skips.

Measured generated slot budget is74 voice +19 bus transfer +91 EQ =184.
This assumes preloaded voice samples and two supplied input samples. It excludes
voice acquisition, DC filtering, assignment/monitor/gain and serial output work;
therefore it is NOT a complete192-slot program and must not be uploaded as one.
The integration establishes arithmetic composition, not a new physical result.
Next required work is interleaving independent operations across these kernels
with the observed input/output schedule rather than concatenating them or
silently dropping required audio paths. No SDK defaults or hardware images
changed;25.3.5.6.3 and25 remain open. Classified-byte inventories unchanged
(OS7.53%, ROM80.19%; no regeneration, both+0.00pp).


### 2026-10-29 EQ/voice co-issue and frame epochs

Task25.3.5.6.3: authored `shelving_voice_bank` now shares each shelf's two
arithmetic drain slots with a stored voice's stereo multiplies. EQ state stores
still retire at their original two-slot latency. Voice stores overlap the next
section's priming read and first calculation; conflicting stores are rejected.
N sections/voices cost10*N+2 slots, including the final drains. Sources/buses
cannot alias EQ inputs or states. No unknown control-bit semantics are added.

Independent equations verify1/2/10 co-issued sections over40 iterations, with
poisoned inherited arithmetic state and full unrelated-RAM preservation. Three
mutants (lost voice prime, voice store, EQ store) reject. A separate40-frame
combined test covers all24 voices and ten shelves: snapshot/clear first,
remaining14 voices, then ten co-issued voices/shelves. EQ uses the complete
previous bus accumulation, while current contributions form the next epoch.
Independent sums and all30 filter state words match every frame.

Generated arithmetic cost falls from184 to165 slots (19 snapshot/clear,
44 remaining voices,102 co-issued EQ/voices). This includes a declared one-frame
bus snapshot dependency and preloaded voice/input samples. It still excludes
acquisition, DC filtering, monitor/assignment/gain and electrical serial timing;
27 remaining slots do not by themselves establish that the whole hardware
schedule fits. Next integration must place those operations with their real
input/output deadlines rather than treating stored samples as free acquisition.

Combined authored/candidate/math/numeric regression command from the preceding
entry:141 passed, no skips. No firmware arrays, hardware image or SDK defaults
changed. Model arithmetic success is not physical instruction qualification.
Task25.3.5.6.3 and25 remain open. Classified-byte inventories not regenerated:
OS7.53%, ROM80.19%, both+0.00pp; overall semantic completion unquantified.


### 2026-10-29 DC blockers and output deadlines

Task25.3.5.6.3: authored `dc_block_bank` computes both independent DC blockers
in12 slots, preserving the recovered recurrence2047/2048*(x-xprev) +
2046/2048*yprev and overlapping only independent reads/calculations with
retired stores. `gain_bank` supplies bounded independent transfers with explicit
retirement slots.100 iterations of both DC recurrences, unrelated-RAM checks,
ten nonuniform/signed/muted gain transfers and lost-store controls pass.

A contiguous output-gain bank cannot match the observed separated port-event
slots under any circular rotation. `gain_event_requirements` therefore supplies
partial read/operand/multiply constraints at retirement-3 and retirement-2,
including modulo-frame wrap. Unspecified fields are left available to other
operations; it emits neither padding nor a complete uploadable program. Twelve
deadlines (ten observed stored-program events plus two boundary controls) pass
with randomized unrelated arithmetic in unspecified fields across three frames.
Duplicate retirement demands reject. This checks the candidate pipeline, not
electrical port selection or serial clock qualification.

Regression command from preceding entries:148 passed, no skips. Both DC blockers
and ten contiguous gains would bring the prior165-slot arithmetic total to190,
but that is NOT a complete frame: acquisition, assignment/monitor and separated
port deadlines still need scheduling. No claim that this total fits the real
hardware contract. Next: combine these per-field deadlines with voice acquisition
and EQ/mixing constraints, rejecting collisions before emitting a candidate.
No SDK default or test disk changed;25 remains open. Classified-byte inventory
unchanged/not regenerated:OS7.53%,ROM80.19%,both+0.00pp.


### 2026-10-30 acquisition and output constraint integration

Task25.3.5.6.3: `merge_requirements` combines partial instruction fields
atomically and reports slot/field conflicts instead of overwriting them.
`acquisition_requirements` separates parallel issue, unity multiplication and
three-slot-later RAM store. `schedule_acquisitions` uses bounded backtracking
inside explicitly supplied cyclic input-valid windows; duplicate destinations,
unsatisfiable windows and search exhaustion reject without emitting a partial
frame. This is conditional scheduling, not recovered electrical phase.

The24 held-input windows from the existing candidate can coexist with all ten
observed stored-program output events. Some captures move from window starts
to avoid output operand conflicts. A four-frame test uses distinct signed,
frame-varying parallel values, randomized unrelated instruction fields and
independent output-gain expectations: all24 stored samples and all ten output
retirements match, including wrapping stores, with unrelated RAM preserved.
Atomic conflict, impossible-capacity, bounded-search and forced-backtracking
controls pass. Reserved requirements remain unchanged by failed/admitted work.

The arithmetic blocks are NOT yet admitted into this combined schedule; valid
acquisition/output occupancy alone does not resolve filter dependencies or
sample epochs. Absolute upstream phase remains a hypothesis. No padding,
complete program upload, SDK-default change or hardware test disk is emitted.
Next: assign the arithmetic operations to remaining compatible fields and
validate their sample/state dependencies against this timetable.

Combined test command from preceding entries:152 passed, no skips. Task25 and
25.3.5.6.3 remain open. Classified-byte inventory not regenerated:OS7.53%,
ROM80.19%,both+0.00pp; overall semantic completion unquantified.


### 2026-10-30 live voice arithmetic with output constraints

Task25.3.5.6.3: `parallel_voice_requirements` issues stereo MACs directly
from a held parallel sample, requiring both operand-issue slots inside the
same explicitly supplied input window. `schedule_parallel_voices` places all
24 around the ten output requirements without an intermediate per-voice RAM
copy. This is conditional on the existing input-window hypothesis; no absolute
IC29 phase or electrical behavior is promoted to fact.

`check_bus_dependencies` separately rejects duplicate bus reads, wrong latency,
and another read before the prior two-slot write retires. A same-slot read/write
is rejected because the candidate reads before retiring writes. A negative
control demonstrates field-compatible operations that still violate this
bus dependency, including cyclic frame boundaries.

Five modeled frames exercise24 changing signed voices, nonuniform stereo gains,
four bus pairs and ten output deadlines. Independent per-voice increments match
every retired bus update; unrelated RAM and output-gain results remain intact.
Cold bus/pipeline state starts at zero, matching the explicit startup contract;
it does not claim safe mid-frame entry with arbitrary pending results. The
output sources remain independent fixtures here: EQ/monitor/assignment dataflow
has NOT yet been joined to those output deadlines.

Combined authored/candidate/math/numeric tests:159 passed, no skips. Next is
placing EQ, snapshot/clear, DC and assignment/monitor operations around this
live-voice schedule and validating full sample epochs. No SDK defaults or
hardware image changed.25.3.5.6.3 and25 remain open. Classified-byte inventory
not regenerated:OS7.53%,ROM80.19%,both+0.00pp.


### 2026-10-30 sparse EQ admission with live voices and output deadlines

Task25.3.5.6.3: `shelving_requirements` exposes only fields required by the
filter recurrence. It retains the otherwise easy-to-miss B-latch hold at+6
until the low-band operation at+7, and releases the final store slots for
independent arithmetic. `place_shelves_with_live_voices` deterministically
tries starts and re-solves live voice placement after each admitted section.
Failure is explicitly a first-fit/search limit, not proof no schedule exists.

All ten non-neutral shelf sections coexist with24 live voices and ten output
deadlines. A six-frame independent observer checks every RAM cell, all filter
state updates, stereo voice increments and actual EQ-result-to-output gains.
The output oracle samples state at the declared read slot before any same-slot
write, so it distinguishes current/prior filter results. Unspecified fields
carry randomized unrelated operations. No original program array is used.

Boundary: EQ input cells are still supplied independent changing test stimuli;
voice accumulation has not yet been connected through snapshot/clear to EQ.
DC and monitor/assignment operations also remain outside this timetable. This
is stronger combined arithmetic/epoch evidence, not an uploadable complete
profile. Next: admit snapshot/clear with bus read/write exclusion intervals,
then DC and monitor/routing, and rerun full input-to-output equations.

Combined authored/candidate/math/numeric tests:160 passed, no skips. No SDK
default or disk image changed;25.3.5.6.3 and25 remain open. Classified-byte
inventory not regenerated:OS7.53%,ROM80.19%,both+0.00pp.


### 2026-10-30 — Snapshot/clear admission fences (25.3.5.6.3)

Added authored sparse bus snapshot/copy/clear requirements and cyclic exclusion
checks to live-voice scheduling. A voice bus read from snapshot-2 through
snapshot+4 inclusive is rejected: reads occur before writes, so those updates
would either miss the snapshot or be discarded by its clear. The shelf placer
propagates these fences when re-solving voice placements.

Independent five-frame contribution accounting verifies live stereo additions,
snapshot retirement and clearing. Boundary tests include frame wrap; a solver
negative control rejects an otherwise field-compatible lost update and verifies
moving the issue to the first legal slot. Combined authored/candidate/math/
numeric regression command:165 passed, no skips.

This verifies the transfer primitive and admission guard, not the complete
24-voice/ten-EQ/ten-output schedule with all eight transfers admitted. That
combined placement and input-to-output oracle remain next, followed by DC,
monitor/assignment and hardware qualification. No SDK default or test disk was
changed. Task25 and25.3.5.6.3 remain open.


### 2026-10-30 — Connected live buses through EQ/output (25.3.5.6.3)

`place_bus_transfers_with_shelves` now admits all eight authored snapshot/clear
transfers alongside24 held-input voices, ten shelves and ten output deadlines,
re-solving voice placements with cyclic bus fences. For the tested routing,
snapshot slots/buses are20/0,22/1,87/2,117/3,123/4,140/5,142/6,147/7.
These are independently timed bus epochs, not a simultaneous frame snapshot.
Placement is deterministic first-fit; failure is not an impossibility proof.

The integration oracle no longer injects the eight output-EQ source cells in
the connected case. It independently accounts voice contributions, snapshots,
clears, shelf recurrences and output reads over six frames, checking all RAM
cells and output retirements under three randomized unused-field fillings.
Shelf input is observed at its actual read slot (+4), and the observer rejects
colliding expected stores. Nonzero voice-derived EQ results are required.
The two input-EQ sources remain external stimuli pending DC/input integration.

Validation: authored/candidate/math/numeric suite170 passed, no skips. This is
conditional arithmetic/scheduling evidence, not electrical clock or precision
qualification. DC/input, monitor/assignment, complete program controls and SDK
integration remain before hardware acceptance.25.3.5.6.3 and25 remain open;
no hardware image or ordinary SDK defaults changed.


### 2026-10-30 — DC filters connected to input EQ/output (25.3.5.6.3)

Added sparse authored DC-block requirements and deterministic admission while
re-solving live voices against existing bus fences. Both channels fit at149
and156 in the tested192-slot candidate timetable alongside24 voices, eight
snapshot/clear transfers, ten EQ sections and ten output deadlines. The
recurrence is y=(2047/2048)*(x-xprev)+(2046/2048)*yprev; state stores retire
at+5/+6. No original microcode array is used.

The combined observer now supplies changing unfiltered inputs in cells90/91,
independently computes DC recurrence/state and follows results through input
EQ and output reads. It no longer injects cells95/97 in this case. Six frames
and three randomized unused-field fillings check all RAM and output retirement
values against independent equations. Authored/candidate/math/numeric suite:
173 passed, no skips.

Scope remains conditional on the candidate arithmetic pipeline: physical serial
input acquisition/clock controls, monitor/output assignment and numeric width
still need qualification. This does not establish a full uploadable program.
Next: monitor/assignment and input-port constraints.25.3.5.6.3 and25 remain
open; no SDK default or hardware image changed.


### 2026-10-30 — Authored assignment and explicit monitor arithmetic (25.3.5.6.3)

Added assignment_rows for the candidate identity, A/B and MIX matrices and
weighted_sum_requirements for sparse weighted summation, including explicit
zero rows. A/B pairs buses0+4 through3+7 and repeats the four sums; MIX sums
even/odd buses into the first pair, retains2/3/6/7 and zeros4/5. This describes
candidate template matrices, not all original OS output-mode behavior.

Independent channel equations verify all eight outputs for each matrix with
explicit first-pair monitor additions at zero, quarter and unity gain. Tests
randomize unrelated fields, wrap the192-slot boundary, require preservation of
sources, and reject destination aliasing/unknown modes. Combined authored/
candidate/math/numeric regression suite:183 passed, no skips.

These primitives are not yet admitted into the full voice/transfer/DC/EQ/output
timetable. Monitor source tap and0..127 control mapping are not inferred from
weighted addition; serial/clock controls also remain unqualified. Next work is
joint routing placement and correct source epochs, then hardware-port and SDK
integration.25.3.5.6.3 and25 remain open. No new disk or SDK default changed.


### 2026-10-30 — MIX routing at output deadlines (25.3.5.6.3)

Added routed_output_requirements: weighted sums retire directly at explicit
output deadlines without writing a scratch cell. Invalid/duplicate deadlines
and instruction conflicts are rejected. Full combined integration now covers
identity and MIX with24 live voices, eight fenced transfers, ten shelves,
both DC filters and ten deadlines. Independent output equations accumulate
sources at each actual read epoch; zero MIX rows must retire zero. Six frames
and three randomized unused-field fillings exercise the connected pipeline.

Direct A/B sums conflict at adjacent output deadlines (slot187 requires two
different reads). A negative control preserves this rejection. This is a limit
of direct evaluation, not the chip: A/B needs earlier sums stored in scratch
RAM. Precomputed A/B and monitor placement remain next, including source epochs;
monitor control mapping and physical serial controls remain unqualified.

Combined authored/candidate/math/numeric regressions:193 passed, no skips.
Task25.3.5.6.3 and25 remain open. No hardware image or SDK defaults changed.


### 2026-10-30 — A/B sums admitted through scratch RAM (25.3.5.6.3)

Added place_sums_with_live_voices to place independent weighted sums while
re-solving the24 live voice windows against existing bus fences. Duplicate
scratch destinations and implicit cross-sum dependencies are rejected.
The four A/B pair sums now use cells80..83; eight output deadlines read the
appropriate scratch cell with their own gain. This avoids the previously
observed conflicting direct-read requirements at adjacent serial deadlines.

Combined integration covers A/B alongside identity and MIX, including the
fully connected voice/snapshot/DC/ten-EQ/ten-output case. The independent
observer samples each sum operand at its actual read epoch, queues its store,
and computes outputs from actual scratch contents before same-slot writes.
Six frames and three unused-field randomizations pass, including previous-frame
scratch values. This checks the selected schedule's latency, not simultaneous
source snapshots or hardware-equivalent output latency.203 combined authored/
candidate/math/numeric tests passed with no skips.

Monitor placement, qualified monitor tap/control mapping, physical serial
controls, numerical width and complete SDK/hardware acceptance remain.25 and
25.3.5.6.3 stay open; no hardware disk or SDK defaults changed.


### 2026-10-30 — Stereo monitor admitted into combined schedule (25.3.5.6.3)

Added monitor_sums: an explicit stereo input tap and encoded gain are mixed
into the first output pair using scratch84/85; other assignment rows remain
unchanged. Aliased scratch and unencoded gain inputs are rejected. The caller
must supply the tap; this API does not infer the original monitor signal path
or convert0..127 control values.

Combined equation observers cover identity/MIX/A-B with monitor gain1/4,
including the fully connected24-voice, eight-transfer, two-DC, ten-EQ and ten
output timetable. A/B scratch producers and monitor sums are placed in
separate explicit scheduling phases, with reads observed at their actual
cyclic epochs. Six frames and three randomized unused-field fillings are
checked. Monitor-off/unity arithmetic remains covered by existing isolated
channel equations. No physical serial capture, clock or exact arithmetic-width
qualification is inferred. No SDK defaults or disk image changed.

Next: bind the monitor and serial input/output requirements to evidence-backed
hardware contracts, then generate/validate the complete authored upload and
ordinary SDK acceptance image.25.3.5.6.3 and25 remain open.

Validation: combined authored/candidate/math/numeric regressions231 passed,
no skips (123.32 seconds).


### 2026-10-30 — Monitor topology correction from original-program basis checks

BUG-302: the preceding combined monitor placement uses an explicitly chosen
post-EQ/post-assignment tap and must NOT count as original-program monitor
acceptance. Original-program candidate slices113..181, across all three
assignment templates, distinguish DC cells95/97 from input-EQ cells124/127.
Unit DC input reaches0/1 in identity and MIX, but0+4 /1+5 in A/B. Unit input-EQ
state contributes nothing to monitor outputs. This establishes candidate
monitor-before-assignment topology; it is not a physical isolation measurement.

Added pre_assignment_monitor_plan with explicit DC inputs and scratch cells.
Twelve basis/template tests compare the pinned original-program candidate
against independent expected output vectors and independently evaluate the
authored plan. Focused monitor checks:13 passed,76 deselected. This is not a
full-suite rerun or full-schedule qualification of the corrected topology.

Next: replace the experimental combined fixture with the pre-assignment plan,
place monitor producers and assignment consumers with correct epochs, and
close BUG-302 only after that passes. Then return to serial/clock qualification.
Task25 remains open; no SDK or hardware-image behavior changed.


### 2026-10-30 — Combined schedule migrated to pre-assignment DC monitor

The combined authored integration now uses pre_assignment_monitor_plan with
DC outputs95/97. Monitor producers are admitted before A/B scratch consumers;
all cyclic read/store epochs remain independently observed, including reads
of prior-frame values. Recording outputs still use separate input EQ results.
The old post-EQ/post-assignment combined fixture has been replaced, not merely
supplemented. Identity, MIX and A/B monitor cases fit with both DC filters,
eight bus transfers,24 voices, ten shelves and ten output deadlines.

This resolves the BUG-302 integration-fixture topology mismatch subject to the
recorded regression result. Original-program basis checks remain a static
candidate comparison, not physical isolation proof. Exact physical latency,
serial/clock controls, arithmetic width and complete SDK/hardware qualification
remain open under25.3.5.6.3. No SDK defaults or test disk changed.

Validation:243 authored/candidate/math/numeric tests passed, no skips
(124.02 seconds). BUG-302 marked FIXED for the fixture mismatch; task25 stays open.


### 2026-10-30 — Explicit serial acquisition in combined candidate schedule

Added serial_input_requirements with explicit selector1/2 and caller-owned
control bits. It rejects disabled serial selection and invalid selectors.
Candidate samples are selected at issue, unity-scaled at+1 and stored at+3;
standalone tests distinguish the serial value from parallel input and later
serial values, including frame wrap. No pin protocol is inferred.

The connected integration fixture now reserves issue31/127 into cells90/91
and feeds explicit serial samples to the interpreter. It no longer injects
those RAM cells directly. All six routing/monitor combinations fit with both
DC channels, eight transfers, ten EQ sections and output deadlines. The
independent observer follows serial retirement through the corrected DC
monitor-before-assignment path and input EQ recording outputs.

Controls0x90 in these tests are explicit candidate-fixture controls, not a
qualified hardware default. Frame bits14/15 and bit1 remain static correlations;
192 remains a candidate period, and uploaded slots192..199 cannot yet be
invented as NOPs. The arithmetic schedule alone therefore still cannot generate
a qualified hardware upload. Next: resolve/preserve the actual electrical
control requirements and tail behavior through firmware/hardware evidence.
Task25 stays open; no SDK defaults or disk image changed.

Validation:250 combined authored/candidate/math/numeric regressions passed,
no skips (119.72 seconds).


### 2026-10-30 — Generated static I/O control pattern

Added compiler/s760_mixer_io_candidate.py, generating192 slots from half-frame
spans and event positions rather than copying an instruction array. Its mask
C602 covers bits14/15,9/10 and1. The pinned original matches every generated
masked slot. Output tags1 appear at31/95/128/190, tags2 at32/96/129/191 and
tags3 at33/97. Tag0 also occurs on non-output operations, so the two bits alone
do not identify every output event. Bits11..13 are zero across all200 words.

The eight tail words are808000E4. Their repetition is not NOP evidence; they
would still affect candidate arithmetic latches if executed. Pattern checking
explicitly reports electrical semantics and tail execution unqualified, and
does not silently validate bit7 or the tail. Eight single-bit perturbations
are rejected at their exact slots. Static I/O plus existing program-contract
checks:24 passed, no skips. No full arithmetic-suite rerun needed for this
isolated pattern module.

This narrows the unresolved upload boundary but does not resolve it: bit7,
execution period/tail control and electrical input/output meaning still need
evidence. The generated pattern is not wired into a hardware upload or SDK
startup.25.3.5.6.3 and25 remain open; no new disk image.


### 2026-10-30 — Bit7 and tail hypothesis counterexamples

All ten original EQ sections contain four consecutive bit7-clear instructions
at section start+1..+4. Other clear positions are2 and139..146. This distribution
contradicts describing the flag as an active-versus-tail discriminator: all
eight uploaded tail words have bit7 set.

Added an explicit competing candidate that suppresses bit7-clear instructions
entirely. For independent signed state/input and non-neutral coefficient
recurrences, it fails all ten EQ sections while the existing operand candidate
matches. This rejects that precise model relative to the required recurrence;
it does not distinguish rounding, saturation, latch-only or other bit7 roles.
The initial new test omitted the independent unity-copy coefficient; corrected
before acceptance. No existing implementation was changed to force a pass.

A tail counterexample starts with nonzero arithmetic/pending state: executing
the eight original tail words changes that state while leaving IRAM unchanged.
Thus they are not full-state NOPs in the candidate. Whether hardware executes
them remains unknown.110 execution/I-O tests passed, no skips. No program
upload, SDK default or physical artifact changed;25 remains open.

Remaining discriminating evidence must come from an electrical timing trace or
bounded original-profile perturbations with captured PCM and verified restore.
Further static pattern matches cannot identify bit7 or establish tail execution.
The next hardware experiment should batch those hypotheses rather than repeat
already passing playback or equation checks.


### 2026-10-30: batched instruction-control experiment manifest

Prepared `compiler/s760_mixer_control_campaign.py`: 25 cases covering eight
output-EQ bit7 variants at two stimulus levels, nine individual tail-slot
record-buffer probes, and eight baselines. All 73 mutations are pinned to the
original OS SHA-256; EQ variants change only bit7, tail variants change only
one write address to recording buffer 31 or32. No DAC destination is targeted.
The manifest is saved at `temp/work/mixer-control-campaign-20261030/experiment.json`.

A transaction auditor rejects missing/duplicate mutations, incorrect before or
after words (including clock/address corruption), and unprotected staging.
Its tests use constructed transactions, not a captured target run: no native
bus evidence or physical qualification is claimed.13 focused tests passed.

Hardware readiness remains false. Existing campaign checks cover high words
only; low-word restore must be addressed explicitly before delivering bit7
experiments. Remaining work: integrate generated controls, audit actual target
transactions and complete program/coefficient reupload, preflight normal and
negative paths, then freeze/deliver one batch. No disk was generated or copied,
no SDK defaults changed, and task25/25.3.5.6.3 remain open.


### 2026-10-30: control campaign built and native preflight completed

Task25.3.5.6.3: integrated and built S760CTL1.IMG (25 cases). Pinned baseline
validation requires all200 program words and all200 coefficient addresses.
Native run completed25 cases/252 journal records, zero flags; actual bus capture
matches all73 intended patch commits with identical shared voice setup. Extended
observer captures initialization/restoration separately: each of25 cases writes
all200 complete original program words and restores all200 baseline coefficients.
Cancellation and protected media leave image unchanged; deliberate wave restore
omission stops after one case at phase97. Five focused tests and four missing
baseline commit negative controls passed. Physical low-word readback remains
unqualified; bus writes and high-word checks do not establish it. Native PCM
is not instruction-semantic evidence. No task25 closure or SDK default change.

Frozen private candidate/evidence: compiler/dist/s760-mixer-control1-20261030,
SHA-256 manifest included. Hardware return and interpretation remain pending.


### 2026-10-30: S760CTL1 physical return audited

Task25.3.5.6.3: all25 cases/252 records returned, two decoders agree on
summaries/PCM hashes,328 frozen files verified. Only journal sectors2053..2304
changed; all recorded transport/preservation checks passed. Bit7 D4 fundamental
change max0.02936dB; tail max0.04002dB; baseline spans0.03803/0.01886dB.
No large settled effect; no exact bit7/tail-execution conclusion. D16 lacks a
matched baseline and tail writes may be overwritten before observation. Before
another disk, prove probe observability against competing timing models.
See docs/hardware/mixer-control1-physical-2026-10-30.md and compact validation
JSON. Task25 stays open; no SDK defaults or authored-profile qualification.


### 2026-10-30: tail probe observability resolved conditionally

Task25.3.5.6.3: traced exact recording-buffer writers118/119 and readers30/94.
No intervening overwrite exists for any of the nine CTL1 tail probes. New
s760_mixer_probe_observability.py compares192/200-slot candidate execution with
explicit synthetic ingress: all nine affect the intended record channel only
under200-slot execution.101 focused tests passed. Hardware absence of a large
change disfavors that200-slot candidate, conditional on store/consumer timing;
it does not prove192-slot hardware execution or decode bit7. Corrected the
maintained physical finding's overwrite caveat. Next discriminating experiment
needs an active-frame positive control of the same write path; do not repeat
CTL1 unchanged. No disk/default changed;25 remains open.


### 2026-10-30: CTL2 active-frame controls and paired resets

Task25.3.5.6.3: built/froze private S760CTL2.IMG.25 cases: six recording-store
positive controls (slots2,5,184, both destinations), six tail probes
(192,194,199, both destinations),13 baselines with a reset after every mutation.
Only formerly disabled write destinations change to recording buffers31/32;
all instruction control/read fields remain intact. Candidate192/200 models both
predict positive-control recording changes; only200 predicts tail changes.
105 focused tests passed. Native normal25/252 records, cancel/protected image
preservation and deliberate restore-failure stop passed. Actual bus audits
confirm12 intended mutations, shared setup identity and all200 program plus
200 coefficient restoration writes per case. Package and predictions frozen at
compiler/dist/s760-mixer-control2-20261030 with SHA256 manifest. Physical return
pending; native PCM does not qualify instruction behavior. Task25 remains open.


### 2026-10-30: CTL2 positive controls physically verified

Task25.3.5.6.3 characterization: returned25 cases/252 records;331 frozen files
verified, independent decoders agree, only journal2053..2304 changed. All
recorded transport/preservation checks passed. Slot2/5 recording-store controls
produce exact zero on the selected channel; slot184 changes that channel;
opposite channels and all baseline resets retain/recover tones. Tail192/194/199
stores on either channel show no corresponding effect (max adjacent-baseline
fundamental difference0.01661dB). This closes the positive-control observability
question, not exact frame-period/arithmetic qualification. Carry forward the
constraint against ordinary200-slot store execution; do not repeat these probes.
See docs/hardware/mixer-control2-physical-2026-10-30.md and validation JSON.
Task25 and authored-profile/default integration remain open. No new disk needed
for this completed characterization question.


### Authored image assembly boundary (2026-10-30)

`compiler/s760_mixer_program_image.py` assembles sparse authored requirements
into explicit200-word PRAM/200-word CRAM binary data. Required operations are
restricted to0..191. The caller supplies every active control word and eight
explicit tail instructions/coefficient pairs. Tail RAM reads/writes are rejected;
no required operation can rely on their physically unobserved retirement.
This scheduling restriction is supported by CTL2 but is not a measured hardware
clock period. Disabled RAM access does not make tail arithmetic state-neutral.

There is no firmware-resource input or implicit bit7/serial/clock selection.
The complete ten-EQ/live-voice/DC/monitor/assignment schedule test now executes
the assembled active words against its independent expected values. This is
candidate assembly integration, not a hardware-approved BSP profile. Remaining
acceptance is the explicit control policy and complete physical authored-profile
run followed by ordinary SDK integration; unused ISA modes are not new gates.


### 2026-10-30: explicit authored control policy bound to complete schedule

Task25.3.5.6: s760_mixer_control_policy.py merges the generated observed I/O
grid with mandatory192 bit7 choices and explicit serial selectors, rejects
field conflicts, and preserves authored dataflow. Combined schedule now runs
bound/assembled words through independent voice/EQ/DC/monitor/routing oracles.
156 tests passed in122.39s (program, control-policy, program-image suites).
The all-set bit7 candidate is explicitly experimental; CTL1 does not establish
universal bit7 semantics. No SDK default or new hardware disk was introduced.

Next implementation dependency: generate the standalone program AND its live
parameter-location map; private note code still patches original slot addresses
and cannot be applied to the relocated program. Policy/ordered remaining gates
are in docs/firmware/os/ic30-authored-control-policy.md. Do not make unused ISA
modes new closure requirements. Task25 remains open pending compiled authored
profile transactions, physical combined acceptance and ordinary SDK integration.


### 2026-10-30: standalone authored identity program and parameter map

Task25.3.5.6: compiler/s760_authored_mixer.py now generates a1200-byte
200-word PRAM/200-word CRAM candidate without original firmware inputs.
Includes24 live voices, eight bus snapshot/clear operations, ten neutral EQ
sections, stereo acquisition/DC filtering and ten output deadlines. Initial
voices muted, identity routing, analog monitor absent. Produces relocated voice
gain/read/write slots, EQ coefficient triples/state cells and output gains.
All118 independent exposed coefficient locations are distinct and active.
Original note-table compatibility is explicitly false.

11 focused tests passed: binary/control validation, parameter-map ownership,
negative-policy checks and12-frame execution with gains changed through the
actual map matches independently summed eight output buses, recording silent
with zero serial ingress. This is candidate execution, not silicon acceptance.
Generated binary/map/source hashes are in temp/work/authored-mixer-identity-20261030.
Not a bootable disk and not an SDK default. Next: compiled upload and map-driven
runtime parameter writes, preserving scalar startup and replacing private slot
patches before physical acceptance. Nonidentity routing/monitor modes still need
production generator integration. Task25 remains open.
