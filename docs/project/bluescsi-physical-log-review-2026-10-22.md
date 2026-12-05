# Physical BlueSCSI Image Library log review

The user's physical sampler test remains blocked on ISO A enumeration (BUG-213)
and repeated D8 switch watchdog failures (BUG-214). This is hardware evidence,
not emulator qualification or proof of an OS-only/board-only root cause.

## Capture identity

Read `K:/log.txt` and `K:/lastlog.txt` without modifying the SD card. Preserve
unchanged copies in the task's temporary workspace.

| Capture | SHA256 |
| --- | --- |
| log.txt, 17061 bytes | b6381e52f65aa4919c3decb73f53eea0cf084d64213ca913e5828651b5bf3948 |
| lastlog.txt, 1599 bytes | 4a9de66d0e1005f6a62f515a4da7c29e2f999e65910c035c8e42df2c40aec2b3 |

Board identity: BlueSCSI Pico2/W, 2026.08.17-rel, build Aug17 2026 16:08:16,
4MiB flash. Card FAT32,29838MiB reported volume. No bluescsi.ini exists.

## Observed configuration and failures

The older pasted log corresponds to the root-image setup: IDs0/1/2 are fixed
disks and ID3 is optical. The newer file auto-discovers CD1/2/6 directories before
scanning root files:

| Target | New log | Backing file |
| --- | --- | --- |
| 0 | Fixed,512 | /HD00_512 580MB.hda |
| 1 | Optical,2048 | CD1/Best Service XX-Large.iso |
| 2 | Optical,2048 (wrong for HDD use) | CD2/HDD001 600MB.hda |
| 3 | Optical,2048 initially | /CD30_Ueberschall - Drum'N'Bass Resonance.iso |
| 6 | Optical,2048 | CD6/Zero-G Datafile.iso |

The root HD1/HD2 images are ignored because IDs1/2 were already assigned by the
directory scan. No files were moved or deleted by this investigation. Current
ID1 is already optical; remapping ISO A to a new ID is not supported by this evidence.

ID3's CD3 directory is empty. Its startup reset/cycling attempts log an invalid
image name containing control bytes and a backing-open failure. This is another
observed failure path, not proof that the valid root CD remained available.

The log contains repeated `scsi_accel_rp2040_stopWrite() timeout` dumps with
WRITE_DONE. Switch attempts on IDs2 and6 repeatedly precede watchdog bus resets
with CDB D8/index0, phase6 and DMA IDLE. The exact user click sequence, ID1 failing
command, statuses and sense are not recorded with Debug disabled. An OS timeout,
handshake problem or board implementation problem cannot yet be distinguished.

The restored client source has a nominal5000-tick idle budget. Directory SD work
or image-open latency exceeding it is a concrete hypothesis to investigate;
neither these logs nor immediate-response emulator fixtures measure that latency.
Do not increase a timeout and call the physical defect fixed without validation.

## Read-only layout check and next capture

Current SD: CD1 has50 ISOs, CD2 has one HDA HDD image, CD3 is empty, CD6 has one
ISO. CD1's first-profile filename/count/alignment check passes. The strict .img
preflight rejects the .hda suffix in CD2; that is a checker/profile restriction,
not evidence that changing a filename converts its format. The actual geometry
error is independently shown by the board log.

