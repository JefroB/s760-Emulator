# Chapter 5 — Mixer, System, Utilities, and Shortcuts

[Previous: Chapter 4 — Sample Recording and DSP](04-sample-recording-and-dsp.md) | [Index](README.md) | [Next: Chapter 6 — Original Manual Parity Matrix](06-original-manual-parity-matrix.md)

---

## 1. Sixteen-Channel Numeric Mixer (`MIXER`)

The `MIXER` screen shows a 16-channel numeric console (`BNK:1-8` and `BNK:9-16`) with **Level (`LVL`)**, **Pan (`PAN`)**, **Bus (`BUS`)**, and **Mute (`OUT`)** on CRT. The 160x64 LCD shows 8 vertical faders with Mute (`M`) and Solo (`S`) badges. Click `BNK:1-8` / `BNK:9-16` on row 3 (or scroll past `P8` with `DOWN`) to switch banks.

| CRT Display — 8-Channel Mixer | Graphical LCD — 8-Channel Mixer |
| :---: | :---: |
| ![OS Next Mixer CRT](../screenshots/osnext-mixer-crt.png) | ![OS Next Mixer LCD](../screenshots/osnext-mixer-lcd.png) |

### Mix Parts Live

1. **Mouse / GB-6:** Click any `LVL` or `PAN` cell (`Left = -1`, `Right = +1`, `Left-drag = sweep`). Click `BUS` to cycle `B1`–`B4`, or click `OUT` to toggle `ON`/`MUTE`.
2. **Rack Panel:** Press `UP` or `DOWN` to step across `LVL`, `PAN`, and `BUS`. Turn `VALUE` to edit.
3. Press `F1` to toggle Mute (`M`) and `F3` to toggle Solo (`S`) on the focused channel.

---

## 2. System and Live MIDI Monitor (`SYSTEM` — Subpage P1/3)

Subpage `P1/3` configures global sampler parameters and shows a live 31,250 baud MIDI event monitor.

| CRT Display — System P1/3 (MIDI Monitor) | Graphical LCD — System P1/3 |
| :---: | :---: |
| ![OS Next System P1 CRT](../screenshots/osnext-system-crt.png) | ![OS Next System P1 LCD](../screenshots/osnext-system-lcd.png) |

### System P1/3 Parameters

| Parameter | Range / Action |
| :--- | :--- |
| `Theme [F1]` | Switches between Dark and Light CRT color palettes. |
| `CC Learn` | Arms MIDI CC Learn for the next incoming MIDI controller. |
| `Tune` | Sets Master Tune (`415.3 Hz` to `466.2 Hz`, default `440.0 Hz`). |
| `OutLvl` | Sets Master Output Level (`0..127`). |
| `Preamp Gain` | Sets stereo ADC input preamp gain (`0..127`). |
| `Control Ch` | Sets the MIDI Control Channel (`1..16`) for remote EQ and CC messages. |
| `SysEx Device ID` | Sets the Roland SysEx Device ID (`17..32`) for MIDI Volume and Sample Dump. |
| `LCD Contrast` | Adjusts the 160x64 SED1335 graphical LCD contrast (`0..15`). |
| `SAVE EEPROM` | Writes all global System settings and Dark/Light CRT Theme to the onboard 93C46 Microwire EEPROM (upper words `0x30`–`0x37`, leaving IC15 Boot ROM words `0x00`–`0x1F` untouched). |
| `RELOAD` | Restores saved settings immediately from the 93C46 EEPROM. Settings are also auto-loaded automatically at power-on boot. |
| `MIDI:` Counter | Shows incoming 31,250-baud MIDI message count in real time (`MIDI:0`..). |

---

## 3. Utilities, Mark/Jump Bookmarks, and Diagnostics (`SYSTEM` — Subpage P2/3)

Subpage `P2/3` holds disk formatting, memory defragmentation, Mark/Jump rapid navigation bookmarks (`01..10`), write protection, and the hardware service self-test.

