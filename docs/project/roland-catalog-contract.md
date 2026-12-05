# Roland catalog compatibility contract — work in progress

Task 26.3.1, audited 2026-10-31. This records a read-only reference profile,
not general format detection or a target SDK filesystem implementation.

## Verified reference

`scripts/audit_roland_catalog.py` checks the fingerprinted JMD CD against the
79 K4 allocation records independently captured through original-OS loading in
`docs/condensed/validation/milestone-5-roland-scsi-load-2026-10-14.json`.
All 6,054,912 allocation bytes match their recorded hashes. Reads are bounded
to one cluster (9,216 bytes); no entire disk or sample is loaded into memory.
Nine tests check noncontiguous chains, cycles, premature termination, excessive
chains, out-of-image addresses, short reads and rejection of unknown identities.

For this fingerprint only, the reader uses FAT at logical sector 1028,
32-byte sample directory entries at sector 1644, header count at 0x11C, and
9,216-byte allocation clusters starting at sector 5548. Entry +28/+30 gives
first cluster/count. These constants must not be generalized from one image.
The terminator test preserves the existing reference rule >=FFF6; individual
reserved FAT values still require original-OS research before a general reader.
Allocation bytes include padding; they are not a declared playable frame count.

## Layout distinctions

The genuine JMD CD and waves760.sdk floppy both have S770 MR25A at offset4,
but their directory and descriptor layouts differ. The template floppy builder
is evidence for its exact template and authored derivatives only. The host C++
format generator instead places the banner at offset0 and writes sequential
records; the local roms/SCSI/HD40_512.img matches that synthetic header layout.
It is not an original-OS-formatted HDD compatibility oracle. This says nothing
about a separately formatted physical BlueSCSI image with a similar filename.

## Remaining gate

Recover original-OS layout/revision dispatch and geometry calculations, confirm
FAT reserved values, directory bounds and object relationships, and qualify a
populated original-OS HDD fixture. Then implement bounded target readers over
the logical-sector adapter, followed by sample metadata/PCM loading. Floppy,
HDD and CD coverage, writes and Akai conversion remain separate mandatory gates.
No new firmware semantic claim or decompiler coverage increase is made here.

Evidence: `docs/condensed/validation/roland-catalog-audit-2026-10-31.json`.

## Static OS catalog-selector candidate

The unchanged OS bytes 049B2A..049BB8 contain a bounded R4A dispatcher.
The focused manifest `scripts/firmware_manifests/os_catalog_research.json`
uses canonical synthetic mapping 0110:932A; the runtime fetch selector and
caller context are not yet established. Existing analyzer/exporter/decompiler
successfully regenerate 45 instructions, zero warnings or unresolved internal
edges, with original bytes retained. No decoder modification was necessary.

| R4A | RW36 mask (input RW4C) | RW30 | RW32 | RW34 | RW44 |
|---|---|---|---|---|---|
| 1 | 007F | 0504 | 8000 | A800 | FFFF |
| 2 | 01FF | 050C | 8800 | A802 | FFFE |
| 3 | 03FF | 052C | 9000 | A804 | FFFD |
| 4 | 0FFF | 056C | 9800 | A806 | FFFC |
| 5 | 1FFF | 066C | A000 | A808 | FFFB |

All table values are hexadecimal. Valid selectors clear carry; others set
carry. RW30=066C agrees with the pinned CD sample-directory sector1644, but
this alone does not prove units or object meanings for every branch. The
masks must not be copied as SDK validation: they wrap rather than reject an
out-of-range input. Trace callers and consumers before assigning universal
format semantics. A byte/decode regression verifies all25 immediate outputs
and the carry/return tail. No runtime or global coverage increase is claimed.
Evidence: `docs/condensed/validation/roland-catalog-dispatch-2026-10-31.json`.

## Multi-image verified layout contract (2026-12-03, Task 26.3.1)

