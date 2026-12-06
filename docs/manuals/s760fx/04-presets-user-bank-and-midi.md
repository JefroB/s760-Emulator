# Chapter 4 — Factory Presets, User Bank U01–U16, and MIDI Map

[Previous: Chapter 3 — Time FX and Lo-Fi](03-time-fx-freeze-and-lofi.md) | [Index](README.md)

---

## 1. Page 4 Overview (`4:SYS`)

Page 4 loads factory presets, manages 16 CRC32 User Preset Slots (`U01–U16`) on Floppy or SCSI ID 1, persists studio config in onboard **93C46 EEPROM (`0x28..0x2C`)**, configures **IC30 4-Bus Multi-Out (`OUTBUS: 1/2..7/8`)** and **IC30 Hardware 2-Band Shelving EQ (`LOW EQ:` / `HI EQ:` `-12..+12 dB`)**, sets the MIDI channel, and toggles Master Bypass (`[BYP]`). On the 160x64 graphical LCD, the right box shows a 4x4 grid of all 16 user slots with the active slot highlighted.

| CRT Display — Page 4 SYS (Floppy U01) | Graphical LCD — Page 4 SYS (Slot Grid) |
| :---: | :---: |
| ![S-760FX Page 4 SYS CRT](../screenshots/s760fx-page4-sys-crt.png) | ![S-760FX Page 4 SYS LCD](../screenshots/s760fx-page4-sys-lcd.png) |

---

## 2. Saving and Recalling User Slots (`U01–U16`)

You can switch storage destination between `FLOPPY` and `SCSI1` at any time.

| CRT Display — User Slot U05 on SCSI ID 1 | Graphical LCD — Slot U05 Highlighted |
| :---: | :---: |
| ![S-760FX Page 4 SCSI CRT](../screenshots/s760fx-page4-sys-scsi-crt.png) | ![S-760FX Page 4 SCSI LCD](../screenshots/s760fx-page4-sys-scsi-lcd.png) |

### Save a Preset to Floppy or SCSI ID 1

1. Press `F4` to open Page 4 (`4:SYS`).
2. Highlight `USER SLOT` and select a target slot (`U01` to `U16`).
3. Highlight `STORAGE` and select `FLOPPY` or `SCSI1`.
4. Press `F5` (`SAVE`) or trigger `SAVE SLOT`.
5. Wait for the top-right status badge to flash `[SAV]`.

### Recall a Saved User Slot

1. Highlight `USER SLOT` and select the saved slot (`U01` to `U16`).
2. Highlight `LOAD SLOT` and press `RIGHT` or Left Click.
3. Wait for the top-right status badge to flash `[LOD]`.

---

## 3. Complete MIDI Control Map

S-760FX responds on the configured `MIDI CH` (`1..16` or `OMNI`) and locks LFO sync to incoming MIDI Clock (`0xF8`).

| MIDI Message | Target Parameter | Notes |
| :--- | :--- | :--- |
| `Note On` / `Note Off` | ADSR Trigger + MIDI Gate + Keytrack | Opens VCA when `GATE = MIDI`. |
| `CC 1` (Mod Wheel) | `LFO->CUT` depth | Live filter modulation. |
| `CC 7` (Volume) | Main output `LEVEL` | `0..127`. |
| `CC 71` (Resonance) | TVF `RESO` | `0..127`. |
| `CC 74` (Brightness) | TVF `CUTOFF` | `0..127`. |
| `CC 91` / `CC 93` | `DLYMX` / `CHORUS` depth | Realtime wet FX mix. |
| `CC 16` / `CC 17` | IC30 `LOW EQ` / `HI EQ` | `-12..+12 dB` hardware shelving EQ on active output bus. |
| `CC 18` | IC30 `OUTBUS` | Routes stereo FX pair to `1/2`, `3/4`, `5/6`, or `7/8`. |
| `MIDI Clock (0xF8)` | LFO Tempo PLL | Active when `SYNC` is `1/1` to `1/16`. |
