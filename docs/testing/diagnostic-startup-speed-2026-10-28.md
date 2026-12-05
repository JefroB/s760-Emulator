# Diagnostic startup and round transitions

BUG-292: ordinary journal startup previously read the descriptor and all795 log
sectors, even on a fresh disk. The input diagnostic repeated this before each
of three rounds. This was real work, not a deliberate sleep.

The shared journal now validates the contiguous used prefix and stops at the
first empty slot. A fresh image takes two journal reads, verified in generated
code against796 reads in explicit strict mode. Before each write its destination
must still be empty; begin also checks the completion destination before writing
anything. Write/readback, record/build/CRC checking, capacity and failed-write
poisoning remain. Explicit `diag_open_checked` retains full-tail gap checking;
PC extraction always checks the full journal. The fast reader defers validation
of the empty tail until use: it does not claim to have checked untouched sectors.
Hidden evidence is never overwritten, as verified by adjacent and later hidden
record tests. Strict mode rejects the gap at startup.

`diag_next_run` advances the round in the existing owned session without disk
reads. The input test holds the media/journal open across all three stages and
performs one startup check before the first prompt. Normal capture stop/cleanup
and scratch restoration still run each round; cancellation releases media.
Maintained diagnostic templates no longer say "wait several minutes."

| Measured guest journal reads | Fresh image | Reopened30-record image |
| --- | ---: | ---: |
| Before first input prompt | 2 | 32 |
| Before second prompt, including prior writes | 27 | 57 |
| Before third prompt, including prior writes | 52 | 82 |
| Whole three-round workflow, including write verification | 77 | 107 |

These are real guest I/O counters, not claims about elapsed hardware seconds.
The old three-round workflow required2448 reads by its source-level accounting
(three796-read scans plus60 append checks/readbacks). No new hardware duration
has been measured. Saving results still performs real bounded disk writes.

Verification:35 retained journal/dialog/input regressions pass, plus six new
generated-code cases: fast empty, strict empty, adjacent hidden record, later
hidden record, strict hidden record, corrupt descriptor. Final targeted run:
six pass. Initial harness failures (export hook and local-name collision) remain
in scratch; no failed run is counted. Seven exact input-image workflows cover
normal, swap, silence, cancel, protected, GB-6 and preserved-log reopen. Independent
per-round board/recording/cleanup checks pass, three board omissions are rejected,
and217 sections/42,384 instructions independently decode.

New image: `S760IN2.IMG`, SHA-256
`afb5214aa70dc2b9aa6430052145ab6f7abf00a206d1064648c3fbff206b957f`.
Frozen package: `compiler/dist/s760-input2-20261028/`.
Raw checks: `temp/work/journal-speed-20261028/` and
`temp/work/input2-20261028/`.

Use the same [external-source procedure](s760-external-input-2026-10-28.md)
when the next input test is needed. No repeat is required merely to demonstrate
the speed fix. This change does not resolve the existing recording guard defect,
qualify duplex or close task25's audio gate. Frozen prior images are unchanged.

Delivery: K:/S760IN2.IMG copied with matching SHA-256; all pre-existing IMG
hashes verified unchanged. Compact check record:
`docs/condensed/validation/s760-diagnostic-startup-speed-2026-10-28.json`.
