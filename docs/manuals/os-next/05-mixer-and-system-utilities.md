# Chapter 5 — Mixer, System, Utilities, and Shortcuts

[Previous: Chapter 4 — Sample Recording and DSP](04-sample-recording-and-dsp.md) | [Index](README.md) | [Next: Chapter 6 — Original Manual Parity Matrix](06-original-manual-parity-matrix.md)

---

## 1. Sixteen-Channel Numeric Mixer (`MIXER`)

The `MIXER` screen presents a fast 16-channel numeric console table (`BNK:1-8` for `P1`–`P8` and `BNK:9-16` for `P9`–`P16`) with **Level (`LVL` `0..127`)**, **Pan (`PAN` `L64..C..R63`)**, **Stereo Output Bus (`BUS` `B1`–`B4`)**, and **Output Mute (`OUT` `ON`/`MUTE`)** on CRT, alongside 8-channel vertical faders with Mute (`M`) and Solo (`S`) badges on the 160x64 LCD. Click `BNK:1-8` / `BNK:9-16` on row 3 (or scroll past `P8` with `DOWN`) to switch banks.

| CRT Display — 8-Channel Mixer | Graphical LCD — 8-Channel Mixer |
| :---: | :---: |
| ![OS Next Mixer CRT](../screenshots/osnext-mixer-crt.png) | ![OS Next Mixer LCD](../screenshots/osnext-mixer-lcd.png) |

### Mix Parts Live

1. **Mouse / GB-6:** Click any cell in the `LVL` or `PAN` rows (`Left = -1`, `Right = +1`, `Left-drag = sweep`), click any `BUS` cell to cycle `B1`–`B4`, or click any `OUT` cell to toggle `ON`/`MUTE`.
2. **Rack Panel:** Press `UP` or `DOWN` to step across `LVL` (`P1..P8`), `PAN` (`P1..P8`), and `BUS` (`P1..P8`), then turn `VALUE` to edit.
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
   - `SYSEX DUMP` (row 22): transmits a Roland S-760 DT1 System/Performance SysEx dump (`F0 41 <ID> 57 12 ... F7`) over MIDI OUT and displays live `TX:` / `RX:` SysEx & MIDI SDS packet counters.
3. Press `F1` (or click `SYSEX DUMP`) to run the highlighted command.

---

## 4. Hardware Clock, IC30 Digital Booster, MIDI Thru, and Roland Disk Maintenance (`SYSTEM` — Subpage P3/3)

Subpage `P3/3` exposes the remaining hardware-level Roland S-760 System and Disk parameters, all persisted automatically into 93C46 EEPROM (`SAVE EEPROM`):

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

- **Non-Volatile 93C46 EEPROM Persistence:** Click `SAVE EEPROM` (or press `DOWN` to `SAVE EEPROM` and press `F1`) on `SYSTEM P1/3` to persist Master Tune, Master Out Level, Preamp Gain, Control MIDI Ch, SysEx Device ID, LCD Contrast, Mouse Sensitivity, SysEx RX Enable, Dark/Light CRT Theme, Master Freq, Digital Boost, Initial Drive, Preview Mode, Output Focus, and MIDI Thru across power cycles. Click `RELOAD` to restore saved values at any time. IC15 Boot ROM settings (`GB-6`, `Mouse`, `Panel-Only`) remain untouched in lower EEPROM words.
- **MIDI SysEx (DT1) & Sample Dump Standard (SDS):** Set `SysEx Device ID` (`17..32`) on `SYSTEM P1/3`. OS Next receives Roland S-760 DT1 parameter frames and Universal Non-Realtime MIDI SDS (`7E`) packets automatically, and transmits System/Performance dumps via `SYSEX DUMP` on `SYSTEM P2/3`. Save individual samples to Roland disks or export `.WAV` files to FAT16 drives with `SAMPLE P1/3` `SAVE`.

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
