# S80C196KB instruction audit

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

**Task 2 native instruction-set audit is complete.** Independent encodings,
decoder boundaries and bounded native/lifted execution pass. This qualifies the
current target policy and native model; physical acceptance remains task 25.
Current evidence: `evidence/ccr-board-20261021-observations.json` and the matching
qualification record. Earlier dated results below remain historical evidence.

`isa-manifest.json` inventories 96 documented KB mnemonics and 322 forms,
including the documented but target-prohibited DJNZW. It records lengths,
opcode families, addressing domains, register alignment, flag references,
applicability and errata. The separate fixture
`tests/toolchain/fixtures/s80c196kb-vectors.json` contains 322 form vectors,
24 additional boundary vectors and 12 invalid-field vectors. These facts were
entered from Intel's documentation, without importing encoder tables or deriving
the inventory from original firmware usage.

## Primary references

- Intel *80C196KB User's Guide*, 270651-003:
  [PDF](https://www.syndex.org/kernels/196/27065103.pdf). Printed pp.9-22,
  especially operand alignment/addressing and Tables 3-1A/B/C and 3-2A/B.
- Intel *1991 16-Bit Embedded Controller Handbook*, chapter 3:
  [archive mirror](https://ftpmirror.your.org/pub/misc/bitsavers/components/intel/_dataBooks/1991_Intel_16-Bit_Embedded_Controller_Handbook.pdf).
  Object-code diagrams, operand definitions and per-instruction flags; printed
  p.3-20 (PDF index 192) for IDLPD, p.3-62 (index 234) for exchange instructions,
  and p.3-8 (index 180) for BMOVI. Reference file hashes are in the manifest.

Downloaded manuals and rendered review pages stay under
`temp/work/compiler-isa-20261021/references/`; they are not SDK dependencies.

## Resolved assembler policies

| Case | Decision |
| --- | --- |
| SKIP | No authored operands; canonical bytes `00 00`. Its second byte is consumed and ignored. Use explicit data bytes for noncanonical padding when preserving a raw stream. |
| IDLPD | Require `#key`, encoded `F6 key`. Keys 1 and 2 select idle/powerdown; other eight-bit keys request reset. No operand, a register and out-of-byte values are errors. Authored v2 permits a symbolic key with a typed unsigned-byte fixup and final range checking. |
| XCH/XCHB | KC-only per Intel's per-instruction headings; rejected by the default KB profile. |
| BMOVI, DPTS, EPTS | KC-only; rejected by the KB profile even if a generic table/native handler recognizes them. |
| DJNZW | Intel's KB guide warns the documented stepping is not functional. The actual S-760 stepping is unqualified, so the default profile prohibits it. Native emulation is not stepping evidence. |
| Shift count registers | Only 18H..FFH are legal; 10H..17H are SFRs and rejected by the KB profile (handbook 3-1). The earlier minimum-register boundary vector was corrected from 10H to 18H (BUG-199). |
| Register fields | Known literal direct byte/word/long registers must be within the register-file byte-address range and aligned to their documented operand width. Typed unresolved-register fixups remain task 3. |

`Assembler()` defaults to `s80c196kb`. Explicit
`Assembler(target_profile="mcs96-family-raw")` retains generic byte-encoding
research such as BMOVI/DJNZW. This profile is not a KB hardware capability claim.
The historical `ZERO_OPERAND_OPCODES` table remains available to the legacy
reconstruction path; the authored assembler uses `NO_OPERAND_ENCODINGS` and the
keyed IDLPD encoder instead. Original firmware round-trip tests remain distinct.

## Summary-table errors

Visual review confirms that KB Guide Tables 3-2A/B contain inconsistencies.
The per-instruction Intel handbook diagrams and addressing-field sizes resolve:

- CMP indirect opcode: `8A`, rather than the table's `AB`.
- ANDB long-indexed length: 5 bytes for two operands, 6 for three.
- Conditional jumps: 2 bytes including displacement; JNC is `D3`, JC is `DB`.
- IDLPD: 2 bytes including the key, despite the KB summary's one-byte entry.
- `LBSZE` in the table means `LDBZE`.

These are documentary discrepancies, not reasons to change correct existing
encoders. The fixture checks the corrected independent values.

## Native and decoder disagreement

The earlier cold invalid-key FD probe confirmed that the one-byte native handler
executed FD as NOP instead of resetting (BUG-179). Both SLEIGH and native code
now consume F6/key. The analyzer no longer shortens the decoder's result.
All 256 key bytes retain the following instruction boundary and are passed to
the SLEIGH mode operation; legal keys preserve flags and invalid keys reset.
Bounded analysis rejects a truncated key, even though pypcode pads short inputs.

The rebuilt native core implements keyed CPU/peripheral reset, idle with live
peripheral scheduling, and powerdown with frozen clocks and aborted A/D. Cold
authored-ROM probes verify invalid keys, ADC interrupt wake/return, mask/global
controls, preserved carry and exact stack restoration. CCR is loaded once per
reset from DATA[2018H] before the first guest instruction and cached thereafter.
Bit0 gates powerdown while leaving idle available. Guest reset and checkpoint
tests independently change the live latch before verifying reload/restoration.

The [board wiring audit](../../../docs/hardware/cpu-power-modes.md) corrects the
earlier generic external-wake interpretation: Roland schematic p18 straps VPP to
VCC; Intel requires VPP to discharge before clocks resume. The schematic-derived
S-760 profile therefore remains stopped on FDC/MIDI external input, regardless
of masks. Timer/TX and checkpoints remain stopped; ordinary machine reset clears
peripherals and reenters authored code. No invented oscillator delay is used.
Previous wake/TX-resume records are preserved as observations of the old generic
model, not board parity. The disabled-key fall-through behavior is an explicit
native model derived from legal key plus disabled entry, not a measured silicon
sequence. CPU-only reset retains current native selector semantics; physical IC4
reset decode and voltage/crystal/UART timing remain later qualification.

Cold native SKIP probes reach a unique result marker with the correct two-byte
encoding. A deliberately corrupted one-byte version fails that same marker
check. The probes use a wholly authored 32 KiB ROM and a blank ROM-loader
placeholder disk; Lua only observes CPU state. They do not use Roland routines,
force guest RAM/PC, qualify the real IC15 disk loader, or close application-boot
requirements. The independent task 2 ISA gate now passes; real-loader boot and
physical qualification remain later gates.

Run host vectors with `python -m pytest tests/toolchain/test_target_isa.py` and
native diagnostics with `python -m pytest tests/toolchain/test_native_isa.py`.
See `isa-disagreements.json` and the spec verification log for identities/results.

## Arithmetic execution and flag qualification

Independent native boundary probes found BUG-184: N followed the wrapped sign
instead of the algebraically correct signed result on overflow, subtraction did
not latch VT, and ADDC/SUBC could set a previously clear Z. Intel 1991 handbook
p.1-21 and the per-instruction flag tables resolve all three. Corrected common
byte/word helpers pass 80 arithmetic boundary cases, 8 three-operand alias cases,
and 5 signed/overflow branch consumers. This is bounded execution evidence for
ADD/ADDC/SUB/SUBC/CMP and their byte variants, not all addressing forms.

A generic p-code interpreter independently exposed BUG-185: missing SUBB result
write, wrapped-sign flags, carry/borrow edge mistakes and destination aliases
being written before flags read their sources. Canonical SLEIGH was corrected,
compiled and installed. The 80 lifted boundaries and 8 alias cases pass. The
interpreter only implements generic bit-vector primitives; expected flags use
unbounded signed arithmetic. Tests explicitly adapt the existing abstract SLEIGH
PSW flag-byte placement; that placement is not hardware ABI acceptance.

Source/tool/fixture identities and before/after results are recorded in
`evidence/powerdown-alu-20261021-observations.json`. All other instruction,
addressing, flag, stack and physical acceptance remains task 2.4.

## Unary, sign extension and logical addressing

Intel 1991 handbook pp.3-9/3-10 specifies CLR/CLRB's Z=1, N/C/V=0 with
VT/ST preserved. Cold probes exposed BUG-186: the native handlers previously
left all flags unchanged (20 failures). The rebuilt handlers now set the defined
flags. CLR/NOT/INC/DEC/NEG word/byte variants pass 100 native and 100 lifted
boundary cases, including clear/sticky VT/ST seeds and adjacent-byte canaries.

EXTB and EXT must sign-extend the narrow byte/word to word/long (pp.3-18/3-19).
BUG-187 widened the masked source before applying sext, losing its sign. SLEIGH
now extracts a narrow temporary. Twenty native and twenty lifted cases check
zero, one, signed extrema and all-ones with nonzero upper canaries; eight
previous lifted failures now pass. Native observation reads the full 32-bit
register group, not only its low half.

AND/OR/XOR word/byte probes pass all six source addressing forms: immediate,
direct register, indirect, postincrement, negative short-indexed and explicit
long-indexed. Thirty-six native and thirty-six lifted executions verify result,
Z/N, cleared C/V, preserved VT/ST and exact pointer side effects. Bounded values
and these addressing contexts do not establish every ISA operand/alias case.

Current bounded execution coverage is summarized below. Host encoding vectors
remain independently checked across all 322 documented forms.

| Group | Bounded execution evidence | Not established by these checks |
| --- | --- | --- |
| Arithmetic ADD/ADDC/SUB/SUBC/CMP byte/word | Independent immediate bounds; all six source modes; ADD/SUB three-operand modes and source aliases; signed branch consumers | Special-register and broader operand aliases |
| Unary CLR/NOT/INC/DEC/NEG; EXT/EXTB | Direct bounds, exact flags, byte canaries and full extended destination | Special-register operand contexts |
| AND/OR/XOR byte/word | All six source modes, broader direct values, self aliases, three-operand AND modes and aliases | Broader special-register aliases |
| SHL/SHR/SHRA byte/word/long; NORML | 96 native + 96 lifted result/count/flag cases, zero-count C, low-five-bit register counts, over-width shifts; supplemental count/destination aliases | Special-register/stack-pointer count contexts |
| Multiply/divide | Signed/unsigned byte/word, two/three-operand multiply, all six source modes; quotient/remainder and KB overflow limits | Divide-by-zero/undefined-output policy and wider aliases |
| LD/LDB/LDBZE/LDBSE; ST/STB | All legal source/destination addressing modes, result, flags and exact pointer increments | Special-register aliases and board memory-boundary contexts |
| CMPL/BMOV | Long comparison sign/overflow bounds; one/three-word block copy, pointer increments, unchanged CNTREG and flags | Zero-count full-address wrap, pointer/count aliases and MMIO effects |
| Stack/calls/control | All 16 conditional branches across five flag states; bit branches; DJNZ wrap; nested short/long calls/RET; jumps; all PUSH/POP modes; concrete PUSHF/PUSHA/POPF/POPA frames; TRAP and RST | Broader SP/pointer/SFR aliases; complete physical CPU qualification |
| EI/POPF/POPA interrupt delay | Cold guest creates a pending ADC interrupt; each enable path executes the following instruction before vectoring and balances SP | Physical interrupt/peripheral timing remains separate |
| SKIP/IDLPD | Length, keyed reset/idle, CCR data fetch/cache/disable, board VPP stop/reset and stopped checkpoint/timer/TX cases | Physical disabled-entry control flow, IC4 reset decode, voltage/crystal/UART timing |


Before/after JUnit and current identities are recorded in
`evidence/unary-logic-20261021-observations.json`. This is historical bounded evidence;
the later CCR/board record closes native task 2.4.

The CLR correction also exposed BUG-188 in the legacy isolated flag-frame
fixture: its manual sequence executes CLRB after PUSHF, so the live PSW is 8000
(Z set), while the saved frame must still be 8005. The phase-specific assertion
was corrected; frame words, window/mask restore, stack pointer and guard checks
remain exact. The isolated fixture and two control/timing regressions pass. This
legacy state-forcing fixture remains a unit regression, not cold-ROM acceptance.


## Historical task 2.4 execution matrix — 2026-10-21

Completed the existing execution-matrix task **2.4.4.2.3** and its **2.4.4.2/2.4.4** parents, without adding checklist levels. The parent ISA gate remains open for **2.4.3.3**.
`execution_matrix.py` provides 238 independent data/ALU/multiply/divide scenarios
for each native/lifted backend; eight additional tests reject illegal shift-count
SFR addresses. The final native subset passes **463 tests** including 96
shift/normalize cases and 121 control/stack/interrupt cases. A supplemental
native/lifted alias suite passes **34 tests**. The host/corpus/original-image and
lifted suite passes **1,464 tests** with no skips.

BUG-189..200 cover reproduced shift/NORML, SUB postincrement, divide packing,
sticky branch VT, PUSH pointer, RST, CMPL, BMOV count, signed divide overflow,
shift-count legality and flag-stack byte-order disagreements. Native fixes were
rebuilt through the referenced CPU/codegen/disassembler projects; actual SLEIGH
was compiled and installed. The concrete stack checks use externally specified
bytes, so a mutually reversed push/pop round trip cannot hide a layout error.
The abstract SLEIGH PSW flag-byte location remains an analysis convention.

Intel handbook 3-1 restricts shift-count registers to 18H..FFH and masks values
to five bits. Pages 3-46..3-53 assign carry only inside their shift loop; a zero
count therefore preserves C. The KB-specific flag description at printed 4-16
(PDF page 254) specifies result-MSB N even at count zero, any-transition left
shift overflow, and signed divide overflow below -127/-32767. Page 3-7 explicitly
preserves CNTREG for BMOV; pages 3-27/3-29 preserve flags for JST/JNST. Existing
summary-table errors and the earlier incorrect 10H boundary vector are not
accepted as primary evidence.

All reports and source/tool/image identities are linked from
`evidence/matrix-20261021-observations.json`. No full-ISA/native/physical gate is
closed by these bounded checks. Additional contexts not established are listed above;
CCR/oscillator qualification remains BUG-179. Original IC15/OS hashes are
unchanged. C11/full C++17 implementation and authored disk-OS boot acceptance
remain later tasks.

Full repository regression: **3,202 passed, 2 existing authored disk-OS skips**, 812.54 seconds. Final native binary SHA-256: `dd4580938f3b3593a9a132c1761562b379e8dd0c60be014ceabea182a065293d`. SLEIGH stack changes occurred during the full run; the complete affected host/lifted suite was rerun against the final language (1,464 passed). Separate supplemental evidence is retained, without claiming one frozen-input full-suite SLEIGH run.

## Native task 2 closeout — 2026-10-21

The later `ccr-board-20261021` evidence supersedes then-open CCR/oscillator and
generic-wake interpretations above. Required native ISA, independent vectors,
decoder/field boundaries and distinct corpus/relink checks pass without skips.
All 95 permitted mnemonics/321 legal authored source forms are represented;
this is source presence plus bounded semantic observations, not an execution
trace or exhaustive operand/address/alias proof. Undefined outputs, zero-count
BMOV full-address/MMIO effects and broader SFR/SP aliases remain unmeasured.
The two full-repository authored boot/display skips belong to later task 7 and
are not used to qualify the ISA gate. C11/full C++17 and physical acceptance
remain required future work. BUG-179 and BUG-201 are resolved in the native model.
