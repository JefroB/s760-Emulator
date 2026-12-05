# CPU banking and native boot contract

The S-760 CPU is an Intel S80C196KB. IC15 is the external boot EPROM; IC20 is an I/O gate array. Earlier claims that IC20 contained an undumpable boot ROM are withdrawn.

See [CPU clock, CCR and low-power wiring](cpu-power-modes.md) for the reset-time configuration-byte data fetch and the service-schematic VPP-to-VCC connection. External powerdown wake is not a finite capacitor delay on this board.

The current native driver has independent fetch selectors at 0100–0106 and data selectors at 0108–010E, covering four 16 KiB logical windows. Its bank translation is `physical = (selector << 10) + (logical & 3FFF)`, with hexadecimal addresses throughout this page. Fetch context and data context must be recorded separately when identifying code and operands.

For a data selector of 0400 in the C000–FFFF window, the implemented peripheral addresses include:

| Logical | Physical | Native interface |
| --- | --- | --- |
| C000 | 100000 | Wave host |
| D000 | 101000 | TVF |
| D800 | 101800 | MEQ |
| DC00 | 101C00 | Panning window; physical chip attribution unresolved |
| E000 / E002 | 102000 / 102002 | FDC status/auxiliary and FIFO |
| E400–E41E, even addresses | 102400–10241E | SCSI |
| E800 | 102800 | VDP window |
| F000 | 103000 | I/O gate window |
| F800 / F802 | 103800 / 103802 | LCD data and command writes |

These are contextual addresses from the implementation and observed firmware, not an unconditional flat CPU memory map. See [s760.cpp](../../mame-source/src/mame/roland/s760.cpp), particularly `banked_address` and banked physical read/write dispatch.

The IC15 loader path copies 112 tracks from disk offsets 004800–1007FF into physical memory 000000–0FBFFF, then hands off at logical C000 with fetch selector 0106 set to zero. The earlier diagnostic relation `file = runtime + 2780` described a synthetic flat-load path; it is not a general mapping for original-firmware execution. Likewise, low-memory HLE selector stubs from early bring-up are not a hardware boot-service specification.

The current native CPU path and synthetic diagnostic path have different scope. Do not infer silicon instruction semantics from a boot workaround. In particular, old instructions to keep PUSHA/POPA as stack-neutral no-ops are obsolete. Low-power instruction behavior remains subject to the [bug backlog](../project/bug-backlog.md).

For independently identified input bytes and bank-aware analysis, use the [firmware manifests](../../scripts/firmware_manifests/) and [firmware documentation](../firmware/README.md). The [native firmware status](../emulator/runtime/native-firmware-status.md) records qualified profiles; successful emulator boot does not prove physical hardware equivalence.


The SDK's [native board profiles](../../compiler/targets/s760/board-profiles.md)
and [programming guide](../../compiler/targets/s760/programming-guide.md) now
derive placement from separate fetch/data contexts, validate physical ownership,
and distinguish real-ROM disk loading from experimental native ROM reset and
legacy flat reconstruction. The banked equates use F800 data/F802 command writes
for LCD, E000/E002 for FDC and E400 stride2 for SCSI with data selector0400.
Old flat equates are explicitly isolated in `s760_registers_legacy_flat.inc`.
The static `s760_mem` flat-map commentary describes the legacy path, not the
handler-backed native map installed at machine start.

A cold native IC15 v1.11 handoff capture at PC4755 observes fetch words
0780,0790,07A0,07B0 before the zero write to0106; the resulting fetch context is
0780,0790,07A0,0000. Operand selectors are0780,03F0,0798,0400 in the tested
configuration. Both legacy and new native-profile images pass an all-byte loader
comparison. These bounded native observations do not identify physical power-on
selector defaults or prove authored program execution/display output. The
task6 evidence records exact source/executable/ROM/image identities.
