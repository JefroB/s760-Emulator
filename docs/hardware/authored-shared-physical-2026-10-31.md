# Standalone shared authored audio: physical pass — 2026-10-31

S760AUT3 passes the physical playback/capture test from a cold boot, using the shared authored profile directly. It has no private compatibility-control stage or isolation wrapper. The user reports running the delivered image on the real S-760 and returning it on K:; it was preserved unchanged before analysis.

Both decoders agree:10 valid records,256 stereo frames, capture error0, guard error0, restoration1, stable crossings16/32, no clipping. Expected-tone fractions are0.996582 left and0.987318 right. Ranges are−1316..1308 and−1364..1406. Only journal sectors2053–2062 changed. All329 frozen package hashes verify; five independent corruption controls reject CRC, identity, guard, raw-data and outside-journal changes.

Pristine image SHA-256: `199577c247a36614523cc87c554eb0f3934d7d13935be522333a285daea0698c`.
Returned SHA-256: `9539024cd5d97b3d04764d60305f53dea66bd0217f8fb108d517532d2023d3ce`.
Build ID: `81d007750609dafb389133042feee157`.

This verifies the shared emitter's implicit consumer-window gain binding and scalar lifecycle for logical voices1/13 at44.1kHz, with supported capture/cleanup. Actual compiled program/coefficients match ISO2. It resolves the bounded authored silence defect BUG-305. It does not qualify every logical voice, absolute serial phase, other rates, dynamic EQ or complete chip parity. Broader task25 gates and the full regression run remain separate.

[Compact evidence](../condensed/validation/s760-authored-shared-return-2026-10-31.json). [Integration procedure](../testing/s760-authored-shared-profile-2026-10-31.md). Reproduce the independent audit with audit-authored-aut1-return.py --image <preserved S760AUT3.IMG> --package compiler/dist/s760-authored-shared-20261031; the generic parser is compiler.s760_audio_diagnostic.decode.

Final task25 closure: required regression is reconciled (5094 pass, one old-order test corrected/rerun pass, zero skips). Installed defaults and15-category physical matrix are complete for the declared profile; see docs/condensed/validation/s760-task25-final-2026-10-31.json.
