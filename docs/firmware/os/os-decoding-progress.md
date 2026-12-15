# OS decoding: scope and current evidence

Latest functional-scope baseline: **OS36/96=37.50%, ROM46/60=76.67%, combined82/156=52.56%** under the [published scopes](../firmware-completion-matrix.md). These count acceptance gates, not effort or byte coverage.

Latest independently accepted inventory: **OS77,680/1,032,192 bytes (7.53%; +1.45 points),126 regions**. ROM26,277/32,768 (80.19%; unchanged). See the reconciled-frontier section below; earlier counts are historical checkpoints. Overall decoding completion: not yet quantifiable.

The objective is systematic OS decoding, independently of whether each discovery helps the filter. The filter-focused manifest remains a focused fixture. `scripts/firmware_manifests/os_exploration.json` is the broader, independently maintained exploration manifest; it includes a snapshot of the earlier regions plus startup, interrupts and resident services. Changes to one manifest do not automatically propagate to the other.

## Reproduce the exploration

```powershell
python scripts/analyze_firmware_routines.py S760224.IMG scripts/firmware_manifests/os_exploration.json --output temp/os-exploration
python scripts/firmware_coverage.py temp/os-exploration/analysis.json --output temp/os-exploration/coverage.json
```

The original input is read-only and hash checked. Generated assembly stays local. The [coverage inventory](../../condensed/validation/os-exploration-coverage-2026-10-16.json) records distinct file-byte coverage, remaining unclassified intervals, unresolved edges and selector-write review candidates. It counts aliases once. Decoding coverage is not semantic understanding, and unclassified bytes may be code, data or padding.

## Broadening beyond the filter

| Area | Evidence and new coverage |
| --- | --- |
| OS handoff/startup | Page 0:C000 initializes separate fetch/data selectors and stack. Recursive exploration includes startup and directly reachable same-window services. |
| Interrupts | Page 0:CD5D is independently identified by existing native FDC evidence. Stop at CDD4, which writes the current window's fetch selector 0106; subsequent instructions need a new mapping. |
| Resident MIDI parsing | Page 000F:213A consumes a byte ring whose read pointer wraps from 1B6C to 196C. Status parsing separates channel and message class and handles F0/F7/FE comparisons. Nine annotated dispatch stubs at 21DE + 4*index expose further message handlers. |
| Pitch control | Page 001F:480C follows additional parameter/mapping paths and ends in hardware writes at 4B0D/4B14. Exact musical semantics require further annotation. |
| Voice housekeeping | Page 001F:4B1B and 4C86 are direct service-call targets; provisional functional grouping, not complete semantic recovery. |
| Other modulation services | Page 002D:87DB decodes additional bounded service code. The dispatcher at 84C7 remains deliberately unresolved pending index evidence. |

The resident 000F mapping is established by startup C00A/C00E. Applying it to other invocations requires the selector to remain unchanged. The MIDI dispatch annotation uses the observed instruction pattern that extracts status-class bits or selects special index 8; an unknown-value edge remains because other writers and invocation states have not been exhaustively proved.

## Current result and limits

This inventory decodes 18,488 distinct instruction encodings spanning 59,244 unique bytes of the loaded OS payload, with 3,405 separately classified data bytes. There are no decoder warnings. It leaves 761 unresolved raw edge records and 969,543 payload bytes unclassified. These figures describe this tool's present inventory, not a percentage of OS understanding. Forty-seven targeted tests pass, including mirrored ROM mapping, alias counting and automatic stopping at direct current-window fetch-selector writes.

The current analyzer uses declared mapping windows. It does not automatically propagate selector writes, prove callee preservation, identify all code/data boundaries, or recover source types. A successful decode does not remove those qualifications. Explicitly stopping at CDD4 prevents one known stale-page continuation; other selector writes remain review candidates.

## Next decoding priorities

1. Explain the newly exposed resident message handlers and their data tables, including outgoing banked calls.
2. Resolve startup/UI/storage call-site mappings from selector setup and existing native traces.
3. Add supported data annotations and inspect referenced tables without treating all gaps as executable instructions.
4. Expand the interrupt handlers across evidenced bank transitions.
5. Continue toward source projects and rebuild tools once instruction and layout contracts support them.

No original image, ROM, guest state or emulator behavior changes in this pass. Milestone 7's complete recursive analysis and decompiler gates remain open.

Waveform display follow-up (2026-12-10): [native Cut & Splice and W.Graph captures](../../investigations/waveform-442/original-os.md) show continuous outlines, all eight deliberately isolated one-word impulses retained, and no per-sample peak normalization at ±1,000. The earlier coarse-page `0x16` waveform label is contradicted by the current source layout and has been corrected. The bank-qualified waveform routine, precise reduction method, and table lifetime remain unknown; no code/data inventory or semantic-coverage increase is claimed.

Resident MIDI follow-up: [status-class and controller dispatch](os-midi-decoding.md) now names the message-family paths and verifies 26 jump stubs across three tables. BUG-077 corrects signed displayed direct destinations; unknown destination banks remain explicit.

Controller/routing follow-up: [assigned controllers, parameter state and routing refresh](os-controller-and-routing-decoding.md) documents the 33-byte channel-list stride, controller amount destinations, registered-parameter flags, and 195 newly decoded instructions in B247/B299/B489. Two bounded tag tables are recorded from the original image; runtime values still need confirmation.

System-message follow-up: [header validation and transfer dispatch](os-system-message-decoding.md) adds 1,874 decoded instructions, checks 43 jump stubs and records the seven-entry lookup table. The original source language remains unknown; assembly-level decoding and calling-convention recovery do not depend on identifying it.

Transfer-field follow-up: [packed fields and length gates](os-transfer-fields.md) resolves F874/F8A6 under the timer context, distinguishes four-byte most-significant-first fields from three-byte least-significant-first fields, and checks the register arithmetic on 8,203 cases. This is algebra validation, not a hardware transfer test.

