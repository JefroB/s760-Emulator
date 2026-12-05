# S80C196KB compiler registration and prototype contract

The accepted architecture remains a real Clang target and LLVM code generator
feeding the canonical Python assembler/linker. Upstream LLVM20.1.8 has no
S80C196KB target. A successful MSP430 build is dependency evidence only.

## Frontend

Add a target-specific `TargetInfo` selected for the explicit `mcs96` target name
in `clang/lib/Basic/Targets.cpp`. Use signed plain char, 16-bit int/short/near
pointers/size_t/ptrdiff_t, 32-bit long/float, 64-bit long-long/double/long-double,
and two-byte natural alignment of wider scalars. Match the proposed ABI's
Itanium C++ object model and stack arguments; do not borrow MSP430's register
calling convention. Establish feature macros and diagnostics for unavailable
inline-asm constraints, address spaces, TLS, CPU variants and calling conventions.

Verify compiled C `_Static_assert` and C++ `static_assert` probes plus actual IR
data-layout/ABI types. Compile without host include/library search paths. A new
target must never acquire host x64 pointer/long semantics through a fallback.

## Backend

Register a separately named MCS96 target, TargetMachine, MC descriptors and
assembly printer through `llvm/lib/Target/MCS96` and LLVM's experimental-target
configuration. Add typed byte/word register classes with alias relationships,
hardware/SFR reservations and the proposed return bytes20..27. Implement
SelectionDAG legalization/selection, stack formal/outgoing arguments, calls,
returns, frame-index elimination, spills and explicit unsupported-node errors.

The prototype keeps code/near data in the proven assembly context, disables
tail calls, uses source-first assembly, and leaves bank veneers to task15.
Do not silently select MSP430 or a raw-family encoder for unsupported operations.
Every generated machine byte still goes through the current assembler and board
layout validation.

During early out-of-tree registration, an explicitly selected target name can
use LLVM's textual unknown-architecture slot; that is not a license to accept
arbitrary unknown triples. The target must validate the exact mcs96 spelling and
data layout. The full integrated target should add an actual Triple enum and
exhaustive TargetParser width/endian/variant cases before general driver support.
Any provisional route must be identified by the prototype's producer identity.

## Symbols, initialization, debugging and exceptions

Transport weak/COMDAT visibility, function/object sizes, source locations and
constructor roots through supported source/object directives; reject unknown
metadata. C++ static initialization must execute in the authored native startup,
not on the host or by substituting a precomputed result.

The selected exception route is SJLJ. The pinned frontend's `-fsjlj-exceptions`
IR path, personality/catch/cleanup information, setjmp/longjmp lowering and saved
frame/bank state need explicit prototype evidence. Unsupported exception lowering
must fail before publishing output. An exceptions-off fixture cannot qualify
the full required C++ profile. The spike may record unfinished runtime hooks;
complete typed catch/rethrow/cleanup/RTTI and bank restoration remain tasks17/18.

## Required proof

9.1 requires the pinned source build and identified host tools/licenses. 9.2
requires an implemented frontend/backend bridge, including metadata transport.
9.3 requires actual C and C++ compilation, dynamic initialization and mixed
assembly calls in a cold IC15-loaded native program with independent expected
results, plus the SJLJ integration evidence. Documentation or baseline Clang
output does not complete those execution tasks.

## Isolated prototype host linkage

`build_port.py` compiles a patched copy of the pinned Clang `Targets.cpp` plus
the real MCS96 TargetMachine/SelectionDAG/MC/printer, and links separate host
executables from Ninja's expanded upstream link inputs. A static initializer
registers only the named MCS96 target before the host driver starts. The original
source checkout, upstream binaries and existing compiler installation remain
unchanged. Patch input hashes and the actual diff, objects and link commands are
recorded. The overlay also carries an experimental-target CMake description for
a subsequent integrated source build. The prototype uses explicit cc1/mcs96
selection; it is not a claim of a finished general driver/SDK installation.
