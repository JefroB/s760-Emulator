# S-760 freestanding C runtime

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The optional [C++17 ABI bundle](../targets/s760/cxx17-runtime.md) lives under
`cxx/`. Its licensed libc++abi sources and authored target services are compiled
separately by `compiler.s760_cxx_runtime_build`, against an identified C bundle.
The common C runtime also provides guards, exit registrations, TLS finalization
and terminal policies. The [task18 unwind contract](../targets/s760/cxx17-unwind.md)
describes typed catches, dependent propagation ownership and bank/IRQ restoration.

This library is authored for `mcs96-unknown-none`, ABI `s760-abi-v1`.
It uses no Roland OS routines, host C library, host include paths or host floating
instructions. Full C/C++ conformance, general startup/IRQ integration and physical
hardware qualification have separate spec gates.

Build identified target objects into a fresh directory:

```powershell
python -m compiler.s760_runtime_build --work temp/work/my-runtime
python -m compiler.s760_runtime_probe --runtime temp/work/my-runtime --group integer --work temp/work/my-runtime-check
python -m pytest tests/toolchain/test_c_runtime.py -q
```

The compiler tools must already be built by `compiler.llvm.build_port`.
`runtime.json` records the sysroot, source/license hashes, compiler records,
object hashes, the BSD-3-Clause / Apache-2.0-with-LLVM-exception license inventory,
all exported symbols and dependency closure. `read_runtime`
rejects stale source, mixed ABI/sysroot, changed/missing/extra objects and missing
dependencies. These are loose target objects; installed SDK packaging and normal
driver library selection remain later work. The native probe selects the needed
object closure and records the selected members.

The sysroot at `compiler/sysroot` contains the mandatory freestanding C11 headers,
`stdatomic.h`, and the memory/allocation/nonlocal-jump interfaces implemented here.
The mandatory headers derive from the pinned LLVM 20.1.8 Clang headers, with the
upstream license retained. `s760/profile.h` checks the target, ABI revision and
freestanding mode and declares the optional complex, thread-library and VLA
facilities unavailable. The backend's VLA extension is separately tested.
The fixed `FLT_ROUNDS=1` and zero atomic lock-free macros are target adaptations.
Both the compiler bridge and runtime loader validate the complete sysroot file
inventory and ABI/layout hashes. Explicit `-nostdsysteminc -nobuiltininc` plus the
single target system include directory exclude host resource/system headers;
environment include paths cannot inject a hosted `stdio.h`.

`compiler/targets/s760/runtime/helper-catalog.json` lists all 598 entries in the
pinned LLVM `RuntimeLibcalls.def`, including entries with no default symbol.
The build adds availability for every entry and a separate complete export map
for target-specific/atomic helpers. A catalog entry does not assert an
implementation: hosted `libm`, unsupported wide formats and later C++ exception
services are not silently supplied by a host library. The existing backend
helper-selection tests exercise the calls actually selected for target C
operations. Missing dependencies remain hard link errors.

## Arithmetic, memory and floating environment

Integer suffixes `qi/hi/si/di` mean 8/16/32/64 bits. Word-array multiplication and
restoring division avoid recursive wide arithmetic libcalls. Signed division
truncates toward zero, remainder has the dividend's sign, and division by zero
terminates with reason 1. Direct signed helper calls for MIN/-1 return MIN bits
and zero remainder; the corresponding overflowing C expression remains undefined.
Shifts have the source language's defined count range. Byte wrappers explicitly
call word helpers so optimization cannot narrow their arithmetic into self-calls.

Memory operations preserve byte values and return the original destination.
`memmove` handles both overlap directions; `memcpy` retains the usual nonoverlap
precondition. Volatile byte accesses prevent optimizer loop-to-libcall recursion.

Software binary32/binary64 arithmetic and conversions derive from the pinned
LLVM compiler-rt sources under `softfloat/`. `upstream.json` binds original URLs,
revision and original/adapted hashes; exact patches and the Apache-2.0 license
with LLVM exception are included. Target adaptations provide comparison wrappers
in the authored assembly dialect and quiet signaling NaNs on format widening.
The comparison helper result is **32 bits**, even though target C `int` is 16.
Atomic ordering arguments and generic operation sizes are **16 bits**.