Addressing follow-up: [transfer address map, slot search and response builder](os-transfer-addressing.md) identifies nibble-addressed readback, a 21-record address table (126 separately classified data bytes), and six-byte response construction. Code/data inventory now rejects classification overlaps.

Lifecycle follow-up: [allocation, packet ordering and retransmission](os-transfer-lifecycle.md) explains reservation before descriptor publication, receive conversion counts, send-tail zero padding and response transitions. It checks 596 existing instruction anchors against the image. A subsequent selector audit establishes entry 0166:87B5 and adds 298 instructions (988 bytes), including rollback 8B5F. Cross-window callee preservation remains unproved. Native transfer acceptance remains open; the coverage increase comes from the new supervisor region, not reinterpretation of old instructions.


Callee and initialization follow-up: [transfer lifecycle](os-transfer-lifecycle.md) corrects the initial staged-descriptor interpretation (BUG-078), resolves the final48-byte publication destination, and documents two bank-call wrappers. [Controller state](os-controller-and-routing-decoding.md) now includes a startup-qualified reset of all16 channels' selection flags. [EEPROM services](os-eeprom-services.md) describes the full64-word read/write/verify loops and serial pin operations. These add581 instructions/1644 bytes beyond the supervisor checkpoint.

`scripts/firmware_bank_frontier.py` reports adjacent, decoded LD/ST/CALL sequences with explicit fallthrough edges. It rejects data selectors, wrong-window calls, self-window remaps and out-of-payload destinations. Its output is a conditional candidate list, not automatic reachability or bank propagation. The current fixture suite has47 passing tests; no runtime source changed.

Boot-ROM work now has a separate [IC15 decoding inventory](../boot-rom/ic15-decoding-progress.md):4,720 instruction encodings,13,870 code bytes and185 data bytes under the explicit mirrored-ROM contract. These figures are separate from the OS payload counts. Original reset defaults on physical hardware remain unqualified.


Storage follow-up: [SCSI session and object notifications](os-scsi-session-decoding.md) qualifies the CDED wrapper, session request fields and three manufacturer41 message formats with588 byte-checked instruction anchors. Native SCSI behavior and request producers remain open.


[SCSI transfer, deletion and reset templates](os-scsi-transfer-and-delete.md) now document command dispatch,48-byte descriptor staging,9216-byte waveform blocks, shared-reference marking and memory compaction. Seven bounded reset templates expand to32/256/128/256/128/128/48 bytes. Incoming MIDI request producers link to the session through1FA4/1FA5/1FA6; all new results remain static-only.


[Selection and stereo pairing](os-selection-refresh.md) qualifies the name-based partner search and copy-progress display hook. [Startup audio control](os-startup-audio-control.md) adds bounded command/routing tables and port-control sequences. Outgoing universal7E request03 now links through resident voice-stop helpers; static qualification remains distinct from native execution.


[Screen descriptor loading](os-screen-descriptor-loading.md) follows actual pointer/geometry consumers and one startup-qualified mutable descriptor. [Floppy initialization](os-fdc-startup.md) connects seek/recalibration waits to the resident ISR completion flag. Current classified byte coverage is4.05% of the OS payload and42.89% of the separate boot ROM; these are classification metrics, not semantic completion percentages.


[Resident UI event dispatch](os-ui-event-dispatch.md) connects000F:2080 producers to0000:F468 consumers, qualifies page0 CDC6 wrapper targets, and explains cached callback target/page ordering. Current generated inventory isos-resident-init-2026-10-16/closure; ROM display resource classification adds2,048 data bytes without new code. Current coverage counts supersede earlier snapshot percentages; neither target is fully decoded.


Latest field/menu continuation qualifies seven-byte OS field records and the initial empty field list, plus boot-ROM setup menu labels and signed LCD contrast updates. OS coverage is regenerated atos-resident-init-2026-10-16/fields; ROM coverage atrom-display-2026-10-16/setup. Historical percentages above are superseded by the generated byte inventory.


[Fixed screen selection and status rows](os-ui-selection-callbacks.md) qualifies initial011E/011F callbacks, submenu event production, numeric metadata loads and four transfer-error messages. Current OS analysis isos-pointer-producers-2026-10-16/final; boot-ROM analysis isos-pointer-producers-2026-10-16/rom-final. [Completion metrics](../../condensed/validation/decoding-completion-2026-10-16.json) preserve prior-run baselines and the conditional native-model resource qualification.


## Current completion percentages (2026-10-16)

| Target | Classified-byte coverage | Classified / total bytes | Change from prior run |
| --- | --- | --- | --- |
| OS loaded payload | 5.20% | 53,664 / 1,032,192 | +0.18 percentage points |
| IC15 boot ROM | 75.68% | 24,799 / 32,768 | +12.60 percentage points |

These are generated classified-byte metrics, not overall semantic completion. The ROM total includes4,096 upload bytes qualified conditionally against the native VDP device model; ordinary execution and physical counter behavior are unvalidated. Overall decoding completion: not yet quantifiable. Complete region/root inventory, mutable dispatch and native end-to-end acceptance remain open; assembler/rebuild gates are separate. Input hashes, exact denominators and previous-run baselines are in[completion validation](../../condensed/validation/decoding-completion-2026-10-16.json).


[Device probe and numeric fields](os-device-probe-and-numeric-fields.md) adds the eight-target startup scan, bounded identification signatures/commands, object template copies and six concrete type3 metadata contracts. Boot-ROM TV-system setup is statically qualified; the existing VDP upload now has4,096 byte-matched native write observations. Current analysisos-menu-init-2026-10-16/final androm; all original identities remain unchanged.


## Current run completion metrics

