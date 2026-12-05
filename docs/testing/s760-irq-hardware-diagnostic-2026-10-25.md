# Bounded IRQ and timer hardware diagnostic

Task 25.1.4.13 prepares `compiler/dist/s760-irq-20261025/S760IRQ.IMG`.
Physical acceptance task 25.2.10 passed on 2026-10-26; see the
[returned-image report](../hardware/irq-timer-physical-qualification-2026-10-26.md).
The [native validation record](../condensed/validation/s760-irq-native-2026-10-25.json)
identifies the exact native-qualified candidate and its controls.

## Hardware procedure

1. Copy the fresh, writable `S760IRQ.IMG` to the Gotek USB drive and select it.
   Keep the delivery image unchanged as the comparison baseline. Cold boot the
   S-760 with the existing GB-6-selectable IC15 ROM and GB-6 + CRT selected.
2. At `S760 IRQ TEST`, press and release F1 or GB-6 button 1 to start. F2 or
   GB-6 button 2 cancels before writing. No MIDI or audio cable is needed.
3. Keep the same image selected while the journal is prepared and the three
   cases run. Both LCD and CRT identify the active case. Preparation and disk
   saves can take several minutes.
4. At `IRQ PASSED LOG SAVED` or `IRQ FAILED LOG SAVED`, wait for Gotek activity
   to stop, photograph both screens, power off, and return the used image.
   For `STOPPED SAVE UNCONFIRMED`, photograph the error/test codes and return
   the image as well. A freeze or runtime trap may leave only a start record;
   that is incomplete evidence, never a pass.

The diagnostic writes only its reserved journal. It uses no SCSI media or sample
memory. The automatic measurements need no operator Pass/Fail dialog.

Extract a returned copy from the repository root using the build ID in
`package.json`:

```powershell
python -m compiler.s760_irq_probe extract K:/S760IRQ.IMG --build-id 949b88f0e728c06d443b6571b9058230
```

Preserve the return and hash before extraction. Also compare it byte for byte
with the fresh delivery: a complete single run may change only sectors 2053..2058.
There must be three correctly paired start/completion records with matching
identity and CRCs. A photographed Pass alone does not close the physical gate.

## Cases

| Decimal ID / displayed hex | Test | Result words |
| --- | --- | ---: |
| 140 / 008C | Authored software assertion of IRQ3, nested IRQ5, depth/count/atomic value, 20 caller-register canaries, FP/BP and saved flags/masks/WSR | 33 |
| 141 / 008D | Public timer ownership, three real HSO one-shot IRQ5 deliveries at 8000/16000/24000 Timer1 ticks, service, depth, pending state and no duplicate during a 2000-tick observation | 35 |
| 142 / 008E | Timer expiry while interrupts are disabled, no early callback, then one callback after restoring interrupt enable | 12 |

The generated IRQ wrappers and the existing public BSP timer API are exercised
without changing the compiler's global optimization default. The fixture uses
O2 explicitly. The IRQ3 nesting stimulus is an authored write to the CPU pending
register; the timer cases use actual HSO command 0x18 and scheduled Timer1 targets.
No stock OS interrupt service is called.

Each case records the eight selectors before and after execution. Case 140 also
records actual register/flag canaries, IRQ depths and the atomic accumulator.
The assembly session preserves incoming interrupt state and isolates the two
tested sources. Its callback performs only bounded timer service/measurement;
display and journal operations run in the foreground after interrupts are
restored. Wait loops have both timer and iteration bounds.

Case 141 records, per arm: requested ticks, arm/wait return values, callback count,
service result, callback depth, pending state, foreground timestamp, callback
timestamp, modular elapsed ticks and count after the observation period.
Acceptance requires exactly one callback and elapsed time between the requested
delay and delay + 20000 ticks. The host independently checks timestamp subtraction.
Case 142 requires no callback during the masked 16000-tick wait, then exactly one
callback, successful service, no pending arm and elapsed 16000..40000 ticks.
These are declared bounded-completion criteria, not calibrated latency ratings.

## Evidence and limits

Sources are `compiler/diagnostic/irq/`; build/extraction/oracles are in
`compiler/s760_irq_probe.py`. The payload uses the core diagnostic's version 1
format: version/count/bad-index/reserved, eight selectors before and after, then
the raw result words. The host computes ABI expectations independently and
rejects verdicts inconsistent with values. Incomplete and failed runs stay
distinct from successful complete runs.

Native observation checks actual interrupt entries and saved frames, actual HSO
command/time writes, callback counts/depth, and caller SP/interrupt-enable/WSR/
selectors around every case. External panel/GB-6 controls start the test; the
observer does not force PC, registers, memory, timers or interrupts. The hardware
result must be compared with this reference; native timing is not physical proof.

This disk does not qualify every IRQ source, ADC/serial interrupt operation,
all possible bank/interrupt interleavings, maximum stack use, long-duration or
periodic scheduling, calibrated clock frequency/latency, audio/SCSI concurrency,
or a complete subsystem matrix. Timer1 timestamps wrap at 65536; the chosen
intervals and acceptance limits are below one wrap. Task 25 remains open beyond
these bounded checks. Any returned discrepancy belongs in the bug backlog and
the hardware-to-SDK promotion ledger before changing normal defaults.

## Native qualification

All 14 IRQ tests and 26 retained journal regressions pass without skips. The exact
delivery passes stock v1.11 and GB-6 ROM cold boots; cancel and write protection
leave it unchanged. Five guest faults (callback count, register restore, skipped
service, wrong HSO source, absent HSO time commit) save Fail and stop later cases.
Independent host controls reject CRC-valid false Pass values and missing actual
interrupt evidence. Independent disassembly covers 20,820 instructions in 174 code
sections. Original firmware and the native executable remain unchanged.

- Fresh image SHA256: `0ce495c6c0261a414081124a5817766ca5791f8c6f5ed01a902bc40206c9e5f2`
- Build ID: `949b88f0e728c06d443b6571b9058230`
- Image size: 1,474,560 bytes.

The exact native runs measure 8453/16463/24452 ticks (stock) and
8453/16463/24459 ticks (GB-6) from pre-arm sample to callback, with 16761 ticks
for masked delivery. These include setup, dispatch and measurement overhead;
they are native observations, not physical microseconds or calibrated latency.

Reproduce with:

```powershell
python -m compiler.s760_irq_probe build --work temp/work/irq-rebuild --runtime temp/work/sdk-console-20261025/delivery-libraries/c
python -m pytest tests/toolchain/test_irq_diagnostic.py tests/toolchain/test_diagnostic_disk.py -q
```
