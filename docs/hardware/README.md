# Roland S-760 hardware

## Current toolchain guidance

Start with the [consolidated tasks 1–25 authoring baseline](../project/toolchain-authoring-baseline.md). Task 25 is complete for its declared profile; task 27 remains open. Dated links below are a historical research/test index. Their pending statements describe the named revision, not current acceptance.

## Topic and historical references

- [Authored AUT1 audio failure](authored-aut1-failure-2026-10-30.md): valid capture and restoration, neither expected tone; replacement mixer remains unqualified.

- [ISO1 physical mixer isolation](mixer-isolation-physical-2026-10-30.md): working control captures strong tones; authored profile is near-silent despite all800 expected program high words matching. Low-word/coefficient delivery and execution remain open.

- [Physical duplex guard Pass](duplex-guard-physical-pass-2026-10-29.md): bounded audio gate complete; authored-profile work remains.

- [Physical duplex tones and wave DMA](duplex-dma-physical-2026-10-28.md): two returned runs; DMA verified, audio criterion corrected, remaining scope explicit.

- [S760IN4 repeated analog capture pass](external-input4-pass-2026-10-28.md): quiet baseline and isolated L/R signal pass; capture initialization reacquired without slow journal scans.

- [S760IN3 rerun](external-input3-rerun-2026-10-28.md): both attempts preserve quiet noise followed by flat later captures; analog gate remains open.

- [S760IN3 first return](external-input3-return-2026-10-28.md): quiet round passes; later channels flat; stereo cable remained connected and controlled rerun is pending.

[Documentation home](../README.md)

This is the maintained hardware reference, including the useful results of the former `ic20-hle-findings` research area. Temporary runs belong under `temp/work/`, outside documentation. There is no replacement shared or per-agent work tree.

- [Components and audio architecture](roland-dsp-asic-and-tvf-architecture.md)
- [AUD3 physical return and playback gaps](audio3-physical-return-2026-10-27.md): two constant -16 captures time out; original OS playback setup differs from the BSP
- [AUD4 candidate and physical return](audio4-candidate-2026-10-27.md): added TVF/amplitude/activity setup still returns constant -16 and timeout7; exact image and journal independently verified
- [AUD2 physical audio failure and startup context](audio2-physical-return-2026-10-27.md): marker unchanged; ADC calibration, analog controls and capture-lifetime RAS omissions identified in original firmware
- [CPU banking, peripheral addresses and boot](memory-and-boot.md)
- [Physical CPU/language/RAM/bank test](core-physical-qualification-2026-10-25.md): five bounded cases, 153 matching result words and preserved caller selectors
- [Physical nested interrupts and timers](irq-timer-physical-qualification-2026-10-26.md): three bounded cases, 80 accepted result words, restored selectors and raw timing comparison
- [Physical combined diagnostic](integrated-physical-qualification-2026-10-26.md): eleven cases in one run, 233 accepted numeric words, GB-6/display/MIDI results and preserved journal boundaries
- [Extended systems physical return](systems-physical-qualification-2026-10-26.md): panel, floppy scratch and 32MiB addressing pass; SCSI transport failure and BlueSCSI filename correction remain separately documented
- [SYS2 physical return](systems2-physical-qualification-2026-10-26.md): both runs preserved; SCSI capacities and whole scratch-image restoration confirmed; target log correlates three status timeouts with CD reopen work
- [SYS3 physical systems pass](systems3-physical-qualification-2026-10-26.md): all 21 bounded cases pass; 44 SCSI commands complete and both whole scratch images restore; unsolicited eject events remain open
- [S760AUD1 physical audio return](audio-physical-return-2026-10-27.md): capture buffers retain their marker; original-OS tracing identifies BSP and native-model gaps
- [CPU clock, CCR and low-power wiring](cpu-power-modes.md)
- [CRT display and native VDP model](roland-rfsc16a-vdp-and-display-architecture.md)
- [Physical CRT drawing and higher-mode evaluation](crt-physical-qualification-2026-10-25.md)
- [LCD controller](roland-sed1335-lcd-architecture.md)
- [Controlled physical floppy-read qualification](floppy-read-qualification-2026-10-24.md)
- [Physical journal write and power-cycle persistence](floppy-journal-persistence-2026-10-25.md)
- [Physical integrated GB-6, LCD and MIDI bring-up](integrated-gb6-lcd-midi-2026-10-25.md)
- [Front-panel controls](front-panel-button-mapping.md)
- [Manufacturer documentation index](ic-documentation-index.md)
- [Screen photographs](screens/index.md)
- [Capture methods and dated comparisons](captures/README.md)
- [Evidence rules and unresolved questions](evidence-and-open-questions.md)
- [Consolidation record](documentation-cleanup-2026-10-21.md)

