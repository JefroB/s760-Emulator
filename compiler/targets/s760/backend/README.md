# S80C196KB backend contract

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The backend targets ABI `s760-abi-v1` and the pinned LLVM20.1.8 dependency.
It emits source-first assembly; the existing canonical assembler/linker owns
final instruction bytes, typed relocations and board placement. No host or
MSP430 code generator is an S-760 fallback.

| Operation | Lowering and verification |
| --- | --- |
| Byte/word arithmetic, bitwise operations, shifts, casts | Native instructions on allocated aligned registers; independent native results include signed narrowing, variable shifts and rotate idioms. |
| 32/64-bit add/sub, comparisons, bitwise operations, shifts | Legalized word operations, explicit select CFG/PHI diamonds and shift helpers; carry/borrow and shifts across word/half-width boundaries are executed. |
| Multiply/divide/remainder | Width-specific target runtime calls; unsupported high/low native multiply nodes are expanded, not advertised as legal instructions. |
| Float/double arithmetic and conversions | Software helper calls with target-width scalar transport; the C runtime supplies binary32/binary64 arithmetic, comparisons and conversions in its documented fixed floating environment. |
| Loads/stores, pointers, packed records, bit fields | Legal byte/word accesses; misaligned values are decomposed. Native packed/bit-field values are checked independently. |
| Switches/selects/branches | Comparison trees and select diamonds; conditional branches use an inverse short guard around an unconditional long jump. No unsupported jump table is generated. |
| Calls and stack frames | ABI-v1 fixed/aligned frames, spills, recursion, dynamic allocation and stack save/restore. Fixed sizes/displacements/alignment outside the near representation fail explicitly. |
| Volatile accesses and fences | Width/order/count remain observable. Fences constrain compiler and scheduler memory motion; this in-order uncached CPU needs no extra hardware fence instruction. |
| Atomics | AtomicExpand emits target runtime calls with16-bit C ordering parameters. The C runtime supplies sized1/2/4/8 and generic operations with bounded interrupt exclusion; asynchronous IRQ/interleaving acceptance remains task13. |

All general allocation uses ABI caller-saved bytes20..27 and40..5F; word registers
are even. SP, BP, FP, the zero/SFR region and other hardware registers remain
reserved. The small shift helpers use the native four-byte-aligned R20/R22 pair.
LLVM machine-instruction verification is enabled for every compilation.
The allocator spills around calls; a30-value native fixture forces values to
survive a separately authored callee that deliberately destroys every caller-saved
word except its return value. Frame pointers keep stack references valid
through calls and dynamic allocation. Automatic checks bound fixed/aligned frames,
outgoing argument budgets and dynamic allocations to the fixed near board stack.
Dynamic checks retain the unrounded extent to reject alignment overflow, while
zero-size allocation remains valid. The runtime adds stack/heap canary checks;
startup/IRQ budget initialization remains task13.

`-O0`, `-O1`, `-O2`, `-Os` select frontend optimization and the corresponding
backend allocation level. `Os` uses the O2 backend after size optimization in
Clang. Cross-bank tail calls remain disabled. Unknown operations/intrinsics and
standalone SJLJ setjmp/longjmp remain hard errors rather than no-op fallbacks.
GNU inline assembly constraints are not offered; use separate assembly units.
Full C/C++ library/frontend conformance and the installed driver are later gates.

## Helper ABI

`helper-cases.json` records representative source-to-helper selections, exercised
at every optimization level. The complete pinned LLVM libcall-name catalog and
target runtime export/availability inventory are described in the
[runtime guide](../../../rt/README.md). Target helpers use
ordinary ABI-v1 scalar slots/returns, with the following type distinctions:

- `hi`, `si`, `di` designate16,32,64 integer bits. `__mulhi3` takes/returns16;
  `__mulsi3` takes/returns32, and `__muldi3` takes/returns64.
- `sf`/`df` designate IEEE binary32/binary64 bit transport, without hardware FPU.
- LLVM's software comparison results are32-bit signed values, even though C
  `int` is16 bits. Define comparison helper results as `__INT32_TYPE__`, not
  the target C `int`. Integer/float conversions likewise follow the emitted
  bit-width family: a16-bit int may be extended to a32-bit helper argument.
- Atomic memory orders are C `int16` for both sized and generic calls. The
  identified AtomicExpand copy corrects the pinned upstream hardcoded i32 TODO
  only for MCS96; it preserves the original source and other targets' behavior.
  Generic atomic sizes are target `size_t16`. Sized CAS has expected-pointer,
  desired-value and success/failure orders, without a weak argument.
- `memcpy`/other C memory functions use near pointers and `size_t16`. Missing
  helpers fail linking with source provenance; an ABI identity anchor alone
  cannot provide runtime functionality.

`compiler/rt/mul16.asm` implements low8/16-bit product helpers using the native
aligned unsigned multiply; low product bits agree for signed/unsigned operands.
`compiler/rt/shift32.asm` implements defined32-bit shift counts0..31 using the
native grouped instructions. `compiler/rt/atomic16.asm` supplies bounded aligned
fetch-add/CAS16 operations on CPU-owned fixed near RAM, with interrupt state
preservation and no spinlock. These small helpers remain in the original backend
fixture. The runtime builder instead selects its complete C/assembly helper set,
which includes headers and generic/width-specific atomic operations. Neither
implementation supports atomic DMA/MMIO ownership.

## MMIO interface and evidence

`compiler/include/s760/mmio.h` provides explicit8/16-bit volatile reads/writes
and compiler/system memory barriers. Logical addresses use the caller's fixed
data mapping; word addresses must be even. Functions preserve selectors and
interrupt state. Barriers clobber compiler memory knowledge, without altering
arithmetic flags or reserved registers. Device ownership and real drivers remain
board-support tasks20/21.

Run a fresh authored native program through the real IC15 loader:

```powershell
python -m compiler.s760_backend_probe -O 2 --seed 1894 --work temp/work/my-backend-check
```

Each run preserves generated C, seed/parameters, compilation/tool identities,
final image/map, independent SLEIGH disassembly, loader/CPU/display observations,
wide result words and bus access events. Expected values use Python arithmetic
with explicit16/32/64-bit masks and signed interpretations. Seeds change volatile
inputs; O0/O1/O2/Os agreement supplements independently expected results.
Wrong-result and removed-volatile-store controls must reject. The latter can
retain every computed result while violating the independent bus witness.

The bus test uses explicitly reserved ordinary near RAM to observe exact access
width/order/count without mutating a device. It proves the generated access
sequence, not a new physical device measurement. Existing actual VDP writes and
CRT-pixel checks remain in the loader/display fixture. Optimized C++ static
initialization/template calls and aligned singleton throw/catch supplement the
integer corpus; production RTTI, cleanup/rethrow and bank-aware unwinding remain
mandatory later milestones. Physical S-760 parity remains task25.
