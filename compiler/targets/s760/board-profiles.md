# Native board layout and boot profiles

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The SDK has three explicit layout profiles. Missing `profile` retains
`legacy-flat-preload` for old projects. New projects must select a native profile.
These profiles describe the audited native implementation and identified IC15
v1.11 observations. Physical gate-array reset selectors remain unmeasured.

| Profile | Entry | Initialized storage | Qualification |
| --- | --- | --- | --- |
| `legacy-flat-preload` | Historical project declaration | Historical runtime+2780 or explicit offsets | Reconstruction only |
| `ic15-loaded-disk` | C000, fetch0106=0000 | Disk4800..1007FF copied to physical0..FBFFF | Real ROM LOAD observed |
| `ic15-rom` | 2080 | Exact32KiB EPROM, mirrored in native physical1E0000..1FFFFF | Experimental native reset decode |

All addresses in this document are hexadecimal unless a unit is stated.
The actual disk container is168000 bytes; ROM is8000 bytes. The SDK authors the
known floppy header (`00000000`, `S770 MR25A`, zero, type50); it does not copy
Roland executable code. The header contract is supported by the identified ROM
comparison and real-loader tests, not the driver's loose image-type sniffing.
Native profiles reject unproven generic checksum overrides.

## Addressing and ownership

Each named `contexts` entry contains four16-bit `fetch` and four16-bit `data`
selectors. Window=`logical>>14`; physical=`(selector<<10)+(logical&3FFF)`.
The source section's `bank=` attribute, when present, must match its layout
`bank_context`. Code uses fetch selectors; data/BSS use operand selectors.
Native file/physical/selector overrides must agree with these derived values.
Sections may not cross a16KiB window; split them explicitly.

Register-file/SFR data below0100 uses CPU register space. Logical0100..011F is
IC4 selector/control interception. The native profile conservatively reserves
logical0000..011F from ordinary section placement. Conditional vector arbitration
at203A and DMA paths require dedicated ownership; absence of a CPU store is not
evidence that memory is free. The vector/CCR window2000..207F is reserved in each
declared RAM operand mapping; ROM vectors/CCR are reserved in the EPROM profile.
An explicit vector producer/ownership adapter remains part of interrupt task12.

Named physical RAM `reservations` must declare `stack`, `heap`, `dma`, `control`
ownership. Each record has `name`, `kind`, `physical`, `size` (JSON integers).
Heap size0 explicitly means no heap. Nonempty reservations and all allocated
sections are checked for physical overlap, including BSS and aliases at distinct
logical addresses/contexts. These are authored SDK resource allocations; they do
not infer stock OS ownership. The examples reserve the ROM's03F0 work-RAM page
FC000..FFFFF for DMA, with separate authored stack/heap/control regions.

Ordinary sections must reach RAM below100000 or, for ROM code, the mirrored
EPROM aperture. MMIO/unmapped placement is rejected. Initialized disk sections
must be wholly in the actualFC000-byte loader extent. BSS can use other declared
RAM but must be cleared by future startup code. ROM initialized data in RAM needs
an explicit physical EPROM `load_addr`; maps preserve load and run addresses.
Startup must perform that copy. ROM aliases collapse to the same32KiB storage
identity and cannot acquire duplicate owners. CCR file2018 is explicitly FF in
the native ROM profile; changing the native CCR contract requires qualification.

Near references are checked against the source context's actual fetch or operand
mapping rather than context-name equality. Distinct names may share a reachable
physical target; equal logical addresses may address different storage. A region
marked `callable_entry` must map to identical physical code in **every** declared
fetch context. Adding a new context can therefore invalidate residency. FAR32,
BANK16 and FUNC16 retain the typed target/range checks from task5.

## Observed disk handoff

At IC15 PC4755 the write of zero to0106 is observed before the write commits.
The captured pre-write fetch words are0780,0790,07A0,07B0; after that write the
handoff context is0780,0790,07A0,0000. Operand words are0780,03F0,0798,0400.
The `entry_context` must state those exact words for this identified native
ROM/configuration. A declared `entry` symbol must name initialized executable
storage atC000. Context changes performed by authored startup belong in separate
declared contexts/sections and must actually be executed; metadata does not
change CPU state.

The real-loader regression runs legacy and native-profile images, observes the
ROM's own transfer/handoff, and compares everyFC000 loaded byte with the generated
disk. It does not qualify authored loop/display execution; that is task7.
ROM reset selectors0780,0790,07A0,07B0 in both domains are explicitly the current
native experiment. Do not publish them as physically measured power-on values.

## Correct banked MMIO equates

`include/s760_registers.inc` is generated from the audited native contract.
MMIO below requires data selector010E=0400; fetch mapping is independent.

| Interface | Logical | Physical |
| --- | --- | --- |
| FDC auxiliary/status, FIFO | E000, E002 | 102000,102002 |
| SCSI low-byte registers, stride2 | E400..E41E | 102400..10241E |
| VDP window | E800..E8FF | 102800..1028FF |
| I/O gate | F000..F01F | 103000..10301F |
| LCD data, command writes | F800,F802 | 103800,103802 |

LCD reads are asymmetric in the native implementation: status uses the existing
handshake; the address+2 path uses the controller data read. Do not infer a
symmetrical read/write port contract from the write equates. Wave/filter/pan
windows remain bounded, feature-dependent implementations with separate hardware
qualification; they are not a complete silicon register map.

The old include is `s760_registers_legacy_flat.inc`, used only by the explicitly
legacy example. The reconciler no longer fabricates independent disk/ROM/MAME
attestations by copying one numeric value into three columns. Its custom-candidate
majority helper remains a historical API and cannot establish board facts.

## Evidence and use

Sources: `s760.cpp` functions `banked_address`, `banked_r/w`,
`banked_physical_r/w`, banked `machine_start`/`machine_reset`; `mcs96.cpp`
register/any-memory routing and board fetch; the identified IC15 indirect-store
and configuration audit under `docs/firmware/boot-rom`; and
`tests/test_rom_boot_os_loader.py`. Source, ROM, executable and report hashes are
recorded in the task6 qualification evidence. Service-schematic evidence for
EPROM A0..A14 decoding supports the mirror model; native execution alone does
not establish physical equivalence.

Use [the programming guide](programming-guide.md) and the two native examples.
Task7 execution/display, full language/runtime startup and physical qualification
remain required after layout acceptance.
