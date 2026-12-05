# Task 9 compiler architecture spike

The pinned Clang frontend and out-of-tree MCS96 SelectionDAG target compile
`compute.c`, `objects.cpp` and independent `bridge.asm` through the canonical
source-first assembler/linker into an authored IC15-loadable disk image. The
read-only native observer verifies the real loader span, exact compiled function
entry PCs and bank selectors, computed results, seeded/cleared BSS, constructor
count, FP/SP restoration and actual CRT pixels.

Run from the repository root after the identified compiler dependency/target build:

```powershell
python -m compiler.s760_compiler_probe --work temp/work/my-language-spike
python -m compiler.s760_compiler_probe --exceptions --work temp/work/my-exception-spike
```

Use a fresh work directory. These commands require the installed native executable
and original IC15 boot ROM in the repository's normal local media locations.
The generated images, copied media, NVRAM and captures stay in private scratch.
Compiler build instructions and identities are in `compiler/llvm/README.md`.

The exception variant compiles an actual C++ `throw unsigned(0x2468)` and
`catch (...)`. Its independently authored resident assembly runtime checks the
compiler-generated versioned exception table, restores saved FP/SP/BP and all eight
selectors, then branches to the generated dispatch/landing pad. It verifies result
E901, thrown payload 2468 and one each of register, personality, transfer,
begin/end catch and unregister. Corrupt-table and omitted-throw controls must fail.

This is an architecture feasibility fixture, not the production C++ runtime. It
supports one outstanding exception and one catch-all site. The `_ZTIj` fixture
identity is not a production RTTI object; typed catches, arbitrary action chains,
nested frames, cleanup/rethrow/termination, allocation failure, interrupts and
cross-bank unwinding remain the full runtime/ABI acceptance tasks. The compiler
retains exceptions and RTTI options; these limitations do not reduce the required
C11/C++17 scope. The prototype has an explicit feature macro and producer identity.

The task10 ABI refresh uses the standard-shaped personality arguments and
INSTALL_CONTEXT result7. The exception pointer identifies the14-byte unwind
header; begin_catch resolves its payload. The36-byte function context references
a24-byte versioned selector/IRQ extension. Tests also use distinct aligned caller
and thrower bases to exercise nonlocal BP restoration. See
[the normative ABI](../../targets/s760/abi/calls-and-unwind.md). This still supplies
only one handler-phase invocation, not a complete two-phase unwinder.
