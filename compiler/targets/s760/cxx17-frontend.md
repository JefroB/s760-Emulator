# C++17 frontend and object integration

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The compiler uses pinned Clang20.1.8 (LLVM revision
87f0227cb60147a26a1eeb4fb06e3b505e9c7261), the project MCS96 backend and ABI-v1.
The driver uses `-std=c++17 -ffreestanding`, exceptions, SjLj lowering and default
RTTI. It excludes host and builtin include directories. No restricted compiler
mode qualifies the full C++ profile.

Task16 qualifies frontend/object behavior. It does **not** close C++ runtime,
library, full exception/RTTI or physical acceptance (tasks17,18,19,25).

| Behavior | Independent evidence |
| --- | --- |
| Templates, specialization, folds, constexpr, `if constexpr`, overloads, namespaces | `cxx_native/core` with explicit guest results at O0/O1/O2/Os |
| Generic/init-capture/reference lambdas, references, structured bindings, initialization, copy elision | Same native program; constexpr assertions also require successful target compilation |
| Automatic construction/destruction, multiple inheritance, adjusted member/data pointers | Native results; standalone assembly caller/callee and known16-bit object sizes |
| Inline variables/static members, template/inline ODR selection and cross-unit identity | Independently compiled `application.cpp` and `other.cpp`; startup data COMDAT selection regression and duplicate strong-definition rejection |
| Virtual/member calls, multiple-base adjustment and virtual-base lookup | `cxx_native/dispatch`: independently authored ABI object bytes and vtable address points, actual compiled member bodies at logical8000 in two physical banks |
| Compiler-generated construction vtables, RTTI descriptors, virtual/nonvirtual thunks | Canonical object round trip at all four optimization levels; real unresolved C++ runtime dependencies recorded rather than replaced by stubs |
| Semantic metadata retention | `llvm.used`/`llvm.compiler.used` become typed relocations in `.runtime.used`; existing semantic-root archive extraction retains them; all selected sections remain (no GC enabled) |
| Frontend positive and rejecting diagnostics | Six unchanged pinned Clang test sources with `-verify` on the actual MCS96 target; upstream path, revision, SHA256 and Apache license in `conformance/cxx17/upstream.json` |

The startup fixture accepts `.c`, `.cpp`, `.cc`, `.cxx`, and assembly units.
Repeated filename stems use a reversible relative-path key so mixed C/C++ units
cannot overwrite each other. Existing unique names retain their diagnostic paths.
Address-taken resident functions use a bounded CE00..CFFF pool; explicit banked
placement overrides it and supplies canonical entries. The linker still rejects
pool overlaps, unsafe ordinary references and capacity failures.

Initialized COMDAT storage keeps its original public exports. Startup tables use
public aliases to private run anchors, including aliases from discarded copies;
they follow the selected fragment. Load copies are conservatively retained, so
duplicate equivalent initial values can consume load/table capacity. There is no
ODR-equivalence checker for arbitrary source bodies: valid ODR definitions are an
author obligation, while incompatible group structure/exports and duplicate
strong definitions are diagnosed.

Native ABI objects in `dispatch/layout.asm` intentionally have no RTTI object;
they only qualify calls and layout interoperability. Compiler-generated RTTI
descriptors still reference the real `__cxxabiv1` type-info vtables. Tests retain
those unresolved dependencies for tasks17/18; there is no fabricated runtime
implementation or success claim for `dynamic_cast`, `typeid`, guarded/static
destruction, allocation or unwinding. The complete C++17 freestanding library
remains task17 and typed/two-phase/banked unwinding remains task18.

Replay the public core probe after building the identified target/runtime:

```powershell
python -m compiler.s760_cxx_probe --runtime temp/work/my-runtime --work temp/work/my-cxx-run -O 2
python -m pytest tests/toolchain/test_cxx_frontend.py -q
```

Use a fresh output directory and the local IC15/native artifacts. Both commands
record exact source/tool/image identities and retain native observations in
private work directories. Neither changes original media.
