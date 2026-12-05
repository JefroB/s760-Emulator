# S-760 compiler toolchain

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Canonical implementation of the MCS-96 assembler, linker, firmware-image
builders, and toolchain qualification tools for the Roland S-760.

The relocating pipeline assembles the original exported instruction corpus and
rebuilds the original OS image byte-for-byte. The native ISA audit is complete; the
freestanding C11/C++17 compiler/runtime have native acceptance, including full
exceptions and RTTI. Tasks 1–25, including the release matrix and declared-profile physical qualification, are complete. Author documentation and the final project checkpoint remain task 27 in the
[completion spec](../.kiro/specs/s760-software-toolchain-completion/tasks.md).
The [basic BSP](targets/s760/bsp-basic.md) provides the authored display, input,
MIDI and timer API. The [media/audio BSP](targets/s760/bsp-media.md) adds floppy,
SCSI, sample-memory DMA, stereo playback and capture. Current qualification
records determine acceptance status.

The [version 2 project workflow](targets/s760/project-workflow.md) supports
mixed-language commands, atomic artifact generations and bank-aware trace decoding.
The [Windows SDK](sdk/README.md) packages the pinned tools and target libraries;
[installed examples](sdk/EXAMPLES.md) cover assembly, C/C++, banked calls, IRQs
and the BSP. Task 23 verifies clean installation and native examples; task 24's
complete qualification matrix and physical acceptance remain separate.

## Contents

| File/directory | Purpose |
| --- | --- |
| `mcs96_isa.py` | Shared instruction tables and operand encoders |
| `mcs96_target.py` | Default KB target filtering and literal register constraints |
| `mcs96_assembler.py` | Relocating assembler, symbols and directives |
| `mcs96_linker.py` | Symbol resolution, relocations, placement and build maps |
| `mcs96_firmware_source.py` | Adapter for locally exported firmware source |
| `s760_os_build.py` | Project build orchestration and disk/ROM image emission |
| `build_firmware_image.py` | Legacy annotated-source, fixed-layout reconstruction |
| `s760_qualify_toolchain.py` | Identified evidence and acceptance-gate evaluation |
| `targets/s760/` | Target/capability manifests, qualification schema and ISA audit |
| `bsp/` | Versioned device, media, DMA and audio support in C and ABI assembly |

Shared authored register definitions remain in `include/`, build examples in
`examples/`, and regression tests in `tests/`. Local firmware-derived source
projects remain under the ignored `firmware_source/` directory.

## Usage

Run from the repository root with Python 3.10 or newer:

```powershell
# Relocating build of the authored project.
python -m compiler.s760_os_build --project examples/minimal_os --target os_disk --output temp/work/compiler/minimal.IMG

# Rebuild a local firmware export through the relocating pipeline.
python -m compiler.s760_os_build --project firmware_source/os_disk --target os_disk --output temp/work/compiler/relinked.IMG

# Legacy fixed-layout reconstruction, preserving annotated original bytes.
python -m compiler.build_firmware_image --project firmware_source/os_disk --output temp/work/compiler/legacy.IMG

# Report current SDK readiness. Incomplete required capabilities return exit 2.
python -m compiler.s760_qualify_toolchain --require cxx17
```

Direct file invocation also works, for example
`python compiler/s760_os_build.py --help`. Python callers should use canonical
imports such as `from compiler.mcs96_assembler import Assembler`.

The older `scripts/<tool>.py` commands and imports remain compatibility entry
points that load these same modules. They contain no second compiler
implementation. The latest layout change invalidates older source-hash
qualification records; use evidence recorded against the current paths rather
than editing historical hashes to make old records pass.

## Verification and limits

```powershell
python -m pytest tests/test_complete_mcs96_coverage.py tests/test_original_project_roundtrip_property.py tests/test_exported_project_import.py tests/toolchain/test_qualification.py tests/test_toolchain_layout.py
```

The corpus/full-image tests require local original firmware exports. The
[build runbook](../.agents/skills/s760-build-and-test/SKILL.md) describes private
scratch paths and native regression execution. Original binaries are immutable;
write generated images to separate paths. A successful build or firmware
reconstruction does not establish new-program boot, full C/C++ readiness, or
physical hardware qualification.

Use the [decompiler tools](../decompiler/readme.md) to export and inspect firmware.
See the [firmware runbook](../docs/firmware/tooling/firmware-toolchain.md) and
[target contract](targets/s760/README.md) for further details.

## Audited assembly target

