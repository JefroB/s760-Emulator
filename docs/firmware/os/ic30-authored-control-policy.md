# Authored IC30 control policy candidate

This policy is an explicit experiment, not an SDK default or qualified ISA.
It is bound by `compiler/s760_mixer_control_policy.py` and assembled by
`compiler/s760_mixer_program_image.py`; neither reads original firmware arrays.

## Selected candidate for combined schedule validation

- Schedule all required operations within192 slots. Upload eight explicit
  tail entries with RAM reads/writes disabled; do not rely on tail retirement.
- Generate frame markers, voice-input markers and output tags from the existing
  observed I/O grid. Keep those fields separate from arithmetic requirements.
- Set bit7 in all192 active slots for this candidate. This is an experimental
  choice: CTL1 supports only its eight tested EQ variants, not a universal
  bit7 interpretation. No claim that it is ignored by silicon is made.
- Select serial input1 explicitly at slots31 and127 for analog acquisition.
  Demand and policy selectors must agree; no undeclared serial access is added.
- Preserve every authored arithmetic/read/write/latch/coefficient requirement
  when binding the control grid. Reject contradictory field ownership.

The independent combined schedule oracle now consumes the bound and assembled
instructions, including their clock/output fields. Candidate arithmetic ignores
opaque fields, so passing that oracle cannot qualify their electrical behavior.

## Remaining acceptance, in order

1. Generate the complete standalone authored program and its parameter-location
   map from the tested scheduling functions; do not reuse the private program
   or allow private note routines to patch its relocated slots.
2. Audit actual compiled upload and live parameter transactions, stop/reset,
   restoration and failure paths. Keep loopback input monitoring disabled.
3. Qualify the combined authored program on hardware with paired PCM/reference
   cases, including initialization, routing, EQ, recording and restoration.
4. Integrate the qualified profile and parameter map into ordinary C/C++ SDK
   startup and runtime paths, then run the final task25 acceptance.

Exact meanings of unused instruction modes and a complete fixed-point emulator
are not additional acceptance gates. If this explicit policy fails, localize
that failure with the saved paired evidence rather than repeating established
playback, DMA, SCSI or tail-observability tests.
