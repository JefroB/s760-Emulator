# Chapter 4 — Sample Recording, Waveforms, and DSP

[Previous: Chapter 3 — Patch Editing](03-patch-and-partial-editing.md) | [Index](README.md) | [Next: Chapter 5 — Mixer and System](05-mixer-and-system-utilities.md)

---

## 1. Overview

The `SAMPLE` screen edits audio samples in Wave RAM. The CRT shows the waveform with Green Loop Start, Yellow Loop End, and Red Slice markers. The 160x64 graphical LCD shows a 156x28 pixel waveform with loop markers.

Roland, Akai, and WAV loads retain a 288-column peak envelope while audio is transferred into Wave RAM. The CRT draws adjacent columns; the LCD combines neighboring peaks into 144 columns. Both use a fixed full-scale height, so a quiet impulse may remain on the center line. Recordings and destructive edits use a bounded, spread-sample overview until an exact envelope is available; that overview can miss isolated peaks between its read slices.

---

## 2. Subpage P1/3 — Waveform View, Recording, Slicing, and Save

| CRT Display — Loaded Clavinet D6 Waveform | Graphical LCD — Loaded Clavinet D6 Waveform |
| :---: | :---: |
| ![OS Next Sample P1 CRT](../screenshots/osnext-sample-crt.png) | ![OS Next Sample P1 LCD](../screenshots/osnext-sample-lcd.png) |

### Record a New Stereo Sample (or Quick-Sample)

1. Connect your audio source to the S-760 stereo analog inputs.
2. Open `SAMPLE` (`P1/3`) and focus `REC`. From any other screen, press `Shift + F1` for one-step Quick-Sample capture.
3. Press `F1` to capture stereo 16-bit PCM audio through the IC29 ADC into Wave RAM.
4. Review the captured waveform on the CRT and LCD screens.

### Select Sample Slot, Root Key (`KEY:`), 7 Loop Modes (`LOOP:`), and Loop Points (`LP:` / `LE:`)

1. **Row 3 Sample Slot Selector:** Row 3 shows the active sample slot (`S01`–`S32`) and name. Click the slot or name to cycle loaded Wave RAM samples.
2. **Direct Root Key (`KEY:`):** Click `KEY:` on row 19 (or focus `KEY:` and turn `VALUE`). Set the MIDI Root Key (`21..108`, e.g. `45` = `A2`, `60` = `C4`).
3. **All 7 Roland Loop Modes (`LOOP:`):** Click `LOOP:` on row 19 (or focus `LOOP:` and turn `VALUE`). Cycle all 7 modes: `FWD`, `FWD+R`, `1SH`, `FWD+1`, `ALT`, `REV1`, and `REV`.
4. **Numeric Loop Points (`LP:` / `LE:`):** Click `LP:` or `LE:` on row 19 (or focus and turn `VALUE`). Step Loop Start and Loop End in 16-frame steps with live waveform markers.
5. **ADC Recording & Trigger Gate (`P2/3`):** Set `REC Sample Rate`, `REC Mode / Len`, and `TRIG:` threshold (`OFF` or `1..127`, live `VU:`). Then press `REC` on `P1/3`.
6. **Sample Rename, Trim & `.WAV` Export (`P3/3`):** Set `Sample Format`, `Start Trim (f)`, and `RENAME:` (`VALUE` cycles characters, `F1` advances `POS:1..12`). `SAVE` on `P1/3` writes Roland samples or FAT16 `.WAV` files.

### Zero-Snap, Auto-Slice, Normalize, Save, and Undo

1. Focus `SNAP` and press `F1` to snap Loop Start and Loop End to rising zero-crossings.
2. Focus `SLICE` and press `F1` to detect audio transients and place up to 16 slice markers.
3. Focus `NORM` and press `F1` to maximize peak amplitude without clipping.
4. Focus `SAVE` and press `F1` to write the sample to your mounted Roland SCSI or floppy disk.
5. Focus `UNDO` and press `F1` to restore the previous sample boundaries from the 4-level Undo ring.

---

## 3. Subpage P2/3 — Crossfade Loop, Trim, Bit-Reduce, Rate, Stretch, and Compress

Subpage `P2/3` provides loop smoothing, auto-truncation, lo-fi conversion, time stretching, and dynamic compression.

| CRT Display — Sample P2/3 (DSP Suite) | Graphical LCD — Sample P2/3 |
| :---: | :---: |
| ![OS Next Sample P2 CRT](../screenshots/osnext-sample-p2-crt.png) | ![OS Next Sample P2 LCD](../screenshots/osnext-sample-p2-lcd.png) |

| Tool Pill | Function |
| :--- | :--- |
| `XFADE` (Crossfade Loop) | Smooths the loop splice boundary (Loop Smoothing) to remove clicks. |
| `TRIM` (Auto-Trim / Truncate) | Runs Auto-Truncate to remove silent audio before Start and after End. |
| `8BIT` (Bit Reduce) | Converts sample resolution to 8-bit crunch in Wave RAM. |
| `RATE` (Rate Convert) | Halves the sample playback rate (`/2`) for lo-fi resampling. |
| `STRCH` (Time Stretch) | Stretches sample duration (`125%`) without changing pitch. |
| `COMP` (Compress) | Applies `4:1` dynamic range compression or expansion to the sample. |

