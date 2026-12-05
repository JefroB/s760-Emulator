# Chapter 2 — DAW Workflow, Audio Sampling, and Diagnostics

[Previous: Chapter 1 — Installation and Configuration](01-installation-and-configuration.md) | [Index](README.md)

---

## 1. Load and Play Patches in a DAW

1. Insert `Roland S-760` on an instrument track in your DAW.
2. Open the plugin editor window and wait for the OS boot sequence to finish.
3. Click **Up** or **Down** on the Gotek OLED panel to select a sample floppy image.
4. Click **Select** to insert the floppy image into the virtual drive.
5. Open `Disk` -> `Load` on the CRT screen and load a volume or patch into Wave RAM.
6. Play MIDI notes from your DAW piano roll or MIDI controller.

| Loaded Disk Browser View (CRT) | Loaded Sample Waveform View (CRT) |
| :---: | :---: |
| ![VST3 Loaded Disk](../screenshots/osnext-browser-disk-crt.png) | ![VST3 Loaded Waveform](../screenshots/osnext-sample-crt.png) |

---

## 2. DAW Audio Sampling and Sidechain Processing

1. Route an external audio bus or sidechain input to the plugin audio inputs in your DAW.
2. Open `SAMPLE` in OS Next (or Page 1 `FLT` in S-760FX) inside the plugin editor.
3. Arm recording (`REC`) or process live audio directly through the IC29 TVF filter and FX chain.
4. Save your DAW project to store the active disk mounts, Wave RAM state, and settings in the project file.

---

## 3. Startup Diagnostics and Recovery

If a configured path is invalid or missing, the plugin factory refuses to load and writes an error log.

1. Open PowerShell in `D:\S-760`.
2. Run the diagnostic command:

```powershell
python scripts/configure_vst3.py --diagnose
```

3. Read `%LOCALAPPDATA%\S760\plugin-settings.json.last-error.txt` if your DAW hides stderr messages.
4. Repair the reported path or JSON syntax with `configure_vst3.py`.
5. Rescan and reload the plugin in your DAW.