| CRT Display — System P2/3 (Utilities) | Graphical LCD — System P2/3 |
| :---: | :---: |
| ![OS Next System P2 CRT](../screenshots/osnext-system-p2-crt.png) | ![OS Next System P2 LCD](../screenshots/osnext-system-p2-lcd.png) |

### Run a Utility Command

1. Press `F3` on `SYSTEM` until the badge shows `P2/3`.
2. Press `UP` or `DOWN` to highlight a utility item:
   - `Mark Slot [F1/VAL]` and `Jump To Mark [F1]` (10 rapid screen/part bookmarks).
   - `1: Init Performance` (resets all 16 parts to factory defaults).
   - `2: Defrag Wave RAM` (compacts free sample memory).
   - `3: Format Roland Disk` (writes a clean Roland S-760 volume header).
   - `4: Write Protect` (blocks destructive disk writes when `ON`).
   - `5: Delete Last Sample` (frees the highest loaded Wave RAM slot).
   - `6: Service Self-Test` (runs CPU, RAM, SCSI, and synth diagnostic checks).
   - `SYSEX DUMP` (row 22): transmits a Roland DT1 System/Performance SysEx dump over MIDI OUT. It shows live `TX:` / `RX:` SysEx and MIDI SDS packet counts.
3. Press `F1` (or click `SYSEX DUMP`) to run the highlighted command.

---

## 4. Hardware Clock, IC30 Digital Booster, MIDI Thru, and Roland Disk Maintenance (`SYSTEM` — Subpage P3/3)

Subpage `P3/3` exposes the hardware-level Roland S-760 System and Disk parameters. Use `SAVE EEPROM` on `SYSTEM P1/3` to save them in 93C46 EEPROM:

| CRT Display — System P3/3 (HW Clk / SCSI / Disk) | Graphical LCD — System P3/3 |
| :---: | :---: |
| ![OS Next System P3 CRT](../screenshots/osnext-system-p3-crt.png) | ![OS Next System P3 LCD](../screenshots/osnext-system-p3-lcd.png) |

| Parameter | Range / Hardware Effect |
| :--- | :--- |
| `Master Freq` | Switches the hardware IC18 audio master clock (`44.1 kHz`, `48.0 kHz`, `32.0 kHz`) via `__s760_audio_clock()`. |
| `Digital Boost` | Programs all 8 IC30 (`TC24SC220AF-007`) output gain coefficient slots live (`-6 dB`, `0 dB`, `+6 dB`, `+12 dB`). |
| `Initial Drive` | Selects the default boot SCSI/floppy drive (`HD0`–`FDD`) persisted in 93C46 EEPROM. |
| `Preview Mode` | Switches `PATCH P3/4` audition playback between `SINGLE` note and `CHORD` (3-note major triad). |
| `Output Focus` | Switches MIDI input routing between `PERFORM` (per-part MIDI channels) and `OMNI SOLO` (active part responds to all channels). |
| `MIDI Thru` | Enables/disables live software MIDI IN -> MIDI OUT forwarding (`OFF`/`ON`). |
| `Save Roland Ptch` | Commits the active Part's TVF/Tune/Envelope Partial parameters back to the mounted Roland S-760 disk (`s760_roland_update_partial`). |
| `Disk Del Sample` | Deletes the active sample entry from the mounted Roland S-760 disk (`s760_roland_delete_sample`, respects `Write Protect`). |

### System Parameters, 93C46 EEPROM Persistence, and MIDI SysEx / SDS

- **Non-Volatile 93C46 EEPROM Persistence:** Click `SAVE EEPROM` (or focus it and press `F1`) on `SYSTEM P1/3`. This saves all `P1/3` and `P3/3` global settings and CRT Theme across power cycles. Click `RELOAD` to restore saved values. IC15 Boot ROM settings stay untouched in lower EEPROM words.
- **MIDI SysEx (DT1) & Sample Dump (SDS):** Set `SysEx Device ID` (`17..32`) on `SYSTEM P1/3`. OS Next receives Roland DT1 frames and MIDI SDS (`7E`) packets on MIDI IN. Transmit dumps with `SYSEX DUMP` on `SYSTEM P2/3`, or save samples/WAV files with `SAMPLE P1/3` `SAVE`.

