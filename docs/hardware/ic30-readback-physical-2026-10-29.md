# IC30 settled high-word readback on the physical S-760

The S760MEQ1 return physically validates the settled program-high-word read
contract used by this probe. All200 expected words match after known mixer
startup and after each channel1/channel13 setup. The final repeated snapshot
is identical. This does not recover the DSP instruction set, coefficient
arithmetic, low-word readback, exact read latency or a changed destination.

The user supplied the used image on K:. Its unchanged preserved copy has SHA256
`dc1418887e81a9c0e879d0e565ad2df67ae05b901c53101ab73fde5547c5fbc7`.
Build is `0604b6a1bb6c960fe35ebee7ad39e33c`. An independent stdlib audit verifies
all44 records, CRC/build/sequence/phase/group/count fields, and the1000 reads.
Only journal sectors2053..2096 changed. All577 frozen package files verify;
eight corrupted/unrun controls are rejected.
[Compact physical evidence](../condensed/validation/s760-mixer-readback-physical-2026-10-29.json).

| Snapshot | Observed result |
|---|---|
| Inherited IC15, after read-only wave initialization | All200 high words8080 |
| Known OS-compatible mixer startup |200/200 expected words;135 distinct values;166 words differ from the inherited snapshot|
| Channel1 setup |200/200 expected words; no change from the startup snapshot|
| Channel13 setup |200/200 expected words; no change from the preceding snapshot|
| Repeated read | No differences; mapping mismatch count0|

The channel setups write the same output assignments already present in the
baseline. Their identical results qualify preservation through those sequences,
not successful reassignment to another destination. No playback/capture was
started; no signal-quality or audio-arithmetic conclusion follows.

Reads select tags0..199 atDC04 and readDC02 with interrupt/mapping preservation.
The ABI call overhead exceeds the original three-NOP delay. This establishes a
settled, full high-word result for that tag range and sequence; it does not
establish zero-delay reads, every selector bank, coefficient readback or commit
atomicity during active audio.

The same compiled image on the current native binary returnsFFFF for all1000
reads, with0/200 expected matches. Hardware instead returns the expected stored
high words. BUG-299 tracks this concrete emulator gap. Native PCM acceptance
cannot compensate for missing program readback or prove DSP execution.

Compiler task25.3.5.6.3.2 closes for its bounded settled-read/preservation scope.
The authored mixer profile and task25 remain open. Next isolate changed routing,
coefficient representation/update flags and execution/state timing using this
validated readback path. The [mixer contract](../firmware/os/ic30-mixer-contract.md)
retains those gates and the distinction between input monitor and playback gain.

Reproduce with the preserved return and
`python docs/firmware/os/observers/audit-mixer-readback-return.py <image> --kind physical --output <private-report.json>`.
The auditor publishes counts and hashes, keeping raw program words private.
