# Testing and qualification

## Current toolchain guidance

Start with the [consolidated tasks 1–25 authoring baseline](../project/toolchain-authoring-baseline.md). Task 25 is complete for its declared profile; task 27 remains open. Dated links below are a historical research/test index. Their pending statements describe the named revision, not current acceptance.

## Topic and historical references


- [S760DUP1 physical Pass](../hardware/duplex-guard-physical-pass-2026-10-29.md): separate guards, restoration and tones verified.

- [S760DUP1 isolated duplex guard check](s760-duplex-guard-2026-10-29.md): one short test; physical return passed.

- [S760TWO1 focused duplex/DMA follow-up](s760-two-failures-2026-10-28.md): DMA now passes physically; output1/2 tones verified, false crossing criterion corrected.


- [S760FIN1 final combined hardware diagnostic](s760-final-diagnostic-2026-10-28.md): physical return reached summary; duplex failed and DMA stalled/skipped. See the focused follow-up.

- [Regression reconciliation](toolchain-regression-reconciliation-2026-10-28.md): full-run failures reviewed and affected tests revalidated.



- [Shared recording endpoint integration](s760-recording-integration-2026-10-28.md): hardware-derived bounds and regression status.

- [S760IN3 controlled input test](s760-external-input3-2026-10-28.md): shared bounds and fast startup; controlled hardware rerun pending.



- [S760AUD3 audio diagnostic](s760-audio3-diagnostic-2026-10-27.md): original ADC calibration, analog controls and recording RAS context; AUD2 physical capture failed; new hardware test pending.


- [Corrected recording candidate - 2026-10-27](s760-audio2-diagnostic-2026-10-27.md): S760AUD2, shared original-OS recording setup and independent protocol checks; 52 checks pass, physical 25.4.3 pending

- [Original stereo playback and sampling candidate - 2026-10-26](s760-audio-diagnostic-2026-10-26.md): S760AUD1 historical baseline; physical capture failed with unchanged markers, superseded by S760AUD2


[Documentation home](../README.md)



Test instructions, coverage inventories and dated milestone acceptance. Coverage inventories do not by themselves establish release readiness or hardware parity.



## References


- [S760SYS3 SCSI target-processing candidate - 2026-10-26](s760-systems3-diagnostic-2026-10-26.md): bounded target-processing deadline; [21-case physical pass](../hardware/systems3-physical-qualification-2026-10-26.md) completes 25.4.2

- [Extended combined diagnostic - 2026-10-26](s760-systems-diagnostic-2026-10-26.md): 21 cases including panel, floppy scratch, RAM address probes and SCSI; subsequent SYS3 physical pass completes 25.4.2


- [Combined diagnostic candidate - 2026-10-26](s760-integrated-diagnostic-2026-10-26.md): core, IRQ, controller, mirrored displays and MIDI in one journal; [eleven-case physical pass](../hardware/integrated-physical-qualification-2026-10-26.md) completes 25.4.1



- [IRQ/timer hardware diagnostic — 2026-10-25](s760-irq-hardware-diagnostic-2026-10-25.md): exact-image native qualification and [bounded physical pass](../hardware/irq-timer-physical-qualification-2026-10-26.md)



- [CPU/language/RAM/bank hardware diagnostic â€” 2026-10-25](s760-core-hardware-diagnostic-2026-10-25.md): native qualification and [S760CORE physical pass](../hardware/core-physical-qualification-2026-10-25.md)

- [Public SDK controller/display defaults â€” 2026-10-25](s760-sdk-console-promotion-2026-10-25.md): ordinary C/C++ native acceptance and [S760UI1 physical pass](../hardware/sdk-console-physical-qualification-2026-10-25.md)

- [Public SDK wave-memory promotion â€” 2026-10-25](s760-sdk-wave-promotion-2026-10-25.md): ordinary C/C++ native acceptance and S760OV8 physical candidate

- [Wave overlay RAS_CNT caller-context probe â€” 2026-10-25](s760-wave-overlay-ras-2026-10-25.md): native qualification and [subsequent physical pass](../hardware/wave-program-overlay-physical-2026-10-25.md)

- [Wave overlay single-mapping transaction probe â€” 2026-10-25](s760-wave-overlay-atomic-2026-10-25.md)

- [Precommit CI check after documentation/toolchain cleanup â€” 2026-10-21](ci-precommit-check-2026-10-21.md)

- [Windows standalone distribution qualification](distribution-qualification.md)

- [Source-built standalone release candidate promotion](standalone-release-promotion.md)

- [Manual workflow research inventory](manual-function-test-coverage.md)

- [Milestone 1 completion â€” one live engine](milestone-1-completion.md)

- [Milestone 2 interface checkpoint â€” 2026-10-11](milestone-2-progress.md)

- [Milestone 5 supported-workflow acceptance matrix](milestone-5-acceptance.md)

- [Milestone 6 historical coverage-claim audit](milestone-6-coverage-audit.md)

- [Packaged unformatted-media and dirty-session recovery](milestone-6-media-recovery.md)

- [Packaged abrupt-termination recovery](milestone-6-crash-recovery.md)

- [Packaged checkpoint-publication fault recovery](milestone-6-checkpoint-publication.md)

- [Milestone6 packaged setup and relocation](milestone-6-package-setup.md)

- [Packaged standalone editing acceptance](milestone-6-packaged-editing.md)

- [Actual WebView2 editing and persistence](milestone-6-webview-editing.md)

- [Actual WebView2 physical sampling and persistence](milestone-6-webview-sampling.md)

- [Complete frozen standalone workflow](milestone-6-complete-standalone-workflow.md)

- [Standalone clean-machine acceptance handoff](standalone-clean-machine-handoff.md)

- [SoundCheck S-760 project workflow](soundcheck-projects.md)

- [Roland S-760 â€” Comprehensive Testing & Verification Documentation](testing.md)

- [Browser UI Test Automation Roadmap](ui-test-automation-roadmap.md)

- [UI research inventory](ui-test-coverage-matrix.md)



- [Physical public C/C++ wave-API pass](../hardware/sdk-wave-physical-qualification-2026-10-25.md): S760OV8 qualifies implicit initialization and transfer control in the bounded test.


- [IC30 settled readback disk](s760-mixer-readback-2026-10-29.md): S760MEQ1 setup, transport qualification and physical return audit.

- [Batched mixer campaign S760MIX1 (2026-10-29)](s760-mixer-campaign-2026-10-29.md): 25 independently logged cases; physical characterization complete, authored profile still pending.
