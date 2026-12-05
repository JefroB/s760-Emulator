# IC15 floppy lifecycle and authored-driver contract

This audit replaces the assumption that porting a command helper is enough to
port the floppy driver. The boot ROM coordinates controller initialization,
physical head position, DMA, two completion paths, interrupt state, retry and
handoff. A native image that loads successfully does not qualify all of those
obligations on the physical board.

Evidence: [byte anchors, input identities and native summary](../../condensed/validation/ic15-floppy-driver-contract-audit-2026-10-24.json).
Scope is original IC15 v1.11, original OS2.24 and the HD floppy boot path.
All addresses below are hex. Static behavior, native observation and physical
interpretation are distinct. No new hardware image was produced for this audit.

## Mapping and ownership

- Instruction window1 uses selector0790, installed at ROM209B/209F. Under this
  retained ROM mapping, logical4000..7FFF corresponds to equal ROM offsets.
- The low interrupt stubs use the retained ROM alias0780. This is an established
  native context, not a new claim about physical power-on selector defaults.
- Operand window1 uses03F0 work RAM:4800 is the result/command buffer;4820 is
  the FDC-completion flag;4821 caches the last cylinder;4822/4824 hold the next
  payload destination. These addresses are not reads from the same ROM page.
- Operand window2 uses0798: table8904 refers to ROM file6904, bytes03 BF02.
- Operand window3 uses0400: E000 auxiliary/status, E002 FIFO, F000 I/O latch,
  F002 port-B controls. IC4 count/address/control are0118,011A..011C,011D.
- RegisterB3 is a live completion-state byte. Bit7 gates the latch pulse in the
  low completion handler; bit0 is set by that handler. It is not ordinary RAM.
- Original IRQ routines preserve flags/registers and operate under these bank
  assumptions. An authored driver must own its own register/stack/vector state;
  it cannot call the original handler after installing different mappings.

## End-to-end state machine

| Phase | ROM evidence | Outcome / next transition |
| --- | --- | --- |
| Reset, mappings, interrupt baseline |2080..2189 | Establish work/ROM/MMIO mappings, acknowledge011D, initialize0110/0112, CPU masks and I/O latch; enter4140. Electrical meaning of every IC4 bit remains separate. |
| Boot/configuration selection |4140 onward; init call42E4 | Setup and selected boot path can choose different devices. Do not generalize the floppy trace to SCSI. |
| Controller reset/clock preparation |4A00..4A1F;49D3;4A67..4B08 | Software reset36; original auxiliary27 exchanges and delay. Treat27 as observed bytes, not a proved START CLOCK command; generic72069 naming does not establish72068 behavior. |
| Controller parameters |4A20..4A26;4B09..4BC6 | SPECIFY03 BF02; auxiliary5B internal mode,4F format, each response drained and controller returned to idle. |
| Drive/media controls |4BC7..4C20;4DA3..4E4D | SENSE DRIVE status; F002 bit2 low/high transactions and density read at bit1; selected4B HD/0B DD. Preserve unrelated port bits. Polarity/electrical timing needs board evidence. |
| Recalibrate |4A35→4C21..4C84 | Clear completion flag, configure interrupt delivery, send07/00, wait for FDC completion, restore state, settle and establish cylinder0. A reported target seek alone is not physical calibration. |
| Header read |4E4E..4EF7 | Read cylinder0/head0/sector1,512 bytes into work buffer; compare boot signature; error/retry path recalibrates and restores requested CHS. |
| DMA preparation |4F74..4FBE | Word count/address stores, byte high-address store; B3=80; program D7. Initial header count0200; payload count2400. Acknowledge011D at appropriate lifecycle boundaries. |
| Command submission |4EF8..4F56;49B2..49FF | Read46, drive/head, C/H/R/N, EOT12 for HD or09 DD, GPL54, DTL00. Poll direction/readiness before every byte. Save0115; use11 and CPU masks00/20 during original interrupt-driven operation. |
| DMA-completion dependency |0130→02E0..0307 | Set B3 bit0. When bit7 set: readF000, OR03, write; AND FD, write; read011D. **FD clears bit1 only: bit0 remains set.** The source-to-vector delivery/timing of this structural stub is not established by the native floppy trace. |
| FDC result completion |013F..019F;4F57..4F73 | FDC ISR issues SENSE INTERRUPT when appropriate, drains result bytes, then sets4820. Foreground waits for4820, restores0115/register state and checks carry from status. DMA count zero is not this whole transition. |
| Payload progression |4FBF..5090 | Motor on; cylinders1..38 hex, both heads,9216 bytes per track. Advance destination only after successful track;112 tracks load1032192 bytes from file4800..1007FF into physical0..FBFFF. |
| Recovery/failure |4ED1..4EF7;5091..50B7;50DA onward | Retry counter is bounded at8 attempts; recalibrate/recover before retrying requested CHS. Exhaustion enters failure UI/return path. Genuine transport retry execution remains unqualified in the current native model. |
| Cleanup/handoff |4FE5;4CD6;474F..4757 | Motor-disable0E and response/idle drain; on success disable interrupts, map fetch window3 to payload page0, jumpC000. Authored code must reinitialize its own runtime. |