Cross-verified `010A:AB2A..AC8F` against genuine Roland media across all three
classes: 720 KB DD floppies (`waves760.sdk`), 1.44 MB HD floppies
(`L701_1.IMG`), and multiple Roland SCSI CD-ROM libraries (`CDROM2.iso`,
`Best Service XX-Large.iso`, `East West Scoring Tools V1.iso`,
`Snd Vision Gigapack I D1/D2.iso`, `Spectrsc Supreme African/World Dance.iso`).

### Content-based detection (Logical Sector 0)
- Bytes `0x04..0x0E`: `"S770 MR25A\0"` (rejects synthetic offset-0 headers).
- Byte `0x0F` (media class):
  - `0x50` (`'P'`): S-760 System Disk (not a sample library; reject for sample reads).
  - `0x33` (`'3'`): 720 KB DD sample floppy (1,440 logical 512-byte sectors).
  - `0x32` (`'2'`): 1.44 MB HD sample floppy (2,880 logical 512-byte sectors).
  - `0x00`: SCSI HDD / CD-ROM sample library (`0x110..0x113` = `u32 LE` logical sector count).

### SCSI HDD / CD-ROM region map (512-byte logical sectors, 18 sectors = 9,216 B / cluster)
- `0x100..0x10F`: 16-byte ASCII disk label.
- `0x110..0x113`: `u32 LE` total logical 512-byte sectors (e.g., `0x001214D4` on `CDROM2.iso`, `0x000F8003` on `Gigapack D2`).
- `0x114..0x11D`: `5 x u16 LE` counts: volumes (<=128), performances (<=512), patches (<=1024), partials (<=4096), samples (<=8192).
- Sector `0x0404` (1028): 16-bit LE FAT (256 sectors; valid cluster `2..0xFFF5`, end-of-chain `>= 0xFFF6`).
- Directories (32 B/entry): Volumes `0x0504` (`0x40`), Performances `0x050C` (`0x41`), Patches `0x052C` (`0x42`), Partials `0x056C` (`0x43`), Samples `0x066C` (`0x44`, `+28 = first_cluster`, `+30 = cluster_count`).
- Parameter records: Volumes `0x086C` (256 B), Performances `0x08AC` (512 B), Patches `0x0AAC` (512 B), Partials `0x0EAC` (128 B), Samples `0x12AC` (48 B, 10 per 512-byte sector).
- PCM cluster pool: Sector `0x15AC` (5548); cluster `c >= 2` starts at sector `5548 + (c - 2) * 18`.

### Floppy region map (`'3'` DD / `'2'` HD, 18 sectors = 9,216 B / cluster)
- `0x106..0x111`: `6 x u16 LE` counts: volumes, performances, patches, partials, samples, used clusters.
- Catalogs (16 B/entry): Volume `0x1200` (sec 9), Patch `0x1600` (sec 11), Partial `0x1E00` (sec 15), Sample `0x2E00` (sec 23).
- Parameter records: Performance `0x4E00` (sec 39, 512 B), Patch `0x8E00` (sec 71, 256 B), Partial `0x10E00` (sec 135, 128 B), Sample `0x18E00` (sec 199, 48 B, 10 per 512-byte sector).
- PCM pool: Contiguous clusters starting at `0x1F800` (sector `252 + cluster * 18`).

### Shared 48-byte Sample Parameter Record (Floppy & SCSI)
- `+0x00..+0x0F`: 16-byte ASCII sample name.
- `+0x10..+0x23`: `5 x u32 LE` sample points (`start`, `loop_start`, `loop_end`, `release_start`, `release_end`), stored shifted left by 8 (`value >> 8` = frame index).
- `+0x24`: loop mode (`0` = forward, `2` = one-shot).
- `+0x28`: `u16 LE` first cluster (floppy; 0 on SCSI where directory `+28` holds it).
- `+0x2A`: `u16 LE` cluster count.
- `+0x2C`: sample rate code (`0`=48000, `1`=44100, `2`=24000, `3`=22050, `4`=30000, `5`=15000, `6`=32000, `7`=16000 Hz).
- `+0x2D`: root key (MIDI note `0..127`).