---

## 5. Service Diagnostic Self-Test (`Shift + MODE`)

Press `Shift + MODE` (or run `6: Service Self-Test` on `SYSTEM P2/3`) to verify CPU, Wave RAM, SCSI, and synth health. The bottom status bar reports `Service Diag: OK` when all checks pass.

| Service Self-Test CRT | Service Self-Test LCD |
| :---: | :---: |
| ![OS Next Service Diag CRT](../screenshots/osnext-service-diag-crt.png) | ![OS Next Service Diag LCD](../screenshots/osnext-service-diag-lcd.png) |

---

## 6. Light Theme and Hidden Hardware Shortcuts

Press `Shift + F3` to toggle between Dark and Light CRT palettes. The monochrome 160x64 LCD stays unchanged.

| Dark Theme CRT | Light Theme CRT (`Shift + F3`) |
| :---: | :---: |
| ![OS Next Dark Theme CRT](../screenshots/osnext-system-crt.png) | ![OS Next Light Theme CRT](../screenshots/osnext-light-theme-crt.png) |

| Shortcut | Function |
| :--- | :--- |
| `Shift + F1` | Opens Patch Quick-Sample mode. |
| `Shift + F2` | Executes instant All-Notes-Off MIDI Panic across all 16 active voices. |
| `Shift + F3` | Toggles Dark and Light CRT themes immediately. |
| `Shift + MODE` | Triggers the hidden Service Diagnostic self-test. |
| `L + R` pointer buttons | Opens `QUICK JUMP` from any screen with a Mouse or GB-6. |

---

## 7. Full MIDI CC Control and 2-Way Roland SysEx Protocol

OS Next provides complete per-part MIDI CC automation and a **2-way Roland S-760 SysEx protocol** (`F0 41 <dev> 57 <cmd> ... <csum> F7`) so DAWs and companion apps can both control and mirror the sampler in real time.

### Complete Per-Part MIDI CC Map

| CC | Parameter | Range / Mapping |
| :---: | :--- | :--- |
| `1` | Mod Wheel Depth | `0..127` (gated by `RX Mod Wheel`) |
| `7` / `10` | Part Level / Pan | `0..127` / `0..127` (`-64..+63`) |
| `16` / `17` | 4-Bus EQ Low / High Gain | `0..127` (`-12..+12 dB`) |
| `18` / `19` | EQ Bus Select / EQ Bypass | `0..3` / `>=64` |
| `70` | TVF Mode | `0..31` LPF, `32..63` BPF, `64..95` HPF, `96..127` BYP |
| `71` / `74` | TVF Resonance / Cutoff | `0..127` |
| `72` / `73` / `75` / `76` | TVA Release / Attack / Decay / Sustain | `0..127` |
| `77` / `78` | LFO Rate / Waveform | `1..127` / `0..7` |
| `79` / `80` / `81` | TVF Env Depth / Attack / Key Follow | `-63..+63` / `0..127` / `-100..+100` |
| `82` / `83` | LFO TVF Depth / LFO Pitch Depth | `-63..+63` |
| `84` / `85` | Analog Feel / Vel Crossfade | `0..127` / `0..64` |
| `86` / `87` | Coarse Tune / Fine Tune | `-24..+24` / `-50..+50` |
| `88` / `89` / `90` | Choke Group / Key Assign / Sample Slot | `0..16` / `0..2` / `0..31` |
| `91` / `92` / `93` | Output Bus / Mute / Solo | `0..3` / `>=64` / `>=64` |
| `102`–`105` | SMT Layer 1–4 `VelHi` | `0` = OFF, `1..127` |
| `106`–`109` | SMT Layer 1–4 Source Slot | `0..31` |
| `120` / `123` | All Sound Off / All Notes Off | Stops active voices on channel |

