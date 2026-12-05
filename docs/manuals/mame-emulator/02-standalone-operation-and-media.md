# Chapter 2 — Standalone UI, Media, BlueSCSI, and Sessions

[Previous: Chapter 1 — Installation](01-installation-and-firmware.md) | [Index](README.md) | [Next: Chapter 3 — Native MAME CLI](03-native-mame-cli-and-os224.md)

---

## 1. Audio, MIDI, and Sampling Configuration

1. Click the gear icon at the top-right corner of `S760Studio.exe`.
2. Select your IC15 boot ROM path and OS disk path if needed.
3. Select your Windows audio output device and buffer size.
4. Select your MIDI input controller port.
5. Select an audio input device if you want to record external audio into Wave RAM.
6. Close the settings drawer to apply the configuration.

---

## 2. Loading Sample Floppies and Disk Volumes

1. Click **Up** or **Down** on the Gotek OLED panel to highlight a floppy image in `roms/FDD/`.
2. Click **Select** to insert the image into the virtual floppy drive.
3. Open `Disk` -> `Load` on the S-760 CRT screen to view patches and samples on the disk.
4. Select a patch or volume and press `Load` to copy it into Wave RAM.
5. Return to `Perform` and play notes from your MIDI keyboard or the virtual keyboard.

| OS 2.24 Disk Load Screen (CRT) | OS 2.24 Perform Play Loaded (CRT) |
| :---: | :---: |
| ![OS 2.24 Disk Load](../screenshots/mame-os224-disk-load-crt.png) | ![OS 2.24 Perform Loaded](../screenshots/mame-os224-perform-loaded-crt.png) |

---

## 3. BlueSCSI Toolbox Virtual Drives

The emulator supports BlueSCSI Toolbox folders (`HD10/`, `CD20/`) for browsing multiple `.IMG` and `.ISO` files over SCSI ID 1 and ID 2.

| BlueSCSI Browser CRT | BlueSCSI Browser LCD |
| :---: | :---: |
| ![BlueSCSI Browser CRT](../screenshots/mame-bluescsi-browser-crt.png) | ![BlueSCSI Browser LCD](../screenshots/mame-bluescsi-browser-lcd.png) |

| BlueSCSI Loaded Perform CRT | BlueSCSI Loaded LCD |
| :---: | :---: |
| ![BlueSCSI Loaded CRT](../screenshots/mame-os224-perform-loaded-crt.png) | ![BlueSCSI Loaded LCD](../screenshots/mame-bluescsi-loaded-lcd.png) |

| BlueSCSI Disk Warning CRT | BlueSCSI Disk Warning LCD |
| :---: | :---: |
| ![BlueSCSI Warning CRT](../screenshots/mame-bluescsi-warning-crt.png) | ![BlueSCSI Warning LCD](../screenshots/mame-bluescsi-warning-lcd.png) |

---

## 4. Sessions, Disk Export, and Clean Shutdown

1. Save firmware edits to your private working disk inside the S-760 OS.
2. Open the settings drawer and click **Export Disk** to copy the modified image to a safe path.
3. Click **Save Session** to write a restorable checkpoint under `%LOCALAPPDATA%\S760Studio\default`.
4. Click **Quit Application** or the window **X** button to exit cleanly.
5. Confirm whether to save recovery state before the application closes.