A diagnostic configuration was prepared against existing card filenames, keeping
the browser target map1/2/3/6 and explicitly setting ID2 to Type0/512. It enables
Debug and Toolbox and supplies Img0 for all current targets, including the root
ID3 CD. Configuration syntax, declared types/sector sizes and all five backing
paths were checked. The card has not been changed and the config is not hardware
qualified. Type, BlockSize, Img0 and Debug follow the
[official configuration reference](https://bluescsi.com/docs/bluescsi.ini).

For the next physical capture, install the prepared configuration, boot the same
OS, select ISO A once and stop after success/error. Preserve that log before
trying HDD switches. Expected boot table: IDs0/2 Fixed512, IDs1/3/6 Optical2048.
The diagnostic must identify whether INQUIRY, MODE SENSE, DA or D7 fails and its
status/handshake context. Debug affects timing, so its result is diagnostic;
normal-logging acceptance remains separate. No Save/Format/Optimize test is needed.

## Diagnostic retry and configuration correction

The subsequent Debug log (SHA256
`0e707e672b0679a9856252946595e1d0ac33323f3d79eea4b54a108ecc75bc5e`)
proves our first diagnostic INI was wrong (BUG-215). Directory-mode startup
prepends the directory to Img0 unconditionally. The supplied `/CD1/...` path
therefore becomes `CD1//CD1/...`; IDs2/3/6 fail similarly. The earlier statement
that direct path-existence checks validated the config was too strong: they
did not validate this firmware transformation. The incorrect capture/config
are preserved separately from the first hardware log.

Inspection of release commit4d0f96fe520688c666f34e6282a2f448f340a617,
`src/BlueSCSI_disk.cpp` SHA256
`83c16d9c7b4f74936a060cf43f92e836c463057a87bb04befc90d90043acca26`,
confirms `findNextImageAfter` returns Img0 verbatim and
`scsiDiskGetNextImageName` prepends ImgDir. `scsiDiskSetConfig` plus
`scsiDiskOpenHDDImage` applies the explicit Type. Use explicit ImgDir and
leaf-only Img0 for collection targets. Do not redirect ISO A to another ID.

The retry falls back to root HD1 as Optical/512, loses intended optical
backing files on reset and never produces an ID1 browser command transcript.
It cannot diagnose DA/D7 latency or qualify D8 recovery. Native commands on
IDs0/2 complete successfully in the captured portion; only busy/free events
follow. No watchdog timeout appears in this particular retry, but D8 was not
captured, so BUG214 is not resolved.

The corrected config resolves to these existing SD files:

| Target | Directory-mode ImgDir | Img0 | Type / sector bytes |
| --- | --- | --- | --- |
| 0 | none | /HD00_512 580MB.hda | Fixed /512 |
| 1 | CD1 | Best Service XX-Large.iso | Optical /2048 |
| 2 | CD2 | HDD001 600MB.hda | Fixed /512 |
| 3 | CD3 | Akai Snd Lib V1.iso | Optical /2048 |
| 6 | CD6 | Zero-G Datafile.iso | Optical /2048 |

All five composed paths exist. The maintained example now follows the same
directory/leaf contract; its regression passes. The corrected config remains
pending physical boot. Replace the first diagnostic INI; it must not be reused.
The next capture is still one ISO A selection with the same OS and Debug enabled.

## Corrected-configuration retry: count latency and new OS

Hardware log SHA256
`dac84be9ed8309e1eaa67e16ff86417e4673acd77d506e20f83eab852141d1e3`
confirms all five intended backing images open, with correct device classes
and block sizes. This physically confirms the BUG215 configuration repair.
Target1's96-byte INQUIRY and48-byte vendor MODE SENSE complete GOOD. DA starts
at98600ms, enumerates50 names and begins DATA IN at98646ms. The target then
hits stopWrite timeout at103648ms while attempting to return the count byte50.
There is no D7 or D8 in this final attempt.

The browser's nominal5000-tick idle cutoff is shorter than this observed46ms
count-processing interval. A controlled native test of the old606e image with
50ms of synthetic target silence reproduces its Collections/SCSI error screen.
The fix removes only that short per-progress cutoff, retaining the existing
32×65536-tick total budget,65535-poll cap, service/cancel calls and cleanup.
These are scoped execution bounds, not a newly proven universal wall-time bound.

Reproducible OS SHA256 is
`43d9b6d8c3142e6b6f2f8c782d0a80dba08d5e8d6e71ec04ee56933684be58b5`.
GB6 v9 boot ROM is unchanged. Code4126bytes, named allocation6751/8002bytes,
1251bytes remain. Builder disassembly/branch/collision assertions pass.

Eight focused tests pass, including five native physical-input cases: immediate
response,50ms count/list delays,150ms count/list delays, a3s stalled response
which still errors within the finite poll budget, and150ms count/list/switch
delays followed by native Disk Load. The final case lists40 files from the
user-provided JMD Roland CD. The controlled delay fixture suppresses peripheral
REQ observations; it never writes guest RAM, registers or PC. No C++ runtime or
emulator behavior changed. Native executable identity, event timings and
old-image negative control are in the
[validation record](../condensed/validation/bluescsi-browser-latency-2026-10-22.json).

Current patch remains pending physical confirmation. Keep the corrected INI
and GB6 boot ROM, replace only the Gotek OS with43d9b6d8, try ISO A once and
preserve the new Debug log. BUG213 and the independently observed D8 watchdog
BUG214 remain open until actual hardware recovery is demonstrated. Debug logging
adds SD latency, but a legal delayed response must not fail merely because it
exceeds5ms; repeat normal-logging acceptance after the diagnostic succeeds.

The user subsequently reports that selecting ISO A/ID1 twice displays the CD1
images, and suspects an error on the first attempt. Record this as reported
eventual physical listing; reliable single-click entry and mount/load remain
unconfirmed. K: was unavailable during follow-up, so no newer log has been read.
The intended flow is Collections → one activation of ISO A → image list.
Check the first activation's screen/error and command transcript before assuming
that another menu level or automatic retry is required.

## Larger click-pattern capture

The232051-byte follow-up log, SHA256
`24fd810f915b68a0c502f7875785021937e6eac4dfdb0dfbf5931edc7aa176ee`,
contains308 commands. All12 DA/D7 pairs finish GOOD:11 pairs on ID1 return
count50 and2000 listing bytes; one ID3 pair returns count1 and40bytes. The
normal OS latency repair therefore works on this physical setup. A D8/index27
on ID1 also finishes GOOD, followed by the expected medium-absent TUR/sense
transition and native reads. No watchdog or stopWrite timeout is present in
this capture. This does not qualify the previous ID2/6 watchdog failures or HDD
writes.

Of10 extended INQUIRY requests, five stop without a subsequent MODE SENSE:
68403ms/ID1,152141ms/ID1,253353ms/ID3,308565ms/ID1,330315ms/ID1.
Each transfers96bytes and finishes GOOD at the board, with identical logged
checksums across successful/unsuccessful discovery attempts. Other attempts
continue through vendor MODE SENSE, count and list. This is command-level
evidence of an early guest-side discovery/transport-result rejection, not
normal two-level menu navigation. The board log cannot establish the guest's
received buffer, length, internal timeout/cancel result or post-reply check.
Neither an identity/API bug nor an automatic-retry workaround is proven.

An optional `--diagnostics` build adds `SCSI Ehh Shh` to the owned error row.
E21 identifies short INQUIRY, E22 the BlueSCSI identity check, E23 the API check;
E09 retains other reply/status rejection. Transport error codes and raw status
remain visible, including cleanup's80 bit. No discovery checks are bypassed
and no automatic retry is introduced. The normal image remains43d9b6d8;
diagnostic image SHA256 is
`24dce7dd0f293b051e5b24db4f1298b41315bd543a25fb6740b2be94c736dd70`.
The diagnostic allocation is6822/8002bytes (1180 free), with disassembly and
collision checks retained. In native testing, a deliberately corrupted API
byte produces `SCSI E23 S00`, then a normal explicit retry lists all50 images.
This validates the diagnostic and recovery path, not the physical failure's cause.

Keep the corrected INI and GB6 boot ROM, boot the diagnostic OS, select ISO A
once and record the exact E/S values before clicking again. This targeted screen
observation is the missing evidence; another large log is not required for it.
The [compact validation](../condensed/validation/bluescsi-discovery-click-pattern-2026-10-22.json)
preserves input identity and the analyzed pattern. BUG213 remains IN-PROGRESS.

## Physical E22/S00 result and received-word diagnostic

The user reports `SCSI E22 S00` from24dce7dd. In this image E22 is reached
only by a failed comparison of the eight bytes at INQUIRY offsets36..43 against
`BlueSCSI`; S00 is the command's raw GOOD status. Length, API validation and
folder count are not the failing check on this attempt. The source for release
4d0f96fe... `lib/SCSI2SD/src/firmware/inquiry.c`, SHA256
`2fa30425e0de2263da9a8a7a1e226be876ebdace59a408176b6fa35e0fec82b4`,
confirms the standard response extension starts at byte36. The log's identical
transmit checksums do not prove identical bytes in guest RAM or identify whether
the mismatch arises in PIO reception, buffer ownership or another host-side step.

Current optional diagnostic676f9fdf saves the mismatched word immediately on
the failure branch and appends `Wxxxx` to the E/S row. It uses the existing
diagnostic/cancel snapshot word C+20 after a non-cancelled completed exchange;
it allocates no new state RAM. W is meaningful for E22 only. The saved numeric
word uses MCS96 little-endian order. No check is skipped and no automatic retry
is added. The default43d9b6d8 image remains unchanged.

Full diagnostic SHA256:
`676f9fdff2f133b148ea22be55ce586a78cc557d6f9e7289756cac76a8916d58`.
Code4219bytes, total declared6852/8002bytes,1150free. The code ends below the
unchanged parser helper at physical5100. Ten focused tests pass. A synthetic
one-time identity-byte change (byte36,42→43 hex) renders `SCSI E22 S00 W6C43`;
one-time API corruption renders E23; both allow a clean explicit retry and
all50 images. Previous immediate/delayed/stalled/mount regressions also pass.
These injected faults validate diagnostics, not a theory of the physical defect.

Keep the corrected INI and boot ROM, replace only the Gotek OS with this
diagnostic, and report the entire E/S/W line from the first failure. Another
large log or rearrangement of the images is unnecessary for that observation.
