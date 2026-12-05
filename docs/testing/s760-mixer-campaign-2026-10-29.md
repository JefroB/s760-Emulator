# Batched mixer characterization — S760MIX1

Task25.3.5.6.3.3 characterization completed on physical hardware. All25 cases
returned valid evidence with no preservation/transport errors. See the
[physical results](../hardware/mixer-campaign-physical-2026-10-29.md), including
the near-silent immediate-capture observation. Overall task25 remains open.

## Run

Use `S760MIX1.IMG`, with output1 connected to input1 and output2 to input2.
Keep the input level fixed throughout the run. No MIDI cable or SCSI setup is
needed. Analog Input Monitor stays zero. The source amplitude is one quarter
of the previous duplex probe, leaving headroom for the booster cases.

After boot, release the controls and press F1 or GB-6 button1 once. All25 cases
run automatically. Each screen shows its case number and name. `M` and `P` in
labels mean minus and plus. Each normal case has a three-second tone interval
followed by measurement/restoration/logging; there is no multi-minute startup
delay. The complete native run takes approximately158seconds after the first
case starts; physical disk timing may differ. One immediate-capture case
deliberately omits the three-second interval.

Wait for **CAMPAIGN LOG SAVED**, then wait for Gotek activity to stop and power
off. Return the used image. `DONE0019` means25decimal. `FLAGS` counts cases
with transport, guard, routing-preservation or restoration discrepancies; it
is not an analog EQ verdict. Keep the image even if flags are nonzero.

For a targeted retry, F2/button2 cycles the selection before starting:
0=all,1..25=one case,26=cancel. F1 confirms. Release between presses. Results
append on reboot; earlier runs are not overwritten. A fresh image has room
for three complete campaigns plus a small number of targeted retries.

Failed logging or failed restoration stops the campaign. Photograph both
screens and retain the used image in that event. A recoverable routing or
capture discrepancy is saved and later cases continue.

## Case-to-gate manifest

| Cases (decimal) | Measurement | Gate/evidence |
|---|---|---|
|1|Conservative-amplitude baseline|Reference PCM for relative comparisons, not another duplex acceptance gate|
|2–6|Pan−32,−16,0,+16,+32|Per-source left/right coefficient response and isolation|
|7–8|Left source only, right source only|Channel leakage and source identity|
|9–12|Digital Booster−6,0,+6,+12dB|Actual relative gain/clipping; no assumed numeric encoding|
|13–16|Low EQ frequency/gain endpoint combinations|Measured response of the known coefficient triples|
|17–20|High EQ frequency/gain endpoint combinations|Measured response of the known coefficient triples|
|21|Swap the two destination fields|Changed high-word fields, preserved unrelated words, actual output mapping|
|22|Route to outputs3/4|Changed destination fields; output1/2 loopback should capture suppression|
|23|Immediate capture|Compare startup response with settled captures; not a complete impulse-response measurement|
|24–25|Reset/restart baseline repeats|Repeatability after intervening parameter/routing changes|

Every case records its start, transport/restoration summary, and256 stereo
frames in four independently journaled chunks. All200 mixer program high words
are compared against the baseline with only the intended routing fields
changed. Sample-memory guards and restoration are checked. The known private
profile is restored between cases. Completion is a measurement, not an
automatic claim that mixer arithmetic is understood. The fixed test tones are
approximately1378Hz and2756Hz; these cases do not recover a full EQ frequency
response or all low-frequency dynamics.

This campaign can close its characterization child after the returned data
is audited. Task25 still needs the authored supported mixer profile, ordinary
SDK integration and final C/C++/physical acceptance. It does not need recovery
of every unused IC30 mode or unrelated emulator fixes. The private baseline
and original coefficient resources in this local package are not distributable
authored SDK resources.

## Local verification

All25 compiled cases complete in the unchanged native executable with252
journal records. Captured words match read-only native wave snapshots, sample
RAM is restored case by case, and only journal sectors2053..2304 change.
Independent bus expectations check the pan/mute/booster/EQ commits. The model
cannot execute the uploaded IC30 EQ program and returnsFFFF for its program
readback (BUG-299); native PCM is injected input, not physical loopback proof.
The two routing cases therefore flag eight mismatches each and continue.

Twelve focused tests pass: actual single-case retry, write protection,
cancellation, full-run/bus/immutable-media checks, seven corruption controls
and incomplete-run classification. A separately compiled missing-restoration
negative control stops at phase97 after the first case and12 records, preserving
its failed result. No negative-control image is delivered.

Preserve the returned disk locally, then audit it using the independent
standard-library reader:

```powershell
python docs/firmware/os/observers/audit-mixer-campaign-return.py <preserved-image> --output <new-private-report.json>
```

The frozen local package is `compiler/dist/s760-mixer-campaign-20261029/`.
Its manifest records the exact fresh image, sources, runtime, native evidence,
case list and file hashes. The auditor verifies that package, unchanged
nonjournal sectors, record order/build/CRC, raw PCM checksum and partial-run
status. Raw PCM and original resources remain private.
