# Original OS 2.24 recording sequence

**Qualification correction after AUD4:** See the [careful review](audio-qualification-review-2026-10-27.md). Recording endpoint/completion acceptance is reopened; global TVF/MEQ startup and mixer routing remain incomplete. Historical native passes below do not override these findings.

**2026-10-27 update:** AUD2 also failed physically with unchanged capture markers.
The local sequence below must include the startup controls and RAS ownership
documented in the [AUD2 return/context audit](../../hardware/audio2-physical-return-2026-10-27.md).
PORT2 ADC calibration, PORT1 internal VCO/analog output selection and the paired
F000 D/A_INT control were missing. PA3 must remain acquired throughout capture.
The new original-port trace observes calibration at boot and Sampling entry;
the candidate must satisfy this broader contract before another physical run.

The stock OS supplies recording setup that S760AUD1's shared audio BSP omits.
Two unchanged-firmware native runs, with the experimental ADC model enabled and
disabled, produce the same eleven recording-control writes. Together with 224
bank-qualified instruction anchors, this establishes a firmware contract to
implement and test. It does **not** establish which omission caused the physical
failure or qualify the emulator's ADC behavior.

[Compact evidence](../../condensed/validation/s760-original-recording-2026-10-27.json)
includes both traces' identities, control transactions, slot parameters, read
examples, disassembly anchors and the independently checked hardware return.
[Physical return](../../hardware/audio-physical-return-2026-10-27.md): all 512
captured words remain the prefilled `5AA5` marker, despite the API reporting 256
frames. No analog capture has been established.

## Provenance and address convention

Original system disk SHA256:
`3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd`.
Stock v1.11 IC15 SHA256:
`ef3b095445bbc1213e1b7ab38dc32a12dc2a0cb6aee3a7b845ff648c1941efc6`.
The hardware diagnostic used the user's GB-6-selectable patched IC15; these
recording traces use stock IC15 and OS 2.24 through ordinary mouse controls.

All code addresses below have fetch page **0074**, unless stated otherwise.
Their disk offset is `(page << 10) + (PC & 3FFF) + 4800`; for example, `64DE`
is disk offset `23CDE`. This mapping applies to the boot-loaded program image.
Data selectors independently map logical `C000..C7FF` to physical
`100000..1007FF`. The bus observer records the CPU's **post-instruction PC**;
the static anchors give instruction-start addresses. `64E8` in the trace is
the store beginning at `64E3`, not another instruction to disassemble.

The observer watches MMIO and DMA without modifying guest memory, registers,
firmware or execution flow. The enabled run queues deterministic stereo PCM
through the native host ADC API. The disabled run has no injected input. Both
use Sampling → Ready → accept name → Start → Stop. Screens confirm that the
enabled run reaches sampling and waveform review. With ADC disabled, the OS
stops automatically about 33 ms after enabling capture; that is an unsupported
model behavior, not a hardware recording result.

The raw traces contain 174,075 / 173,842 rows respectively, with zero capacity
drops. Repeated read values are retained only for the first 16 observations per
stage/site; separate counters retain poll counts. Stage labels are updated on
frame boundaries and are coarse UI labels, not firmware state identifiers.
CPU-internal port accesses bypass these program-space taps; no dynamic port
write or clock-latch timing claim is made.

## Observed setup, start and stop

| Original operation | Instruction / routine | S760AUD1 BSP comparison |
| --- | --- | --- |
| Write `C004 = 0003` on entering Sampling and while preparing capture | helper `64DE`, store `64E3` | Generic wave initialization leaves `C004 = 0`; duplex never enables this recording control |
| Write `C01C = E008`, `C01E = 0070` | helper `64F6`, stores `64FB`, `6504` | Generic initialization uses `DC09/0070`; no recording-specific change |
| Configure recording slots 4 and 20, with control mode nibble 8 | `6630..677C`, `677D..67D5` | Same slot/mode choice, but boundary and transaction details differ |
| Enable stereo recording with `C002 = 0010` then `C000 = 0010` | stereo branch `65F9`, `65FE` of `65C5` | Duplex uses playback slots 5/21 as well, enabling `0030` in the opposite register order |
| Stop both halves with `C002 = 0`, `C000 = 0`, then clear `D012/D010` | `660F..662F` | BSP stop clears enables, but needs reconciliation against the complete recording lifecycle |
| Write `C004 = 0` after stopping | helper `64EA`, store `64EF` | No matching capture ownership/cleanup operation |

The `C004` helpers bracket the store with `PUSHA/POPA`. The parameter and
position transactions below also use these protected blocks and explicit NOPs.
`C004` is called a recording control here because of its observed lifecycle;
the independent electrical meanings of its two set bits remain unresolved.
Likewise, `E008` is an observed recording profile, not a fully decoded bitfield.