`Assembler()` now uses the S80C196KB profile. It emits canonical two-byte `SKIP`
and requires `IDLPD #key` with a byte key. KC-only instructions are rejected;
DJNZW is prohibited until the installed CPU stepping is qualified. Literal
register operands are checked for byte/word/long alignment and register range.
Explicit `Assembler(target_profile="mcs96-family-raw")` is available for generic
encoding research and does not qualify those instructions for the S-760.

The [ISA audit](targets/s760/isa-audit.md) records 96 documentary mnemonics,
322 forms, independent vectors, table corrections and native/decoder disagreements.
SLEIGH and the native CPU consume the IDLPD key. Cold probes verify keyed reset,
idle wake/masking, CCR data-fetch/caching and disabled powerdown, plus stopped
timer/TX/checkpoint behavior. The board VPP-to-VCC strap prevents external
powerdown restart in the schematic-derived native profile; normal reset recovers.
Independent vectors and bounded native/lifted result, flags, addressing and stack
checks pass across all 95 permitted mnemonics/321 legal source forms. Source-form
presence is not an instruction trace or exhaustive operand-space proof. Physical
CPU/board acceptance and full C11/C++17 conformance remain later gates. Authored
assembly cold boot and ABI interoperability have separate qualification records.
Historical legacy raw-image reconstruction remains a separate regression.


## Expressions and symbolic operands

The authored frontend supports bounded integer expressions, forward constants,
scoped local labels and global/extern/weak bindings. Every unresolved operand
field carries its own typed fixup and final range/alignment checks. Symbolic
indexes default to an exact long form; `:8`/`:16` select widths explicitly.
See the [dialect and API migration](targets/s760/assembly-expressions.md).
Source-first v3 adds macro/conditional expansion, data and compiler metadata;
[S76O v1 objects](targets/s760/assembly-objects.md) preserve typed fields and
validate target/ABI identities. [Separate linking](targets/s760/separate-linking.md)
adds deterministic static archives, COMDAT selection, aligned input sections,
explicit bank/physical/callable fixups and human/JSON maps. Board layout and ABI
qualification remain separate milestones.


## Native image layout

Use the [board profiles](targets/s760/board-profiles.md) and
[programming guide](targets/s760/programming-guide.md) for `ic15-loaded-disk`
and `ic15-rom`. New examples live in `examples/native_disk` and
`examples/native_rom`. The explicitly named flat profile and include preserve
legacy reconstruction only. Real-ROM LOAD acceptance remains distinct from
authored execution/display and physical hardware qualification.

The [authored assembly cold-boot example](examples/assembly_boot/README.md) runs
through the real IC15 loader and qualifies linked execution, guest results, VDP
writes and actual CRT pixels with `python -m compiler.s760_assembly_probe --work
temp/work/my-assembly-boot` (use a fresh output directory).

## C/C++ target backend

Task17 adds the [C++17 freestanding runtime](targets/s760/cxx17-runtime.md):
mandatory headers, static/TLS lifetime, termination, allocation forms, RTTI and
bounded exception storage. Build its optional C++ ABI bundle after the C runtime
with `python -m compiler.s760_cxx_runtime_build --c-runtime <C bundle> --work <new directory>`.
Task18 adds [typed and bank-aware unwinding](targets/s760/cxx17-unwind.md),
including mixed assembly/C/C++ and actual IRQ boundaries. See current spec
evidence for qualification; the full C++ checkpoint remains task19.

The identified Clang/LLVM bridge now uses the frozen [ABI v1](targets/s760/abi/README.md)
and the [backend contract](targets/s760/backend/README.md). It supports explicit
O0/O1/O2/Os selection and source-first S76O output:

```powershell
python -m compiler.s760_compile program.c -O2 -o temp/work/program.s76o --work temp/work/program-compile
python -m compiler.s760_backend_probe -O2 --seed 1894 --work temp/work/backend-check
```

Use fresh work directories and the qualified local compiler dependency/build.
The [C runtime](rt/README.md) supplies the target-only headers/sysroot,
integer/memory/software-floating helpers, selected nonlocal jumps, guarded near
allocation and bounded interrupt-masked atomics. Build it with
`python -m compiler.s760_runtime_build --work temp/work/my-runtime`.
Runtime qualification is separate from full C/C++ conformance, C++ RTTI/unwinding,
general startup/IRQ integration, the project driver/SDK and physical acceptance.
Missing helpers fail linking; an ABI identity anchor alone supplies no library.

The [freestanding C11 profile](targets/s760/c11/README.md) supplies an executable
support matrix, pinned frontend constraint tests and separately compiled packet,
numeric and sequencer examples at O0/O1/O2/Os. Its native qualification is distinct
from full C++17, generic bank/far support, the installed SDK and physical acceptance.
