# Roland operating system

Start with the [consolidated toolchain baseline](../../project/toolchain-authoring-baseline.md) for SDK authoring. Firmware observations and candidate models below are not automatically public SDK guarantees. Dated pending statements describe historical revisions.

- [Authored audio profile: resource boundaries](authored-audio-profile-boundaries.md): identified opaque uploads and the remaining implementation scope.

[Documentation home](../../README.md)

OS 2.24 subsystem decoding, disk structures, UI descriptors, MIDI and SCSI behavior, plus proposed OS changes. Firmware behavior and emulator support have separate evidence requirements.

## References

- [Filter modulation dataflow recovered from bounded OS analysis](filter-modulation-dataflow.md)
- [Sony GB-6 experimental OS patch](gb6-os-patch.md)
- [GB-6 and GB-6 + SCSI patch bundles](../../../patches/README.md)
- [Firmware modulation path audit — 2026-10-15](modulation-firmware-path.md)
- [Roland S-760 Next-Gen OS — Feature Roadmap, Modern Sampler Inspiration & Hardware Feasibility Analysis](nextgen-os-features-and-feasibility.md)
- [Controller assignment, registered parameters and routing refresh](os-controller-and-routing-decoding.md)
- [OS decoding: scope and current evidence](os-decoding-progress.md)
- [OS decoding work queue](os-decoding-queue.md)
- [Device probing, startup templates and concrete numeric fields](os-device-probe-and-numeric-fields.md)
- [EEPROM configuration services](os-eeprom-services.md)
- [OS code research inventory](os-exhaustive-code-matrix.md)
- [Floppy-controller startup closure](os-fdc-startup.md)
- [Roland S-760 OS v2.24 — Architecture & Forensics Deep Dive](os-forensics-deep-dive.md)
- [Independent review of Gemini cumulative batch L](os-gemini-batch-l-review.md)
- [Resident MIDI parsing and controller dispatch](os-midi-decoding.md)
- [Numeric propagation and the complete initial screen 012F field list](os-postprocess-and-full-fields.md)
- [Screen descriptor loading and control flags](os-screen-descriptor-loading.md)
- [SCSI session and object notifications](os-scsi-session-decoding.md)
- [SCSI sample transfer and deletion](os-scsi-transfer-and-delete.md)
- [Sample selection, stereo pairing and preview state](os-selection-refresh.md)
- [Independent OS source-project/toolchain review](os-source-toolchain-review.md)
- [Startup audio control and command tables](os-startup-audio-control.md)
- [Original OS recording setup, buffer parameters and position reads](original-recording-contract.md)
- [Original OS playback, amplitude, filter and mixer context](original-playback-contract.md)
- [Original OS waveform display: native captures and peak test](../../investigations/waveform-442/original-os.md)
- [Roland S-760 OS v2.24 — Ground-Truth String & Screen Catalog](os-string-catalog.md)
- [System-message parsing and transfer dispatch](os-system-message-decoding.md)
- [OS subsystem research inventory](os-test-coverage-matrix.md)
- [Transfer address mapping, slot search and responses](os-transfer-addressing.md)
- [Transfer field packing and length checks](os-transfer-fields.md)
- [Transfer allocation and packet lifecycle](os-transfer-lifecycle.md)
- [Resident UI event queue and descriptor dispatch](os-ui-event-dispatch.md)
- [Fixed screen callbacks and temporary status rows](os-ui-selection-callbacks.md)

- [Wave-host memory initialization, PIO and caller control contract](wave-host-memory-contract.md)

- [IC30 mixer contract and remaining proof](ic30-mixer-contract.md): CPU field writers, pan/EQ paths, silicon unknowns and authored-profile gates.
