# Physical CPU, language, RAM and bank qualification

The returned `S760CORE.IMG` passes all five bounded cases on the user's S-760.
Task **25.2.9** is complete for this image and reported GB-6/Gotek setup. The
[physical evidence](../condensed/validation/s760-core-physical-pass-2026-10-25.json)
preserves all raw result words, journal records, image identities and checks.
The [native qualification and procedure](../testing/s760-core-hardware-diagnostic-2026-10-25.md)
define this disk's scope. Parent task 25 remains open.

## Result

| Case | Physical result |
| --- | --- |
| Assembly/C/C++ calls | Eight expected words, including type widths, assembly ABI canaries and global construction |
| Integer arithmetic | All 62 selected 16/32-bit result words match independently calculated values |
| Owned CPU RAM | All 64 pattern words match; adjacent guards pass and the saved restoration error count is zero |
| C++ runtime | All nine words match for construction, dispatch, RTTI, allocation/deallocation, catch result and unwind cleanup |
| Nested bank calls | All three results match; both bank visit counters are four; caller selectors are restored |

There are 153 matching result words and zero mismatches. All eight before/after
selectors match for every case: `0000 0010 0080 0000 0000 0010 0020 0400`.
One run contains exactly ten consecutive, valid start/completion records for
tests 130 through 134, all attempt 1. Each automatic result is Pass; no operator
answer is used to produce the verdict.

An independent byte parser checked descriptor fields, build identity, immutable
program hash, record sequence/pairing, CRCs, reserved bytes, payload sizes and
raw values. Its expectations were calculated separately from the target tables
and standard decoder. Both native reference runs match the physical result
payloads. Deliberate in-memory record corruption, a wrong result with a repaired
CRC, a scratch-sector write and a missing completion were all rejected. The
preserved user image was not modified by these checks.

Only journal sectors **2053–2062** changed: 645 bytes in total. The full program,
descriptor, remaining journal and scratch region match the fresh delivery.
All files in the frozen delivery package still match its hash manifest.

## Provenance and limits

- Fresh image SHA256: `94546653063ac10b0f29be67764de628f812312a5c0bd57ed0feea7c581525ec`
- Returned image SHA256: `286fb8a4d33ad396bb8eb30903c64324a7e7e22a6d983abb138f46c8b19af45d`
- Build ID: `2b500e2d78af408578d7480a28f69eee`
- Immutable program SHA256: `4d15a2a8b001628de78dea5ab59bc20fa27af35b0110ecd343e2a9d643a54952`

The user supplied the result at `K:/S760CORE.IMG`. The source hash before/after
preservation and the local copy hash agree. Configuration follows the existing
session: physical S-760, GB-6-selectable patched IC15, Gotek and S-video through an
HDMI converter. The installed ROM chip was not read independently. No photos
were supplied with this return, so this record adds no visual/startup claim.
The saved automatic measurements provide the core-test evidence.

The RAM region is only 128 bytes of declared scratch space. This does not qualify
installed capacity or every memory bank. Physical bank evidence consists of
returned values, visit counts and restored selectors; detailed PC/bus traces and
stack/WSR/interrupt-enable observations belong to the native predecessor only.
This is an explicitly O2-compiled program; the normal compiler default is still O0.

Complete instruction/flag and C/C++ conformance, interrupt/timer delivery and
latency, installed memory capacity, SCSI, audio/sampling and simultaneous
subsystem behavior remain separate task-25 gates. No new discrepancy was found
in this return. A subsequent [bounded interrupt/timer test](irq-timer-physical-qualification-2026-10-26.md)
passed on 2026-10-26; broader IRQ/timing and concurrent operation remain open.