| Target | Classified-byte coverage | Classified /total bytes | Change |
| --- | --- | --- | --- |
| OS loaded payload | 5.99% | 61,813 /1,032,192 | +0.79 percentage points |
| Boot ROM | 75.75% | 24,821 /32,768 | +0.07 percentage points |

Overall decoding completion: not yet quantifiable. Full root/region inventory,mutableinvocationbounds andnativeend-to-end acceptance remainopen; rebuildgates areseparate. Prior-run baselines53,664 OS/24,799 ROMbytes andinputidentities arestoredin[completion evidence](../../condensed/validation/decoding-completion-device-probe-2026-10-16.json). The ROMupload's4,096 bytes nowhaveobservednativequalification, withoutphysicalparity.47 toolingtests passed.


[Postprocessing and all40 initial012F fields](os-postprocess-and-full-fields.md) now qualify bounded object propagation, type-dependent tuple widths, dynamic word limits and indexed byte editing. Four boot-ROM input-mode cases have native execution evidence. Current OS analysisos-postprocess-2026-10-16/final; ROM inventory unchanged.


Current classified-byte coverage: OS6.07% (62,649/1,032,192; +0.08 percentage points), ROM75.75% (24,821/32,768; +0.00 points). Overall decoding completion remains not yet quantifiable. Previous baselines, identities and exact denominators are in [completion evidence](../../condensed/validation/decoding-completion-postprocess-2026-10-16.json). Four native ROM mode cases add qualification without byte-count growth;47 tooling tests pass.


## Boot-ROM residual closure and native qualification (2026-10-16)

Current generated classified-byte coverage is **79.65% ROM (26,101/32,768; +2.87 percentage points)** and **6.07% OS (62,649/1,032,192; +0.00 points)**. ROM contains5,172 instruction encodings/15,060 code bytes and11,041 identified data bytes. There are6,667 unresolved bytes, including6,488 in uniformFF intervals and179 in nonuniform intervals. These are classification metrics, not overall completion. Overall decoding completion: not yet quantifiable. [Metrics and identities](../../condensed/validation/decoding-completion-rom-followup-2026-10-16.json) preserve the immediately preceding25,162-byte ROM baseline and regenerated OS denominator.

[Residual helper report](../boot-rom/ic15-residual-helpers.md) explains bounded fill, storage phase waits, command bodies, positioned counted text, geometry/frame helpers, single-word EEPROM read, delay loops and redundant transfer stubs. Invocation remains unresolved for structural-only roots. All instruction bytes match the original, zero decoder warnings,47 existing firmware tests pass. The16-byte hexadecimal table now has independently bounded nibble consumers.

Ordinary native evidence now qualifies original-media112*9216-byte payload transfer, invalid-signature rejection without handoff, and2,789 exact audio-initialization writes against original tables and indices. The short720KB-media experiment instead exposed repeated handoff/restart (BUG-079); it does not qualify retries. Original ROM/OS inputs remain unchanged. Physical timing and reset defaults remain open; assembler/rebuild gates are separate.

Boot-ROM continuation additionally qualifies64-word EEPROM persistence and the extended TV gate-bit update through ordinary menu inputs. Native SCSI command transfer is blocked at theB0 status wait by observed81 (BUG-080); no forced guest-state workaround was used. The [residual helper report](../boot-rom/ic15-residual-helpers.md) now includes all nine copied command records, twoFC000-byte SCSI loader variants, exact transfer widths and status/message failures. Current classified-byte metrics remain unchanged at ROM79.65%/OS6.07%; semantic/native qualifications do not increment byte coverage.


## Boot-ROM configuration, mapping and independent decoder audit (2026-10-16)

[Configuration and mapping report](../boot-rom/ic15-configuration-and-mapping-audit.md) closes the initial-image pointer-candidate audit under retained mappings, accounts for all14 direct selector writes/restores and46 indirect memory store sites, and separates EEPROM startup validation from valid-state menu limits. There are147 raw numeric matches into nonuniform unknowns; all originate in already classified code/data, with no newly justified pointer table. Reset/initial-vector reachability reaches4,720 encodings/13,870 code bytes;452 encodings/1,190 bytes remain structural-only under that root contract. IntelHEX independently matches every original BIN byte exactly once. This does not prove every erased byte unused or arbitrary runtime pointers bounded.

All five setup fields now have ordinary native input evidence at both limits with repeated attempted edits: ID0..7, BootDrive0..9, Controller0..2, signed contrast-50..50 and TV0..1. A matched Mode-only baseline isolates disabled encoder-profile aliasing (BUG-081); the normal runtime already enables the encoder model. Existing HD media does not match the ROM SCSI header shape, so transport repair alone would not demonstrate OS boot.

[Independent MAME disassembly](../../condensed/validation/ic15-independent-mame-decoder-2026-10-16.json) agrees with SLEIGH on all5,172 instruction lengths/mnemonics and1,365 direct targets. A private standalone host compiles unchanged decoder/utility sources; production emulator and firmware are unchanged. This qualifies decoding agreement, not all operand semantics or runtime invocation.

Freshly regenerated classified-byte coverage: boot ROM **79.65% (26,101/32,768; +0.00 percentage points)**; OS **6.07% (62,649/1,032,192; +0.00 points)**. [Metrics, baselines and identities](../../condensed/validation/decoding-completion-rom-reference-audit-2026-10-16.json). Overall decoding completion: not yet quantifiable. Remaining gates include SCSI transport, genuine retry execution, unresolved byte use and physical reset/interrupt/dormant-entry evidence; assembler/rebuild acceptance remains separate.


## Boot-ROM SCSI command transport repair (2026-10-16)

[SCSI transport report](../boot-rom/ic15-scsi-boot-transport.md) supersedes the command-phase blocker: BUG-080 is fixed with independently supported active/busy status, command-byte counter consumption and transfer completion. Original-ROM ordinary setup input now sends CDBs and completes status/message handshakes. The new native regression observes nine active/completed transfers with zero SPC counters;452 tests and native runtime verification pass. Original HD header rejection is expected.

