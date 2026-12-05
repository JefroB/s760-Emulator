# Independent review of the expanded IC30 analysis

Gemini's completed structural/arithmetic changes pass **22 tests**. An earlier
run caught an in-progress table assertion; the completed files no longer fail.
The review preserves the added producers and ten-section mapping. It does not
accept a complete instruction set from static relationships alone.

## Accepted static results

The original OS SHA256 is
`3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd`.
An independent pypcode decode of002D:AF69..B4EB and0166:9C1E..A3A0
finds exactly89 indexed accesses at the byte-pattern locations counted by the
auditor. Counts for DC00/02/04/06/08/0A are21/24/10/28/3/3. No counted match
in those regions falls inside another instruction.

The added input-EQ consumers reach the final six bytes of each30-byte tag
table. All ten structures have the reported coefficient interleave and three
distinct repeated high-word field values. The extra input-gain, preview,
monitor and interface-switch instruction anchors pass against the original.
These are useful constraints on an eventual authored program.

## Qualifications applied to the shared documentation

- The89-access scan covers the exact pattern `01 xx DC` in
  `[0x4800,0x84800)`. It is not a control-flow proof covering indirect access,
  computed pointers, other encodings or the entire1,032,192-byte loaded payload.
- Selecting a program word, changing one half and committing establishes the
  CPU's partial-update protocol. A full-word read latch and a selective-write
  mechanism can both explain those sequences. Low-word readback and the exact
  internal latch mechanism remain unproved.
- Matching read/write candidates two or three slots apart is not a measured
  two- or three-clock latency. Neither192-slot execution nor LRCK timing is
  established just by the layout.97-slot booster spacing must not be rounded
  into an exact96-slot timing claim.
- The0..127/128 field domain and128 state-clear writes support the proposed
  scratchpad interpretation. They do not establish all opcode semantics,
  address-space identities, safe unused cells or a universal128 disable value.
- Cross-device part identities and encoding compatibility were not independently
  established by this review. Similar MAME DSPs are research leads.

The stronger claims are now explicitly qualified in the shared documents.
BUG-300 records this evidence-labeling correction. No SDK defaults or native
DSP behavior were changed, and no hardware pass is inferred from these tests.

## Independent implementation progress: pan generator

The new `compiler.s760_mixer_math.pan` function generates both65-entry pan
tables without embedding them. For integer position p clamped to[-32,32],
define q(i)=round(2047/63 × round(63 × cos((i+1)π/130))). The left coefficient
is q(p+32); the right is q(32-p). All130 original values match exactly.
This is an equivalent generator, not proof of Roland's table-generation code.

Saved MIX1 captures independently check five pan settings with both tones on
both recording channels. Each channel/tone is normalized against its own
full-pan endpoint, removing fixed analog-path gain. The largest nonzero
amplitude residual is0.031dB; muted ratios are below0.00161 of full scale.
Endpoint normalization checks the shape, not absolute analog gain. A standard
continuous equal-power curve fails the same0.05dB criterion; linear pan fails
by more than2dB. No new hardware test was needed for these recorded settings.

```powershell
python -m pytest tests/toolchain/test_mixer_pan.py tests/toolchain/test_mixer_math.py tests/toolchain/test_mixer_program_contract.py -q
```

The combined run passes **25 tests**, with no skips. See
[pan evidence](../../condensed/validation/s760-mixer-pan-2026-10-29.json).
The generator is host-side and is not yet promoted into the ordinary SDK.
Task25.3.5.6.3 and the final authored-program/hardware gate remain open.


## Follow-up: low-word claims

The subsequent Gemini changes pass the expanded combined suite: **27 passed**
(structure, coefficient math and pan). This does not test all prose claims.
Independent [low-word auditor](observers/audit-mixer-low-word.py) and
[evidence](../../condensed/validation/s760-mixer-low-word-2026-10-29.json)
confirm minimal circular period 96 for bits 14..15, the 24 bit-1 positions,
and the ten nonzero bits-9..10 positions. Electrical meanings remain unknown.

Three proposed opcode claims are contradicted by the original bytes: bit 7
is clear in 49 active slots and set in every tail word; routing primary
bits 2..4 take both 0 and 1; and the stated EQ sequence is incorrect.
Section 5 of the shared reference now records the actual observations.
All ten EQ sections have identical low-nine-bit patterns after excluding
bit 1: E4,164,124,124,124,EC,A0,81,85. This isolates a useful repeated
arithmetic candidate from an overlapping periodic control, but does not
identify its operations or precision. BUG-300's evidence correction extends
to these follow-up claims. No hardware or task-25 completion is inferred.


## Ordered closure: input model constraints

[Execution-model constraints](ic30-execution-model-constraints.md) record
five new tests and the service-note wiring review. IC29 feeds IC30 on parallel
WO/WB lines, not a serial voice link. The single-held-sample/fixed-delay model
has no solution for all 24 stereo voice pairs; the bit-2 two-FIFO-tap variant
also has none. These reject specific interpretations, not every possible
input architecture. Combined tests: 32 passed, no skips. SDK integration and
a new acceptance image remain downstream of the unfinished execution model.
