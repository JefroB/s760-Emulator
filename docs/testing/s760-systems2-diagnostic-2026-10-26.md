# SCSI correction candidate S760SYS2 — 2026-10-26

Use `compiler/dist/s760-systems2-20261026/S760SYS2.IMG` for the next hardware run.
It retains the21-case suite and ID5 write confirmation from
[S760SYS1](s760-systems-diagnostic-2026-10-26.md), with a corrected public SCSI
transport and extended error telemetry. The SYS1 physical return passed14 cases
but failed SCSI before writes; its [evidence](../hardware/systems-physical-qualification-2026-10-26.md)
is preserved. This disk is a physical test candidate, not a hardware pass.

**Return reviewed:** [Both physical runs](../hardware/systems2-physical-qualification-2026-10-26.md)
are preserved. Run2 completes21 cases with18 passing verdicts (including absent
ID0) and status timeouts at IDs1/3/5. IDs4/5 confirm512-byte geometry. ID5 restores
the two touched scratch sectors, but does not complete all four. The subsequent
[BlueSCSI log review](../condensed/validation/s760-systems2-bluescsi-log-2026-10-26.json)
places the timeouts during CD reopen work and verifies whole scratch-image
restoration. The follow-up candidate is S760SYS3; preserve this returned image.

## Procedure

1. Safely remove the BlueSCSI SD card from L: and return it to BlueSCSI with the
   sampler powered off. The two scratch filenames now explicitly select512-byte
   sectors; their contents and the card configuration are unchanged.
2. Select the fresh writable **S760SYS2.IMG** on the Gotek. Keep32MB RAM, GB-6 +
   CRT, the existing patched IC15, and MIDI OUT connected to MIDI IN. Analog
   outputs1/2 may remain connected to inputs1/2; this disk does not test audio.
3. Cold boot and follow the same panel, Value, GB-6, display and MIDI prompts as
   SYS1. Select Pass and then Confirm using Value or vertical ball movement;
   F1/button1 accepts the selected choice. Journal/floppy tests take several
   minutes. Keep the image selected throughout.
4. At **SCSI ID5 SCRATCH WRITE**, confirm only the authorized disposable HD50
   disk. The test discovers its capacity, then saves, writes, reads and restores
   LBAs8,31,32 and the last block. Other SCSI IDs receive discovery/reads only.
   No Roland filesystem or formatting is needed. An interrupted write can leave
   a test pattern, which is why the selected disk must be disposable.
5. Wait for Gotek activity to stop at the result screen. Photograph failures,
   power off, and return the used **S760SYS2.IMG** on K:. Also return the BlueSCSI
   SD/log if SCSI fails again. Keep the old SYS1 return for comparison.

The corrected names on the card are `HD40_512 600MB.hda` and
`HD50_512 600MB.hda`. Each file has1228896 blocks at512 bytes per block; the actual
device reply must confirm that. ID0 is not mounted in the supplied card inventory;
correctly reporting its absence is expected. The existing CD/HDD image folders
remain unchanged. Raw-sector success does not qualify Roland/Akai file parsing.

## Implementation and validation

The shared media driver drains buffered data even after the target changes to
status, waits for REQ release before dropping ACK, uses programmed FIFO mode84,
and supplies the original IC15 selection count10:00:04. It consumes status and
command-complete messages through bus release. An incomplete busy transaction
gets a bounded bus reset; commands and partial writes are never retried
implicitly. All ordinary callers of the public SCSI APIs inherit this code.

Nine exact-image native scenarios cover mouse/GB-6, cancellation, protection,
wrong/skipped panel input and skipped/absent/undersized scratch media. Independent
bus replay checks every data byte, allowed writes and restoration. An additional
host C peripheral test compiles the unchanged production protocol core against
an8-byte FIFO, delayed REQ release and asynchronous data completion. It checks11
normal/error/recovery scenarios and rejects three old-behavior mutations. This
is a protocol contract test; it is not new physical or native timing evidence.
The unchanged native model still lacks this asynchronous behavior (BUG-282).

The frozen [qualification record](../condensed/validation/s760-systems2-native-2026-10-26.json)
and package retain exact inputs, run/replay records, test XML, sources and hashes.
SCSI records now have version2 and232 bytes, adding the failing protocol stage,
bytes transferred, status/message, PSNS/SSTS/INTS/SERR and three transfer-count
registers. The decoder continues to accept the old version1 records.

SHA256: `8f7a38747ae60718c3e537da80ad90a5e738b5cc1b9e373d25f387c1618d7522`

Build ID: `a7fe42e0a3b4392b302870f35d0a0533`

After preserving the returned image, extract read-only from the repository root:

```powershell
python -m compiler.s760_integrated_probe extract K:/S760SYS2.IMG --systems --build-id a7fe42e0a3b4392b302870f35d0a0533
```

Task25.4.2.2 stays open until that actual return validates SCSI. The remaining
audio/DMA/concurrency/configuration gates and parent25 stay open too.
