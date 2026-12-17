# Chapter 4 — Factory Presets, User Bank U01–U16, and MIDI Map

[Previous: Chapter 3 — Time FX and Lo-Fi](03-time-fx-freeze-and-lofi.md) | [Index](README.md)

---

## 1. Page 4 Overview (`4:SYS`)

Page 4 loads factory presets and manages 16 CRC32 User Preset Slots (`U01–U16`) on Floppy or SCSI ID 1. Page 4 also controls **IC30 4-Bus Multi-Out (`OUTBUS`)**, **IC30 2-Band EQ (`LOW EQ` / `HI EQ`)**, MIDI channel (`MIDICH`), Keytrack (`KEYTRK`), and Master Bypass (`BYPASS`). S-760FX stores these system settings in **93C46 EEPROM (`0x28..0x2C`)**. On the 160x64 graphical LCD, the right panel shows a 4x4 grid of all 16 user slots.

| CRT Display — Page 4 (`4:SYS`) | Graphical LCD — Page 4 (`4:SYS`) |
| :---: | :---: |
| ![S-760FX Page 4 SYS CRT](../screenshots/s760fx-page4-sys-crt.png) | ![S-760FX Page 4 SYS LCD](../screenshots/s760fx-page4-sys-lcd.png) |

---

## 2. Save and Recall User Slots (`U01–U16`)

You can switch the storage target between `FLOPPY` and `SCSI1` at any time.

### Save a Preset to Floppy or SCSI ID 1

1. Press `F4` to open Page 4 (`4:SYS`).
2. Select `USER` and choose a target slot (`U01` to `U16`).
3. Select `MEDIA` and choose `FLOPPY` or `SCSI1`.
4. Press `F5` (`SAVE`) or select `[ SAVE SLOT ]`.
5. Confirm that the top-right status badge shows `[SAV]`.

### Recall a Saved User Slot

1. Press `F4` to open Page 4 (`4:SYS`).
2. Select `USER` and choose the saved slot (`U01` to `U16`).
3. Select `[ LOAD SLOT ]` and press `RIGHT` or click the left mouse button.
4. Confirm that the top-right status badge shows `[LOD]`.

---

## 3. MIDI Control Map and 2-Way Roland SysEx

S-760FX listens on the selected `MIDICH` (`1..16` or `OMNI`). It locks LFO tempo sync to incoming MIDI Clock (`0xF8`). S-760FX also supports 2-way Roland SysEx (`DT1`, `RQ1`, live UI telemetry, and `0x40` remote commands).

### MIDI Channel Messages and CC Map

| MIDI Message | Target Parameter | Value Range / Notes |
| :--- | :--- | :--- |
| `Note On` / `Note Off` | ADSR Trigger, MIDI Gate, Keytrack | Opens VCA when `GATE = MIDI`. |
| `Program Change 0`–`3` | Factory Preset `1`–`4` | Loads the selected factory preset. |
| `Program Change 4`–`19` | User Preset Slot `U01`–`U16` | Selects and loads user slot (`PC - 4`) from active media. |
| `CC 1` / `CC 23` | `LFO->CUT` Depth | `CC 1`: `0..63`; `CC 23`: signed `-63..+63` (`val - 64`). |
| `CC 7` / `CC 10` | Main Output `LEVEL` / `PAN` | `0..127` / `-64..+63`. |
| `CC 16` / `CC 17` / `CC 18` | IC30 `LOW EQ` / `HI EQ` / `OUTBUS` | `-12..+12 dB` / `-12..+12 dB` / `1/2`, `3/4`, `5/6`, `7/8`. |
| `CC 21` / `CC 76` / `CC 22` | `LFO WAVE` / `LFO RATE` / `LFO SYNC` | `0..4` / `1..127` / `0..5` (`FREE`..`1/16`). |
| `CC 24` / `CC 25` | `LFO->RES` / `LFO->LVL` Depth | `-63..+63` (`val - 64`). |
| `CC 26` / `CC 27` | `ENV->CUT` / `ENV->RES` Depth | `-63..+63` (`val - 64`). |
| `CC 28` / `CC 91` | `DLY MS` / `DLY MIX` | `0..127` (`4 ms` steps) / `0..127`. |
| `CC 93` / `CC 29` | `CHORUS` Depth / Rate | `0..63` / `1..127`. |
| `CC 30` / `CC 31` | Granular `FREEZE` / `IC20` Decimation | `0..6` (`OFF`..`512F`) / `1..16X`. |
| `CC 65` / `CC 70` | `GATE` Mode / `TVF MODE` | `<64` THRU, `>=64` MIDI / `0=LPF, 1=BPF, 2=HPF, 3=BYP`. |
| `CC 74` / `CC 71` | TVF `CUTOFF` / `RESO` | `0..127`. |
| `CC 73` / `CC 75` / `CC 79` / `CC 72` | ADSR `ATK` / `DEC` / `SUS` / `REL` | `0..127`. |
| `CC 82` | `HW CLK` | `0=44.1K`, `1=48.0K`, `2=32.0K`. |
| `CC 83` / `CC 84` | `KEYTRK` / Master `BYPASS` | `0..127` / `<64` ACTIVE, `>=64` BYPASS. |
| `CC 120` / `CC 123` | All Sound Off / All Notes Off | Releases envelopes and clears held notes. |
| `MIDI Clock (0xF8)` / `Start (0xFA)` | LFO Tempo PLL / Phase Reset | Active when `SYNC` is `1/1` to `1/16`. |

