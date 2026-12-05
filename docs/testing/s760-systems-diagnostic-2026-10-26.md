# Extended combined diagnostic — 2026-10-26

**Historical SYS1 candidate:** the physical return passed14 cases and failed
SCSI before scratch writes. See the [return analysis](../hardware/systems-physical-qualification-2026-10-26.md).
Use [S760SYS2](s760-systems2-diagnostic-2026-10-26.md) for the next run. The original
frozen SYS1 package and native qualification are retained unchanged.

`compiler/dist/s760-systems-20261026/S760SYS1.IMG` extends the physically
qualified eleven-case S760INT1 suite with ten panel, floppy, sample-memory and
SCSI cases. Tasks 25.1.4.14 and 25.1.5.3 cover its implementation and native
qualification; physical acceptance is separately pending under 25.4.2.
The [qualification record](../condensed/validation/s760-systems-native-2026-10-26.json)
identifies the exact image, inputs, native executable, ROMs and checks.

## Hardware setup and procedure

1. Select the fresh writable **S760SYS1.IMG** on the Gotek. Keep the existing
   GB-6-selectable IC15 ROM, GB-6 + CRT mode, 32 MB sample RAM and
   S-video-to-HDMI display setup. Connect MIDI OUT to MIDI IN; leave THRU unused.
   Analog outputs 1/2 may remain connected to sampling inputs 1/2, but this disk
   does not yet generate or capture audio.
2. Keep BlueSCSI connected. The user authorized HD40 and HD50 as disposable test
   disks; **this candidate writes only the HD50 hard disk at SCSI ID 5, LUN 0**.
   Its actual block size must be 512 bytes, with at least 65 blocks. Total image
   capacity is discovered at runtime. No Roland format or filesystem is required.
   Other IDs, including ID 4, receive only discovery and reads. No FORMAT command
   is implemented. CD images may remain in the existing configuration.
3. Cold boot. At `S760 COMBINED TESTS`, press and release F1 or GB-6 button 1.
   F2/button 2 cancels before journal writes. Keep the image selected throughout;
   journal preparation and the scratch test may each take several minutes.
4. Complete the existing automatic core/IRQ checks, four GB-6 directions and
   both buttons. Answer display readability and MIDI-cable prompts. Turn Value
   or move the ball vertically to select **Pass**, press F1/button 1, then select
   **Confirm** and press again. Repeated F1 alone leaves the default Cancel.
5. Follow the new front-panel prompts, pressing and releasing **one control at a
   time**: Command, S1 decrement, S2 increment, Right, Value knob push, Mode,
   Exit, Up, F1, F3, Left, F2, Shift, Down. Turn Value clockwise and then
   anticlockwise for the final two prompts. GB-6 button 2 skips this whole case
   as Not tested. Pressing the requested key together with another key fails it.
6. Let the floppy scratch and sample-RAM address tests finish. The SCSI scan
   queries IDs 0–6 and checks two identical reads of sector zero on supported
   devices. At **SCSI ID5 SCRATCH WRITE / PASS IF ID5 IS DISPOSABLE**, select Pass
   and Confirm only for the authorized HD50 test disk. Not tested skips writes;
   Retry retains the prior attempt. An absent ID 5 cannot qualify the suite.
7. At the saved-result screen, wait for Gotek activity to stop, photograph both
   screens, power off and return the used S760SYS1 image on K:. Return failed or
   interrupted runs too. `BOUNDED SUITE PASSED` covers these cases only;
   the final `FULL HARDWARE TEST PENDING` message intentionally remains.

The scratch test saves each sector in RAM before writing and verifies its
restoration. Only disposable media is eligible: an interrupted run can leave a
test pattern in the sector being tested. There is no need to format HD40/HD50.
The local `roms/SCSI/HD40_512.img` inspected on 2026-10-26 is 10,485,760 bytes and
has a Roland disk header; that header alone does not establish a valid filesystem
or identify the roughly 600 MB device described by the user. It was not modified.
Native HD40 attachment is tracked separately as BUG-281; no ID 4 native hard-disk
pass is inferred from this candidate's ID 5 qualification.

## Added cases and expected evidence

| Log ID | Check | Required result |
| --- | --- | --- |
| 150 | Fourteen known matrix switches and Value in both directions | Exact row/bit values, release between keys, at least three counts each encoder direction |
| 151 | All 32 owned floppy scratch sectors, LBAs 2848–2879 | Two patterns per sector, 64 verified pattern transfers, all 32 original sectors restored; pattern CRCs match the host oracle |
| 152 | 32 MB sample-RAM address/alias check | 26 distinct word addresses: zero, 24 address-bit locations and the last word; expected unique patterns and all original values restored |
| 153–159 | One discovery/read case per SCSI ID 0–6 | Raw INQUIRY/capacity, type/block size, stable sector-zero bytes and CRC; absent optional IDs explicitly recorded |
| 158 additionally | Confirmed ID 5 scratch | LBAs 8, 31, 32 and the reported last block: save, pattern/write/read/compare, restore/read/compare; four complete restorations |

The RAM case probes addressing, not every memory cell, and uses the qualified
public word-PIO path rather than DMA. SCSI reads are raw sectors: a Roland or
Akai file/bank parser is not exercised. A pass for an absent optional discovery
ID means that absence was handled; it is not evidence of working media there.
The required scratch ID 5 being absent or skipped leaves the suite incomplete.

## Native validation and extraction

Nine exact-image workflows cover stock-ROM mouse/panel, patched-ROM GB-6,
cancel, write protection, panel skip, wrong simultaneous panel keys, SCSI skip,
absent ID 5 and an undersized ID 5 disk. Read-only taps observe real SPC commands
and every data byte; an independent host replay checks device identity, reads,
write ownership and restoration. Independent wave snapshots match the restored
guest evidence. No guest memory, registers, interrupts or timing are forced.
Six contradictory raw-result controls and three corrupted bus traces must fail.

A normal native run has 21 cases and 42 paired journal records; only sectors
2053–2094 differ from the pristine image. All 32 floppy scratch sectors return
to their original bytes. Native transfer observation counts 1,008 floppy reads
and 138 writes, including restoration and journal writes. SCSI has 18 data reads
and eight writes, all writes confined to the four ID 5 sectors and their restores.
Cancellation and write protection preserve every floppy-image byte.

Preserve/hash the returned image before extraction. From the repository root:

```powershell
python -m compiler.s760_integrated_probe extract K:/S760SYS1.IMG --systems --build-id 99805329bbe4fafb5ef960164a6e94c9
```

Extraction is read-only. Compare the returned image with the exact pristine
delivery, including all non-journal bytes. Retries add paired records; missing,
corrupt, failed or Not tested cases must not be silently converted into passes.

## Remaining task 25 gates

After the physical return, evaluate 25.4.2 without closing parent 25. The next
implementation work is stereo playback/sampling and its duplex resource
ownership, followed by wave-DMA handoff (BUG-272/273), required concurrency and
configuration cases, combined CRT/performance coverage and the remaining SDK
default/promotion decisions. Existing bounded language/CPU/IRQ results do not
establish exhaustive instruction, timing or all-configuration coverage. The
[promotion ledger](s760-toolchain-hardware-promotion-ledger.md) and spec checklist
retain these requirements. This disk adds no new compiler optimization default.