Primary sources are the [service notes](../../Manuals/ROLAND_S-760_SERVICE_NOTES.pdf) and [owner's manual](../../Manuals/S-760_OM.pdf). The [service-note OCR](service-notes-ocr.txt) is a search aid with transcription errors; consult the scanned pages for component names and wiring. Detailed firmware analysis remains in [firmware documentation](../firmware/README.md), with bounded research summaries and machine-readable observations in [condensed research](../condensed/README.md). Current project acceptance belongs in the [completion roadmap](../project/completion-roadmap.md).

- [CRT speed benchmark](../testing/s760-crt-performance-2026-10-25.md): native batching results and test procedure; [physical measurements](crt-performance-physical-2026-10-25.md) now show19.02x batching improvement and16.74 partial updates/s.

- [Sample RAM as program storage](sample-ram-program-storage.md): separate-bus evidence and limits of the qualified small overlay.
- [Physical wave-program overlay pass](wave-program-overlay-physical-2026-10-25.md): exact byte recovery, four CPU-RAM calls, bounded restoration and RAS_CNT context.
- [Physical public wave-API qualification](sdk-wave-physical-qualification-2026-10-25.md): ordinary C/C++ clients inherit initialization and per-transfer control; capacity and other SDK defaults remain open.
- [Physical public controller/display qualification](sdk-console-physical-qualification-2026-10-25.md): boot-selected GB-6, front-panel input, default/checked display output and clean startup pass on the tested setup.

- [Wave host memory contract](../firmware/os/wave-host-memory-contract.md): original PIO/DMA sequences and current qualification limits.
- [Toolchain default-promotion ledger](../testing/s760-toolchain-hardware-promotion-ledger.md): hardware findings, owners and ordinary-SDK acceptance tasks.

- [Audio qualification correction after AUD4](../firmware/os/audio-qualification-review-2026-10-27.md): endpoint discrepancy, completion-model gap and missing global startup; recording task reopened.

- [AUD5 physical return](audio5-physical-return-2026-10-27.md): repeated backward capture positions, timeout and flat audio; playback and completion remain separate open problems.

- [S760PLAY private playback control](../testing/s760-playback-control-2026-10-27.md): baseline/global/reference left and right tones; physical listening pending.

- [S760PLY2 control](../testing/s760-playback-control2-2026-10-27.md): repaired reference-read budget/error display, and original auxiliary voice-start comparison; physical acceptance pending.

- [PLY2 physical playback pass](playback2-physical-pass-2026-10-27.md): steady correctly routed tones with the auxiliary start; [PLY3 SDK comparison](../testing/s760-playback-control3-2026-10-27.md) tests the shared default before loading reference setup.

- [PLY3 physical return](playback3-physical-return-2026-10-27.md): SDK-only silence on both sides; reference tones audible. Auxiliary start alone is insufficient; SDK qualification remains open.
- [Complete compiled audio baseline](full-audio-baseline-2026-10-27.md): physical retest passes all four listening cases and wave restoration; complete setup executes from banked code. Subsequent bounded shared SDK playback also passes; authored-profile and duplex gates remain open.
- [Shared SDK playback](../testing/s760-sdk-playback-integration-2026-10-28.md): physical saved results confirm SDK left/right and reference playback, with complete restoration. Local compatibility profile qualified for bounded playback; capture remains open.
- [AUD6 physical return](audio6-physical-return-2026-10-28.md): log/restoration pass and wait reports256 frames; raw inputs contain tiny varying data without expected tones. Duplex signal-path qualification remains open.
- [Original Sampling/MIDI comparison](../firmware/os/original-sampling-midi-2026-10-28.md): two unchanged-OS traces separate recording from deferred playback; the observed official workflow does not validate the SDK's simultaneous-duplex assumption.
- [External-source input return](external-input-return-2026-10-28.md): two attempts preserved; second contains strong captured audio. Guard failure keeps capture acceptance open; channel-isolation setup needs clarification.
- [Exact capture guard overrun](capture-bounds1-return-2026-10-28.md): full memory witness identifies one changed word immediately after each256-word buffer; an isolated original-OS endpoint candidate is prepared for hardware validation.
- [Corrected recording endpoints pass](capture-bounds2-pass-2026-10-28.md): BND2 records256 words on each channel with no markers/guard changes and restores memory. Shared integration and native-model reconciliation remain open.


Physical return2026-10-29: [IC30 readback result](ic30-readback-physical-2026-10-29.md) verifies200/200 expected post-startup high words and stable repeats. Bounded readback/preservation checkpoint complete; DSP instruction/arithmetic gates remain open.

- [IC30 batched mixer physical measurements (2026-10-29)](mixer-campaign-physical-2026-10-29.md): all25 cases logged; pan, booster, EQ, changed routing and restoration; immediate capture remains near-silent.
- [NUM1 physical numeric measurements](mixer-numeric-physical-2026-10-29.md): spectral measurements preserved; clean-stimulus/headroom qualification withdrawn after BUG-301, superseded by the corrected NUM2 return below.
- [Corrected NUM2 physical results](mixer-numeric2-physical-2026-10-29.md): all25 cases pass preservation; authored shelf and matched-output headroom gains meet0.1dB gate. Supersedes NUM1 stimulus interpretation.

- [IC30 control campaign physical results (2026-10-30)](mixer-control1-physical-2026-10-30.md)

- [IC30 recording-store positive controls (2026-10-30)](mixer-control2-physical-2026-10-30.md)

- [Authored mixer input-binding physical pass](mixer-isolation2-physical-2026-10-31.md): ISO2 control and authored stereo captures pass; 800 high-word matches and bounded causal comparison.

- [Standalone shared authored audio physical pass](authored-shared-physical-2026-10-31.md): cold boot with no compatibility stage; stereo capture, guards and restoration pass.