A private synthetic valid-header fixture passes that gate, then stalls at269D with IC4 count0000 and SPC count080000. BUG-082 tracks the independently unresolved full-count and DMA interrupt/vector contract. Service Notes page18 confirms IC25 INT→INT1 and DREQ/DACK channel0 wiring; it does not supply IC4 internal DMA semantics. No event, vector or guest state was forced.

Fresh classified-byte coverage remains ROM79.65% (26,101/32,768; +0.00 points) and OS6.07% (62,649/1,032,192; +0.00 points). Overall decoding completion: not yet quantifiable. [Metrics](../../condensed/validation/decoding-completion-rom-scsi-contract-2026-10-16.json) and [build/test/schematic evidence](../../condensed/validation/ic15-scsi-transport-validation-2026-10-16.json) preserve identities and failed/corrected validation attempts. Source/rebuild and physical parity remain separate.


## Gemini round4 independent review and qualified promotion (2026-10-16)

Gemini's frozen round4 output contains89,016 code bytes/27,844 encodings plus3,405 data bytes:92,421/1,032,192 candidate classified bytes (8.95%). Its23-25% executable-code estimate depends on an unqualified360,000-400,000-code-byte denominator and is not overall project completion. [Independent review](../../condensed/validation/os-round4-independent-review-2026-10-16.json) verifies original bytes, page/CPU/file mapping, no instruction-boundary or code/data conflicts, zero warnings, all27,844 independent MAME length/mnemonic comparisons and7,282 direct targets. These are static checks, not all candidate entry provenance, callee selector preservation, semantic understanding or runtime invocation. The142 additional regions add no conditional bank links in that snapshot.

Two caller-qualified roots001F:4F28/4F5E are now promoted with explicit bank links and87 code bytes.166:8B9D/8BA1/8BA6 and166:8D87/8D8B/8D90 each form an uninterrupted LDpage/ST0102/LCALL chain. The routines saveR9D in1BA7, conditionally invoke known controller reset4F7F withR9D=0, later restore the saved value through that reset helper unlessFF, and invalidate the saved byte.4F28 saves/restores data010C around0299:8F9C; CE14 saves/restores fetch0102. Callee-return and interrupt/state qualifications remain explicit. [Promotion evidence](../../condensed/validation/os-controller-session-pair-2026-10-16.json).

Maintained classified-byte coverage is now **OS6.08% (62,736/1,032,192; +0.01 percentage points)** and **boot ROM79.65% (26,101/32,768; +0.00 points)**. Overall decoding completion: not yet quantifiable. [Metrics](../../condensed/validation/decoding-completion-ghidra-review-2026-10-16.json). The broader8.95% candidate total remains separate until its additional root/context claims are individually qualified.

[IC15 Ghidra export instructions](../../../scripts/ghidra/ic15-readme.md) provide three immutable contextual views, entry CSV and full manifest evidence. Five focused exporter tests pass. These are separate inspection programs, not a complete bank-aware decompiler loader or a claim that a Ghidra project has been run. Gemini's existing setup files were preserved.


## Boot-ROM stack/monitor and CPU frame closure (2026-10-16)

[Stack/monitor report](../boot-rom/ic15-stack-and-monitor.md) reconciles ordinary native ROM boot: observed low stack47D6;171 extra word writes exactly match real FDC interrupt return/SP logs; total writes minus reads leaves2 bytes at handoffSP47FE. The retained word4338 is the return afterSCALL4336, documenting the nonreturning loader frame. Setup sampled stack deltas also agree; these are observed cases, not universal worst-case bounds.212/222 local static roots balance only under explicit assumed-call-return rules; reset/handoff/continuation cases are retained, not treated as faulty functions.

The monitor's manual16-byte frame andg/G cleanup exposed BUG-083: reversedWSR/mask packing and unintendedWSR clearing in the native CPU. Intel documentation and original bytes support the repair. Valid-window isolated CPU tests fail before and pass after, including the original manual frame.457 full regressions and the new CPU pytest pass; native runtime boot/playback/release/shutdown passes. Installed Ghidra SLEIGH PUSHA lifting has a separate wrong-register/order issue (BUG-084); byte-disassembly checks do not certify p-code/decompiler semantics. No installed package or Gemini project was changed.

Fresh classified-byte coverage: **OS6.08% (62,736/1,032,192; +0.00 points)** and **boot ROM79.65% (26,101/32,768; +0.00 points)**. Overall decoding completion: not yet quantifiable. [Metrics](../../condensed/validation/decoding-completion-rom-stack-2026-10-16.json) and [exact before/after evidence](../../condensed/validation/ic15-stack-cpu-validation-2026-10-16.json). Physical IC4 DMA/vector behavior, native monitor invocation and unresolved byte use remain open.


Gemini batchL independent review (2026-10-16): [review and acceptance limits](os-gemini-batch-l-review.md). Raw candidate coverage36.88%; zero original-byte/mapping or direct-target disagreements, but1,360 boundary-conflict pairs and25,858 length/mnemonic mismatches. Intel-supportedSKIP/IDLPD decoder defects account for25,837;21 need variant/support review. Triage flags1,504 regions;5,653 pass those checks only. BUG-086/087 logged. MaintainedOS62,736/1,032,192=6.08% (+0.00 points),ROM26,277/32,768=80.19% (+0.00); overall not yet quantifiable. Next operation: controlled KB decoder correction and regeneration, then reference-qualified/global-conflict-filtered candidate promotion. No Gemini-owned files or installed libraries changed.


## Independently accepted reconciled frontier (2026-10-16)