The selected environment uses round-to-nearest/ties-to-even, gradual underflow,
signed zeros, infinities and quiet NaNs. Representable NaN sign/payload bits are
retained by the upstream algorithms; exact payload choice is not promised.
No dynamic rounding, floating traps or sticky exception flags are exposed. This
is not an Annex F / full `fenv.h` conformance claim. Floating-to-integer C
conversions are qualified over their defined representable range. The native
reference computes results using exact Python rational arithmetic and explicit
IEEE encoding, rather than relying on target compiler results or host float
rounding. Required native cases include ties, subnormals, overflow, zeros,
infinities, signaling/quiet NaNs, conversions and signed comparisons.

## Memory budgets and failures

Compiler-generated functions check the complete fixed frame, alignment padding
and maximum outgoing argument frame before their first push. Dynamic allocation
retains the unrounded extent and checks alignment/subtraction overflow and aligned
bounds before changing SP; stack restore
checks bounds too. The current S-760 board stack is fixed near RAM
`1000..1fff`; `1000..1107` reserves the canary/emergency region and256 bytes for
asynchronous IRQ context entry/failure. Ordinary calls preserve the
interrupt-enable bit, masks and selectors. Bounds failures stop in an exact
local compiler trap loop with R20=2, without needing another usable stack frame.
Startup initializes the stack and checks declared ISR/nesting budgets; see
`compiler/targets/s760/startup-and-irq.md` for the shared-stack policy.

`s760_stack_init(low, high)` seeds the bottom canary, and
`s760_stack_check(bytes)` verifies it and an explicit remaining budget.
`s760_heap_init(memory, bytes)` explicitly initializes an aligned near heap.
It rejects register/SFR addresses, MMIO and ranges outside fixed near RAM before
writing any heap memory; the caller still owns the supplied RAM region.
The native board fixture uses `4000..4fff`. No heap initialization is inferred
from zero RAM. Allocation uses deterministic first fit with 32 fixed descriptors,
two outer canaries and a canary before/after each allocation. All sizes and
alignment arithmetic are bounded before touching memory. Free slots and gaps
are reusable; `realloc` preserves the original allocation on failure. Zero-size
allocation returns null. Exhaustion and injected allocation failures return
null; invalid pointers, double frees and corrupted canaries terminate.

`s760_heap_inject_failure(n)` makes the next n allocation attempts return null.
Heap checks and metadata operations preserve incoming interrupt state using
bounded exclusion; there is no lock variable or spin loop. The same mechanism
serializes sized 1/2/4/8-byte and generic atomic load/store/exchange/CAS operations
and all fetch/add/sub/bitwise forms. All memory orders use this stronger policy.
CAS is strong even for a weak request, and failure updates the expected value.
Runtime atomics accept CPU-owned fixed near RAM only (`0200..bfff`) and reject
MMIO, DMA/shared ownership and wrapping ranges. No lock-free capability is claimed.
Native observations check actual helper writes with both masks and I cleared,
and separately verify incoming I/masks/WSR are restored. The startup/IRQ suite
also exercises real timer IRQs during foreground integer helpers, shared atomic
updates, nested handlers and partial selector transitions. ISR API eligibility
and restrictions are defined in the startup/IRQ contract.

Terminal runtime failures store `__s760_failure_code`, then the `dead` marker in
`__s760_failure_magic`, disable interrupts and stop at `__s760_failure_loop`:

| Reason | Meaning |
| --- | --- |
| 1 | Integer division by zero |
| 2 | Explicit stack guard/budget failure |
| 3 | Heap corruption or invalid free |
| 4 | Invalid/nonmatching nonlocal-jump context |
| 5 | Abort/compiler-rt abort |
| 6 | Invalid heap/stack initialization |
| 8 | Invalid atomic memory range |

## Nonlocal jumps

`jmp_buf` holds 26 bytes: post-return SP, FP, BP, return PC, eight selectors and
a validity marker. `setjmp` is declared `returns_twice`; `longjmp(env,0)` returns
one. Jumps are restricted to the same live fixed-near bank context and the fixed
stack. `longjmp` validates marker, selectors, stack alignment/range before
restoring the frame. It leaves current interrupt state unchanged.
Cross-bank/nonresident jumps, IRQ crossings, dead frames and C++ destruction or
exception unwinding through `longjmp` are outside this selected interface.
