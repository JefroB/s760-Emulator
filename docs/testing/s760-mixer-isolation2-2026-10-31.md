# S760ISO2 hardware comparison — 2026-10-31

Keep the ISO1 connections and levels: output 1 to input L, output 2 to input R.

1. Boot S760ISO2.IMG. At **1 OF 2 WORKING CONTROL**, press F1 (GB-6 button 1) and listen during the three-second interval.
2. After logging, at **2 OF 2 AUTHORED MIXER**, press F1 again and listen during that interval.
3. Wait for **BOTH MIXER TESTS SAVED** and Gotek activity to stop. Power off and return the used image before rerunning. Report which stage produced tones.

Only four compiled live gain-selector writes differ from ISO1: 530 to 558, 531 to 559, 621 to 656, 622 to 657. The working control, all 200 program words and initial coefficients match. Applying input delay consistently makes both candidate phases normalize to consumer order 20,21,22,23,0..19. This remains conditional model evidence pending hardware.

Build: d07f4273bf1aa7b35df4d9f2019fa6f8.
SHA-256: 6982cfce80e5d57503a63a96da729b09f9e10bdff55cc28fbede9986bbc1f445.
Private frozen package: compiler/dist/s760-mixer-isolation2-20261031 (635 verified files). Private compatibility resources are not a distributable SDK default.

Validation: 26 focused tests; seven native cases (both ROM/controller boots, silence, swap, wrong frequency, cancel, protection); independent disassembly of 245 sections / 43,334 instructions. Two return parsers agree, reject five corruption controls and retain readback mismatch evidence. Native ADC is injected: these runs prove protocol, guards and restoration, not physical audio. See docs/condensed/validation/s760-mixer-isolation2-2026-10-31.json and s760-mixer-input-binding-2026-10-31.json. Task 25 and BUG-305 remain open.
