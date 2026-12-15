# C++17 exceptions and bank-aware SJLJ unwinding

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Task18 extends the mandatory freestanding runtime with typed exception
propagation across compiled C++, compiled C and declared unwind-transparent
assembly. It uses the ABI-v1 36-byte LLVM SJLJ context and a resident transfer
routine. Exceptions and RTTI remain enabled; no host unwinder is linked.
The full C++ checkpoint, SDK and physical S-760 qualification are separate gates.

## Search, cleanup and ownership

The compiler emits a versioned `.data.sjlj.<function>` table and a raw EH16
dispatch address. The table contains magic9601, version1, context size36,
site/type counts, 32-bit site IDs, counted action IDs and type-info pointers.
LLVM's stored action vector is reversed to recover source catch priority;
action0 means cleanup, a null type pointer means catch-all. Typed selection
uses genuine generated RTTI, including adjusted multiple/virtual base pointers,
public accessibility and ambiguous-base rejection. Catch-by-value obtains the
adjusted pointer before its copy constructor runs.

Phase1 searches without destroying objects. Phase2 visits cleanups in stack
order and transfers to the selected handler. Cleanup continuation state belongs
to each propagation, rather than the primary exception object. Bare rethrow and
exception_ptr rethrow both allocate a separate bounded dependent transport, so
a destructor may catch another rethrow while an earlier unwind is suspended.
Each transport owns a primary reference; each active catch owns its incoming
transport reference. Ending an inner catch cannot destroy an object retained
by an outer catch or exception_ptr. The final reference runs the actual object
destructor exactly once, through a terminating exception boundary, then frees
storage. exception_ptr assignment/destruction retain their noexcept contract.

Uncaught exceptions begin a catch before invoking terminate, allowing the
terminate handler to inspect current_exception. The target chooses not to run
stack cleanups when phase1 finds no handler. Throwing from noexcept, failure of
a catch-parameter copy, a destructor escaping during unwind, and a throwing
exception-object destructor invoke terminate. Default terminate records fault10;
a returning custom terminate handler falls back to the same fault.

## State and interrupt contract

Registration captures eight selectors, IRQ masks/PSW, bank-frame cursor and IRQ
depth in an owned sidecar. The compiler context saves SP, FP, BP and the raw
bank-local dispatch address. Transfer executes in resident code, disables IRQs
before changing the bank cursor or selectors, restores the saved frame and
then restores the captured interrupt state before branching. Dispatch remains
a raw body address even when ordinary function pointers use canonical veneers.
Sidecar version/size/ownership/activity, stack/frame alignment and bounds,
registered chain cycles and IRQ depth are checked before transfer.

The mixed native application deliberately places handler and virtual thrower
at the same logical8000 address in different physical banks. It abandons
compiled C and assembly frames, including deliberately changed FP/BP values,
and checks SP/FP/BP, all selectors, cursor and aligned local stack guards against
an ordinary-return control. Actual depth1/depth2 hardware interrupts run during
the throw path and exceptional destructors. The callback is nonthrowing; SJLJ
registration and exception allocation/propagation from an ISR fail with fault10.
A separate native case also compares IRQ enable/masks and WSR after a
callback that preserves its incoming state, entered with nonzero masks and
interrupts enabled. An omitted-IRQ-restore control must fail this comparison. Exceptions may not cross an interrupt boundary. Assembly bridges must preserve
the normal ABI, own no C++ cleanups, and allow abandonment to a registered caller.
CFI records describe their ordinary frame; CFI alone does not register cleanups.

## Metadata and finite resources

The final linker validates table headers, exact extents, bounded counts, unique
nonzero 16-bit site IDs, valid action indices, reachable aligned type data and
initialized load sources. The link map records retained tables, load/run
addresses, source-priority actions and raw dispatch contexts. All sections in
selected objects are retained; there is no section garbage collection. Object
round trips, COMDAT selection and final bank placement precede validation.
COMDAT-owned immutable LSDA and function-address pools share their function
group and load directly like RTTI; these are not writable startup copy/zero records. Nongroup metadata retains
ordinary initialized copy records, including C function pools in ROM profiles. Any-group
member sets may differ with optimization, while exported definitions must agree. Missing/unreachable or malformed data rejects the link.

Limits are eight active registered frames, eight active catches and eight
simultaneous dependent transports. Tables allow at most128 sites/types/actions
per site. Counts/references are checked rather than wrapped. Normal exception
objects use the bounded target allocator; two emergency slots each provide a
128-byte payload when the heap is exhausted. Further resource exhaustion
terminates. These are documented finite target resources, not unbounded storage.
The native fixture places the272-byte dependent pool in declared near RAM at
6000, apart from the fixed code, heap, stack and metadata regions. Every byte is
covered by startup zeroing and physical ownership validation.

IRQ callback stack budgets include their complete call graph and bank bridges;
observed SP minima do not establish a worst-case bound. The existing shared
near-stack guards and depth-two IRQ policy continue to apply. No operating-system
thread, foreign-exception interoperability or asynchronous cancellation is
provided by this single-context freestanding implementation.

## Verification

```powershell
python -m pytest tests/toolchain/test_cxx_unwind.py -q
```

Independent native result/order oracles cover typed/reference/value catches,
source priority, rethrows from active cleanups, lifetime/uncaught counts,
virtual/multiple-inheritance RTTI, mixed C/assembly/virtual banked calls,
allocation failure and actual nested IRQs at O0/O1/O2/Os. Separate negative
controls deliberately break the BP/selector/IRQ transfer and expected program
results. Terminal cases inspect the active exception, actual ISR throws fail
at the boundary, and malformed object tables reject after final placement.
Mixed-optimization COMDAT cases execute both ownership orders and reject stale
discarded-body metadata. Task17 guard/array/emergency-allocation tests remain
required predecessors.
Full repository regression and current identity-bound qualification are
required before checking task18 complete.