### 2-Way Roland SysEx (`DT1` `0x12` & `RQ1` `0x11`) Address Map

- **Frame Format:** `F0 41 <dev> 57 <cmd> <ah> <al> <data_or_len...> <csum> F7`, where `<csum> = (128 - (sum(ah..last) & 0x7F)) & 0x7F`.
- **Live Telemetry (Sampler -> App):** Front-panel, Mouse, and GB-6 edits emit 10-byte `DT1` packets automatically (`sysex_tx_echo = 1`, toggleable via `DT1 00 09 00/01`). Incoming MIDI/SysEx writes never echo back, preventing feedback loops.
- **Full Companion Sync (`RQ1`):** Send `F0 41 <dev> 57 11 7F 00 01 00 F7` to stream checksummed `DT1` snapshots of System state (`0x00`), the active Part (`0x01..0x10`), all 4 EQ buses (`0x20..0x23`), and every loaded Sample/Keymap slot (`0x30..0x3F` for slots `0..15`, `0x50..0x5F` for slots `16..31`).

| `ah` | Scope | `al` Offsets (7-bit `0..127`) |
| :---: | :--- | :--- |
| `0x00` | System, UI & Storage Telemetry | `00` Selected Part, `01` Master Out, `02/03` Tune Hi/Lo, `04` Preamp, `05` LCD Contrast, `06` HW Clock, `07` Digital Boost, `08` MIDI Thru, `09` SysEx Echo, `0A/0B` Screen/Subpage, `0C` Active Voices, `0D` Loaded Samples (`0..32`), `0E` Focus Idx, `0F` Active Sample (`0..31`), `10` Slice Sens, `11` Slice Count, `12` Active Dev, `13` Mounted FS, `14` Item Count, `15` Service Diag Mask |
| `0x01`–`0x10` | Part `1`–`16` (`ah - 1`) | `00` Cutoff, `01` Reso, `02` TVF Mode, `03` TVF Env, `04` TVF Atk, `05` TVF KF, `06..09` TVA ADSR, `0A` Level, `0B` Pan, `0C` Mute, `0D` Solo, `0E` Out Bus, `0F` MIDI Ch, `10/11` Key Lo/Hi, `12` Key Assign, `13..15` Coarse/Fine/Oct, `16` Choke, `17` Bend, `18..1B` LFO Wave/Rate/TVF/Pitch, `1C` Feel, `1D` Vel XFade, `1E` Vel Curve, `1F` Sample Slot (`0..31`), `20..23` SMT Src 1–4 (`0..31`), `24..27` SMT VelHi 1–4 |
| `0x20`–`0x23` | 4-Bus EQ (`ah - 0x20`) | `00` Low Gain (`+12`), `01` High Gain (`+12`), `02` Bypass, `03` Q Factor |
| `0x30`–`0x3F` | Loaded Sample `0..15` (`ah - 0x30`, R/W) | `00` Root Key, `01` Key Low, `02` Key High, `03` Set Group (`0..32`), `04` Loop Mode, `05` Stereo |
| `0x40` | Remote Automation Commands (WO) | `00` Screen (`0..5`), `01` Subpage (`0..4`), `02` Focus Idx, `03` Select Part, `04` Select Sample (`0..31`), `05` Set Slice Sens (`1..100`) + Re-Slice, `06` Run `Slice->Keys` (`start_key`), `07` Action (`1`=Slice, `2`=Snap, `3`=Norm, `4`=Trim, `5`=Defrag, `6`=Diag, `7`=InitPerf, `8`=Panic, `9`=Theme), `08` Mount Drive (`0..5`), `09` Open Item (`0..126`, `127`=Back) |
| `0x50`–`0x5F` | Loaded Sample `16..31` (`16 + ah - 0x50`, R/W) | Same `al` layout as `0x30`–`0x3F` (`00` Root Key .. `05` Stereo) |
