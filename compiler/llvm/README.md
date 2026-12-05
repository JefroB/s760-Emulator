# Pinned compiler dependency

This directory owns the LLVM/Clang revision lock, build automation and maintained
S-760 target work. It is part of the locally ignored compiler tree. Upstream
checkouts and build outputs belong under `temp/work`, not the distributable SDK.

The baseline is LLVM/Clang **20.1.8**, commit
`87f0227cb60147a26a1eeb4fb06e3b505e9c7261`, from the official llvm-project
repository. This deliberately selected stable dependency is not a claim to use
the newest LLVM. The annotated tag and peeled commit were checked independently
with `git ls-remote`; the bootstrap verifies HEAD and refuses dirty upstream
source before baseline configuration/build.

On the supported Windows x64 development host, install Visual Studio 2022 C++
build tools and a Windows SDK, CMake, Ninja, Git, and Python. The qualification
records identify the exact tools actually used. Commands, logs, exit codes,
elapsed times, revision and tool hashes are saved alongside the build.

```powershell
python -m compiler.llvm.bootstrap --work temp/work/llvm-20.1.8 --phase fetch
python -m compiler.llvm.bootstrap --work temp/work/llvm-20.1.8 --phase configure
python -m compiler.llvm.bootstrap --work temp/work/llvm-20.1.8 --phase build --jobs 6
python -m compiler.llvm.bootstrap --work temp/work/llvm-20.1.8 --phase verify
```

The script imports the Visual Studio x64 developer environment for its child
commands; it does not modify the installed compiler or persistent environment.
MSVC's program-database compiler service cannot complete compiler checks in
this task's restricted sandbox (C1902); the native source build needs normal
host process access. The initial failed configuration log is development
evidence, not a compiler acceptance result.

The minimal baseline builds Clang, llc, opt, llvm-as, llvm-dis, llvm-config and
FileCheck, with assertions enabled and Release optimization. Optional compression,
XML/curl/terminal dependencies, tests, benchmarks, static analysis and ARC
migration are excluded by the lock. **MSP430 is only a baseline LLVM target.**
It cannot encode MCS-96 instructions and is never an S-760 fallback.

The baseline is an upstream dependency build. A passing baseline does not close
9.2/9.3, provide a C/C++ SDK, prove native program execution, or qualify physical
hardware. See [the target registration plan](target-registration.md).

## Provenance and dependencies

LLVM/Clang are Apache-2.0 WITH LLVM-exception, with historical/component notices
in the upstream license files. Preserve the complete notices and per-file
headers for adapted upstream code. `dependency-lock.json` lists license inputs;
the verification record retains their hashes. The LLVM source license also
identifies imported components with distinct notices; the main SPDX identifier
does not replace those notices.

Python, Git, CMake, Ninja, MSVC and Windows SDK are host build tools, rather than
target runtime libraries. Their actual locations/versions and binary hashes are
recorded. Microsoft's installed toolchain/SDK are used under their own terms;
no copies are bundled here. Vendored benchmark and unit-test sources are not
enabled by this baseline. LLVM compiler-rt, libc++, libc++abi, unwind/runtime
helpers and a target sysroot are **not** built or supplied by this step. Their
selection, licenses and target adaptations remain explicit later spec work.

