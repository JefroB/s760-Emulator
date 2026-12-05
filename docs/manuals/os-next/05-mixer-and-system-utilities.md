# Chapter 5 — Mixer, System, Utilities, and Shortcuts

[Previous: Chapter 4 — Sample Recording and DSP](04-sample-recording-and-dsp.md) | [Index](README.md) | [Next: Chapter 6 — Original Manual Parity Matrix](06-original-manual-parity-matrix.md)

---

## 1. Eight-Channel Mixer (`MIXER`)

The `MIXER` screen shows all 8 parts as vertical faders with Mute (`M`) and Solo (`S`) badges on CRT and LCD.

| CRT Display — 8-Channel Mixer | Graphical LCD — 8-Channel Mixer |
| :---: | :---: |
| ![OS Next Mixer CRT](../screenshots/osnext-mixer-crt.png) | ![OS Next Mixer LCD](../screenshots/osnext-mixer-lcd.png) |

### Mix Parts Live

1. Press `UP` or `DOWN` to focus channel `1` to `8`.
2. Turn the `VALUE` encoder to set channel level (`0..127`).
3. Press `F1` to toggle Mute (`M`) on the focused channel.
4. Press `F3` to toggle Solo (`S`) on the focused channel.

---

## 2. System and Live MIDI Monitor (`SYSTEM` — Subpage P1/2)

Subpage `P1/2` configures global sampler parameters and shows a live 31,250 baud MIDI event monitor.

| CRT Display — System P1/2 (MIDI Monitor) | Graphical LCD — System P1/2 |
| :---: | :---: |
| ![OS Next System P1 CRT](../screenshots/osnext-system-crt.png) | ![OS Next System P1 LCD](../screenshots/osnext-system-lcd.png) |

### System P1/2 Parameters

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
| `Live MIDI Monitor` | Logs incoming Note, CC, Program, Pitch Bend, and SysEx events in real time. |

---

## 3. Utilities, Mark/Jump Bookmarks, and Diagnostics (`SYSTEM` — Subpage P2/2)

Subpage `P2/2` holds disk formatting, memory defragmentation, Mark/Jump rapid navigation bookmarks (`01..10`), write protection, and the hardware service self-test.

| CRT Display — System P2/2 (Utilities) | Graphical LCD — System P2/2 |
| :---: | :---: |
| ![OS Next System P2 CRT](../screenshots/osnext-system-p2-crt.png) | ![OS Next System P2 LCD](../screenshots/osnext-system-p2-lcd.png) |

### Run a Utility Command

1. Press `F3` on `SYSTEM` until the badge shows `P2/2`.
2. Press `UP` or `DOWN` to highlight a utility item:
   - `Mark Slot [F1/VAL]` and `Jump To Mark [F1]` (10 rapid screen/part bookmarks).
   - `1: Init Performance` (resets all 8 parts to factory defaults).
   - `2: Defrag Wave RAM` (compacts free sample memory).
   - `3: Format Roland Disk` (writes a clean Roland S-760 volume header).
   - `4: Write Protect` (blocks destructive disk writes when `ON`).
   - `5: Delete Last Sample` (frees the highest loaded Wave RAM slot).
   - `6: Service Self-Test` (runs CPU, RAM, SCSI, and synth diagnostic checks).
3. Press `F1` to run the highlighted command.

### System Parameters and Disk Persistence

- **Save and Load System Parameters:** Controller mode (`GB-6`, `Mouse`, `Panel-Only`) persists in IC15 EEPROM. Save performance and sample edits to disk with `SAMPLE P1/3` `SAVE`.
- **MIDI System, Volume, and Sample Dump:** Set `SysEx Device ID` (`17..32`) on `SYSTEM P1/2` to match your sequencer before sending SysEx dumps.

---

## 4. Service Diagnostic Self-Test (`Shift + MODE`)

Press `Shift + MODE` (or run `6: Service Self-Test` on `SYSTEM P2/2`) to verify CPU, Wave RAM, SCSI, and synth health. The bottom status bar reports `Service Diag: OK` when all checks pass.

| Service Self-Test CRT | Service Self-Test LCD |
| :---: | :---: |
| ![OS Next Service Diag CRT](../screenshots/osnext-service-diag-crt.png) | ![OS Next Service Diag LCD](../screenshots/osnext-service-diag-lcd.png) |

---

## 5. Light Theme and Hidden Hardware Shortcuts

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
