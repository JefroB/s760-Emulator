# Historical toolchain promotion ledger

Historical sequence, superseded for current status by [the authoring baseline](../project/toolchain-authoring-baseline.md). Pending/failure statements below describe earlier revisions.

# Hardware findings to toolchain-default promotion ledger

Updated 2026-10-27. Requirement16.15 / task25.3.5 requires ordinary SDK programs to inherit qualified target behavior without copying diagnostic assembly/MMIO. This ledger tracks required integration; entries marked pending are not delivered defaults. Physical/model/diagnostic evidence must not be conflated.

| Finding | Owning layer | Current evidence and workaround | Required integration and verification |
| --- | --- | --- | --- |
| Boot controller selection / GB-6 versus Mouse+CRT | Target configuration, startup and BSP | Public `S760_AUTO` and `s760_console_open` inherit the validated IC15 configuration; ordinary C/C++ native cases cover mouse, GB-6, panel and absent CRT | Implemented with explicit override and invalid/RC100 rejection. S760UI1 physical gate 25.3.5.4 passes boot-selected GB-6, all six pointer checks and front-panel Value/F1. Separate panel-only/mouse/absent-CRT physical profiles remain unqualified; GB-6 is not forced on every machine. |
| CRT status ownership, BUG-274 | Display/startup library | Public console owns both displays, clears owned planes before text and preserves the border/font/timing; independent early-text and font faults are rejected | FIXED for the tested public path: S760UI1 records both display observations Pass, zero retries, and the user separately confirms watched startup was clean. Native protocol checks and physical observation agree; no physical bus trace was captured. |
| CRT word batching / BUG-270 | Target display library and optimizer where applicable | Physically19.02x faster equal transfer in the diagnostic; public console now defaults to bounded batches with a checked override | Per-word readiness, state restoration and time/iteration limits are retained; ordinary C/C++ native and failure controls pass. Exact S760UI1 default and checked paths now pass physically. This does not qualify a new compiler optimization policy, physical IRQ latency or a new speed figure. |
| Wave DMA timeout / BUG-273 | BSP DMA protocol; emulator model; backend only if generated bus sequence proves wrong | CPU-to-wave BC times out physically; native model completes synchronously. Original OS reads011D before/after DMA, unlike adapter; root cause unproved | Pending: repair/qualify complete handshake and normal device handoff. Word-PIO overlay isolates storage, not a generic DMA fix. Do not promote unqualified DMA or silently alter model to make tests pass. |
| Missing wave initialization / BUG-276 | Wave subsystem BSP/startup, feature-linked or first-use default | Original OS680-write global/32-bank sequence passes the independent native oracle and is retained in physically passing V7. V5 showed initialization alone was insufficient | Implemented in default s760_wave_transfer: lazy initialization before first valid transfer, ordinary C/C++ native acceptance and ordered680-write oracle. S760OV8 physically passes the ordinary C/C++ API path; BUG-276 is fixed. Broader audio startup and repeated physical initialization remain unqualified. |
| Wave PIO mismatch / BUG-275 | BSP host-port protocol and native model; backend only if byte access generation proves wrong | FIXED for the bounded diagnostic: V7 physically retrieves all46 program bytes, makes four correct CPU-RAM calls, preserves adjacent guards and verifies scratch restoration after V3..V6 failures | Implemented default public word PIO; ordinary C/C++ native clients, invalid-request, failure cleanup and address-carry checks pass. S760OV8 physical gate passed, including exact content, four correct results and target restoration. No generated-instruction defect was established; capacity, physical concurrency and latency remain unqualified. |
| Wave access RAS_CNT ownership / BUG-277 | BSP wave-access ownership and emulator model | V7 physically logs D9/D1/D9 with zero state error and a saved Pass. Original caller clears F000 bit3; V6 omitted it. The native model accepts both states | Implemented implicit per-transfer acquisition/release in the public API, with ordinary SDK and failure-cleanup/state tests. S760OV8 physically qualifies the per-transfer path with zero state errors and D9/D1/D9 telemetry. Independent skip-ras rejection remains; BUG-277 stays open for native silicon-effect modeling. |
| Save failure after wave activity / BUG-272 | BSP shared-device ownership, media/journal diagnostics | Separate test/IO telemetry works physically; reset-only V2 still fails. PIO candidate avoids wave DMA | Pending: qualify hardware-safe transitions inside ordinary APIs so applications need no manual reset boilerplate. Preserve original errors even if recovery/logging fails. |
| Native optimistic CRT timing / BUG-271 | Native CPU/bus/VDP timing, cause unresolved | Physical durations exceed native by workload-dependent amounts | Pending independent timing isolation; no blanket multiplier. Does not justify changing compiler code generation without evidence. |
| Safe optimization defaults | SDK/project driver, backend and target libraries | Project driver currently defaults to O0; several explicit optimized variants exist | Pending deliberate default/override policy based on acceptance, generated-program equivalence, code size/timing and failure safeguards. Do not blindly change O0 to O2 merely because one diagnostic passes. |
| SCSI FIFO/REQ completion and recovery / BUG-282 | Shared media BSP and native peripheral model | SYS1 stalled after INQUIRY; SYS2 timed out during target CD reopen work; SYS3 passes physically with the bounded longer processing wait | All six actual targets and all four ID5 scratch locations pass. Independent target log verifies44 GOOD/message/bus-free commands/eight authorized writes; both complete scratch hashes restore. Shared BSP behavior is qualified for this configuration. Native asynchronous-model fidelity remains open; host contract checks do not repair it. |
| Unsolicited BlueSCSI eject / BUG-285 | External target button handling, cause unresolved | User reported no button press; unchanged-config SYS3 still logs seven events and four49–50 ms reopen pauses | BSP tolerates the observed pauses and all commands complete. Button cause remains OPEN; no automatic media-change or card-configuration policy is promoted. |
| Simultaneous playback/sampling / BUG-287, BUG-288 | Shared audio BSP recording lifecycle and native ADC qualification | AUD1/AUD2 retain every capture marker. AUD3 adds calibration, analog output/VCO and audio-lifetime RAS defaults, with55 native acceptance checks; both physical AUD3 attempts instead return constant-16 PCM and timeout, with owned board bits restored | Implementation25.3.5.5 remains a bounded native recording-contract result. Physical25.4.3/BUG-287 still fails;86 reported positions do not establish86 recorded frames. Model fidelity BUG-288 remains open. No cable fault, other-rate, second-pair, concurrency or optimizer-policy promotion. |
| Standalone playback prerequisites / BUG-289 | Shared audio BSP and independent downstream qualification; native model | Eight unchanged-OS amplitude/pan/filter cases show missing filter/bypass, amplitude command/companion, activity bitmap and mixer program/routing sequences in exact AUD3. Native audition still passes. Five independent trace mutations are rejected | Pending25.3.5.6: resolve dependencies, implement an independently authored supported downstream profile implicitly in public APIs, qualify ordinary C/C++ bus sequences and publish a fresh physical candidate. Original firmware tables are evidence, not SDK assets. Native sound does not establish actual DAC routing. |