Gemini's65 ->119 ->126 region progression is independently reproduced:92 call sites/54 new destinations, then9 sites/7 destinations, then0 new destinations. All23,134 instruction locations and6,089 direct targets agree with the independent MAME decoder; original bytes/mapping match, warnings and global boundary conflicts are zero. The maintained manifest now includes61 new conditional roots plus101 explicit contextual links recording the original adjacent LD/ST/CALL evidence. Existing links and unknown control edges remain.57 focused tests pass; initial3 sandbox temp-directory errors disappear with workspace --basetemp.

Current OS classified-byte coverage: **77,680/1,032,192 =7.53% (+1.45 percentage points)**, including74,275 code bytes and3,405 data bytes. Boot ROM: **26,277/32,768 =80.19% (+0.00 points)**. Overall decoding completion: not yet quantifiable. [Promotion/evidence](../../condensed/validation/os-reconciled-frontier-promotion-2026-10-16.json), [independent checks](../../condensed/validation/os-reconciled-independent-review-2026-10-16.json), [metrics/baseline](../../condensed/validation/decoding-completion-reconciled-frontier-2026-10-16.json).

Convergence applies only to the strict adjacent-selector/direct-call frontier, not all OS control flow. Callee preservation/return context, interrupt clobbers, indirect/trampoline/nonadjacent setup and physical invocation remain separate gates. The discovery script does not itself enforce global code ownership or explicitly reject warning lists; those checks were supplied independently and pass for this final result. The installed SLEIGH length defect remains upstream; the analyzer's documented workaround is independently checked for this inventory. Candidate batchL's broader36.88% is not promoted wholesale. Next work: annotate new callee selector effects and return contexts, then expand justified nonadjacent/trampoline/indirect paths rather than rescan arbitraryRET bytes.


## Quantified boot-ROM functional scope (2026-10-16)

[Boot-ROM completion matrix](../boot-rom/ic15-completion-matrix.md) establishes rubric `ic15-native-decoding-v1`:15 named paths, four equal binary gates each (entry/context, layout, behavior, native execution). Initial acceptance is **46/60 =76.67%**:context11/15,layout15/15,behavior12/15,execution8/15. This is completion against the published scope, not a percentage of effort, full hardware fidelity or OS-plus-ROM completion. No partial credit; failed/blocked paths remain in the denominator. Scope changes require a versioned amendment and a comparable old/new denominator.

Unfinished gates cover genuine floppy recovery, SCSI DMA delivery/completion, original diagnostic/monitor invocation, auxiliary interrupt routing, structural-only helpers and unreferenced resource ownership. The user-accepted6,490FF bytes do not block this scope; the final08 byte remains provisional. Physical parity and Milestone7 source/rebuild acceptance are separate unscored requirements. All gate criteria and citations are in the machine-readable scope; a generator verifies evidence-file existence/JSON, input identity, byte accounting and arithmetic rather than pretending to re-prove semantics automatically. Three guard tests pass; deterministic --check passes.

Byte coverage unchanged this scoring pass:ROM26,277/32,768=80.19% (+0.00 points),OS77,680/1,032,192=7.53% (+0.00 points). Combined overall decoding completion remains not yet quantifiable until an OS subsystem scope is published. Reproduce with `python scripts/report_ic15_completion.py --check`. Next evidence work should target one named open gate and update it only against its criterion; retain this initial score as baseline.


## OS and combined functional-scope acceptance (2026-10-16)

[Published firmware matrix](../firmware-completion-matrix.md) addsOS rubric `s760-os-decoding-v1`:24 contracts/families and96 binary gates. InitialOS acceptance is **36/96 =37.50%**. Combined with ROM46/60, the explicit gate checklist is **82/156 =52.56%**; this sums gates rather than averaging percentages. It is not a source-understanding, effort-remaining or physical-fidelity estimate.

Unmapped scheduler/interrupt-wide behavior, voice lifecycle, filesystem/persistence, synthesis, remaining screens/inputs, object hierarchy and sampling/editing remain open. The remaining-payload family explicitly covers all unclassified bytes, overlays and unassigned functions; it cannot receive completion credit while unexplained bytes remain. Historical81/33-row catalogues were not used as verified addresses/status. Every scope row has criteria and evidence, with conditional contexts preserved. OS-side execution is credited only to the narrow original-ROM-to-running-OS handoff; unrelated native tests and ROM EEPROM tests do not count as OS routine execution.

Six scope/arithmetic guard tests pass. Both generators' deterministic --check passes. Scope changes require a versioned denominator amendment; initial scope/score snapshots are retained. Reproduce with `python scripts/report_firmware_completion.py --check`. Combined overall semantic decoding completion remains unquantifiable; **published functional-scope acceptance** is now measurable and reproducible. Physical parity and Milestone7 source/rebuild gates remain separate.

Byte coverage unchanged:OS77,680/1,032,192=7.53% (+0.00 points);ROM26,277/32,768=80.19% (+0.00). Next quantitative update must change a named gate against its acceptance criterion, not convert candidate-byte growth into semantic credit. Near-term targets include native parser/event-ring contracts and remaining callee preservation, alongside still-open boot-ROM SCSI/retry/diagnostic gates.


OS source toolchain review2026-10-16: [findings and next acceptance steps](os-source-toolchain-review.md). Fresh no-change byte reconstruction independently passes, but instruction text is ignored, aliases overwrite and offsets are not bounded. BUG-088/089/090 logged;4 original tests pass plus4 strict expected failures. No source-assembler or modified-firmware gate closed. Existing decoding scores/byte coverage unchanged. Next toolchain operation is a real instruction encoder with text-only edit/invalid-syntax acceptance, canonical alias ownership and strict layout validation; do not edit hex comments and label it assembly.


## 2026-10-24 — Floppy lifecycle audit for physical compiler qualification

