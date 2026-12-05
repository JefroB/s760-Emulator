# Roland S-760 VST3 Plugin Manual

**Plugin Binary:** `build/Release/Roland_S760.vst3` (Windows x64 VST3 + WebView2 Editor)

---

## Table of Contents

1. [Chapter 1 — Installation and Persistent Configuration](01-installation-and-configuration.md)
2. [Chapter 2 — DAW Workflow, Audio Sampling, and Diagnostics](02-daw-workflow-and-diagnostics.md)

---

## 1. Overview

The Roland S-760 VST3 plugin embeds the native 16 MHz S-760 MAME engine inside a Windows DAW. It receives sample-accurate MIDI from the host track and streams stereo PCM audio directly into the DAW mixer. Its WebView2 editor shows the complete OP-760 CRT monitor, S-760 rack front panel, 160x64 LCD, and Gotek floppy selector.

### Full VST3 Plugin Editor UI

![Roland S-760 VST3 Plugin Full UI](../screenshots/vst3-plugin-full-ui.png)

### Supported Operating Systems Inside the VST3 Plugin

You can point the VST3 plugin to Original OS 2.24, S-760 OS Next, or S-760FX:

| Original OS 2.24 (CRT / LCD) | S-760 OS Next (CRT / LCD) | S-760FX (CRT / LCD) |
| :---: | :---: | :---: |
| ![OS 2.24 CRT](../screenshots/mame-os224-crt.png) | ![OS Next CRT](../screenshots/osnext-perform-crt.png) | ![S-760FX CRT](../screenshots/s760fx-page1-flt-crt.png) |
| ![OS 2.24 LCD](../screenshots/mame-os224-lcd.png) | ![OS Next LCD](../screenshots/osnext-perform-lcd.png) | ![S-760FX LCD](../screenshots/s760fx-page1-flt-lcd.png) |
