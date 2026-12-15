# Chapter 1 — Disk Browser and Media

[Back to OS Next Manual Index](README.md) | [Next: Chapter 2 — Performance and EQ](02-performance-and-eq.md)

---

## 1. Overview

The `BROWSER` screen mounts SCSI hard drives, BlueSCSI Toolbox folders, CD-ROMs, and floppy disks. It supports non-destructive Append/Merge loading into Wave RAM up to 32 sample slots (`00/32` to `32/32`), accommodating full multi-sample Roland S-760 sample disks (such as 23-sample factory floppies) without truncation.

### Supported Storage Devices and Formats

| Device Slot | Hardware Target | Supported Formats |
| :--- | :--- | :--- |
| `HD0` | SCSI ID 0 Hard Disk | Roland S-760/S-770, Akai S1000, FAT16/WAV |
| `HD1` | SCSI ID 1 / BlueSCSI `HD10/` | BlueSCSI image folders, Roland, Akai, FAT16 |
| `CD2`–`CD4` | SCSI ID 2–4 / BlueSCSI `CD20/` | ISO9660 CD-ROM, Akai S1000 CD, Roland CD |
| `FDD` | Internal Floppy / Gotek | Roland 720 KB DD and 1.44 MB HD disks |

### Sound Data Compatibility and Drive Scan

- **Roland Compatibility & Volume Load:** Reads S-760, S-770, S-750, and SP-700 volumes. `[LOAD ALL VOLUME]` (`VOL`) loads all samples, builds key split zones, and reads Partial TVF/Tune values onto the active Part.
- **Akai S1000 Programs (`PRG`):** Selecting an Akai `PRG` parses its keygroups and loads each referenced sample into Wave RAM. It fills the active part key-zone map (`low_key`..`high_key`) so MIDI notes trigger each zone.
- **Full 32 MB Wave RAM and Sample Rates:** Uncapped 32 MB (`16M` 16-bit words) Wave RAM addressing. Supported rates are 44.1, 48, 32, 22.05, and 24 kHz.
- **SCSI Drive Rescan:** Press `LEFT` or `RIGHT` (or click `HD0`–`FDD` on CRT) to switch drives and rescan the bus.

---

## 2. Browsing a BlueSCSI Folder

When `HD1` detects a BlueSCSI Toolbox folder, `BROWSER` lists all disk images (`.IMG` and `.ISO`) in the folder.

| CRT Display — BlueSCSI Image List | Graphical LCD — BlueSCSI Image List |
| :---: | :---: |
| ![OS Next BlueSCSI CRT](../screenshots/osnext-browser-crt.png) | ![OS Next BlueSCSI LCD](../screenshots/osnext-browser-lcd.png) |

### Select a Device and Open an Image

1. Press `LEFT` or `RIGHT` to highlight `HD0`, `HD1`, `CD2`, `CD3`, `CD4`, or `FDD`.
2. Press `UP` or `DOWN` to highlight a disk image (for example `01_CLAV_D6.IMG` or `02_ACOUSTIC.IMG`).
3. Press `F1` (`OK`) to mount the image and scan its filesystem.

---

## 3. Browsing Roland, Akai, and WAV Contents

After you mount a Roland disk image, `BROWSER` shows each sample entry with a `ROL` tag and total count (`1/18`). On the graphical LCD, the right edge shows a live vertical scrollbar and the inverted bar tracks the focused file.

| CRT Display — Mounted Roland Volume | Graphical LCD — Mounted Roland Volume |
| :---: | :---: |
| ![OS Next Roland Disk CRT](../screenshots/osnext-browser-disk-crt.png) | ![OS Next Roland Disk LCD](../screenshots/osnext-browser-disk-lcd.png) |

### Audition, Page, Convert Load, and Auto-Assign to Active Part

1. Press `UP` or `DOWN` (or click `PG-` / `PG+` on row 21) to highlight a sample, Akai `PRG`, or `.WAV` file.
2. Press `F3` (`AUD`) to preview the sample before loading.
3. Click a row with a Mouse/GB-6 (or press `F1` `OK`) to load the sample into Wave RAM. A yellow `>>> LOADING... <<<` banner shows during PIO transfer. OS Next converts Akai and `.WAV` files during load.
4. OS Next assigns each loaded sample to the active Part at load time. You can play it over MIDI and edit it on `PATCH` and `SAMPLE`.
5. Press `F2` (`BACK`) or Right-click to return to the parent BlueSCSI image list.
6. To remove the last loaded sample after audition, open `SYSTEM` (`P2/2`) and run `5: Delete Last Sample`.

| CRT Display — Sample Appended to Wave RAM | Graphical LCD — Sample Appended |
| :---: | :---: |
| ![OS Next Sample Loaded CRT](../screenshots/osnext-browser-loaded-crt.png) | ![OS Next Sample Loaded LCD](../screenshots/osnext-browser-loaded-lcd.png) |