[End-to-end IC15 floppy contract](../boot-rom/ic15-floppy-driver-contract.md)
connects startup, media selection, recalibration, read/DMA/interrupt completion,
retry, cleanup and handoff, with675 anchor checks across15 overlapping spans.
Fresh unchanged-ROM native execution loads1032192 exact bytes with113 D7 starts
(one512-byte header,112 tracks of9216 bytes), but emits no completion-stub F000
writes. The fast model therefore cannot qualify that physical obligation.
The authored driver lacks the structural completion-strobe/011D acknowledgment
sequence; its source/vector delivery and timing remain unresolved. New hardware
candidates depend on the compiler spec's25.3.2/25.3.3 completion contract/oracle
gates. No new image was issued in this audit.

Fresh accepted-manifest classified bytes: OS77680/1032192=7.53%, ROM26277/32768
=80.19%, both +0.00 percentage points. Overall decoding completion: not yet
quantifiable. These are byte classification metrics, not semantic/hardware
completion. [Durable evidence](../../condensed/validation/ic15-floppy-driver-contract-audit-2026-10-24.json).


## 2026-10-29 IC30 MIDI producers and physical-readback checkpoint

OS-010 remains active. [Mixer contract](ic30-mixer-contract.md) now establishes
normal UI/MIDI producers,25x25 coefficient-table bounds,233 unchanged-OS native
cases, all128 assigned-CC values and shared-CC fanout.15,744 coefficient commits
match independent source-table addressing. The1993 manual corroborates the
control ranges; the master/part-write version discrepancy is retained.

Next required evidence: physical S760MEQ1 return, delivered on K:. It records
five200-word high-word readbacks using known setup/routing, with no audio cable
requirement or guessed DSP instructions. Native returnsFFFF and matches0/200
expected initial/routed words, so it cannot answer silicon readback/ISA questions.
[Procedure](../../testing/s760-mixer-readback-2026-10-29.md); independent return
auditor: observers/audit-mixer-readback-return.py. Preserve the return, validate
44 records per run and untouched media, then investigate actual readback before
coefficient/program experiments. Authored audio profile/compiler25 remain open.

Fresh existing-manifest OS inventory regenerated at
 temp/work/ic30-mixer-20261029/known-regions/coverage.json:
74275 code+3405 data=77680/1032192 bytes=7.53%, +0.00 percentage points.
Boot-ROM accepted inventory unchanged:26277/32768=80.19%, +0.00 points.
New semantic bounds were not silently promoted into byte-classification totals.
Functional-scope acceptance unchanged82/156; overall semantic decoding completion
not yet quantifiable. Physical return and IC30 instruction/arithmetic semantics
remain separate from source/rebuild and native transport checks.


2026-10-29 physical-readback update: S760MEQ1 returns44 valid records/1000 words,200/200 expected high words in all three post-startup/setup snapshots and identical repeat. Compiler25.3.5.6.3.2 closes for settled readback/same-assignment preservation; OS-010 remains active. [Physical report](../../hardware/ic30-readback-physical-2026-10-29.md). BUG-299 tracks nativeFFFF discrepancy. Next: bounded changed-routing and coefficient/state semantics; no identical readback rerun needed. Classified-byte inventories and overall decoding estimate unchanged.


### 2026-10-29 mixer program structure checkpoint

Compiler25.3.5.6.3 remains open. MIX1 physical campaign and bounded arithmetic
are completed in the compiler checklist; no duplicate readback/campaign rerun
is pending. The new [program structure audit](ic30-program-structure.md)
proves all48 routing pairs have a two-slot relationship modulo192, across a
200-word upload; EQ coefficient slots follow a shared interleaved schedule.
This is not proof of the IC30 execution period or pipeline latency.

Global assignment writes nine program words and six coefficients. Startup's
0299:8FB6 -> CPU RAM1BA4 latch is mapped through selector-preserving callees;
UI metadata names values0..3 as4st/MIX/1st+6outs/8outs. MIX selects template2;
non-MIX uses the A/B-C/D parameter8FB8 to select template1/0. No raw firmware
program arrays were promoted to SDK code. Independent arithmetic plus
structural tests:19 passed. Compact evidence:
../../condensed/validation/s760-mixer-program-structure-2026-10-29.json.

Next operation: trace remaining RAM1BA4 writers and the original9D84 caller
contexts, then correlate valid global-template differences with the known
voice/EQ consumer slots. Candidate raw references are not classified code.
Use temp/work/ic30-mixer-20261029/known-regions/analysis.json for established
entry points, and the pinned audit for resource relationships. Unknown
instruction operations/state/accumulation still prevent an authored program;
SDK defaults and the final hardware acceptance remain unchanged.

Classified-byte coverage unchanged against the latest generated OS inventory:
77680/1032192=7.53% (+0.00 points). Accepted prior ROM inventory:
26277/32768=80.19% (+0.00 points; not regenerated for this CPU-side OS analysis).
No new manifest classification was claimed. Overall decoding completion:
not yet quantifiable. These percentages do not measure compiler completion.


2026-10-29 Gemini reconciliation and authored-pan follow-up: reviewed the new
ic30-isa-and-producers.md plus both shared contract files. All89 bounded
indexed-pattern hits independently decode; expanded ten-section structural
suite passes22 checks. Qualified complete-ISA/latch/pipeline claims (BUG-300);
static matching alone cannot uniquely prove those internal mechanisms.
Authored pan formula matches all130 coefficients and normalized saved PCM to
0.031dB; combined25 tests pass. See ic30-gemini-review-2026-10-29.md and the
compact mixer-gemini-review/mixer-pan evidence. No fresh image/default changes.
Next: compare the remaining low-word controls across the ten repeated sections,
using the accepted producer inventory but treating its internal role names as
hypotheses. Check Gemini's shared files before editing. Compiler25.3.5.6.3 stays
open; no new mandatory hardware campaign was added. Classified-byte coverage
unchanged: OS77680/1032192 (7.53%, +0.00 points), prior ROM26277/32768 (80.19%,
+0.00 points); neither inventory regenerated for this structural review.
Overall decoding completion: not yet quantifiable.


