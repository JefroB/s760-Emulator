# Bank execution on the native S-760 profile

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Task15 adds explicit bank planning to native project layouts. Ordinary functions
still fit within one16KiB fetch window. Each function in a declared banked context
that a reference can only reach through the resident window gets a word-aligned
resident entry; its original public name and function-pointer
relocations resolve to that entry. A separately named body retains the physical
bank identity. A function keeps its entry when any of these is true: a by-name
fixup other than a same-context branch (REL8/REL11/REL16) or an EH16 landing
refers to it, a section-relative `FUNC16` or cross-context `LCALL` lands on it,
another symbol's expression names it, or it is a link root. Other banked
functions get no entry. Their public name stays the body address, and the map
lists them under `banking.pruned` (task #451). Two functions may share a logical address without sharing either
physical storage or pointer identity. Selected weak/COMDAT definitions retain the
linker's ordinary selection rules. No private Roland entry points are used.

## Layout contract

`compiler/examples/banked/banking.json` supplies the application-specific contexts,
section placements and a `banking` object. The project driver consumes the latter:

```json
"banking": {
  "resident_context": "run",
  "contexts": ["page_a", "page_b"],
  "code_start": 51712,
  "code_capacity": 1024,
  "state_start": 3584,
  "max_depth": 8
}
```

The code pool is in fetch window3 and must remain resident in every declared
fetch context, including the loader context. Banked execution contexts have the
same ordinary data selectors as `resident_context`; frame storage is fixed near
physical RAM in0200..0fff. Both the entire code budget and frame pool must be
disjoint from other sections/reservations, including aliases. The linker rejects
missing contexts, changed fixed-data mappings, oversized function sections,
invalid near references, physical collisions and insufficient resident capacity.
The map gives exact required/available/free bytes, generated assembly and its
hash, body/entry identities, and the state budget `2 + 24 * max_depth`.

Body addresses are explicit and never shifted by veneer insertion. Entries and
metadata occupy separate pools. Regenerating identical fixed-form assembly in
two sizing passes establishes a fixed point; no iterative body relaxation or
cyclic address adjustment is accepted. Increasing entry count consumes measured
resident bytes before layout succeeds. This is explicit placement, not an
automatic packing algorithm.

Generated entries' stack/failure handlers and IRQ depth storage are semantic
runtime roots before lazy archive extraction. Supplying the runtime through an
archive therefore selects those members and their dependencies, just as explicit
object linkage does. Their sections still need declared placement and budgets.

## Call and interrupt contract

At a canonical entry, the incoming hardware return PC is removed from its stack
slot and saved in a24-byte bank frame with all eight selectors and incoming
PSW/masks/WSR. LCALL to a resident BR instruction creates the callee's return PC
in exactly that slot. Arguments, hidden result pointers, varargs, FP/BP and
return registers keep ABI-v1 positions. Resident return code restores selectors
and interrupt state before branching to the original PC. All frame publication,
selector updates and removal occur under PUSHA/POPA exclusion; the callee runs
with the caller's incoming interrupt state. IRQs may themselves use canonical
entries and consume the same bounded frame pool. Depth exhaustion faults9;
entry SP below1110 faults through the existing stack-overflow path. The bank
entry uses up to six transient stack bytes; ISR callback budgets must include
banked callees and the resident call overhead. Observed SP minima do not replace
static callback/recursion budget obligations. Cross-bank tail-call optimization
remains disabled in the compiler.

`s760_bank_setjmp` / `s760_bank_longjmp` use a separate34-byte buffer. They save
SP/FP/BP/PC, all selectors, bank cursor, IRQ depth and interrupt state. Transfer
removes abandoned bank frames, restores the target mapping from resident code,
and returns the requested value (zero becomes1). Invalid markers, stack/cursor
bounds, resident/stack mappings and IRQ-origin/crossing attempts fault9. The
target must still be a live frame; these are C nonlocal returns, with no C++
destruction or exception-unwind claim. The existing `setjmp`/`longjmp` interface
retains its stricter same-context contract.

## Far data

`<s760/bank.h>` exposes a32-bit physical descriptor, not a near pointer, and
checked `s760_far_read` / `s760_far_write`. The current transfer profile requires
identity-mapped fixed data windows0/1, near buffers in0200..7fff, nonoverlapping
ranges and CPU-owned physical RAM in0200..fbfff. It excludes MMIO, DMA-reserved
fc000..fffff and invalid/wrapping descriptors. Owners must exclude live stack,
runtime and other allocations from their far buffers. No DMA coherency is claimed.

Data window2 is a temporary aperture. Each transfer splits at physical16KiB
boundaries, masks interrupts, saves its selector, copies through8000..bfff,
restores the selector, then restores incoming interrupt state. Interrupts can run
between chunks and see the original data mapping. Ordinary near objects may not
serve as transfer buffers through the aperture itself; invalid ranges fault9
before copying. Zero-length valid ranges are no-ops. Data selectors are never
silently changed by an ordinary pointer or cross-bank code call.

## Qualification

The authored RAM/disk example places two separately compiled functions at8000
with selectors64 and80. Its independent reference checks nested direct/indirect
calls, same-unit pointer identity, assembly FP/BP sentinels, far bytes across
3ffff/40000 and nonlocal returns to both a resident caller and a live banked
caller. Guest software/timer IRQs interrupt both bank contexts and resident
dispatch/return code; ISR callbacks also enter banked code. Read-only native
taps record actual selector writes, IRQ frames and stack state. Changed results,
missing restoration, depth overflow, bad far/near descriptors and invalid/IRQ
jump contexts are rejecting controls. All four optimization modes are required.

```powershell
python -m compiler.s760_runtime_build --work temp/work/bank-runtime
python -m compiler.s760_bank_probe --runtime temp/work/bank-runtime --work temp/work/bank-app -O2
```

The checkpoint qualifies the identified native emulator and RAM/disk loader.
Physical S-760 acceptance remains25; general C++ virtual dispatch/object semantics
remain16, lifetime/library support17 and full typed/two-phase/banked exceptions18.
ROM-to-RAM bank loading is not demonstrated by this RAM/disk example.
