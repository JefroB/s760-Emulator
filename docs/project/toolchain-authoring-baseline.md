# Toolchain authoring baseline

Reviewed 2026-10-31 after tasks 1–25, before task 27. This is the current reading
order and scope for author documentation. Dated experiment reports preserve what
was known at that time; their “pending” statements are not current gate status.

## Status and evidence rules

Tasks 1–25 are complete within their declared contracts. New task 26 implements missing application SDK capabilities, including Roland floppy/HDD/ISO read/write and Akai S1000 ISO import/conversion, before documentation begins. The SDK as a whole is not yet complete. Task 27 (cookbook,
traceability audit and final project checkpoint) remains open. The
[task checklist](../../.kiro/specs/s760-software-toolchain-completion/tasks.md)
defines scope; its dated verification log preserves the sequence of work.
[Final task 25 evidence](../condensed/validation/s760-task25-final-2026-10-31.json)
and the [15-category physical matrix](../condensed/validation/s760-task25-closure-matrix-2026-10-31.json)
define the accepted hardware bundle. No single image exercised every system together.

The full final regression invocation had 5,094 passes and one obsolete synthetic
input-order expectation failure. That C++ test was corrected and passed on rerun;
there were zero skips/errors. Do not describe it as a single 5,095-pass invocation.

Public headers and implementation define callable APIs. Target contracts explain
ownership, memory and error semantics. Physical records establish only their named
hardware procedures. Native models and original-OS observations are separate
evidence layers, not substitutes for those physical results. New code or broader
claims need corresponding verification; completion is not universal hardware parity.

## Current references for tasks 1–24

| Area | Maintained contract |
| --- | --- |
| CPU restrictions and assembly | [ISA audit](../../compiler/targets/s760/isa-audit.md), [expressions](../../compiler/targets/s760/assembly-expressions.md), [objects](../../compiler/targets/s760/assembly-objects.md) |
| Linking, placement and banking | [Separate linking](../../compiler/targets/s760/separate-linking.md), [board profiles](../../compiler/targets/s760/board-profiles.md), [banked execution](../../compiler/targets/s760/banked-execution.md) |
| Compiler ABI and language profiles | [ABI](../../compiler/targets/s760/abi/README.md), [backend](../../compiler/targets/s760/backend/README.md), [C11](../../compiler/targets/s760/c11/README.md), [C++ checkpoint](../../compiler/targets/s760/cxx17-checkpoint.md) |
| Runtime, exceptions and IRQs | [C runtime](../../compiler/rt/README.md), [C++ runtime](../../compiler/targets/s760/cxx17-runtime.md), [unwind](../../compiler/targets/s760/cxx17-unwind.md), [startup/IRQ](../../compiler/targets/s760/startup-and-irq.md) |
| Project build and SDK | [Project workflow](../../compiler/targets/s760/project-workflow.md), [SDK installation](../../compiler/sdk/README.md), [installed examples](../../compiler/sdk/EXAMPLES.md), [native qualification](../../compiler/targets/s760/native-qualification.md) |
| Display, input, MIDI and timers | [Basic BSP](../../compiler/targets/s760/bsp-basic.md), [console](../../compiler/targets/s760/console.md), [public header](../../compiler/sysroot/include/s760/bsp.h) |
| Floppy, SCSI, sample memory and audio | [Media contract](../../compiler/targets/s760/bsp-media.md), [public header](../../compiler/sysroot/include/s760/media.h) |

Milestone-era paragraphs in these references describe the gate owned by that
document, not the current status of successor tasks. The checklist and final
evidence above resolve that chronology; supported restrictions remain in force.

## Hardware behavior to carry into the cookbook

| Topic | Current supported result and boundary |
| --- | --- |
| Controller/display defaults | Console inherits validated boot selection and batches drawing. GB-6 + CRT, mirrored LCD and clean startup passed through public APIs; other physical controller configurations are not inferred. See [UI1](../hardware/sdk-console-physical-qualification-2026-10-25.md). |
| CRT performance | Batching improves the measured workload; partial updates are preferable to full redraws. Measurements are update throughput, not monitor refresh or a universal compiler speed ratio. See [physical benchmark](../hardware/crt-performance-physical-2026-10-25.md). |
| Floppy and SCSI | Bounded shared controller lifecycle and recovery, raw block operations and scratch restoration are qualified by [SYS3](../hardware/systems3-physical-qualification-2026-10-26.md). Raw blocks do not imply a Roland/Akai filesystem or sample parser. |
| Sample RAM | Public PIO owns initialization, mapping and gate restoration. [Small overlays](../hardware/wave-program-overlay-physical-2026-10-25.md) copy code back to CPU RAM before execution. 32 MiB address probes do not prove every cell, a 16 MiB program partition, or direct execution from sample RAM. |
| DMA and duplex | Use the exact cases in the physical matrix, including TWO1 and DUP1. A bounded pass does not make every legacy experimental DMA mode a supported automatic fallback. |
| Capture | Controlled input and boundary/guard checks have separate records. Signal level depends on the physical setup; do not waive failed guards or infer silence from one counter. |
| Authored audio | Standalone [AUT3](../hardware/authored-shared-physical-2026-10-31.md) passed cold with the shared authored profile. Supported scope is 44.1 kHz neutral stereo on the named configuration, not all mixer programs/rates/voices. |

The installed `media.c` automatically includes `audio_default.inc`: authored
mixer upload, scalar initialization, logical-channel gain mapping and note
lifecycle are implicit library behavior. An explicit `audio_board_profile.h`
overrides it. Keep BSP source dependencies together. Do not copy private reference
tables or diagnostic MMIO sequences into author examples.

The shared emitter uses the physically exercised consumer-window binding and
scalar lifecycle. The mathematical `generate()` function still defaults to a
synthetic identity order; it is not the ordinary target integration entry point.
See [installed-default evidence](../condensed/validation/s760-installed-audio-default-2026-10-31.json).
This distinction resolves the ISO1/AUT1/AUT2 failures; high-word upload readback
alone did not establish correct live gain ownership or audible output.

## Historical evidence and remaining research

The [documentation catalog](toolchain-document-catalog.md) separates target
references, dated evidence, and firmware research. Raw validation JSON and frozen
release bundles retain their bytes and identities. Failure reports remain useful
negative evidence; they are not instructions to deploy an old test image.

Absolute IC29/IC30 electrical phase, complete IC30 precision/ISA recovery,
unexercised voices/rates and unrelated emulator fidelity remain research. They do
not reopen task 25 without a demonstrated failure in its declared supported scope.
The original-OS mixer/recording contracts explain observed firmware; they do not
automatically define a supported public SDK API.

Task 27 must verify actual callable APIs and clean installed builds for each recipe:
MIDI messages and configurable CC/channel mapping with conversion/clamping/smoothing;
sample loading from floppy/SCSI; playback, modulation and recording; display/input
and application services. Identify parser or API gaps explicitly instead of presenting
raw-sector reads or pseudocode as complete sample loading. This consolidation does
not mark those cookbook tasks complete or broaden hardware claims.
