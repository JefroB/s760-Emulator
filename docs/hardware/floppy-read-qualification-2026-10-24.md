# Controlled floppy reads on physical S-760 — 2026-10-24

The user's physical S-760 completed the dedicated authored read-only test and
showed **ALL READS AND CRCS PASS**. Both summary photographs show all six OK
rows and the exact expected CRC32s. The case1 detail photograph shows ERR0000,
DMA0000, TC0001, R0/R1/R2 all0000 and STATE0000. The complete LCD summary and
details are readable on hardware; the separate native capture defect remains.

| LBA (hex) | Position | Observed and expected CRC32 |
| --- | --- | --- |
| 0000 | Boot header | 7E214DD0 |
| 0804 | Descriptor location / cylinder57 head0 sector1 | F543417E |
| 0815 | Cylinder57 head0 sector18 | F709AF69 |
| 0816 | Cylinder57 head1 sector1 | 2F1DB1D2 |
| 0827 | Cylinder57 head1 sector18 | 3C3747C2 |
| 0828 | Cylinder58 head0 sector1 | 73193267 |

These positions use18 sectors per track and two heads; cylinders/heads/sectors
in the table are decimal. Sectors after the header contain authored known
vectors, rather than a journal descriptor. This qualifies task25.3.4's bounded
read matrix on the reported Gotek/floppy and GB-6-selectable patched IC15 setup.
The published image is SHA256
`d5f20a94aeb42ab5eb187aa7b8f36c065f6b8a3720aa024065a1346977a6606e`.
The photos follow delivery of that candidate; neither physical disk bytes nor
installed IC15 bytes were independently extracted and hashed.

Source captures: IMG_0719.jpeg (summary), IMG_0720.jpeg (case1 details),
IMG_0721.jpeg (summary). Raw originals are preserved unchanged outside maintained
documentation. Their hashes and exact transcription are in the
[physical validation record](../condensed/validation/s760-controlled-physical-read-pass-2026-10-24.json).
The [firmware contract](../firmware/boot-rom/ic15-floppy-driver-contract.md)
explains the authored completion sequence and independent software gates.

The observed success supports the complete driver candidate on this setup;
it does not isolate every previous change as necessary, independently measure
completion pulse timing or prove the original interrupt route. Only case1's
register details were photographed. No writes, neighboring-sector preservation,
power-cycle persistence or PC log extraction have passed. Those remain the next
acceptance gate under task25.2, before relying on the integrated diagnostic log.
BUG-265 remains in progress until that original workflow is rerun; CRT BUG-264
and native pixel-capture BUG-267 remain separate open defects.


The subsequent [2026-10-25 journal persistence qualification](floppy-journal-persistence-2026-10-25.md)
now passes the focused writes, preservation, reboot and PC extraction gates.
The preceding pending statements describe the2026-10-24 read-only milestone.