2026-10-29 ordered closure step 1: source schematic page19 confirms parallel
IC29 WO / IC30 WB connection, separate from SDI/SDO. The proposed one-latch
fixed-delay model fails all192 delays; bit2 two-tap extension fails all4608
combinations. Five focused checks include constructive and negative controls;
combined32 tests pass. See ic30-execution-model-constraints.md. Next operation:
separate multiplier/accumulator controls and model the ten repeated EQ schedules
against their coefficient bindings; parallel sample retention remains unknown.
No authored instruction implementation/default promotion or new disk yet.
Classified-byte inventories unchanged and not regenerated: OS77680/1032192,
7.53%, +0.00 points; ROM26277/32768,80.19%, +0.00 points. Overall decoding
completion not yet quantifiable. Task25.3.5.6.3 remains open.


2026-10-29 execution-model continuation: bounded single-bit latch search across
all three assignment templates retains three alternative predicates (bit0 clear,
bit5 set, bit6 set; delays0/1). Fifteen voices distinguish predicted captures;
voice14 slots152/153 and voice1 slots44/45 are compact discriminators.
Six focused tests pass. See ic30-execution-model-constraints.md and
s760-mixer-input-hypotheses-2026-10-29.json. No candidate promoted to semantics.
Remaining: correlate multiplier/accumulator source selection and EQ coefficient
issue timing; obtain independent timing evidence to select input hypotheses.
Step1/task25.3.5.6.3 stays open. Classified-byte inventories remain unchanged
(not regenerated): OS77680/1032192=7.53%, ROM26277/32768=80.19%, both+0.00pp.
Overall decoding completion not yet quantifiable.


2026-10-29 task25.3.5.6.3: whole-frame review rejects current-slot bit0
parallel-source generalization for monitor operations. Separate pipelined
operand candidate retains EQ/DC checks and explains monitor plus two deferred
voices through cells1C/1D. With storage paths included, bit1 latch search now
has24 distinct voices at delays0/96 (phase unresolved), with duplicate-source
negative control.100 focused tests pass; sixteen prior physical EQ gains
match instruction-slice execution within0.024835dB. See
`docs/firmware/os/ic30-execution-model-constraints.md`. Next: selector2,
serial input/output and numeric limits, then whole assignment matrix.
No SDK defaults, fresh disk, or completion checkbox changed. Classified-byte
inventories were not regenerated: OS77680/1032192=7.53%, ROM26277/32768=80.19%,
both+0.00pp. Overall decoding completion not yet quantifiable.


2026-10-29 continued whole-frame refinement: separate multiply/add RAM latches
and old-B selector2 explain all three output assignment templates. Eight-frame
runs cover24 distinct voices, four stereo destinations, gains, two deferred
voices and eight booster retirement events. Missing-store and late-input faults
reject in every mode.110 focused tests pass, no skips. Evidence:
`docs/condensed/validation/s760-mixer-whole-frame-candidate-2026-10-29.json`.
Remaining step1 dependency is finite-precision/control-bit7/coefficient-bit15
behavior and physical I/O timing; saved unclipped MIX1 gains do not select an
overflow policy. Next operation: define the bounded numeric policies that the
supported authored profile needs, check whether prior raw PCM distinguishes
them, and batch any necessary discriminators. Do not repeat passed baseline
playback. No SDK default/disk/checkmark changed; task25.3.5.6.3 remains open.
Classified-byte coverage remains the last generated inventory, not regenerated:
OS77680/1032192=7.53%, ROM26277/32768=80.19%, both+0.00pp. Overall decoding
completion not yet quantifiable.


2026-10-29 task25.3.5.6.3: NUM1 numeric campaign built and frozen at
compiler/dist/s760-mixer-numeric-20261029. Twenty-five cases batch matched-output
headroom pairs, bit15 coefficient pairs, authored shelf settings and reset
repeats. No unknown instruction bits are changed. Full native run:25 cases,
252 records, guards/restoration and independent transaction audit pass;117
focused checks and8 journal corruption/interruption checks pass. Cancel,
write-protection and deliberate restoration failure verified. Independent
extractor confirms only journal sectors2053..2304 changed. Native ADC is
synthetic; arithmetic claims await physical return. See
`docs/testing/s760-mixer-numeric-campaign-2026-10-29.md` and
`docs/condensed/validation/s760-mixer-numeric-preflight-2026-10-29.json`.
Next: analyze returned NUM1 pairs before authored-program/SDK promotion.
Task25 remains open. Classified coverage unchanged from last generated
inventory:OS77680/1032192=7.53%,ROM26277/32768=80.19%,both+0.00pp;
overall decoding completion not yet quantifiable.


2026-10-29 NUM1 physical return:25 cases/252 records; both decoders agree,
all preservation checks pass. Four authored shelves match eight fundamental
gains within0.002717dB. Bit15 pair differences <=0.001718dB are smaller than
baseline repeat variation. Matched-output headroom tests show nonlinear changes
at intermediate levels and nonmonotonic unity output: preserve raw PCM as an
arithmetic constraint, not a pass or proof of a particular overflow rule.
See docs/hardware/mixer-numeric-physical-2026-10-29.md. Next: sample-level
candidate comparison against this saved capture; no repeat disk needed for EQ.
Task25/step1 remain open; no SDK defaults promoted. Classified inventories not
regenerated:OS7.53%,ROM80.19%,both+0.00pp; overall completion unquantified.


