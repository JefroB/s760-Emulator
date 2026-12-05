# Regression reconciliation before the combined hardware disk

The full backend run completed with4650 passes and nine failures in5638.96s.
All nine failures were reviewed and their affected tests now pass targeted
reruns. This is not a claim that a second complete suite invocation was green.

| Failure group | Cause and resolution | Verification |
| --- | --- | --- |
| Wrong recording boundary (one) | The bounded native model now rejects the bad descriptor before PCM writes. Retain independent original-OS bus rejection and require zero progress | Eight protocol controls pass in the current14-test recording/journal run |
| CRT benchmark (four variants) | Shared BSP data outgrew the old near-data region. Add checked CPU data regions, retaining linker overlap/reservation checks | Four variants pass in the29-test retained run |
| Integrated normal boots (two), integrated protection and systems protection | Assertions retained obsolete full-tail scan counts. Reconcile57 normal and4 protected reads, preserving exact writes and per-transfer/error/immutability checks | All affected cases pass in the29-test retained run |

Current checks additionally include20 final-disk tests,14 recording/journal
tests and21 repeated-capture/media/boundary tests. Final exact-image native
runs retain independent state, bus, PCM, pixel, execution, media and corruption
oracles. Release CMake/core/plugin and live native firmware/MIDI checks passed
after the native ADC rebuild. No source MAME change followed that build.

Compact evidence: `docs/condensed/validation/s760-final-native-2026-10-28.json`
and `docs/condensed/validation/s760-recording-integration-2026-10-28.json`.
The full report and targeted logs remain under
`temp/work/recording-integration-20261028/` and
`temp/work/final-hardware-20261028/`. Final targeted logs are frozen in
`compiler/dist/s760-final-20261028/`. BUG-294/295 track the harness/layout fixes;
BUG-293 separately records the physically qualified capture lifecycle fix.

Final hardware acceptance and authored replacement of the compatibility audio
profile remain separate. These regression repairs do not close task25 alone.
