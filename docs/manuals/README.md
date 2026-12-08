# Roland S-760 Project Manuals

**Screenshot Archive:** [screenshots/](screenshots/) (`85` deduplicated CRT, graphical LCD, Boot ROM, and full UI captures)

---

## Manual Directory

| Manual | Markdown | PDF | Scope |
| :--- | :--- | :--- | :--- |
| **S-760 OS Next Owner's Manual** | [os-next/README.md](os-next/README.md) | [Roland-S760-OS-Next-Manual.pdf](pdf/Roland-S760-OS-Next-Manual.pdf) | 6 chapters covering all 6 screens, all 18 subpages, graphical LCD, auto-slice to keys, 4-layer SMT velocity splits, recording, DSP, IC30 Multi-Out/EQ/Booster, EEPROM, and utilities. |
| **S-760FX Owner's Manual** | [s760fx/README.md](s760fx/README.md) | [Roland-S760FX-Manual.pdf](pdf/Roland-S760FX-Manual.pdf) | 5 chapters covering TVF filter modes, LFO/ADSR modulation, delay/chorus/freeze/lo-fi, presets, and MIDI. |
| **MAME Emulator and Standalone Manual** | [mame-emulator/README.md](mame-emulator/README.md) | [Roland-S760-MAME-Emulator-Manual.pdf](pdf/Roland-S760-MAME-Emulator-Manual.pdf) | 4 chapters covering `S760Studio.exe`, full UI controls, firmware setup, BlueSCSI, and `mames760.exe` CLI. |
| **VST3 Plugin Manual** | [vst3-plugin/README.md](vst3-plugin/README.md) | [Roland-S760-VST3-Plugin-Manual.pdf](pdf/Roland-S760-VST3-Plugin-Manual.pdf) | 3 chapters covering `Roland_S760.vst3`, persistent configuration, DAW workflow, and diagnostics. |
| **MCS-96 Compiler and SDK Manual** | [compiler/README.md](compiler/README.md) | [Roland-S760-MCS96-Compiler-SDK-Manual.pdf](pdf/Roland-S760-MCS96-Compiler-SDK-Manual.pdf) | 4 chapters covering toolchain architecture, 16 KB banking, build commands, BSP APIs, and 16 MHz optimization. |

---

## Rebuilding the PDFs

Regenerate all five PDFs (or a subset) from the Markdown sources with:

```powershell
python scripts/build_manual_pdfs.py
python scripts/build_manual_pdfs.py --manual os-next s760fx --format A4
```
