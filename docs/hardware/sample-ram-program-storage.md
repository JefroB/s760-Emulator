# Sample RAM as program storage: feasibility review

Reviewed2026-10-25. A small compiled routine has now been stored in physical wave RAM, recovered exactly and executed four times from CPU RAM, with bounded scratch restoration. See the [S760OV7 physical pass](wave-program-overlay-physical-2026-10-25.md). A16MiB program-store /16MiB sample split remains a plausible custom-OS design that needs capacity, aliasing and playback tests. Storing native instruction bytes is distinct from fetching instructions directly from their location.

The original Roland S-760 Service Notes (Dec1993), printed/PDFp4 block diagram, connect CPU IC1 through CPU gate array IC4 to the main bus and main DRAM IC68/69. Wave memory IC41..44 and SIMM sockets IC87/88 sit below SP1 IC27 and SP2 IC28 on their wave address/data paths. Printed/PDFp18 shows the CPU/main-memory circuitry; p19 shows the wave ASICs and separate wave-memory buses. These are primary wiring observations. The diagrams do not establish an instruction-fetch mapping into the complete wave memory.

Original firmware analysis and the current native implementation expose wave address registers and host data ports, plus CPU-RAM/wave DMA transfers. See [audio evidence](../condensed/06-audio-dsp-and-hardware-parity.md), particularly the bank005A:6A31..6A73 RAM-to-wave transfer, and compiler/bsp/media.c:s760_wave_transfer for the authored adapter. Native host-port reads are explicitly provisional. Native behavior does not prove silicon execution semantics; successfully executing a proposed mapping in a modified emulator would not establish hardware support.

Consequently, direct execution from wave RAM is unsupported by the evidence and looks unlikely through the documented bus arrangement. This is not a proof excluding every undocumented ASIC mode. Fetch banking expands the CPU's view of its mapped memory; it does not by itself connect the SIMMs to that bus.

A program store does not require direct execution. A custom loader could reserve a wave-memory range for module images, constants or other non-audio bytes, copy a required module into CPU-accessible executable RAM, relocate it if needed, then call it there. The reserved bytes would be excluded from sample allocation, playback and recording. This increases stored program capacity, not simultaneously resident executable RAM. Program overlays must keep resident callers, interrupt handlers and live state intact. Transfer speed and interference with playback require measurement; the current authored transfer adapter rejects transfers during its own active-audio session, which is a software restriction rather than proof of an unavoidable hardware limit.

Before selecting16MiB/16MiB, dedicated physical tests must establish installed capacity, nonaliasing across the proposed split, round trips at its address boundaries, preservation of sample regions and playback contention. S760OV7 establishes only the first small overlay step:46 compiled bytes in a64-byte slot inside a128-byte low-address envelope at wave words0FF0..102F. Its recovered bytes match the packaged program, four results match the independent expression, and the target compares restored contents successfully. No direct fetch from an unqualified mapping follows from that storage test.

[Source service notes](../../Manuals/ROLAND_S-760_SERVICE_NOTES.pdf). Compact source identity and scope are retained in [review evidence](../condensed/validation/s760-sample-ram-program-storage-review-2026-10-25.json).


## Qualification history and required caller context


The first overlay disk stopped with IO000A during completion/close; only its Start record persisted. V2 exposed a wave-DMA failure followed by floppy IO failure. The later PIO diagnostic saved valid Fail records, enabling byte-level review. Generic DMA and its shared-device recovery remain unqualified under BUG-272/273.

V3 through V6 failed before execution. Adding the original680-write initialization in V5 left all64 verification words different; V6's single-mapping transaction still failed51 words. [V5 evidence](../condensed/validation/s760-wave-overlay-v5-physical-failure-2026-10-25.json) and [V6 evidence](../condensed/validation/s760-wave-overlay-v6-physical-failure-2026-10-25.json) remain historical failures; neither established arbitrary-byte storage or restoration.


The [original-OS caller audit](../firmware/os/wave-host-memory-contract.md#memory-test-caller-and-external-row-address-control) found an omitted F000 bit3/RAS_CNT clear before wave-memory access. The service schematic identifies this row-address control signal. V7 adds acquisition/restoration around the otherwise retained initialization and word transactions. The physical log reports D9→D1→D9, zero state error and zero mismatches. This is the first physical pass of the corrected combination; it does not isolate every earlier initialization/mapping step's necessity or explain complete electrical timing.

Task 25.2.8 is complete and BUG-275 is resolved for the small diagnostic. The subsequent [S760OV8 physical API test](sdk-wave-physical-qualification-2026-10-25.md) completes 25.3.5.2: ordinary C/C++ programs inherit initialization and per-transfer control without copied application assembly. BUG-276 is fixed; BUG-277 remains open for the permissive native model. [The promotion ledger](../testing/s760-toolchain-hardware-promotion-ledger.md) retains other controller/display/optimization work. Neither a 16 MiB split nor larger stored-program capacity is established by this 128-byte test.
