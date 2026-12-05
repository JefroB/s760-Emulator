# Authored mixer input-binding physical result — 2026-10-31

S760ISO2 passes both the working control and corrected authored mixer on the user's S-760. The used image was copied unchanged from K: before analysis. Two parsers agree on 28 records, valid identity/CRC/sequence, and changes confined to sectors 2053–2080. All 635 frozen package files verify.

| Measurement | Working control | Authored mixer |
| --- | --- | --- |
| Left range | -1295..1303 | -1304..1295 |
| Right range | -1329..1382 | -1327..1337 |
| Left expected-tone fraction | 0.996691 | 0.996553 |
| Right expected-tone fraction | 0.987340 | 0.987200 |
| Stable crossings L/R | 16/32 | 16/32 |
| Capture / guard errors | 0/0 | 0/0 |
| Restored | yes | yes |

All 800 program high-word reads match expected values. Each capture contains 256 stereo frames. Expected tones are 1378.125 Hz left and 2756.25 Hz right at 44.1 kHz. No clipping occurs.

ISO1 previously passed its control but failed authored audio. The compiled ISO2 bus changes only four live gain-selector writes; its program words, initial coefficients and working-control transactions match ISO1. This supports incorrect logical-voice gain ownership as the cause of silence in this bounded authored case. It does not independently establish the absolute electrical input phase, every voice mapping, general DSP instruction semantics or other sample rates. The recorded waveform now qualifies the tested authored output/capture path; unlike native injected ADC, it is physical audio evidence.

Pristine SHA-256: `6982cfce80e5d57503a63a96da729b09f9e10bdff55cc28fbede9986bbc1f445`.
Returned SHA-256: `4cfaf4904f07723f973345d4db218a9b101d86801ee1853b6206ed57566e822f`.
Build ID: `d07f4273bf1aa7b35df4d9f2019fa6f8`.

[Machine evidence](../condensed/validation/s760-mixer-isolation2-return-2026-10-31.json). [Procedure](../testing/s760-mixer-isolation2-2026-10-31.md). Reproduce with both audit-mixer-isolation-return.py and audit-mixer-isolation-raw.py, passing the preserved image and --package compiler/dist/s760-mixer-isolation2-20261031.

Next: integrate the verified binding into the shared authored profile, retain independent mapping/omission controls, and qualify the resulting integrated package. Task 25 and BUG-305 remain open until that delivery is verified. No SDK default has been promoted by this observation alone.

Subsequent result: [standalone AUT3 also passes](authored-shared-physical-2026-10-31.md), qualifying the tested shared path without the compatibility stage. BUG-305 is fixed for this bounded case; broader task25 gates remain open.
