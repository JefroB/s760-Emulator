# Chapter 1 — Installation and Firmware Setup

[Back to MAME Emulator Manual Index](README.md) | [Next: Chapter 2 — Standalone Operation](02-standalone-operation-and-media.md)

---

## 1. Prerequisites and Required Firmware

The emulator package ships with empty firmware folders. You must supply your own dumped Roland IC15 Boot EPROM and OS disk image.

| File Type | Exact Size | Folder |
| :--- | :--- | :--- |
| IC15 Boot EPROM (`.BIN`) | `32,768` bytes (32 KB) | `roms/BOOT/` |
| System OS Disk (`.IMG` / `.OUT`) | `1,474,560` bytes (1.44 MB) | `roms/System/` |
| Sample Floppy Images (`.IMG`) | `737,280` or `1,474,560` bytes | `roms/FDD/` |

---

## 2. Install `S760Studio.exe`

1. Verify the release ZIP checksum before extraction.
2. Right-click the ZIP file in File Explorer, select **Properties**, check **Unblock**, and click **Apply**.
3. Extract the archive into a new folder and keep all application files together.
4. Install the Windows x64 Visual C++ runtime and WebView2 runtime if they are absent.
5. Copy your 32 KB IC15 boot ROM into `roms/BOOT/`.
6. Copy `S760224.IMG`, `S760NEXT.IMG`, or `S760FX.IMG` into `roms/System/`.
7. Copy your Roland sample floppy images into `roms/FDD/`.
8. Double-click `S760Studio.exe` to start the emulator.

---

## 3. IC15 Boot ROM Power-On Setup

Holding `MODE` at power-on opens the IC15 Boot ROM controller setup menu.

| IC15 Setup Menu CRT | IC15 Setup Menu LCD |
| :---: | :---: |
| ![IC15 Setup CRT](../screenshots/mame-ic15-setup-crt.png) | ![IC15 Setup LCD](../screenshots/mame-ic15-setup-lcd.png) |

1. Hold `MODE` while starting the emulator to enter the IC15 Mode menu.
2. Select `Mouse + CRT`, `GB-6 + CRT`, or `Panel Only` (LCD only, no OP-760 board).
3. Save the EEPROM configuration and reboot into your OS disk.