Primary references: [release](https://github.com/llvm/llvm-project/releases/tag/llvmorg-20.1.8),
[CMake build options](https://llvm.org/docs/CMake.html),
[Windows host build](https://llvm.org/docs/GettingStartedVS.html),
[backend interfaces](https://llvm.org/docs/WritingAnLLVMBackend.html).

## Verified task9 source-first bridge

The target port is kept outside the clean pinned checkout. Build and compile:

```powershell
python -m compiler.llvm.build_port --work temp/work/my-mcs96-host-build
python -m compiler.s760_compile compiler/examples/language_spike/compute.c -o temp/work/compute.s76o --work temp/work/my-c-compile
python -m compiler.s760_compiler_probe --exceptions --work temp/work/my-native-language-spike
```

`build_port` generates all five TableGen outputs, compiles the target and an
identified adaptation of Clang's target registry, then links new executables
against the exact upstream static libraries. It never edits upstream sources or
replaces the baseline tools. `prototype-tools.json` selects the most recent
successful identified build. The compiler refuses changed binaries or stale
overlay source hashes; missing target tools are blocking, never a host/MSP430
fallback. The tools use `mcs96-unknown-none`, CPU `s80c196kb`, and a target-only
frontend with no host includes. Optimization is O0 for this spike.

Task10 supersedes the initial feasibility calling convention with
[s760-abi-v1](../targets/s760/abi/calls-and-unwind.md). Scalar words return in
20..27; two-byte stack slots carry scalars or pointers to caller-owned aggregate
copies. FP6E preserves the argument base and BP6C preserves aligned local frames.
Varargs, aggregate returns, recursion, indirect calls and mixed assembly linkage
have independent native probes. The compiler and linker enforce the ABI revision
and exact contract hashes. Full operation coverage, dynamic frames, optimization
and production runtime acceptance remain later tasks.

SJLJ exception transport uses an explicitly versioned prototype table rather than
claiming binary compatibility with GNU's LSDA. LLVM20's real SjLjEHPrepare pass
creates its 36-byte context: prev at0, 32-bit call-site at2, four data words at6,
personality at22, LSDA at24, five near pointers at26. The target installs dispatch
at28, saves BP32 and reserves extension pointer34; LLVM stores FP26 and SP30.
The resident runtime supplies a versioned24-byte extension with all eight selectors,
IRQ depth and flags. At transfer, it installs the one-based call-site identity,
exception pointer and selector, restores banks/SP/FP/BP, and jumps to dispatch.
The assembly printer preserves every site/action/type-id/type-info entry in a
`.data.sjlj.<function>` section; normal FUNC16 relocations preserve personality
and dispatch function addresses. Table words are 9601, version1, context-size36,
site-count, type-count; each site is u32 id, u16 action-count and signed16 type ids,
then the near type-info pointers (zero for catch-all). Negative filters are rejected.

The authored singleton fixture runtime validates that format and only accepts its
one-site catch-all case. It is deliberately not the general `__gxx_personality_sj0`
implementation: cleanup chains, typed RTTI, nested exceptions, foreign frames,
rethrow, terminate, allocation policy and cross-bank resident unwinding are still
mandatory tasks17/18. Standalone llvm.eh.sjlj.setjmp/longjmp requests fail instead
of using LLVM's generic zero/no-op fallback. The proven normal/static-init and
throw/catch native paths establish feasibility only; physical S-760 execution
and full C++17 acceptance remain separate gates.


The prototype also compiles an identified copy of pinned Clang CGException.cpp.
Its exception-selector address uses the allocation's actual alignment instead of
hardcoding four bytes (BUG212). The original two-byte-aligned i32 alloca otherwise
received an invalid align4 store. The exact source hash, one-line patch and linked
object are recorded; upstream sources/baseline binaries remain untouched. This
corrects frontend IR semantics before optimization, not only observed O0 output.

Task10 also compiles an identified copy of pinned Clang LiteralSupport.cpp:
nonordinary character literals use their actual target width, preserving UTF32
supplementary values when int is16 bits (BUG218). Source/patch/object hashes are
recorded alongside the target-registry and exception-alignment adaptations.
The clean upstream checkout and baseline binaries remain unchanged.

Run the independent ABI integration fixture with a fresh work directory:

```powershell
python -m compiler.s760_abi_probe --work temp/work/my-abi-check
```

Its authored assembly tests both call directions, promotions, aggregate copies,
sret, wide/floating results, alignment, member pointers and a banked callee.
IRQ wrapper execution, general bank-aware unwinding and full C++ runtime remain
separate spec gates; the task10 IRQ/unwind contract does not claim those complete.

## Task11 backend and optimization

The [backend contract](../targets/s760/backend/README.md) describes current
legalization, frame/spill, volatile/atomic and helper interfaces. Compile source
with `python -m compiler.s760_compile source.c -O2 -o temp/work/unit.s76o --work
temp/work/unit-compile` (a fresh work directory). O0/O1/O2/Os are explicit choices;
no host headers/libraries are searched.

The identified target build also compiles an adapted copy of pinned LLVM
AtomicExpandPass.cpp. Ordering parameters use MCS96 C int16 instead of the
upstream hardcoded i32. The source hash, two-anchor patch, compiled object and
new binary identities are recorded; upstream checkout/baseline remain unchanged.
Runtime helper implementation/installation and full language acceptance remain
later spec gates.

Task17 additionally compiles an identified copy of CGAtomic.cpp, casting a
dynamic compare-exchange failure order to the i32 switch-case representation.
This fixes invalid IR when the language int is16 bits. Both frontend and backend
atomic patches preserve the original pinned checkout. C++ initializer priorities,
TLS aliases, external-weak declarations, local EH labels and raw `.unwindaddr`
dispatch constants are emitted in the source-first target dialect.
