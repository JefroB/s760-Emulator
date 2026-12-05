# SCSI target-processing candidate S760SYS3 — 2026-10-26

**Physical return reviewed:** [all 21 bounded cases pass](../hardware/systems3-physical-qualification-2026-10-26.md),
completing 25.4.2 and 25.4.2.2 on the declared setup. Whole scratch images match
their baseline hashes. The full hardware matrix and unsolicited BlueSCSI eject
events remain open; this does not close parent task 25.

`compiler/dist/s760-systems3-20261026/S760SYS3.IMG` retains the 21-case suite,
on-device scratch confirmation and backward compatible journal decoding. The
frozen package preserves its original pre-hardware qualification record; the
linked return report supplies the subsequent physical evidence.

## Why this disk changed

The [SYS2 return](../hardware/systems2-physical-qualification-2026-10-26.md)
has 18 passing verdicts and three SCSI failures. Its BlueSCSI log places all
three failures during CD-image reopen work: the target takes 49 ms to reopen,
while our reset arrives 31 ms after the reported eject event. Both complete
scratch disk files match their original hashes after that run.

The shared BSP now permits 32 timeout windows for target processing between
command/data/status, using accumulated 16-bit timer deltas and a fixed poll
ceiling. Ordinary applications inherit this behavior. Byte/ACK and message
handshakes keep their short deadline. Target error status still fails and
partial writes are never retried implicitly. The reason for BlueSCSI's repeated
button 2 events remains unresolved. The user confirms no physical button was
pressed; BUG-285 records this separately. This run leaves the card configuration
unchanged to test the BSP correction separately.

## Hardware procedure

1. Power off the sampler. Return the SD card from L: to BlueSCSI and reconnect
   BlueSCSI before booting. Keep the current ID/folder configuration and debug
   log enabled. The disposable scratch disk is **ID 5, HD50_512 600MB.hda**.
2. Select the fresh writable **S760SYS3.IMG** on the Gotek. Keep 32 MB RAM, the
   existing GB-6-patched IC15 and CRT setup, and MIDI OUT connected to MIDI IN.
   The analog loopback may remain attached; this image does not test audio.
3. Follow the panel, encoder, GB-6, mirrored-display and MIDI prompts. Value
   or vertical ball movement changes the selection; F1/button 1 accepts it.
   Select the observed result, then Confirm. Floppy testing takes several minutes.
4. At **SCSI ID5 SCRATCH WRITE**, confirm only the authorized disposable HD50.
   The test preserves, writes, reads and restores LBAs 8, 31, 32 and the last block.
   IDs 0–4 and 6 receive discovery/reads only. ID 0's absence is expected. Do not use
   BlueSCSI eject controls or change media while the test is running.
5. Wait for the result screen and for Gotek activity to stop, then power off.
   Return the used **S760SYS3.IMG** and the BlueSCSI SD card/log for comparison.
   Preserve the old SYS2 result. Confirmed scratch restoration requires successful
   readback; interruption during a write can leave a pattern on the disposable disk.

## Verification and identity

Nine exact-image emulator scenarios cover stock mouse and patched GB-6, plus
cancel, protection, panel skip/wrong input and three scratch-disk negative cases.
Independent bus replay checks payloads, allowed writes and restoration. The
remaining 35 checks cover media, integrated diagnostics and installed SDK use.
Six host protocol checks execute 19 delayed peripheral scenarios and reject five
mutations, including the old short target deadline and incorrect timer-wrap
arithmetic. These are distinct from physical acceptance.

The [frozen qualification record](../condensed/validation/s760-systems3-native-2026-10-26.json)
retains sources, producer/observer identities, map, independent disassembly,
native fixtures, bus/replay data, screens and test reports. The existing native
peripheral model remains unchanged; its asynchronous timing gap is BUG-282.

SHA256: `725e190a62b09c2edd9aa0875025859afd6ba0c58f685daaf6eaec6ac3c72327`

Build ID: `605ec3fe25720cafcc174ef214a3ca76`

After preserving the returned image, extract read-only:

```powershell
python -m compiler.s760_integrated_probe extract K:/S760SYS3.IMG --systems --build-id 605ec3fe25720cafcc174ef214a3ca76
```
