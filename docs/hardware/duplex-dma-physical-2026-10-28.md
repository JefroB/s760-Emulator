# Duplex and wave DMA: physical return2026-10-28

The user ran S760TWO1 twice: output1/2-to-inputL/R first, then output3/4.
Returned image SHA2565ab4c2b81f33600aae77a8eb3eacb2a75bcc62f61b21d8468078d1d71dde27a0.
Delivered image SHA256badb7dbe3da1f9b558e00d9315e0c1ec77195c7f9d40d65a28d7e6af48f2b744;
builda37f0fb8abf0ea3ed73034b59bb81a07. Both full attempts remain retained.

## Established physical behavior

Both DMA runs pass:128 bytes write to owned wave scratch and verify by PIO,
128bytes read by DMA match the independently reconstructed pattern, original
scratch compares restored, and every subsequent journal checkpoint/result saves.
No timeout or shared-floppy interruption occurs. This resolves the bounded
normal-transfer failures BUG-273/296. It does not establish arbitrary sizes,
addresses, concurrent DMA, or recovery after a real hardware timeout.

The output1/2 duplex run records256 stereo frames with capture error0 and
restoration1. Expected tone energy fractions are0.996645 left and0.987398
right; opposite-tone fractions0.000052 and0.000209, with no clipping. Both
expected signals are therefore physically present during simultaneous playback
and capture. Amplitudes are -1300..1299 and -1324..1364. Recording gain/output
level are not calibrated; these amplitudes are not required to equal native
model amplitudes. The3/4 run records low-level noise only (-18..1,-22..-1).
That is consistent with the diagnostic's declared output1/2 routing; it is not
a failure of generic output3/4 support, which this diagnostic does not exercise.

## False failure and the remaining acceptance limit

The guest's naive mid-level crossing counts are24/40, outside its12..20 and
28..36 bands. Small excursions near zero are counted as extra cycles; raw
examples and both spectra remain retained. A one-eighth-span hysteresis band
counts16/32 on exactly the same physical samples, and2/2 on the noise-only run.
This explains a definite false-negative criterion (BUG-298). Input level can
change amplitude, but no calibrated causal relationship to this ripple is
claimed. Three-second settling is the changed tested condition relative to
FIN1; the evidence does not isolate it as the sole cause of newly observed tones.

The legacy summary's audio_bad=1 combines the frequency test with the earlier
guard/ownership checks. Because it does not log those checks separately, the
known false crossing result cannot independently rule out another guard flag.
The revised diagnostic uses hysteresis while retaining the original raw counts,
adds separate pre-statistics guard/ownership status and exact accepted counts,
and verifies those fields in the host decoder. Existing hardware records are
not rewritten or relabeled as full passes. BUG-287/full25.4.3 acceptance stays
open for that distinct guard criterion; the signal itself is verified.

Task25 additionally retains25.3.5.6: the current private original-resource audio
profile must be replaced by a project-authored distributable profile and its
ordinary SDK callers qualified. Native or physical private-profile success
cannot close that requirement. Earlier physical MIDI qualification remains
valid; FIN1's unintended MIDI readiness result is a separate BUG-297.

## Independent evidence

The stdlib-only auditor independently checks all44 paired records, each CRC,
sequence/build/schema, raw samples/checksum/statistics/spectra, both DMA expected
patterns and all ten progress checkpoints. Only occupied journal sectors
2053..2096 differ from the exact baseline. All677 frozen package hashes verify.
Seven corruptions (including repaired-CRC altered payloads) are rejected.

Reproduce: `python docs/firmware/os/observers/audit-two-return.py` against the
preserved local return/package. Raw return and full reports are under
`temp/work/two-return-20261028/`. Compact durable record:
[physical validation](../condensed/validation/s760-two-physical-2026-10-28.json).
No new physical test is inferred from the corrected native-only candidate.
