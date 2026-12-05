# Physical duplex guard qualification: Pass

S760DUP1 completes the remaining bounded physical audio check on the declared
32MB S-760/GB-6/Gotek setup, output1/2-to-inputL/R.
Return SHA256:4e59e0d65d19f94d7743cacf224552ac3069d0536f674ba7aa139ea544211820.
Delivered SHA256:d3f64dcb748a2b7bf900e7673b896aca1cedbaf1f286813d338488e68b590885.
Build:3fc6e3e47d90e415bd13cddf5f4054ad. Original return is retained unchanged.

Ten valid records contain256 stereo frames. Capture error0, separate guard/
ownership flag0, all markers replaced, busy-operation codes3/3/3, stop/restore
codes0/0/0/0, scratch restoration1 and stable crossings16/32 pass. Raw crossing
counts remain24/40, confirming the old false-negative criterion without rewriting
any historical verdict. Expected spectral fractions are0.996589 left and0.986989
right, with negligible opposite-tone energy and no clipping. Amplitudes
-1304..1291 and-1327..1326 are uncalibrated analog levels.

Owned board bits restore: PORT1 maskF0 (mute/clock selection), PORT2 mask41
(calibration/clock latch), IC20 PA mask0C (RAS/audio control). PORT2 changes
C1 to E1 only in unowned bit5. The SDK preserves that live bit rather than
forcing the whole old byte back; no electrical cause is assigned. Guard/state
acceptance checks actual ownership rather than unrelated input snapshots.

An independent stdlib parser verifies every CRC/build/sequence/schema,
reconstructs512 sample words, recomputes checksum/statistics/raw and stable
crossings/spectra, and requires the separate guard and restoration fields.
Only occupied journal sectors2053..2062 change. All668 frozen hashes verify.
Eight controls reject CRC/build/sequence/guard/stable-count/raw-sample/program/
outside-scratch damage, including repaired-CRC payload corruption.
Reproduce: `python docs/firmware/os/observers/audit-duplex-guard-return.py`.
[Compact evidence](../condensed/validation/s760-duplex-guard-physical-2026-10-29.json).
Raw preservation/report: `temp/work/duplex-guard-return-20261029/`.

Task25.4.3 and final bounded duplex subcheck25.4.3.9 complete; BUG-287 is fixed
for this configuration. This does not establish output3/4 routing, other rates/
lengths, calibrated analog gain, effects or arbitrary concurrency. The candidate
uses the identified private compatibility profile. The authored distributable
profile25.3.5.6 and final integration remain open; parent25 is not complete.
