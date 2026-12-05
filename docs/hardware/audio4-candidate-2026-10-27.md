# AUD4 bounded downstream-control candidate

AUD3 recorded constant -16 samples and timed out. Its physical return remains
preserved; no cable change or faulty output pair has been established.

AUD4 adds the original-OS-observed filter-Off channel initialization, amplitude
start/companion/update and active-channel bitmap to the shared play/duplex driver.
The gain is7C7A, with bit15 set on the initial amplitude write. Duplex selects
TVF channels1/13 and mask2002; standalone playback selects0/12 and mask1001.
Stop clears the mask. Recording calibration, clock, board ownership and journal
layout remain as in AUD3. No Roland mixer program table is included.

This is a diagnostic candidate, not completion of task25.3.5.6: the IC30 mixer
program and per-note routing remain unresolved. A silent return cannot by itself
identify a cable problem, and native PCM success cannot establish analog output.
BUG-287/288/289 and physical audio acceptance remain open.

The user currently cannot identify which output pair the patchbay connects.
For a controlled test, identify the rear-panel jacks and connect output1 to
input1/L and output2 to input2/R, preferably bypassing the patchbay. Output3/4
routing is not qualified. No MIDI or BlueSCSI connection is needed.

Boot a writable copy of S760AUD4.IMG. Confirm the AUD4 title, set recording level
around midpoint and monitoring volume low, then press and release F1/GB-6 button1.
F2/button2 cancels. Wait for the final screen and stopped Gotek activity, power
off, and return the used image for raw-PCM and journal verification. Do not
overwrite the previously returned AUD3 image.

The release directory contains the exact image, source, generated disassembly,
qualification evidence and hashes. Validation results are recorded there after
qualification; this document alone is not evidence that tests passed.

## Qualification and delivery

All59 checks passed:24 audio cases (including four new real-driver omission
controls) and35 media/integrated/SDK regressions. Independent disassembly covers
184 sections and23,309 instructions. Stock and GB-6 native runs use the same
delivered image. Both native result screens were inspected. The package's1,542
file hashes verify. This is native qualification only.

- Image: `compiler/dist/s760-audio4-20261027/S760AUD4.IMG` (1,474,560 bytes).
- Build ID: `b18c3f93bcaf38c436a3331207bd85b2`.
- SHA256: `c6beee744168b93260468d3e14d8f908840f8d38bbb4ca2b6a176e074070b4f9`.
- Evidence: [native qualification](../condensed/validation/s760-audio4-native-2026-10-27.json).
- A new `K:/S760AUD4.IMG` was created without overwriting earlier images and
  its hash verified against this build.

## Physical return: failed

The returned image was preserved unchanged from K: and its source hash checked
before and after copying. SHA256:
`b7a335dfdd36958c1ccdad2a446554e055f63eff2113d4c0e0533eb2998d5c6b`.
It contains one complete run with ten valid records. Error7, reported position86,
and all256 saved stereo pairs equal(-16,-16) match AUD3's measurement. Neither
test tone is present. The guest reports scratch restoration; before/after board
snapshots both equal[8,193,217]. This is not proof of valid analog capture.

Only journal sectors2053..2062 changed (1,407 bytes); the program and remaining
media are unchanged. All1,542 frozen package hashes verify. The independent
auditor rejects seven corruption controls. See the
[physical audit](../condensed/validation/s760-audio4-physical-return-2026-10-27.json)
and [replay script](../firmware/os/observers/audit-audio4-return.py).

The added TVF/amplitude/activity controls are insufficient to resolve the
observed failure. This does not establish that they are unnecessary or that
patchbay routing is wrong. IC30 setup/routing and the capture completion problem
remain unresolved; do not request an identical repeat or close task25.
