# Windows SDK packaging

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The package contains an explicit reviewed inventory in `files.json`, the pinned
LLVM 20.1.8 MCS96 compiler binaries, their original build provenance, target
sysroot, authored runtime source, pinned pypcode 4.0.0 disassembler and dependency
licenses. The decoder lock identifies the locally modified MCS96 language bytes
and includes its source, compiled language, distribution metadata and licenses.
Original Roland ROMs,
disk images, firmware exports, tests and scratch directories are excluded.

Create the archive from the repository using the identified local compiler build
and the matching LLVM source checkout (both are explicit packager inputs):

```powershell
python -m compiler.s760_sdk --output D:/SDK/s760-sdk.zip --tools D:/build/port/bin --llvm-source D:/build/llvm/src
```

The destination must not exist. Identical inputs produce identical ZIP bytes;
timestamps and file order are fixed. Archive hashes identify a package, rather
than claiming that a different Windows compiler/linker reproduces LLVM bytes.
The original `port-build.json` retains historical build paths as provenance;
installed compilation uses only SDK-relative paths and verifies its compiler,
backend source, ABI and sysroot identities.

Install CPython 3.13 x64 separately (tested with 3.13.0), extract into an empty directory, and verify:

```powershell
Expand-Archive D:/SDK/s760-sdk.zip D:/SDK/installed
python -B D:/SDK/installed/compiler/sdk/verify.py
python -I -S D:/SDK/installed/compiler/sdk/s760.py build D:/projects/demo/project.json -o D:/projects/demo/output
```

Keep project output and diagnostic work outside the installation. Python and
Microsoft system libraries are host prerequisites, not bundled components.
Target compilation does not use a host C/C++ sysroot. No native executable or
Roland firmware is distributed. Copy `compiler/sdk/examples/assembly` to a new
project directory and follow its README for the verified native display example.
See [EXAMPLES.md](EXAMPLES.md) for the installed C/C++/banked/IRQ/BSP matrix,
copyable application templates, independent expectations and exact commands.

Rebuild the C and C++ target libraries into a new directory:

```powershell
python -I D:/SDK/installed/compiler/sdk/build_libraries.py --output D:/projects/libraries
```

This compiles the included runtime sources, checks their vendor/ABI/sysroot
identities and rejects unresolved helper dependencies. Each library directory
contains canonical objects and an identified `runtime.json`. These objects
require explicit placement/link selection by the application's layout.
Native and physical qualification are separate. Packaged example acceptance
does not replace task 24's complete regression matrix or task 25's hardware tests.
