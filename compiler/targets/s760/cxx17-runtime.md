# C++17 freestanding library and lifetime runtime

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Task17 uses the same ABI-v1 C++17 profile as task16, with exceptions and RTTI
enabled. Library/lifetime acceptance is separate from task18's complete mixed
language, banked two-phase unwind matrix and task19's combined C++ checkpoint.
Physical S-760 and installed SDK qualification remain later tasks.

The required header set follows [N4659 Table19](https://timsong-cpp.github.io/cppwp/n4659/compliance).
The 177-file dependency closure in `compiler/sysroot/cxx/include` comes from
LLVM20.1.8 revision87f0227cb60147a26a1eeb4fb06e3b505e9c7261. The accompanying
`upstream.json` identifies original/adapted SHA256 values, the license and target
configuration. The sysroot manifest validates every installed file before use.
Target configuration keeps RTTI and exceptions enabled. No host includes or
libraries are searched. C compilations retain their own C-only include path.

| Mandatory headers | Implementation and acceptance |
| --- | --- |
| ciso646, cstdalign, cstdbool | C++ alternative tokens, alignment and bool language support |
| cstddef, cstdint, climits, cfloat, limits | ABI-v1 16-bit int/near pointers, fixed integer widths, binary32/64 limits and traits |
| cstdarg | Target stack varargs, independent native sum |
| initializer_list, type_traits | Actual libc++ templates, compile-time assertions and native initializer iteration |
| atomic | Actual libc++ atomic templates, target-width helper calls, compare-exchange success/failure and expected-value update, RMW, flag, fences |
| cstdlib | Required abort, atexit, at_quick_exit, exit, quick_exit; target C allocation and immediate exit extensions |
| new | Replaceable scalar/array/over-aligned forms, sized/aligned deallocation, placement, nothrow, new-handler retry, bad_alloc and bad_array_new_length |
| typeinfo | Licensed libc++abi type_info and complete class/virtual-multiple-inheritance cast algorithm, bad_cast/bad_typeid |
| exception | exception/bad_exception, terminate handlers, uncaught counts, exception_ptr ownership/rethrow, nested_exception and templates |

The private dependency closure includes additional implementation headers. It
does not advertise hosted containers, strings, streams, files, threads,
localization, clocks, operating-system services or general hosted C libraries.
Those are optional separate work; a transitive include is not a hosted support
claim. The C runtime's existing optional omissions remain unchanged.

## Building and observing

From the repository root, with the identified target compiler configured:

```powershell
python -m compiler.s760_runtime_build --work temp/work/my-c-runtime
python -m compiler.s760_cxx_runtime_build --c-runtime temp/work/my-c-runtime --work temp/work/my-cxx-runtime
python -m pytest tests/toolchain/test_cxx_runtime.py -q
```

The C++ builder compiles actual target-only library objects and rejects any
unresolved helper after combining them with the identified C runtime. Its
`runtime.json` inventories every provider, exported symbol, object, compilation,
source, sysroot and C-runtime dependency. Runtime consumers reject stale or
mismatched inputs. LLVM tools are independently identified by the port build.
The independently authored examples in `compiler/examples/cxx_runtime` run at
O0/O1/O2/Os through the original IC15 loader. Guest code poisons writable run
storage and stack and performs two language entries. Read-only observations
check the exact loaded image, results, termination records and final state.
Compiler-generated immutable RTTI/vtable bytes are loaded directly; they are not
host-injected objects or zero RTTI placeholders.

## Lifetime and termination

Constructor arrays run in ascending numeric priority with stable input order;
destructor arrays run in reverse. Default priority is65535. Registered TLS
destructors run before registered static/C exit callbacks, each in reverse
registration order. Finalize removes each entry before invoking it, so recursive
finalization is exactly-once and new registrations participate in the order.
The runtime is one execution context with no operating-system threads. Dynamic
TLS uses genuine compiler TLS wrappers/aliases and one instance per program.

There are32 normal callback slots shared by C atexit and __cxa_atexit,32 TLS
slots and32 quick-exit slots. Registration returns nonzero on capacity failure.
Static guards are eight bytes: initialized byte0 and in-progress byte1.
Acquire/release/abort preserve incoming interrupt state and never spin. Failed
initialization clears the busy guard so the next entry retries. Recursive
initialization faults12. Allocation/lifetime services requiring foreground
context reject IRQ use (lifetime fault9; exception transport fault10).

Normal exit runs TLS and normal callbacks, destructor arrays and the native
final hook. Quick exit runs only quick callbacks and the quick hook. Immediate
exit runs neither. Abort faults5; pure/deleted virtual dispatch faults11;
terminate faults10 after invoking an installed foreground terminate handler.
The default terminate handler is non-null. Installed handlers must obey C++'s
nonreturning/nonthrowing contract. Terminal records and loops are observable.

## Allocation, RTTI and exception storage

The default heap is fixed near4000..4fff with32 checked descriptors, first-fit
allocation, alignment rounding and per-block canaries. It has no host allocator.
Zero-sized C++ allocation requests at least one byte. A failed throwing new
calls the selected new-handler and retries, or throws a real std::bad_alloc.
Nothrow forms invoke the replaceable throwing form and catch any exception.
Array, aligned, sized and nothrow deletes delegate through replaceable deletes.
Native examples independently exhaust descriptor and byte budgets, preserve a
live exception while throwing another, reclaim storage and check alignment.

RTTI is the pinned libc++abi implementation with target assertions replacing
hosted diagnostics. Actual compiler-generated fundamental/class/vtable metadata
supports dynamic down/cross/virtual casts, failed/null casts, complete-object
queries, names, equality, hash and ordering. No forgiving-cast mode is enabled.

Primary exceptions use checked target heap storage plus two128-byte,128-aligned
emergency payloads, each in a256-byte slot. They allow bad_alloc and other small
exceptions when heap bytes or all descriptors are exhausted. Larger unavailable
storage, a third simultaneous emergency exception, corrupt ownership, refcount
overflow or unavailable unwind state terminates. The primary object header owns
type, adjusted catch pointer, destructor and references; exception_ptr and nested
exception use real reference ownership. No exception object is a host object.

The SJLJ implementation has8 active registered frames and8 catch slots,24-byte
ABI selector extensions, a36-byte compiler context and an explicit LSDA inventory
of up to128 sites/types/actions per function. Resource exhaustion is terminal;
these are finite target budgets, not unlimited-heap promises. Full phase-one/
phase-two state, C/assembly/virtual/banked and IRQ-boundary qualification remains
task18 even though library exceptions execute real transport here.

## Bank and atomic contracts

Library bodies use explicit bank placements. Eight-byte per-function entries
share selector-loading code per context, keeping large RTTI libraries within the
resident capacity. Existing bank frame/cursor and IRQ contracts remain in force.
SJLJ registration and final context transfer stay resident. `.unwindaddr`/EH16
denotes an aligned typed raw saved-context dispatch address; it must never be
replaced by a canonical callable veneer. Ordinary `.funcaddr` retains canonical
callable semantics. Both are validated after actual placement.

General atomic lock-free macros and queries remain conservatively0/false.
The mandatory atomic_flag test-and-set/clear use bounded one-byte IRQ-excluded
operations, with no spinlock, allocation, callback or wait for another context.
On the declared single CPU/single execution context this guarantees completion
without another execution context making progress, matching the
[C++17 forward-progress requirement](https://timsong-cpp.github.io/cppwp/n4659/intro.progress).
Incoming interrupt masks are restored. Fixed CPU-owned near RAM is required;
DMA/MMIO/shared-memory multiprocessing and host threads are outside this model.
This is a target progress argument, not a claim of a hardware atomic RMW opcode.

Task18 transport, typed selection, termination and bank/IRQ rules are specified
in [C++ unwinding](cxx17-unwind.md). Historical task17 verification does not
qualify later runtime changes; use the current combined gate record.
