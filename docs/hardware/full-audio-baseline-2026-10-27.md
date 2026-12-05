# Complete compiled audio baseline

Task 25.3.5.6 / BUG-289 remains open. The PLY3 physical failure establishes
that auxiliary voice start alone does not make the ordinary SDK audible.
At the user's request, the complete working reference sequence is now the
baseline; further omission experiments are not prerequisites to integrating it.

`S760FULL.IMG` compiles all 2,398 startup and 76 note transactions into banked
code. It includes global filter/output initialization, mixer program and
coefficients, per-note routing, activity and auxiliary voice start. Live mixer
reads supply the preserved byte in routing updates. Startup no longer fetches
reference sectors from the floppy. Small noinline functions prevent compiler
optimization from combining the sequence into an oversized bank function.

This is a **private compatibility baseline**, containing locally generated
original firmware resources. It is not the distributable authored mixer
replacement, and does not yet change ordinary public play/duplex defaults.
Four listening cases (200–203) repeat left/right on channel zero, followed by
wave-memory restoration (204). They do not qualify simultaneous stereo,
recording, other channels, or outputs 3/4.

Native verification passed normal, silent-answer, not-tested, cancel,
write-protected, unattended timeout and GB-6 scenarios. Independent checks
compare all 9,896 reference transactions in each completed normal run, exact
native stereo PCM, silent stop, wave restoration and journal integrity. Four
negative controls reject omitted global filter, output, mixer and auxiliary
transactions. Seven generator tests cover invalid input and live read/update
across a generated function boundary. The unchanged native mixer remains an
approximation; physical audibility is pending.

Image SHA-256:
`b310fcbd23b6cc56e8ef333ea48ef94c54816e955ec2e7cf1980fae7b72adf9b`.

Private build and evidence: `temp/work/full-audio-startup-20261027/`.
Frozen package: `compiler/dist/s760-full-audio-20261027/`.
Reproduce with the preserved `build.py`, `run.py`, and `audit.py`; the producer
uses the original private capture identified by its provenance and checks the
original firmware hashes before building. No native emulator changes were made.

Next: verify this compiled baseline physically, integrate a complete supported
profile into the shared lifecycle, and retain the separate authored-profile,
stereo/duplex, cleanup and capture acceptance gates. Do not promote a successful
private channel-zero reference into a claim of complete SDK support.

## First returned image

The first K: return was preserved unchanged and independently extracted. Its
SHA-256 equals the fresh image above: no sectors changed and the journal has
zero records. This supplies no physical pass/fail evidence, including whether
the listening cases ran. Final-screen/image-selection clarification is pending;
task 25.3.5.6 and BUG-289 remain open. Raw preservation and extraction:
`temp/work/full-audio-return-20261027/`.

## Retest: physical pass, 2026-10-28

The retested image contains all ten records, paired and sequenced correctly.
Cases 200/202 record left HEARD and 201/203 record right HEARD; case 204 records
automatic wave restoration and self-test Pass (`[1,1,1]`). These are operator
listening answers, not captured measurements of amplitude or frequency.

Only journal sectors 2053–2062 changed. All 359 frozen package hashes verify;
seven corrupted variants are rejected (descriptor, record CRC, program,
sequence, build identity, payload and reference sector). Returned SHA-256:
`b947152deae4ec3f7dae48017329824637d8887644678660c54ac61113da521b`.

The complete baseline therefore works when compiled into banked program code,
without runtime reference-sector reads. This closes its bounded physical gate.
It does not establish which individual setup pieces are necessary, simultaneous
stereo or duplex support, or an authored mixer replacement. Task 25.3.5.6 and
BUG-289 remain open for shared SDK integration. The first unsaved attempt remains
an intermittent failure with no captured error code; this pass does not diagnose
or close that failure.

Compact evidence: `docs/condensed/validation/s760-full-audio-return-2026-10-28.json`.
Raw returned image: `temp/work/full-audio-return-20261028/`.
