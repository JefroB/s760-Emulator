# Full freestanding C++17 native checkpoint

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Task19 combines the frontend/object, mandatory library/lifetime/RTTI, and typed
bank-aware exception gates from tasks16–18. It qualifies the ABI-v1 target
compiler and runtime in native emulation. Installed SDK delivery, BSP interfaces,
and physical S-760 acceptance remain tasks20–25. Requirement15.3 is covered here
for its C++/mixed-language/unwind/RTTI examples; its BSP examples remain later work.

## Accepted profile and coverage

The accepted profile is `cxx17-freestanding-full`: C++17, target-only headers and
libraries, real RTTI, and SJLJ exceptions enabled. The identified LLVM20.1.8 port
uses revision `87f0227cb60147a26a1eeb4fb06e3b505e9c7261` and ABI-v1.
The checkpoint requires every exact case in the frontend, runtime and unwind
gates, their prerequisite gates, and the qualification scope/failure controls.
Required failures, skips or xfails cannot close it.

| Acceptance | Combined evidence |
| --- | --- |
| Core language and separate compilation | Templates, constexpr, lambdas, references, namespaces, inline/COMDAT identity, independent assembly layout, vtables and member calls; `core` and `dispatch` at O0/O1/O2/Os |
| Mandatory C++17 library | All16 headers in `target.json`, licensed dependency inventory, native `headers` program at all four optimizations; see [library matrix](cxx17-runtime.md) |
| Initialization, allocation and RTTI | Eight runtime programs at all four optimizations; guards, TLS, constructor/destructor arrays, replacement allocation, alignment, descriptor/byte exhaustion, emergency storage, virtual/multiple-inheritance casts and typeid |
| Full exceptions and mixed banked execution | Eleven unwind programs at all four optimizations; exact lifetime/order, adjusted typed catches, nested rethrows, C/assembly/virtual calls with equal logical addresses in distinct banks, actual nested IRQs and state restoration |
| Resource and failure behavior | Wrong-program and broken BP/selector/IRQ controls; frame exhaustion, termination policies, actual ISR throw rejection, malformed final metadata, stale runtime and capacity rejection |
| Optimization interoperability | O0/O1/O2/Os throughout, plus both O0/O2 COMDAT ownership orders with optimized-away private metadata |
| Acceptance integrity | Restricted/missing-feature evidence, missing dependencies, stale identities, altered counts and required nonpasses are rejected by the qualification evaluator |

The [frontend](cxx17-frontend.md), [runtime](cxx17-runtime.md) and
[unwind](cxx17-unwind.md) documents retain their historical task-specific scope.
Their current combined status comes from the checkpoint qualification record.

## Restricted modes

The current supported compile entry accepts only O0/O1/O2/Os and always enables
exceptions and RTTI for C++. It exposes no exception-disabled or RTTI-disabled
profile. `Os` is a full-profile optimization, not a restricted language mode.
Externally constructed builds using `-fno-exceptions` or `-fno-rtti` are
restricted, unqualified builds; they are not advertised as a supported alternate
SDK profile. Any future such profile must be published and qualified separately.
The checkpoint accepts only `build_mode: full` with both features present.

## Evidence and replay

The checkpoint reuses task18's complete repository run and its explicitly
documented two-case diagnostic replay: 4,357 distinct cases verified, with no
remaining failures, skips or xfails. The original full run had4,356 passes and
one outdated diagnostic expectation; the two affected controls passed after
that test-only expectation was corrected. The aggregate is not represented as
one green full run. Raw reports, AST proof and input identities remain preserved.

The checkpoint audit rechecks the633 final input identities, allowing only the
documented gate-registry change; compiler/runtime/test sources remain identical.
It checks recorded native artifacts and program oracles, target compilation
flags, all optimization cells, linked runtime manifests, predecessor acceptance,
and the exact combined required-case set. A focused rerun of the existing
qualification tests verifies the newly configured registry. No compiler/runtime
change or rebuild is needed for this checkpoint review.

```powershell
python compiler/targets/s760/evidence/cxx-full-20261024-audit.py
python -m compiler.s760_qualify_toolchain --records compiler/targets/s760/evidence/cxx-full-20261024-qualification.json --require cxx17 --level native
```

The first command requires the preserved private task18/task19 scratch and media;
the second validates current identified qualification evidence. Both must pass.
The audit, scope review and focused test report accompany the checkpoint record
under `evidence/cxx-full-20261024-*`. Historical task18 records remain unchanged.

The finite heap, eight registered frames/catches/dependent transports, bounded
exception reserve, table limits, single execution context, nonthrowing ISR
boundary and complete callback stack-budget obligations still apply. Hosted
containers, streams, files, threads and OS services are outside this freestanding
profile. Native acceptance establishes the observed program matrix, not an
unlimited-resource guarantee or a proof about every possible C++ program.