Completion of a diagnostic task does not complete promotion. Each implemented default must have source/tool identities, ordinary generated-project tests, override/unsupported-combination checks and the matching native/physical gate. Broad compiler completion remains open until required entries are resolved or explicitly scoped by supported target profiles.

The [V7 physical report](../hardware/wave-program-overlay-physical-2026-10-25.md) completes 25.2.8. Native wave API promotion 25.3.5.1 is complete ([report](s760-sdk-wave-promotion-2026-10-25.md)); the [S760OV8 physical pass](../hardware/sdk-wave-physical-qualification-2026-10-25.md) completes 25.3.5.2. Parent 25.3.5 remains open for other defaults. A 16 MiB partition, direct wave execution and concurrent playback are not qualified.

The [public console report](s760-sdk-console-promotion-2026-10-25.md) covers the
controller/display implementation. The [S760UI1 physical report](../hardware/sdk-console-physical-qualification-2026-10-25.md)
completes25.3.5.4 for the GB-6 + CRT profile, including panel controls and clean
startup. Only reserved journal sectors2053/2054 changed. BUG-274 is fixed;
parent25.3.5 remains open for the other pending entries above.


The [S760IRQ candidate](s760-irq-hardware-diagnostic-2026-10-25.md) exercises
existing generated IRQ wrappers and public BSP one-shot timer APIs in three
logged cases. Native task 25.1.4.13 is complete; the
[physical return](../hardware/irq-timer-physical-qualification-2026-10-26.md)
completes 25.2.10 on 2026-10-26. All 80 words satisfy the independent checks,
selectors restore, and only the six reserved log sectors change. Physical
elapsed ticks exceed the GB-6 native values by 111/102/138/185 within the
predeclared bounds; these differences are retained in the evidence.
Its timing values are raw Timer1 intervals including setup/measurement overhead,
not calibrated IRQ latency. It adds no new default policy. Any returned hardware
discrepancy must be reconciled at its owning wrapper/BSP/model layer before a
broader interrupt or concurrency claim.