---

## 4. Subpage P3/3 — Splice Cut, Area Erase, Reverse, Mix, Live Loop Scrub, and Defrag

Subpage `P3/3` holds destructive waveform edits, real-time loop scrubbing, and Wave RAM defragmentation.

| CRT Display — Sample P3/3 (Edit / Scrub / Defrag) | Graphical LCD — Sample P3/3 |
| :---: | :---: |
| ![OS Next Sample P3 CRT](../screenshots/osnext-sample-p3-crt.png) | ![OS Next Sample P3 LCD](../screenshots/osnext-sample-p3-lcd.png) |

| Tool Pill | Function |
| :--- | :--- |
| `CUT` (Splice Cut) | Cuts a marked 16-frame region and joins the remaining audio. |
| `ERASE` (Area Erase) | Silences a marked 16-frame region inside the waveform. |
| `REV` (Reverse) | Reverses sample playback order in Wave RAM. |
| `MIX` (Mix) | Mixes or combines two loaded samples into one slot (Stereo or Mono). |
| `SCRUB` (Live Loop Scrub) | Moves Loop Start in real time during playback with `VALUE` or `F1`. |
| `DFRAG` (Defrag Wave RAM) | Compacts fragmented Wave RAM across active samples without rebooting. |

1. Press `F3` until the badge shows `P3/4`.
2. Highlight `Splice Cut`, `Area Erase`, `Reverse`, `Mix`, `Live Loop Scrub`, or `Defrag Wave RAM`.
3. Press `F1` to run the selected tool. On `Live Loop Scrub`, turn `VALUE` to scrub Loop Start live.
4. Use `UNDO` on `P1/4` if you want to revert boundary edits.

---

## 5. Subpage P4/4 — Auto-Slice Sensitivity, Slice-to-Keys, and Per-Sample Keymap

Subpage `P4/4` (`KEY/SLICE`) turns any loaded loop or drum sample into playable chromatically mapped chops with **zero extra Wave RAM**, and edits per-sample key ranges (`Key Low`, `Key High`, `Root Key`) and **Sample Set** groupings (`G01`–`G32`). On the 160x64 graphical LCD, a live 128-key keyboard bar displays the active sample's key range alongside live Sensitivity (`SN:`), detected slice count (`SL:`), Group (`GRP:`), and Root Key (`RK:`).

| CRT Display — Sample P4/4 (Keymap & Slice-to-Keys) | Graphical LCD — Sample P4/4 (128-Key Zone Bar) |
| :---: | :---: |
| ![OS Next Sample P4 CRT](../screenshots/osnext-sample-p4-crt.png) | ![OS Next Sample P4 LCD](../screenshots/osnext-sample-p4-lcd.png) |

### Auto-Slice with Adjustable Sensitivity and Map Chops to Keys

1. Press `F3` until the badge shows `P4/4 KEY/SLICE`.
2. Highlight `Slice Sens` (`1..100`, default `50`) and turn `VALUE` to tune transient detection — lower values isolate loud kick/snare hits, while higher values capture softer ghost notes. The slice badge (`[12] OK`) and LCD `SL:` readout update immediately.
3. Highlight `Start Key` (`21..108`, default `36` = `C2`) to choose the lowest MIDI key for Chop 1, and optionally set `Choke Grp` (`OFF` or `EX01`–`EX16`) so triggering a new chop silences the previous one.
4. Highlight `Slice->Keys` and press `F1` (`OK`). OS Next creates up to 16 one-shot chops (`CHOP 01`–`CHOP 16`) sharing the source sample's Wave RAM buffer, assigns consecutive keys (`Start Key + k`), groups them into a Sample Set (`G01`–`G32`), and binds the active Part to the chop set.

### Edit Per-Sample Key Ranges and Build Multi-Sample Sets

1. Cycle the active sample slot (`S01`–`S32`) on row 3.
2. Adjust `Key Low` (`0..127`), `Key High` (`0..127`), and `Root Key` (`21..108`) to define the exact playable range for that sample.
3. Set `Set Group` (`G01`–`G32`) to the same group number across multiple samples to link them into one playable multi-sample or drum kit set. You can then assign that `Gxx` set to any Part (`ASSIGN PART`) or to a velocity layer on `PATCH P5/5`.
4. **Roland Backwards Compatibility:** When loading an original Roland S-760/S-770 volume via `[LOAD ALL VOLUME]`, OS Next loads up to 32 samples without truncation (covering full 23-sample Roland factory floppies such as `waves760.sdk`), imports the on-disk Roland Patch `key_to_partial[88]` split table automatically, and populates each sample's `Key Low` / `Key High` directly (falling back to `Root Key` midpoints only if a disk has no Patch record).
