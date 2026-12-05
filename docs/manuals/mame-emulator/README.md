# Roland S-760 MAME Emulator and Standalone Manual

**Emulated Hardware:** S80C196KB CPU (16,000,000 Hz), IC15 EPROM, RF5C16A VDP, SED1335 LCD, IC29 DSP, MB89352A SCSI

---

## Table of Contents

1. [Chapter 1 — Installation and Firmware Setup](01-installation-and-firmware.md)
2. [Chapter 2 — Standalone UI, Media, BlueSCSI, and Sessions](02-standalone-operation-and-media.md)
3. [Chapter 3 — Direct MAME CLI, IC15 Setup, and OS 2.24 Reference](03-native-mame-cli-and-os224.md)

---

## 1. Overview

The Roland S-760 MAME emulator runs original OS 2.24, S-760 OS Next, and S-760FX on Windows. The emulator clocks the S80C196KB CPU at 16,000,000 Hz to match physical hardware execution speed. You can run it with the full `S760Studio.exe` desktop UI or directly through `mames760.exe`.

### Full Standalone Emulator UI

![S-760 Standalone Emulator Full UI](../screenshots/emulator-standalone-full-ui.png)

The standalone window shows four integrated panels:

- **OP-760 Color Monitor:** Renders live 640x400 CRT video with direct mouse click and drag input.
- **S-760 Rack Front Panel:** Shows the 160x64 SED1335 LCD, softkeys `F1`–`F6`, `MODE`, `MENU`, `EXIT`, `VALUE`, and cursors.
- **Gotek OLED Drive Panel:** Browses and mounts sample floppies from `roms/FDD/` with **Up**, **Down**, and **Select**.
- **Virtual Keyboard:** Sends live MIDI notes to the active S-760 channel.
- **Settings Gear Button (Top Right):** Opens firmware, audio, MIDI, session, and disk-export controls.
