# Shared SDK playback integration

Task25.3.5.6 / BUG-289: `S760SDK1.IMG` tests public `s760_audio_play`
with the complete locally provisioned compatibility profile. Applications do
not replay reference setup themselves in the first two listening cases.
The SDK initializes output/filter/mixer resources lazily, applies full note
setup for channels0/12, then applies stereo pan and activity controls. Duplex
uses the same initialization and channel setup path for1/13; its physical
capture and simultaneous operation are not yet qualified.

The generator pins the original OS hash. Data page02BE:B45C provides24
four-byte routing groups; B4BC/B4D4 independently match the first/third byte
of every group. These resources are generated locally into private source,
never installed as distributable SDK tables. The authored mixer replacement
required by the plan remains open. A build without the provisioned header
retains the previous implementation and is not physically qualified.

The optional `audio_board_profile.h` build input supplies the board provider;
the copied shared `media.c` discovers it automatically. This is build-time
provisioning, not a resident-original-OS dependency. Complete setup is owned
by the public lifecycle rather than diagnostic application code.

Native checks verify all downstream transactions in four public calls, exact
speaker PCM, stop silence, journal and wave restoration. Three omission
controls reject missing global filter/output/mixer setup. Nine generator
tests pass, including pinned-input rejection and live routing-byte preservation.
Normal, GB-6, protected, cancel and unattended-timeout runs complete as expected.
No emulator change was made. Physical status: pending.

Image SHA-256:
`3ee55ae6a875e3d1bc102bbbad5b740f6cd10f53906b26dbd71cd83827537b2b`.
Private producer/native evidence: `temp/work/profile-integration-20261028/`.
Frozen package: `compiler/dist/s760-sdk-playback1-20261028/`.

## Hardware procedure

Select S760SDK1.IMG and cold boot with the existing GB-6/CRT setup. No sampling
input loopback is needed for listening. Press F1 to start. Answer the left and
right SDK prompts, then the reference left/right prompts; select HEARD only
for a steady tone on the requested side. Confirm each answer. Wait for
PLAYBACK ANSWERS SAVED and Gotek activity to stop before removing the drive.
Return the same image for extraction. If SAVE UNCONFIRMED appears, photograph
ERROR BLOCK, EVENT FDC and ST DMA before switching off.

Task25 remains open until ordinary shared playback, recording boundary/progress,
valid physical raw capture and final required matrix/combined gates pass.

## Physical return

The user reports a listening pass. The preserved K: return independently confirms
all four HEARD answers190–193 and automatic restoration/self-test Pass194.
All ten records match the build and pair correctly; only2053–2062 changed.
All287 frozen hashes verify and seven corrupt variants are rejected. Returned
SHA-256: `2f910fac849bf80669fced329ea792abd16a6a75c557a82587ef44a43c856da9`.
Evidence: `docs/condensed/validation/s760-sdk-playback-return-2026-10-28.json`.
This qualifies bounded public playback with the locally provisioned profile;
it does not close authored-profile, capture or simultaneous-duplex acceptance.
