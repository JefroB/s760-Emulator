# Chapter 3 — Direct MAME CLI, OS 2.24 Reference, and Troubleshooting

[Previous: Chapter 2 — Standalone Operation](02-standalone-operation-and-media.md) | [Index](README.md)

---

## 1. Native MAME CLI Execution (`mames760.exe`)

Developers and hardware testers can run `mames760.exe` directly from PowerShell with exact 16 MHz CPU timing.

| Original OS 2.24 CRT Output | Original OS 2.24 LCD Output |
| :---: | :---: |
| ![MAME OS 2.24 CRT](../screenshots/mame-os224-crt.png) | ![MAME OS 2.24 LCD](../screenshots/mame-os224-lcd.png) |

### Environment Variables

| Variable | Function |
| :--- | :--- |
| `S760_ROM_BOOT` | Absolute path to the 32 KB IC15 boot ROM `.BIN` file. |
| `S760_FLOPPY` | Absolute path to the 1.44 MB bootable OS disk `.IMG` file. |
| `S760_SAMPLE_FLOPPY` | Absolute path to a sample floppy disk image. |
| `S760_POINTING_DEVICE` | Selects controller mode: `mouse`, `gb6`, or `panel` (LCD only). |
| `S760_NATIVE_VALUE_ENCODER` | Set to `1` to enable hardware VALUE encoder input. |
| `S760_NATIVE_ADC` | Set to `1` to enable live ADC audio input capture. |
| `S760_TOOLBOX_IMAGE_ROOT` | Folder path for BlueSCSI Toolbox virtual drives (`HD10/`, `CD20/`). |

### Launch Command Example

1. Open PowerShell in `D:\S-760`.
2. Set the ROM, disk, and controller variables and run `mames760.exe`:

```powershell
$env:S760_ROM_BOOT = "D:\S-760\roms\BOOT\Roland_S-760_v1.11.BIN"
$env:S760_FLOPPY = "D:\S-760\temp\work\os-next\S760NEXT.IMG"
$env:S760_POINTING_DEVICE = "mouse"
.\mame-source\mames760.exe s760 -rompath roms -skip_gameinfo
```

3. Press `Tab` inside MAME to configure input bindings.
4. Press `Esc` to stop the emulator.

---

## 2. Troubleshooting

| Symptom | Cause | Corrective Action |
| :--- | :--- | :--- |
| Black CRT screen after boot | `panel` mode active or invalid boot ROM | Check 32 KB IC15 ROM and set `S760_POINTING_DEVICE=mouse`. |
| Floppy fails to mount | Wrong image size or corrupt file | Verify disk image size is 737,280 or 1,474,560 bytes. |
| No sound output | Wrong audio device or muted channel | Check Settings audio device and unmute parts in `MIXER`. |
| Missing BlueSCSI drives | Missing `HD10/` or `CD20/` folder | Set `S760_TOOLBOX_IMAGE_ROOT` to a valid BlueSCSI directory. |
