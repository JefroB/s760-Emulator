# Freestanding C11 target profile

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The machine-readable [support matrix](support-matrix.json) maps the C11 language,
nine mandatory freestanding headers, selected runtime facilities, diagnostics and
target choices to actual tests. Clause numbers use the public
[WG14 N1570 C11 committee draft](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf).
This is a target qualification matrix, not an assertion of exhaustive ISO
certification or a hosted C library. The `c-native` gate records acceptance;
the source matrix by itself cannot close that gate.

The frontend is pinned LLVM/Clang20.1.8 at
`87f0227cb60147a26a1eeb4fb06e3b505e9c7261`. Seven unmodified upstream C11
constraint/diagnostic files are pinned with hashes and original paths in
`compiler/conformance/c11/upstream.json`, with the upstream license alongside
them. They run against this target and its isolated sysroot with Clang's
diagnostic verifier. Their deliberate invalid/unsequenced examples are never
executed. Authored core-language fixtures additionally compile literals,
preprocessing, alignment, declarations and type rules at O0/O1/O2/Os.

## Language and library contract

The [ABI](../abi/README.md) is the representation authority: little endian,
signed8 plain char, int16, long32, longlong64, pointers/size_t16, align2 for
ordinary wide objects, binary32 float and binary64 double/longdouble. UTF16
literal elements have the same C type as `uint_least16_t` (unsigned short);
UTF32 elements match `uint_least32_t` (unsigned long). Narrowing and signed
right-shift choices are documented in the ABI. Only defined-behavior C programs
are used as native semantic oracles.

The complete mandatory freestanding headers are float.h, iso646.h, limits.h,
stdalign.h, stdarg.h, stdbool.h, stddef.h, stdint.h and stdnoreturn.h. Project
atomics are also mandatory: stdatomic.h and the runtime implement bounded
interrupt-masked operations, with all lock-free macros zero. The public
string.h, stdlib.h and setjmp.h expose the selected memory, bounded allocation,
abort and nonlocal-jump subset documented in [the runtime guide](../../../rt/README.md).
They do not supply a full hosted library. Includes of unavailable hosted or
optional headers fail; no host include/library search is a fallback.

The profile defines `__STDC_NO_COMPLEX__`, `__STDC_NO_THREADS__` and
`__STDC_NO_VLA__` to1. It does not define `__STDC_NO_ATOMICS__`. Complex libraries,
threads.h, a thread scheduler and optional VLA conformance are not promised.
The bounded VLA/alloca lowering remains a separately tested backend extension.
Clang may parse additional syntax as an extension; successful parsing does not
provide missing libraries or certify an optional facility. Missing helper
dependencies fail linking. IEC60559 AnnexF/G behavior and AnnexK bounds-checking
libraries are not claimed; software arithmetic uses the fixed floating
environment in the runtime guide.

C11 `_Thread_local` has one initialized or zeroed fixed-near instance per
object. External declarations across translation units refer to that instance;
block-static thread objects retain their values across calls. IRQs share the
same C execution context. This contract provides no context switching or
per-thread allocation, and does not implement C++ thread-local construction or
destruction (later C++ gates).

## Independent native applications

`compiler/examples/c_native` contains three authored multi-file applications:

- `packets`: packet transformation/layout and serialization logic, flexible
  payloads, bit fields/unions, generic selection, designated/compound literals,
  recursive combinations, varargs, external inline definitions, singleton TLS,
  function pointers, atomics and actual volatile bus width/order observations.
  Its authored assembly provides an explicit resident function entry, a
  C-called arithmetic function and an assembly-to-C callback.
- `numeric`: aggregate transport across C units with binary32/binary64
  arithmetic/conversions and wide integer results. It shares no frontend
  implementation constants or code-generation assertions with its oracle.
- `sequencer`: an independent four-voice event scheduler and energy/hash model.
  A separately written Python reference predicts all40 tick results, stealing,
  accumulated energy and final voices. It does not use compiler implementation
  fixtures, and does not claim to drive the sampler's audio hardware.

Every application runs at all four optimization levels through the identified
IC15 disk loader and authored startup. Guest code poisons stack, globals and
heap before two entries. The observer is read-only, verifies the complete loader
copy, exact entry/exit records and result arrays, and records the generated
image/ROM/native identities. Wrong sequencer results and a missing volatile
store are rejecting controls. Missing project dependencies and RAM capacity
overflow reject before image publication.

Build runtime objects, then run an example using fresh work directories:

```powershell
python -m compiler.s760_runtime_build --work temp/work/c-runtime
python -m compiler.s760_c_probe --runtime temp/work/c-runtime --application sequencer -O2 --work temp/work/c-sequencer
```

## Current memory limits and remaining gates

The application adapter owns stack1000..1fff, RAM globals3000..3fff, heap4000..
4fff and load bytes/tables0800..0fff. Compiler guards keep C frames at or above
1108; the lower264 bytes reserve the canary/emergency region and IRQ context
entry/failure. Callback nesting and stack obligations follow
[the startup/IRQ contract](../startup-and-irq.md). Observed stack minima do not
replace worst-case call-graph analysis.

Ordinary code is allocated in5000..bfff, then2080..2fff. Explicit entry, bridges,
startup and IRQ sections occupy the resident C000..C7ff alias of low RAM.
Every function remains inside one16KiB mapping window. Whole runtime object
members, alignment gaps and startup metadata consume capacity; the map reports
actual placement and physical ownership. Overflow, invalid near references,
reserved-memory collisions and alias collisions are hard errors. Splitting
independent applications keeps their declared footprints within these limits;
no bank-switch veneer support is inferred from C compilation.

Generic far/banked execution is task15. Full C++17/RTTI/exceptions/lifetime,
complete BSP coverage, the installed project driver/SDK and physical S-760
acceptance remain mandatory later gates. This C checkpoint does not close them.