The original clock-selection helper is separately decoded at **0166:A4D1**:
select PORT1 bits 7:6, then pulse PORT2 bit 6 low/high. The BSP directly changes
PORT1 without this pulse. See [startup audio control](os-startup-audio-control.md).
Its static sequence is established; whether the already-44.1-kHz hardware run
required a new pulse is not established by these traces.

## Recording buffer parameters

The original writes each selector, waits two NOPs, writes `C014`, and waits two
NOPs before the next selector. It programs parameters 0/1, then 3/4, then 5/6,
then 2; parameter 7 is not rewritten by these recording routines. It initially
sets the 24-bit parameter-0/1 pair to `00FFFFFF` and later replaces that limit.
The observed final state is:

| Slot | Parameters 0..6 | Control high:low |
| --- | --- | --- |
| 4 | `E606 007F 4000 0700 0000 0700 7FE6` | `8000:0040` |
| 20 | `CC06 00FF 4000 0700 7FE6 0700 FFCC` | `83FF:3040` |

The initial position represents word 8 / `7FE608`. Parameters 3/4 represent
the preceding word, in 8-fractional-bit form: `00000700` / `7FE60700`.
The `66FA` subtraction proves this is deliberate. S760AUD1 instead puts the
starting word directly in parameters 3/4. At `6790..6797`, the OS subtracts one
word from its other descriptor and shifts to integer form for parameters 0/1.
Parameter 5/6 is `7FE60700` / `FFCC0700` in this run. These numeric relations are
established; generalizing the allocator's descriptors to every mode is pending.

Writing a position uses a **write** to `C200 + slot*16`, two NOPs, `C010` low,
two NOPs, then `C012` high, with mode bit 31 set. Reading a live position is a
different operation.

## Current position and completion

The OS reads the selector address; it does not write it when polling:

1. At `5CC3` / `6372`, **read** `C200 + slot*16` into the zero register.
2. Wait two NOPs; read `C010` low.
3. Wait two NOPs; read `C012` high.
4. End the `PUSHA/POPA` block and convert the returned value.

The observed polling slot is 4 (`C240`). Routine `6369` shifts left 5 then
logically right 8, equivalent to `(raw & 07FFFFFF) >> 3` for a 32-bit value.
Routine `5CBA` keeps the 8-fractional-bit representation after shifting left 5.

S760AUD1's `position()` **writes** the selector, reads high/low/high and masks
with `0FFFFFFF`. The comment explicitly relies on the native low-word read
updating the modeled live counter. That is not the original firmware protocol.
The physical return's reported count therefore cannot establish that recording
progressed. The raw marker check correctly failed the overall diagnostic.

## Why native qualification missed the discrepancy

In the traced native source, `native_wave_monitor_update` records input when the
experimental ADC is enabled, the selected rate is 44.1 kHz, a slot is enabled,
and its control mode is 8. It does not require the `C004 = 3` or `C01C = E008`
setup. Both selector reads and writes select the same modeled control, and a
`C010` read updates the live stream instead of implementing an independently
qualified selector-read snapshot. Thus the model can accept the BSP sequence
that differs from Roland's. BUG-288 tracks this model/qualification gap.

The [S760AUD2 follow-up](../../testing/s760-audio2-diagnostic-2026-10-27.md)
implements shared capture/duplex setup, clock latching, parameter boundaries,
read protocol and cleanup. Caller code inherits these through the SDK APIs.
All 52 checks pass; five deliberately broken drivers are rejected by the
independent contract oracle despite plausible native ADC results. This closes
implementation task25.3.5.5 only. BUG-287/physical25.4.3 require a new physical
raw-PCM return, and BUG-288 remains open for native model fidelity. No CPU
instruction defect, optimizer policy change or cable fault is established here.

## Replay

Run from the repository root with local stock images and the native executable:

```powershell
python docs/firmware/os/observers/trace-original-recording.py --work temp/work/recording-adc
python docs/firmware/os/observers/trace-original-recording.py --work temp/work/recording-no-adc --no-adc
python docs/firmware/os/observers/summarize-original-recording.py --adc-work temp/work/recording-adc --no-adc-work temp/work/recording-no-adc --returned temp/work/audio-physical-20261027/S760AUD1-returned.IMG --output temp/work/recording-summary.json
```

The work directories must be new. Runtime control needs local loopback access.
The reducer verifies the exact stock disk identity, both control sequences,
bounded instruction decoding, and the failed hardware journal independently of
the compiler decoder. Raw traces/screens remain in
`temp/work/original-recording-20261027/`. Failed initial attempts (sandbox socket
access and an unavailable Lua shutdown callback) are excluded from the two
successful traces. Production BSP/emulator code and frozen disk packages are
unchanged by this analysis.