The original foreground check at4F67 tests ST0 bit6; this does not justify
weakening the authored driver's checks of other error bits or incomplete DMA.
Normal original-ROM reads do not establish its behavior under malformed commands.

## Completion sequence is an open hardware obligation

The completion stub is real, byte-checked code. Its operation is exact:

```
B3 |= 1;
if (B3 & 0x80) {
    value = read(F000);
    write(F000, value | 0x03);
    write(F000, (value | 0x03) & 0xFD);
    read(011D);
}
```

It must not be paraphrased as clearing both low bits or simply restoring the
original latch. Low bits finish as01. It is a strong candidate for the missing
transfer-termination obligation, consistent with observed End-of-Cylinder and
overrun after DMA count0. **Physical causation, exact source/vector delivery,
required pulse timing and the safe authored implementation remain open.**
Do not assert undocumented electrical behavior or insert this sequence blindly.
A polling implementation must prove latency, ownership and acknowledgment;
an interrupt implementation must additionally establish delivery/vector context.

## What the fresh unchanged-ROM trace proves

Fresh isolated native NVRAM, unmodified v1.11/OS2.24, ordinary boot, read-only
observers: handoff occurs at frame464 and all1032192 loaded bytes match exactly.
There are113 D7 DMA starts: one512-byte header and112 tracks of9216 bytes.
Original0115 writes include11; CPU masks at DMA programming are00/20.

Only four F000 writes were observed before handoff, all from reset/startup.
**No F000 completion-stub writes occurred in this run.** The native fast path
copies the requested bytes, zeroes the DMA count and directly enters FDC result
phase. It does not require a separately delivered DMA-completion pulse.
Therefore this successful unchanged-ROM run demonstrates native loading but
cannot validate the missing physical completion sequence. Merely rerunning
more programs against that fast path cannot close this gap.

The first observer attempt used an unaligned IC4 tap start0115 and was rejected
by MAME. It was corrected to0114 with byte masks decoded; the final run retains
all handoff, exact-byte and immutable-input checks. Tap PCs are generally the
post-instruction PC; byte anchors use instruction-start offsets.

## Comparison with current authored BSP

| Obligation | Current state | Remaining acceptance |
| --- | --- | --- |
| Bank/stack/register ownership | Completion leaf restores selector3, PSW/masks/WSR and stack; normal/remapped-selector native checks pass | Physical controlled-read state check remains pending. |
| Initialization, format, motor, calibration | Added incrementally; physical CAL0020 and SEEK3920 observed | Consolidate lifecycle once; do not infer all individual changes were necessary. |
| Exact read command | ROM EOT/GPL/DTL matched; raw FIFO trace verifies first descriptor command | Test physical termination including last sector and head/track transitions. |
| DMA width and transfer | Word accesses added; physical DMA reaches0 | Verify destination bytes/CRC on hardware, not just count. |
| DMA-completion pulse/acknowledgment | Bounded polling leaf performs exact OR03/AND FD writes then011D read before results; independent oracle and omission controls pass | Physical signal reception and electrical timing remain unqualified. |
| IRQ policy | Foreground completion leaf masks interrupts with PUSHA, then restores caller state with POPA; ROM uses0115=11 with ISR paths | Blocking API is not realtime-safe; hardware qualification remains pending. |
| Results | Bounded seven-byte collection, one-byte80 handling, strict error checking | Cover result-ready before DMA, late overrun and interrupted transfer with independent protocol checks. |
| Retry/reset | Recalibrates after invalidation, preserves successful controller state | Verify recovery preserves all selectors, flags, media ownership and immutable sectors. |
| Writes/persistence | Native write/readback and refusal gates pass | Separate physical read-only qualification before owned-sector write/power-cycle/extraction. |

## Gate before the next hardware candidate

1. Close the source-to-completion contract or explicitly justify a bounded
   authored polling replacement, including the exact F000/011D sequence and
   preservation/latency constraints.
2. Add an independent protocol observer that detects omitted termination even
   when the native fast DMA model returns success. Negative controls must fail
   for missing pulse, wrong latch mask, premature result consumption, incomplete
   data and status suppression. Synthetic protocol tests are not silicon proof.
3. Make the authored driver conform once, then rerun data/ownership/failure and
   reset-recovery checks. No End-of-Cylinder/overrun error masking.
4. Publish one controlled read-only hardware test with known byte/CRC checks
   across boot/header/descriptor sectors and track/head boundaries. State its
   expected result and evidence needed before asking for another image swap.
5. Only after reads qualify, test writes strictly inside reserved sectors,
   neighboring-sector preservation, power-cycle persistence and PC extraction.

This is a completed bounded static/native audit with explicit open dependencies,
not full boot-ROM semantic understanding or physical driver qualification.