2026-10-29 BUG-301 correction: NUM1 source_divisor returned unsigned, so C
converted negative sine words to unsigned before division. Actual native
wave-armed witnesses reproduce the corrupt stimuli; headroom/clean-sine
qualification from NUM1 is withdrawn. Signed divisor in NUM2 now passes all25
uploaded-wave comparisons and the same oracle rejects NUM1. Full native run252
records, guards/restoration, bus audit, cancel/write-protection pass. Frozen
compiler/dist/s760-mixer-numeric2-20261029; delivered K:/S760NUM2.IMG with hash
1cf7d7dbae5c320308459f739977131352845a1fe5a235e995e0ae580774f23d.
Next: corrected physical return. This is a diagnostic source defect, not a
compiler-codegen or established IC30 overflow defect. Task25 remains open.


2026-10-29 corrected NUM2 return, task25.3.5.6.3.4: all25 cases/252 records
verified by two decoders;690 frozen files match; only owned journal sectors
changed and all preservation checks pass. Four authored shelves/eight tone
gains differ from prediction by <=0.030523dB. Matched-output headroom pairs
agree within0.051653dB. Bit15 differences<=0.019011dB are below baseline repeat
variation0.021759dB.91 focused regression checks pass, including rejection of
NUM1 as invalid stimulus. Evidence:docs/hardware/mixer-numeric2-physical-2026-10-29.md.
Generated settings are bounded physically qualified in the private program;
no overflow boundary, exact rounding/width or universal bit15 meaning inferred.
NUM1 nonlinear interpretation withdrawn (BUG-301); no rerun needed. Next remains
supported authored instruction-program semantics/implementation, then ordinary
SDK defaults and combined acceptance. Parent25 remains open. Classified-byte
inventory unchanged:OS7.53%,ROM80.19%,both+0.00pp; overall completion unquantified.


2026-10-30 focused AUT1 follow-up: reusable os_amplitude_command_window.json
retains the original amplitude command bracket and correct instruction versus
post-store PC identities. Actual AUT1 omits that bracket; causal silicon
meaning remains open under BUG-305/compiler25.3.5.6. See
[physical failure investigation](../../hardware/authored-aut1-failure-2026-10-30.md).
Classified-byte coverage was not recomputed; no whole-OS understanding claim.


2026-10-30 focused mixer startup correction: pinned helper9CDF commits zero
to program selector0;9D78 is RET. Removed unsupported0600 halt/start prose.
Reusable os_mixer_upload_helpers.json and native cold554-commit inventory agree;
45 instructions/zero warnings, one unresolved edge retained. Evidence:
[helper correction](../../condensed/validation/s760-mixer-upload-helper-correction-2026-10-30.json).
ISO1 adds working-control/authored captures plus physical high-word readback;
results pending under compiler25.3.5.6/BUG-305. Classified-byte coverage was not
recomputed; no whole-OS semantic-completion claim.


2026-10-30 ISO1 physical return: working control passes, authored stage
near-silent; all800 settled program high words match. This rules out high-word
upload corruption for the failure, not low-word/coefficient delivery or
execution. Two parsers agree. [Physical evidence](../../hardware/mixer-isolation-physical-2026-10-30.md).
Compiler25.3.5.6/BUG-305 remain open; classified-byte inventory unchanged.


2026-10-30 wider audio interface research: logical/TVF channel, doubled word
offset and sparse IC20 slot identities now corroborated by unchanged-OS24-note
read-only trace. Conditional original input order exposes an authored synthetic
identity false pass; absolute IC29/mixer phase remains unqualified. BUG-306
fixed explicit audio/VDP context annotations. Six routines/182 instructions
regenerate with zero warnings, six unresolved edges retained; byte-exact OS
rebuild passes. [Research and next dependencies](audio-interface-contracts-2026-10-30.md).
Compiler25.3.5.6.3.5/BUG-305 remain active. Classified-byte coverage not recomputed;
no whole-OS semantic percentage or hardware fix claimed.

### 2026-10-31 input-phase correction / ISO2 candidate

The earlier comparison rotated phase labels without the corresponding input delay. Replay now normalizes both: the retained phases share consumer order 20,21,22,23,0..19. Forty-eight channel/phase probes verify conditional gain ownership. Original dated evidence is preserved; see docs/condensed/validation/s760-audio-interface-order-2026-10-31.json. This does not prove electrical input timing.

ISO2 changes four compiled live gain selectors only; the working control and 200 program words match ISO1. Twenty-six focused tests and seven native controls pass; two return parsers reject five corruption controls. Physical result pending. Procedure: docs/testing/s760-mixer-isolation2-2026-10-31.md. Task 25.3.5.6.3.5.2 stays open; low-word/coefficient execution and wider clock/output ownership remain open. No SDK default or coverage count promoted.

### 2026-10-31 ISO2 physical return

Both working-control and corrected authored stages pass physical stereo capture. Expected-tone fractions: control .996691/.987340, authored .996553/.987200; stable crossings16/32 both. All800 high words match, capture/guard errors0, restoration1. Two parsers validate28 records and only sectors2053–2080 changed;635 frozen hashes verify. Four gain-selector changes restore bounded authored output; this supports the input-binding correction without proving absolute phase or all channels/rates. Integrate into the shared profile before promoting defaults or closing task25. See docs/hardware/mixer-isolation2-physical-2026-10-31.md.

### 2026-10-31 AUT3 standalone physical pass

User-returned AUT3 passes from cold boot without the compatibility-control stage. Two decoders agree on10 records/256 frames; expected-tone fractions .996582/.987318, stable crossings16/32, capture/guard errors0, restoration1. Only2053–2062 change;329 package hashes verify and five corruption controls reject. Shared authored binding/lifecycle now has bounded standalone physical qualification for logical1/13 at44.1kHz. BUG-305 fixed for this case. Broader channel/phase, rate/EQ and parent task25 gates remain open; full regressions still running. Evidence: docs/hardware/authored-shared-physical-2026-10-31.md.
