# Recording endpoint integration

The shared BSP now supplies the recording endpoint shape qualified by the
original OS descriptors and the physical BND2 return: lower `(S-1)<<8`, upper
`(S+N-1)<<8`, and compare `S+N-2`. Playback endpoints are unchanged. This is
implicit in ordinary capture and duplex setup; callers do not need a special
endpoint option. The SDK header identity is refreshed in the sysroot manifest.

The experimental native ADC now writes through the inclusive upper bound and
wraps to the word following the lower bound. It accepts this bounded integral
descriptor profile only when the compare is one word before the upper bound.
Fractional and inconsistent descriptors are not assigned invented semantics.
The rest of BUG-288's control/selector/analog fidelity gaps remain open.

Two unchanged hardware-tested programs provide independent regression anchors:

| Image | SHA-256 | Required native result |
| --- | --- | --- |
| BND1 | `9a97acc67b517affe827735705f58bce25dcc68599387ddb7a4c49ad1cea22e9` | 256 frames; changed guard indices 418 and 690; boundary Fail |
| BND2 | `05a04e9b014800dfbe207fd297079fbb82589e012bfc286f487220a27450cc90` | 256 frames; no changed guards; boundary Pass |

Both replays pass with zero retained capture markers and exact scratch
restoration. The native executable was rebuilt through the driver and main
Release/x64 projects; SHA-256
`47d5bea8afe73772d827bc6e5b172d529163af892bc83c19df00dd2c3f0abc77`.
The physical evidence remains unchanged in the
[BND1 report](../hardware/capture-bounds1-return-2026-10-28.md) and
[BND2 report](../hardware/capture-bounds2-pass-2026-10-28.md).

`tests/toolchain/test_recording_endpoint_replay.py` also builds the current
shared BSP without the isolated candidate transform and checks every word of
the 704-word witness. Frozen packages retain their original sources and
identities. The historical endpoint transform recognizes the already corrected
shared source and cannot decrement it twice.

The wrong-boundary negative test still requires the separate original-OS bus
oracle to reject the descriptor. The bounded native model additionally refuses
to write samples for that inconsistent profile. Other omitted prerequisites
remain covered by independent protocol checks despite the permissive model.

Release CMake/core/plugin checks and the live native runtime firmware/MIDI
check pass. Focused SDK checks record71 passes plus one superseded boundary
expectation; its corrected replacement, all eight negative controls and the
three final boundary regressions pass (11 checks). The full backend run
completed4650 passes/nine failures. All nine affected cases now pass targeted
reruns; see the [regression reconciliation](toolchain-regression-reconciliation-2026-10-28.md).
Current14 recording/journal,29 retained,20 final-package and21 capture/media
checks pass. Implementation25.3.5.5 is requalified; broader task25 stays open.

Compact evidence: `docs/condensed/validation/s760-recording-integration-2026-10-28.json`.
The [S760IN4 physical return](../hardware/external-input4-pass-2026-10-28.md)
qualifies bounded repeated analog capture. The [S760FIN1 procedure](s760-final-diagnostic-2026-10-28.md)
is the delivered combined hardware gate.

This integration does not qualify every capture extent, exact known-waveform
analog acceptance, simultaneous playback/recording, or the authored replacement for
the private compatibility mixer profile. Task 25 remains open for those gates.
Raw build/test artifacts are retained under
`temp/work/recording-integration-20261028/`.