## Reproduction

Regenerate the static views with the existing tools, keeping outputs private:

```powershell
python scripts/analyze_firmware_routines.py roms/BOOT/Roland_S-760_v1.11.BIN scripts/firmware_manifests/ic15_exploration.json --output temp/work/floppy-audit/rom
python scripts/firmware_coverage.py temp/work/floppy-audit/rom/analysis.json --output temp/work/floppy-audit/rom-coverage.json --payload-start 0 --payload-end 0x8000
python scripts/analyze_firmware_routines.py S760224.IMG scripts/firmware_manifests/os_exploration.json --output temp/work/floppy-audit/os
python scripts/firmware_coverage.py temp/work/floppy-audit/os/analysis.json --output temp/work/floppy-audit/os-coverage.json
```

The [read-only observer](observers/ic15-floppy-lifecycle.lua) is project-authored
and contains no original ROM bytes. Run it against immutable original inputs in
a fresh private MAME working directory. Stage the original OS as
`roms/s760/s760224.img`, set S760_ROM_BOOT and S760_FLOPPY to absolute paths,
and pass isolated rompath/nvram/cfg paths, video/sound none, nothrottle,
autoboot_delay0, the observer's absolute path and str50. It writes audit.json
and loaded.bin and stops at the original4755 handoff or2400-frame bound.
Independently require handoff=true and compare loaded.bin to original OS
slice4800..100800 (end exclusive); do not accept mere process exit as success.
The native summary in the durable JSON records exact input/executable/observer
hashes, count widths and every observed pre-handoff F000 write.

Fresh classified-byte coverage is ROM26277/32768=80.19%, OS77680/1032192=7.53%,
both unchanged (+0.00 percentage points) from the comparable accepted baseline.
This audit adds semantic/model-limit evidence, not newly classified bytes.
Overall decoding completion remains not yet quantifiable.

## Authored polling replacement and software qualification (2026-10-24)

The blocking BSP now owns completion in `__s760_fdc_wait_tc`, rather than relying
on the unqualified interrupt route. It maps data selector3 to0400, samples the
word count0118, then performs the exact ROM F000 OR03/AND FD/011D sequence when
count reaches zero. Selector3 and caller PSW/masks/WSR are restored on every
exit. PUSHA masks interrupts during this foreground wait: this is a deliberate
blocking API, not a realtime-safe design. Result-ready with count still pending
proceeds to strict status collection; it is not accepted as a successful read.
Overrun and End-of-Cylinder errors remain errors.

Decoded instruction bounds are at most14 instructions between count samples
excluding the sample instruction, five instructions from the zero-count sample
to the high write, two to the low write and one to acknowledgment. These are
instruction-count constraints, not electrical pulse width, bus-cycle or physical
worst-case timing proof. Unsigned timer elapsed windows are bounded to32767
ticks and64 windows, with an independent65535-poll cap per window. Closing
media stops DMA, resets/drains the FDC, sends motor-off0E and releases ownership.

A read-only bus observer and independent protocol oracle require completion
before the seven result bytes, preserve unrelated latch bits and reject status
errors. Thirteen host cases cover all256 initial latch values and omitted,
wrong-mask, early-result, incomplete-DMA, IRQ and status-suppression controls.
Seven native cases cover normal/remapped selector and five deliberate faults:
missing pulse, wrong mask, missing acknowledgment, premature results and stalled
DMA. The first four faults still pass native CRC reads but fail this separate
oracle; stalled DMA times out with state/guards intact. Sixteen media and four
journal regressions pass. Both stock and project GB-6 ROMs boot the exact same
new image and pass six known CRC reads with immutable disk export. All17313
final code instructions across149 sections independently decode.

Durable identities, results and limits are in
[completion qualification](../../condensed/validation/ic15-floppy-completion-qualification-2026-10-24.json).
The controlled candidate is `compiler/dist/s760-read-only-completion-20261024/S760READ.IMG`,
SHA256 `d5f20a94aeb42ab5eb187aa7b8f36c065f6b8a3720aa024065a1346977a6606e`.
It reads LBA0,2052,2069,2070,2087,2088; the latter five contain authored known
vectors. F1 selects/cycles details; F2 returns to summary. No journal writes or
log extraction belong to this disk. Task25.3.4 remains pending physical evidence;
physical writes/persistence remain gated afterward. Native LCD pixel captures
are partial/mixed despite complete eight-row VRAM; tracked separately as BUG-267.
Neither the capture nor this protocol oracle proves silicon behavior.

## Physical controlled-read follow-up

Task25.3.4 passed on2026-10-24: the user's S760READ photos show all six expected
CRCs and case1 clean results/STATE0000. See the
[physical finding](../../hardware/floppy-read-qualification-2026-10-24.md).
This qualifies the whole authored read candidate on the reported setup, not an
isolated electrical cause, original interrupt delivery or every earlier patch.
Writes, neighbor preservation, persistence and log extraction remain pending.
