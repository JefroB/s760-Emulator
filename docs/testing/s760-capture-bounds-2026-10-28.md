# S760BND1: exact capture memory-boundary witness

This focused test identifies the guard changes inferred from the first quiet
S760IN1 round. It needs no synth, tone or input-level adjustment and does not
change driver endpoint programming. Task25.3.5.5 / BUG-287 remain open.

Disconnect both sampling inputs, cold boot **S760BND1.IMG**, and press F1 once.
F2 cancels before writes. One capture runs automatically. Wait for
**CAPTURE BOUNDS LOG SAVED** and Gotek activity to stop, then return the same
image. Guard changes may still produce BAD=1; that is evidence to inspect, not
a reason to discard or rerun the image. Photograph any SAVE UNCONFIRMED error.

The disk writes indexed canaries around two256-word capture buffers within a
704-word owned wave region. It checks the prepared region, captures via public
SDK calls on4/20 without output voices, reads the full region, and restores the
original contents. It saves the usual summary/raw256 stereo pairs plus seven
chunks containing expected and actual values for every one of the704 words.
Each memory pair is recorded before restoration discards the measurement.
The journal contains24 paired begin/completion records for tests160–164 and
170–176. Each chunk is at most456 bytes, within its232-word payload buffer and
the journal's466-byte maximum. Repeated runs are retained separately.

The decoder cross-checks raw PCM against the complete memory witness, canaries,
payload sizes/chunk positions, checksum, verdict and guard flag. It reports
every changed guard's index, physical word address, expected and actual value,
remaining capture markers and restoration/error state. It observes only the
bounded owned region; it does not claim that all other sample RAM was checked.

Validation:20 focused tests pass. Native normal and GB-6 runs have no guard
changes; protected/cancel leave the disk unchanged. A separate deliberately
corrupted software variant writes0x1234 to guard index418 after capture; its
saved data identifies exactly that index and matches the independently captured
wave-memory snapshot, while restoration passes. That variant is not delivered.
The normal image's recording/board protocol, quiet speaker output, full memory
snapshots and helper instructions verify independently. Full decode covers216
sections/42,242 instructions. Native ADC behavior does not qualify physical
endpoint semantics; the physical return is the missing evidence.

The faster journal startup is retained:2 startup reads and62 total journal
reads for this expanded one-shot witness. No repeated full-tail scans or
multi-minute prompts. No elapsed hardware duration has been measured.

Image SHA-256:
`9a97acc67b517affe827735705f58bce25dcc68599387ddb7a4c49ad1cea22e9`.
Frozen package: `compiler/dist/s760-capture-bounds1-20261028/`.
Private runs: `temp/work/capture-bounds1-20261028/`.
Physical status: pending. The locally provisioned board profile remains private.
