# S-760 OS Next Owner's Manual

**Bootable Disk Image:** `S760NEXT.IMG` (1,474,560 bytes, 1.44 MB HD Floppy / Gotek)

---

## Table of Contents

1. [Chapter 1 — Disk Browser and Media](01-disk-browser-and-media.md)
2. [Chapter 2 — Performance, MIDI Filters, and 4-Bus EQ](02-performance-and-eq.md)
3. [Chapter 3 — Patch, TVF, TVA/LFO, and SMT Editing](03-patch-and-partial-editing.md)
4. [Chapter 4 — Sample Recording, Waveforms, and DSP](04-sample-recording-and-dsp.md)
5. [Chapter 5 — Mixer, System, Utilities, and Shortcuts](05-mixer-and-system-utilities.md)
6. [Chapter 6 — Original S-760 Owner's Manual Parity Matrix](06-original-manual-parity-matrix.md)

---

## 1. Overview

S-760 OS Next is a replacement operating system for the Roland S-760 Digital Sampler. It boots directly from the IC15 Boot EPROM on physical hardware, a Gotek drive, or MAME. It drives the 320x200 OP-760 CRT monitor and the 160x64 graphical SED1335 LCD together. Units without an OP-760 display board get full graphical LCD operation on every screen.

### Hardware Capabilities

- **Multi-Format Storage:** Reads Roland S-760/S-770, Akai S1000 (including `.PRG` multisample keygroups), FAT16/WAV, ISO9660 CD-ROM, and BlueSCSI drives with burst-accelerated PIO transfers.
- **16-Voice / 16-Part Hardware DSP Engine:** Drives the real IC18/IC19 S-760 DSP across 16 multi-timbral parts (`Bank 1–8` / `9–16`), 24 loaded sample slots, 4-layer SMT, `Exc1..16` choke groups, resonant TVF, ADSR envelopes, 8-waveform LFOs, Factory Patch Templates (`A`–`J`), and 4-bus EQ over the full 32 MB Wave RAM.
- **Sample Editor and DSP:** Records stereo ADC audio, edits Root Key (`KEY:`) and Loop Mode (`LOOP:`), trims, loops, auto-slices, processes DSP, and saves to Roland disks.
- **Non-Volatile 93C46 EEPROM Settings:** Saves and auto-loads global System settings and Dark/Light CRT Theme in upper 93C46 EEPROM words (`0x30`–`0x37`) without disturbing IC15 Boot ROM settings.
- **Graphical 160x64 LCD:** Shows waveforms, filter curves, ADSR graphs, 8-channel faders, scrollbars, and 5 inverted softkeys.

---

## 2. Boot and Navigation

### Boot Procedure

1. Copy `S760NEXT.IMG` to a 1.44 MB floppy disk, Gotek USB stick, or MAME floppy path.
2. Connect your SCSI hard drive, BlueSCSI SD card, or sample floppy disk.
3. Turn on the S-760 unit and wait for the IC15 Boot ROM handoff.
4. S-760 OS Next detects `GB-6`, `Mouse`, or `Panel-Only` mode and opens `BROWSER`.

### Quick Jump Overlay (CRT and Graphical LCD)

| CRT Display (640x400) | Graphical LCD (160x64, 2x Scale) |
| :---: | :---: |
| ![OS Next Quick Jump CRT](../screenshots/osnext-quickjump-crt.png) | ![OS Next Quick Jump LCD](../screenshots/osnext-quickjump-lcd.png) |

1. Press `MODE` (or press both Mouse/GB-6 buttons together) to open `QUICK JUMP`.
2. Press the arrow keys to highlight `BROWSER`, `PERFORM`, `PATCH`, `SAMPLE`, `MIXER`, or `SYSTEM`.
3. Press `F1` (or Left Click) to open the selected screen.
4. Press `F2` (or Right Click) to close `QUICK JUMP` without switching screens.

### Control Map

| Control | Function |
| :--- | :--- |
| `MODE` or `L+R` chord | Opens or closes `QUICK JUMP`. |
| `UP` / `DOWN` | Moves focus across rows, tools, channels, or menu items. |
| `LEFT` / `RIGHT` | Switches drives (`HD0`–`FDD`) on `BROWSER`, or switches screens elsewhere. |
| `VALUE` encoder | Changes the selected parameter value or scrolls lists. |
| `F1` or Left Click | Confirms selection, loads item, or runs the focused command. |
| `F2` or Right Click | Cancels `QUICK JUMP` or steps back one folder in `BROWSER`. |
| `F3` | Steps to the next subpage (`P1`..`P4`), auditions on `BROWSER`, or solos on `MIXER`. |
| `Shift + F1` | Opens Patch Quick-Sample mode. |
| `Shift + F2` | Runs instant All-Notes-Off MIDI Panic. |
| `Shift + F3` | Toggles Dark and Light CRT color themes. |
| `Shift + MODE` | Runs the Service Diagnostic self-test. |

### Dark and Light CRT Themes

Press `Shift + F3` from any screen to toggle between Dark and Light CRT themes.

| Dark Theme CRT | Light Theme CRT |
| :---: | :---: |
| ![OS Next Dark Theme](../screenshots/osnext-sample-crt.png) | ![OS Next Light Theme](../screenshots/osnext-light-theme-crt.png) |
