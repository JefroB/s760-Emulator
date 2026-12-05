# Extended systems diagnostic physical return — 2026-10-26

The returned S760SYS1 image validates fourteen cases and fails all seven SCSI
cases. This closes task25.4.2.1 only. The preserved image, raw result words,
independent audit, card inventory and identities are recorded in the
[physical evidence](../condensed/validation/s760-systems-physical-return-2026-10-26.json).

## Confirmed results

- The retained core, IRQ, GB-6, display and MIDI cases pass.
- Panel150 records fourteen exact switch identities and Value in both directions.
- Floppy151 verifies two patterns in all32 owned scratch sectors and restores
  their original bytes. Independent full-image comparison agrees.
- Wave152 verifies26 word addresses spanning the installed32MiB, including all
  address-bit locations and the last word, then restores the original values.
  This is an address/alias test, not an every-cell or DMA qualification.

All42 paired journal records have valid build identities and CRCs. Only sectors
2053–2094 differ from the pristine disk, totaling2218 changed bytes. All437 frozen
release hashes verify. A separate parser rejects five plausible contradictory
result mutations. The original failed return is retained unchanged.

## SCSI failure and separate card configuration error

ID0 returned timeout7. IDs1–6 returned short-transfer13 with no completed
inquiry/capacity evidence; the diagnostic did not reach scratch writes. The
actual BlueSCSI log shows ID1 accepted INQUIRY, transferred36 bytes and offered
GOOD status, then waited until its watchdog expired in the status phase. Later
ID failures therefore cannot establish individual device failures.

The public BSP incorrectly used bus phase as FIFO availability and released ACK
without waiting for REQ to fall. The native model advances these interactions
immediately and did not expose the timing assumptions. BUG-282 tracks both the
driver correction and the remaining model discrepancy. S760SYS2 requalifies the
driver with a delayed peripheral contract test and exact native boots; its
physical return is now reviewed in the [SYS2 report](systems2-physical-qualification-2026-10-26.md):
discovery and several reads work, but three status timeouts keep the gate open.

The card log independently reports600-byte sectors for HD40_600MB.hda and
HD50_600MB.hda. Under the [official filename convention](https://bluescsi.com/docs/Usage),
the number following the underscore is sector size, not capacity. The files on
L: were renamed to **HD40_512 600MB.hda** and **HD50_512 600MB.hda**. Each remains
629194752 bytes with SHA256
`04b88a995691af20008060067ce64885a6292f95f1f2aa34a858cb7491e1da91`.
No contents, other images or bluescsi.ini settings changed; no formatting was
performed. SYS2 now confirms actual512-byte capacities at IDs4/5. BUG-283 records
this filename correction separately from the transport failure.

## Next physical gate

Use the [S760SYS2 procedure](../testing/s760-systems2-diagnostic-2026-10-26.md).
Its returned floppy is preserved; the new BlueSCSI debug log is still needed to
investigate the remaining status timeouts. Scratch writes remain
limited to the explicitly confirmed disposable ID5 disk. Parent25 and25.4.2
remain open; stereo sampling/playback, DMA, concurrency and other documented
matrix obligations are not covered by these new passes.