The [combined candidate](s760-integrated-diagnostic-2026-10-26.md) reuses these
public console/timer/media defaults and the bounded core/IRQ checks in one boot
and one journal. The [S760INT1 physical return](../hardware/integrated-physical-qualification-2026-10-26.md)
completes 25.4.1: eleven cases pass, all 233 numeric words satisfy their checks,
pointer/MIDI evidence and operator display confirmation pass, and only the 22
used log sectors change. Physical elapsed ticks exceed the exact combined GB-6
native values by 111/103/147/183 within the declared bounds; all non-timestamp
words match. It adds no new hardware default or calibrated timing claim. The
remaining complete-system gate stays open under 25.4. Native observer exit
regression BUG-280 is separate from guest behavior.

The [extended combined candidate](s760-systems-diagnostic-2026-10-26.md) adds
panel/encoder, restored floppy scratch, 32 MB address probes and SCSI discovery/
authorized scratch checks (25.1.4.14/25.1.5.3). The public `s760_scsi_info` API
owns the bounded read-only discovery sequence; applications receive raw inquiry
and capacity fields without diagnostic MMIO boilerplate. All44 focused native/
regression/SDK packaging checks pass. Physical25.4.2 remains pending; raw block
IO does not imply sample-file parsing. HD40 native attachment is BUG-281; the
authorized ID5 workaround does not resolve it. No new optimization default is
introduced. Playback/capture still exclusively share slots4/20, so simultaneous
analog loopback required the explicit resource-ownership work in25.1.4.15,
now implemented and natively qualified by the audio candidate below.

The [SYS1 physical return](../hardware/systems-physical-qualification-2026-10-26.md)
subsequently qualifies panel150, restored floppy151 and26-address wave152 only
(25.4.2.1). SCSI fails and is reworked in the shared BSP for the
[SYS2 candidate](s760-systems2-diagnostic-2026-10-26.md). The correction is implicit
in ordinary API calls, but hardware qualification is not inherited from a native
pass. Card filename bug283 was corrected without changing image contents.

The [SYS3 physical report](../hardware/systems3-physical-qualification-2026-10-26.md) completes bounded 25.4.2/25.4.2.2. It does not close native model discrepancies, audio/sampling, wave DMA, concurrency or other hardware profiles.

The [S760AUD1 candidate](s760-audio-diagnostic-2026-10-26.md) completes native
implementation25.1.4.15 with47 passing audio/media/combined/SDK checks. The
four-output mapping is corrected from the original rear-panel drawing (BUG-286):
outputs1/2 are the first stereo pair, outputs3/4 the second. The intended jack
assignment is correct; actual patchbay routing is unverified. The disk saves all256 stereo frames for independent returned-data
analysis; physical25.4.3 and BUG-287 remain open. The API supplies repeated setup
and cleanup implicitly, while the caller still owns sample allocation and
restoration. This does not change global optimizer defaults.

On2026-10-27 the [physical return](../hardware/audio-physical-return-2026-10-27.md)
fails with every raw sample still equal to the prefilled marker. The
[stock-OS recording contract](../firmware/os/original-recording-contract.md)
records concrete driver/model differences. Required recording setup belongs in
the shared BSP, with ordinary SDK call coverage and a fresh hardware gate;
another identical image run or a cable change alone cannot qualify this driver.

The [AUD4 bounded candidate](../hardware/audio4-candidate-2026-10-27.md) adds
shared filter-Off/amplitude/activity-mask prerequisites identified by the
original playback trace. Four compiled omission variants must fail the bus
oracle even though native PCM passes. This promotes the observed controls into
the shared driver, not a complete standalone mixer profile or a hardware pass.
IC30 programming/routing, task25.3.5.6 and physical25.4.3 remain open. The next
physical comparison must use the new AUD4 build identity and preserve AUD3.
