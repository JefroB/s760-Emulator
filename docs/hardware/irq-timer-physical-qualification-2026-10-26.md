# Physical interrupt and timer qualification

The returned `S760IRQ.IMG` passes all three bounded cases on the user's S-760.
Task **25.2.10** is complete for the delivered image and reported GB-6/Gotek
configuration. The [physical evidence](../condensed/validation/s760-irq-physical-pass-2026-10-26.json)
preserves the complete raw records, identities, independent checks and native
comparison. The [test procedure and native qualification](../testing/s760-irq-hardware-diagnostic-2026-10-25.md)
define the acceptance limits. Parent task 25 remains open.

## Results

| Case | Physical result |
| --- | --- |
| 140: nested IRQ state | IRQ3 and nested IRQ5 each enter once; depth, atomic accumulator, 20 register canaries, FP/BP and flags/masks/WSR witness match |
| 141: one-shot timers | All three arms deliver exactly one callback, return successful service and clear pending state; no duplicate appears during each 2,000-tick observation |
| 142: masked delivery | No callback during the masked wait; one serviced callback after interrupt enable is restored, with pending state cleared |

All **80 raw result words** satisfy their independent value/range checks. Each
case restores all eight recorded selectors:
`0000 0010 0060 0000 0000 0010 0020 0400`. Run 1 contains exactly six consecutive
start/completion records for tests 140–142, attempt 1. Each automatic verdict is
Pass and no operator answer supplies the verdict.

The independent byte parser checks geometry, descriptor and build identity,
immutable program hash, sequence/pairing, CRCs, padding, payload lengths,
canaries, callback counts, service/pending states, timer arithmetic and declared
completion bounds. It agrees with the standard decoder. Seven controls reject
corruption, CRC-valid false results, selector changes, inconsistent timestamps,
an early masked callback, an out-of-journal write and a missing completion.
These controls modify only in-memory copies, never the preserved return.

Only journal sectors **2053–2058** change: **338 bytes** in total. Program bytes,
descriptor, unused journal and scratch remain byte-identical to the delivery.
The complete frozen delivery package still matches its checksum manifest.

## Physical and native timing

These are raw Timer1 ticks from the diagnostic's pre-arm sample to its callback
sample. They include setup, dispatch and measurement overhead.

| Measurement | Physical | Native stock ROM | Native GB-6 ROM | Declared acceptance |
| --- | ---: | ---: | ---: | --- |
| 8,000-tick arm | 8,564 | 8,453 | 8,453 | 8,000–28,000 |
| 16,000-tick arm | 16,565 | 16,463 | 16,463 | 16,000–36,000 |
| 24,000-tick arm | 24,597 | 24,452 | 24,459 | 24,000–44,000 |
| Delivery after masked 16,000-tick wait | 16,946 | 16,761 | 16,761 | 16,000–40,000 |

Physical elapsed values exceed the GB-6 native reference by 111, 102, 138 and
185 ticks, respectively. All non-timestamp result words and selector snapshots
match both native references. Absolute timestamp origins differ across boots;
the three one-shot elapsed values independently match modular subtraction of
their saved timestamps. The differences are retained as observations within
the predeclared bounds, not a claim of cycle parity or a calibrated latency
measurement. This return establishes no new correctness defect or timing fix.

## Provenance and limits

- Fresh image SHA256: `0ce495c6c0261a414081124a5817766ca5791f8c6f5ed01a902bc40206c9e5f2`
- Returned image SHA256: `a1c15fb7acdbff0353ab671d4260d4f82c0b965ef3f811f7b4e61a2325369ebf`
- Build ID: `949b88f0e728c06d443b6571b9058230`
- Immutable program SHA256: `9a0b80f3e81b8dd8377417b1dea87373f64ec3a3c1ae6c978b98062a35514e06`

The user supplied `K:/S760IRQ.IMG`; source hashes before and after preservation
match the local copy. Configuration follows the existing session: physical
S-760, GB-6-selectable patched IC15, Gotek and S-video through an HDMI converter.
The installed ROM chip was not independently read. No photographs accompanied
this return, so it adds no display/startup appearance claim.

The nested IRQ3 stimulus is an authored software assertion; timer cases use the
public BSP one-shot API and HSO timer commands. The result qualifies these
generated wrappers and timer paths on this configuration. Detailed entry-frame,
PC, caller stack pointer and instruction observation remain native evidence;
the physical evidence is the persisted raw measurements. This is one completed
run, not a duration or repeated-boot stress test.

Other IRQ sources, periodic scheduling, every bank/interrupt interleaving,
maximum stack/latency bounds, calibrated clock frequency and simultaneous
audio/SCSI/sampling operation remain unqualified. No compiler/runtime/BSP change
was required for this return, and the global optimization default is unchanged.
