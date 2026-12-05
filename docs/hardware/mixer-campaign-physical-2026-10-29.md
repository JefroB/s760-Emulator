# IC30 batched mixer measurements on the physical S-760

The returned S760MIX1 image contains one complete25-case campaign. All252
records verify. Every case captured256 stereo frames and reports zero IO,
guard, unexpected program-field and restoration discrepancies. There are no
clipped samples. This closes characterization task25.3.5.6.3.3; it does not
close the authored mixer implementation or overall task25.

Returned SHA256:
`32e8fa8bc95a9dc913a16dcf5f87a50a8dc483e8ae7376418cdde1870ac8d1e7`.
Fresh SHA256:
`4747a9bea9b4926b6d01f32cc603431e8b13ee7104b0013d7f9aa1eb315df82c`.
Build identity: `2b4612a0ad2213f46c3a0b498ef6e17f`.
Only journal sectors2053..2304 changed. All714 frozen package hashes verify.
Two decoders agree on every summary; seven corrupted physical-return controls
are rejected by the independent reader. Raw images and PCM remain private.

The setup is the previously qualified output1/2-to-input1/2 loopback, with
Analog Input Monitor disabled. Levels below are ADC counts, not calibrated
voltages. Relative measurements use the same run's baseline; source tones are
approximately1378Hz and2756Hz, and each capture contains256 frames.

## Observations

| Cases | Physical observation |
|---|---|
|1 baseline|AC RMS228.48 left /230.81 right; expected-tone energy fractions0.995/0.986|
|2–6 pan|Both tones move from the left input to the right as pan advances. Center RMS224.20/230.84 versus endpoint active-channel RMS320.75/330.23, approximately0.699 amplitude ratio on each channel. Intermediate pan positions change monotonically.|
|7–8 source isolation|Left-only RMS227.92/1.76; right-only5.52/230.75. Muted channels contain low-level residual/noise, not mathematical zero.|
|9–12 booster|RMS approximately doubles for every6dB step: left228.08,456.27,912.44,1824.92; right230.93,461.48,923.01,1845.78. The inherited baseline matches the−6dB setting.|
|13–16 low EQ|At the lower frequency endpoint the two test tones barely change. At the upper endpoint, gain−12 changes left/right RMS by−3.19/−1.05dB; gain+12 changes them by+3.17/+1.07dB relative to baseline.|
|17–20 high EQ|At the lower frequency endpoint, gain−12 gives−10.15/−11.43dB and gain+12 gives+10.15/+11.46dB. At the upper frequency endpoint changes are much smaller at these test tones.|
|21 swapped destinations|The dominant frequencies swap inputs. All200 program high words match the expected modified/preserved fields; restoration succeeds. This adds changed-destination evidence beyond MEQ1's same-assignment reads.|
|22 outputs3/4 routing|Output1/2 loopback drops to RMS5.62/5.61, about32dB below baseline. Field readback/restoration match. This does not measure the physical signals on outputs3/4.|
|23 immediate capture|RMS2.61/2.81, approximately38–39dB below baseline, with negligible expected-tone energy. The immediate sequence does not yield a usable tone capture.|
|24–25 reset/restart repeats|Both settled captures regain the correct separate tones. RMS differs from initial baseline by at most0.303%.|

All settled cases use the existing three-second interval. Case23 deliberately
omits it. These results establish that the immediate path is not equivalent
to the settled path; they do not isolate playback onset, ADC readiness,
pipeline delay or the minimum necessary wait. Do not convert this observation
into a claim that three seconds is a hardware minimum or add arbitrary
multi-minute preparation delays.

The gain ratios corroborate the four observed booster settings and the tested
pan table entries. They do not establish a universal coefficient encoding,
rounding/saturation rules or a complete IC30 instruction set. The two tones
also cannot establish a full EQ transfer function, especially at low frequency.
Future implementation should use this evidence without demanding another
identical campaign or treating these characterization records as an authored
program qualification.

## Remaining implementation boundary

The private original-backed mixer and coefficient resources still underlie
these measurements. Task25 still requires an independently authored supported
audio profile, ordinary SDK integration and its final C/C++/physical acceptance.
The zero-delay observation must be considered when defining capture readiness;
no claim is made that every SDK call must impose the diagnostic's three-second
interval. BUG-299 remains an emulator readback discrepancy, independently of
the physical routing success here.

See the [case manifest and procedure](../testing/s760-mixer-campaign-2026-10-29.md)
and [compact evidence](../condensed/validation/s760-mixer-campaign-physical-2026-10-29.json).