### 2-Way Roland SysEx (`DT1` `0x12` and `RQ1` `0x11`)

- **Frame Format:** `F0 41 <dev> 57 <cmd> <ah> <al> <data_or_len...> <csum> F7`. `<dev>` defaults to `0x10` (Device ID 17) or `0x7F` (broadcast). `<csum> = (128 - (sum(ah..last) & 0x7F)) & 0x7F`.
- **Live UI Telemetry:** Front-panel, Mouse, and GB-6 edits send 10-byte checksummed `DT1` packets when `sysex_tx_echo = 1`. Incoming MIDI and SysEx writes do not echo back.
- **Full Companion Sync (`RQ1`):** Send `F0 41 <dev> 57 11 7F 00 01 00 F7` to request two checksummed `DT1` frames: `0x00` (24-byte system snapshot) and `0x01` (all 32 FX parameters).

| `ah` | Scope | `al` Offsets (7-bit `0..127`) |
| :---: | :--- | :--- |
| `0x00` | System, State, and Telemetry | *(R/W)* `00` Factory Preset (`0..3`), `01` User Slot (`0..15`), `02` Storage (`0=FDD, 1=SCSI1`), `03` Bypass (`0/1`), `04` MIDI Ch (`0..16`), `05` SysEx Echo (`0/1`), `06` Device ID (`17..32`), `07` Pan (`+64`). *(RO)* `08` UI Page (`0..3`), `09` Selected Param (`0..37`), `0A` Controller (`0=Panel, 1=Mouse, 2=GB6`), `0B` HW Clock (`0..2`), `0C` Eff Cutoff, `0D` Eff Reso, `0E` Eff Level, `0F` LFO Vis (`+64`), `10` Env Vis, `11` Audio Peak Vis, `12` Held Notes, `13` Last Note, `14` Last Vel, `15` Freeze Mode (`0..6`), `16` OS Identity (`0x01` = S-760FX), `17` Persistence Ops Counter. |
| `0x01` | FX Engine Params (R/W) | `00..1F` maps 1:1 to `FX_P_MODE`..`FX_P_EQ_HIGH` (single or 32-byte bulk `DT1`/`RQ1`; signed depths use `+64`, EQ uses `+12`). |
| `0x40` | Remote Commands (WO) | `00` Set UI Page (`0..3`), `01` Set Selected Param (`0..37`), `02` Adjust Selected Param (`val - 64`), `03` Load Factory Preset (`0..3`), `04` Load User Slot (`0..15`), `05` Save User Slot (`0..15`), `06` Audition Note-On (`val` = note), `07` Audition Note-Off (`val` = note), `08` Action (`1`=Toggle Bypass, `2`=Toggle Storage, `3`=Save EEPROM, `4`=Force Redraw, `5`=Reset LFO Phase). |
