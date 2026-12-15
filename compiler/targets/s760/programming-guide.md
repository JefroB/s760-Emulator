# Building an authored S-760 image

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Select `ic15-loaded-disk` for a disk loaded by IC15 v1.11, or `ic15-rom` for the
experimental native reset profile. Read [the board contract](board-profiles.md)
before choosing contexts and physical reservations. C/C++ runtime startup is
implemented by the [startup contract](startup-and-irq.md). Use the
[basic BSP](bsp-basic.md) for authored display, input, MIDI and timer programs;
the examples below are deliberately minimal assembly placement fixtures.

Build the disk placement fixture from the repository root:

```powershell
python -m compiler.s760_os_build --project examples/native_disk --target os_disk --output temp/work/authored-disk.img
```

Its complete authored assembly is:

```asm
.include "s760_registers.inc"
.section .text
entry: DI
idle: SJMP idle
```

The project places `entry` atC000 using the observed ROM handoff context. File4800
therefore reaches physical0. A file offset is not itself a CPU address. The real
ROM-loader regression verifies all loaded bytes, not display/runtime execution.

Build the ROM placement fixture:

```powershell
python -m compiler.s760_os_build --project examples/native_rom --target ic15_rom --output temp/work/authored-rom.bin
```

The ROM fixture uses the same complete assembly above with entry2080 in the
native reset context. Its EPROM offset is2080; the generated CCR at2018 isFF.
Both projects declare contexts and stack/heap/DMA/control reservations explicitly.
These minimal fixtures do not initialize a language runtime or draw a screen.

Successful builds produce the image, `build.map`, and `build.map.json`. Inspect
the JSON `board` record for context selectors, entry, loader extent and reserved
ownership, and section records for logical/run physical/load physical/file
locations. BSS consumes RAM without initialized disk bytes. ROM-to-RAM initialized
data requires an explicit `load_addr` and a generated startup copy table.

For assembly, use source-first operand order and symbolic fields. Includes,
macros, section attributes, object/archive inputs and typed address directives
are documented in [assembly objects](assembly-objects.md) and
[separate linking](separate-linking.md). MMIO requires the documented operand-data
selector; loading a numeric peripheral address alone does not select that bank.

`examples/minimal_os` and the legacy include remain reconstruction fixtures.
Their flat peripheral addresses and2080 disk entry are not native board guidance.
