# S760IN3 rerun: later captures remain flat

The updated image preserves the first30 records byte-for-byte and appends30
new records. In the second attempt, quiet capture passes (L22..41, R-1..6).
The left round contains constant -6 on both channels. The right round contains
constant -6 on L and1 on R. Both signal tests fail. All rounds report256 frames,
error0, scratch restoration and zero markers/clipping. The guest bad flag is
set for the flat signal rounds; this does not isolate a guard failure.

The user reran after receiving the disconnected-baseline/single-input procedure.
The exact second wiring/source setup was not separately confirmed. The first
attempt's stereo cable report cannot establish the cause of this second result.
Repeated-capture initialization is a hypothesis to investigate, because both
attempts have varying first-round noise followed by flat later data. No driver
or cable cause is confirmed and analog acceptance remains open.

Only journal sectors2053–2112 differ from the delivered disk. Independent
stdlib audit verifies60 records, all306 frozen hashes, preservation of the
first attempt, raw summaries/checksums and eight rejected corruptions.
Returned SHA-256:
`f143bc5d029db5415f3b08c060405984704ad4852581ea9576018814205e5ef7`.

Reproduce: `python docs/firmware/os/observers/audit-input3-return2.py`.
Compact evidence: `docs/condensed/validation/s760-external-input3-return2-2026-10-28.json`.
Raw preservation: `temp/work/input3-return2-20261028/S760IN3-returned.IMG`.
