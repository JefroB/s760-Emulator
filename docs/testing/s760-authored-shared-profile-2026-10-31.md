# Shared authored audio profile integration — 2026-10-31

Current status: **standalone AUT3 physical PASS**; see ../hardware/authored-shared-physical-2026-10-31.md. Seven rebuilt native cases, original-OS runtime and core/plugin checks pass. Full regression result remains pending; earlier pending statements below record the investigation sequence.

The shared emitter now defaults to the S-760 consumer-window binding20..23,0..19 and scalar note lifecycle. Callers retain explicit bit7 and control-register policy; synthetic identity/minimal-note policies require explicit overrides. This is the opt-in authored profile, not a replacement of every public BSP default.

The shared S760AUT3 application uses ordinary media playback/capture calls without the isolation wrapper or copied private mixer resources. Its emitted map matches the physical ISO2 candidate. An actual compiled-bus audit confirms identical program words, initial/live coefficients and complete scalar lifecycle (40 writes per voice with settling). Twenty-seven focused tests pass with a private pytest basetemp; the first run's temporary-directory setup error is not a code failure.

Initial native run exposes BUG-308: experimental C++ input supply retained synthetic identity. The independent PCM assertion fails by0.005062491167336702. The corrected consumer mapping is being rebuilt; acceptance and broad regression results are pending. No physical rerun or task25 closure is claimed yet.

Build S760AUT3:81d007750609dafb389133042feee157.
Image SHA-256:199577c247a36614523cc87c554eb0f3934d7d13935be522333a285daea0698c.
Physical predecessor: ../hardware/mixer-isolation2-physical-2026-10-31.md.

## Rebuilt native result and hardware procedure

The corrected experimental native input supply passes the independent PCM check (maximum errors4.35e-10/2.10e-10), both stock and GB-6 boots, all three invalid-audio controls, cancellation and protection. CMake build, core/plugin tests and original-OS runtime with pull rendering/scheduled MIDI pass. Full pytest remains running. The final default-binding regression uses the four physical selector values directly and needs no private frozen fixture.

For the hardware integration check, keep the same output1/inputL and output2/inputR connections and levels as ISO2. Boot S760AUT3.IMG, press F1/GB-6 button1 when prompted, let the single three-second playback/capture run finish, and wait for saved results and stopped Gotek activity before powering off. Return the used image. This image has one authored stage and no private working-control stage. Do not rerun before returning the image.

Delivered as K:/S760AUT3.IMG and read-back hash verified; prior disk results preserved. Targeted acceptance passes; broad regression run is separate and still pending.

### 2026-10-31 AUT3 standalone physical pass

User-returned AUT3 passes from cold boot without the compatibility-control stage. Two decoders agree on10 records/256 frames; expected-tone fractions .996582/.987318, stable crossings16/32, capture/guard errors0, restoration1. Only2053–2062 change;329 package hashes verify and five corruption controls reject. Shared authored binding/lifecycle now has bounded standalone physical qualification for logical1/13 at44.1kHz. BUG-305 fixed for this case. Broader channel/phase, rate/EQ and parent task25 gates remain open; full regressions still running. Evidence: docs/hardware/authored-shared-physical-2026-10-31.md.

## Installed default promotion and finite closure boundary

Subsequent packaging audit found and fixed BUG-309: the installed BSP now selects the self-contained authored audio_default.inc unless an explicit board-profile header overrides it. No diagnostic generator invocation is required from ordinary applications. Four SDK package tests pass; clean isolated C/C++ clients compile; the installed default passes seven native scenarios and its actual program/live coefficients match physical AUT3. Generated source provenance is reproducible and the final SDK archive hashes its actual include bytes. See ../condensed/validation/s760-installed-audio-default-2026-10-31.json.

The15 required physical subsystem categories have now been reconciled to existing evidence. Full regression closure is the only current blocker; complete IC30 recovery/absolute phase/unused rates are research follow-ups, not newly added task25 gates. See task25-closure-ledger-2026-10-31.md. Historical opt-in/pending notes above describe earlier stages.

Final task25 closure: required regression is reconciled (5094 pass, one old-order test corrected/rerun pass, zero skips). Installed defaults and15-category physical matrix are complete for the declared profile; see docs/condensed/validation/s760-task25-final-2026-10-31.json.
