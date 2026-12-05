# Capture boundary result: one word beyond each buffer

S760BND1 returns24 valid paired records. Error0/256 frames and restoration pass,
but two guard words change. The full704-word before/after witness locates them:

| Capture | Requested word range | Changed guard | Expected | Actual |
| --- | --- | --- | --- | --- |
| Left | 0x100A2..0x101A1 | 0x101A2, index418 | 0x3A32 | 0x0014 |
| Right | 0x101B2..0x102B1 | 0x102B2, index690 | 0x89C2 | 0xFFFA |

Both are immediately after their256-word buffers. No other guard within the
owned704-word region changes, no capture markers remain, and the full original
region is restored. This is direct evidence of a one-word overrun per channel;
it does not identify which of the two related endpoint registers is the sole
cause or qualify memory outside this region.

The SDK programs parameter5/6 as `(start+N)<<8`, parameter0/1 as `start+N-1`.
The unchanged original OS uses `(start+N-1)<<8` and `start+N-2`; the independent
descriptor audit and pinned0074:667B/6790/6797 instructions establish that shape.
The driver values are one word higher at both endpoints.

The native ADC currently writes through parameter0/1 inclusively and then stops.
It does not reproduce the physical overrun or wrapped progress. Therefore it
accepted the incorrect bounds and will report255 words after an OS-matching
correction, leaving one marker per channel. This is an existing model gap,
not evidence to retain the unsafe driver values or fabricate a native pass.

Only journal2053–2076 changes. All366 frozen hashes and eight corrupted variants
verify. Returned SHA-256:
`793456a88827e11538010070b1a21abc0e8b2d1daffb2d482451bb118c67296c`.
Reproduce with `python docs/firmware/os/observers/audit-capture-bounds1-return.py`.
Evidence: `docs/condensed/validation/s760-capture-bounds1-return-2026-10-28.json`.
Raw preservation: `temp/work/capture-bounds1-return-20261028/`.

Next candidate S760BND2 applies the original endpoint shape in an isolated copy
of the BSP, keeping default SDK code unchanged until physical validation and
native reconciliation. Task25.3.5.5 / BUG-287/288 remain open. The acceptance is
256 actually written words per channel, zero changed guards and restoration;
reported progress alone cannot close it.
