# Roland S-760 — Emulator, Custom Operating Systems, and MCS-96 Compiler SDK

A complete open-source hardware preservation, emulation, and bare-metal software development ecosystem for the **Roland S-760 Digital Sampler** (Intel S80C196KB @ 16 MHz, IC18/IC19/IC29 synth & ADC, IC30 `TC24SC220AF-007` multi-out/EQ DSP, OP-760 RF5C16A CRT, SED1335 160x64 graphical LCD, MB89352A SCSI / BlueSCSI, and 93C46 EEPROM).

This repository contains:
- **A 100% Clean-Room 32 KB IC15 Boot ROM (`S760BOOT.BIN`)** that boots **S-760 OS Next**, **S-760FX**, and **Original Roland OS 2.24** from floppy or SCSI — with power-on `MODE` Setup Menu, 93C46 EEPROM persistence, OP-760 CRT font upload, and 160x64 graphical LCD support.
- **Two clean-room, IC15-bootable Operating Systems** (`S-760 OS Next` and `S-760FX`) that run on **real S-760 hardware** (floppy / Gotek) and in emulation.
- **An Intel MCS-96 (`80C196KB`) C11/C++17 Compiler, Banked Linker & Hardware BSP SDK** for building bare-metal `.IMG` OS disks and `.BIN` ROMs.
- **S760Studio** — a hardware-accurate Windows standalone emulator, native MAME driver (`mames760`), and matching **VST3 instrument plugin**.
- **Five Complete Illustrated Manuals** backed by live 16 MHz MAME CRT & graphical LCD screenshots and automated dual-control (Mouse/GB-6 + Rack Panel-Only) E2E test suites.

| S-760 Clean-Room Boot ROM (CRT) | S-760 OS Next (CRT) | S-760FX Processor (CRT) |
| :---: | :---: | :---: |
| ![Clean-Room Boot ROM Setup CRT](docs/manuals/screenshots/bootrom-setup-crt.png) | ![S-760 OS Next Patch CRT](docs/manuals/screenshots/osnext-patch-crt.png) | ![S-760FX Filter CRT](docs/manuals/screenshots/s760fx-page1-flt-crt.png) |
| ![Clean-Room Boot ROM Setup LCD](docs/manuals/screenshots/bootrom-setup-lcd.png) | ![S-760 OS Next Sample LCD](docs/manuals/screenshots/osnext-sample-lcd.png) | ![S-760FX Filter LCD](docs/manuals/screenshots/s760fx-page1-flt-lcd.png) |

---

## Documentation & Owner's Manuals

All manuals live in [docs/manuals/README.md](docs/manuals/README.md) with a deduplicated archive of 75 live CRT, graphical LCD, and UI screenshots:

| Manual | Entry Point | Highlights |
| :--- | :--- | :--- |
| **S-760 OS Next Owner's Manual** | [docs/manuals/os-next/README.md](docs/manuals/os-next/README.md) | 6 chapters covering all 6 screens, all 16 subpages, Browser, 16-Part Performance & 4-Bus EQ, Patch/TVF/SMT/Env/Mod, Sample Recording & DSP, Mixer, System/EEPROM/SysEx, and the 1:1 Original Owner's Manual Parity Matrix. |
| **S-760FX Owner's Manual** | [docs/manuals/s760fx/README.md](docs/manuals/s760fx/README.md) | 4 chapters covering realtime TVF filter topologies, 250 Hz LFO & ADSR modulation, Stereo Delay / Chorus / Granular Freeze / Lo-Fi Crusher, IC30 2-Band EQ & 4-Bus Multi-Out, 93C46 EEPROM auto-recall, User Bank `U01–U16`, and MIDI CC map. |
| **MCS-96 Compiler & SDK Manual** | [docs/manuals/compiler/README.md](docs/manuals/compiler/README.md) | 3 chapters covering the C11/C++17 + MCS-96 assembly toolchain, 16 KB banking architecture, build commands, hardware BSP APIs (`ic30.h`, `eeprom.h`, `synth.h`, `media.h`, `roland_fs.h`, `akai_fs.h`, `midi.h`), and 16 MHz optimization. |
| **MAME Emulator & Standalone Manual** | [docs/manuals/mame-emulator/README.md](docs/manuals/mame-emulator/README.md) | 3 chapters covering `S760Studio.exe` installation, firmware setup, BlueSCSI & floppy workflows, and native `mames760.exe` CLI usage. |
| **VST3 Plugin Manual** | [docs/manuals/vst3-plugin/README.md](docs/manuals/vst3-plugin/README.md) | 2 chapters covering `Roland_S760.vst3` installation, persistent DAW configuration, audio/MIDI routing, and diagnostics. |

---

## Custom Operating Systems (Real Hardware, Gotek & MAME)

Both custom operating systems boot directly from the stock Roland **IC15 Boot EPROM** with no hardware modifications and drive both the **OP-760 CRT** and the front-panel **160x64 graphical LCD** simultaneously (units without an OP-760 video board get full graphical LCD operation on every screen).

### 1. S-760 OS Next — Full Replacement Sampler OS
- **Bootable Image:** [releases/os-images/S760NEXT.IMG](releases/os-images/S760NEXT.IMG) (`1,474,560` bytes, standard 1.44 MB HD floppy / Gotek image)
- **Full Original Owner's Manual Parity + Modern Enhancements:**
  - **16-Part / 16-Voice Hardware Synth Engine:** Drives the real IC18/IC19 DSP across 16 multi-timbral parts (`Bank 1–8` / `9–16`), 4-layer SMT velocity switching, `Exc1..16` drum choke groups, 8-waveform LFOs, Factory Patch Templates (`A`–`J`), and deep `PATCH P4/4` editing (`TVA Sustain`, `TVF KeyFollow`, `TVF Attack`, `Analog Feel`, `Bend Range`, `Aftertouch Tgt`, `LFO Pitch Dep`, `Vel Crossfade`).
  - **Live IC30 (`TC24SC220AF-007`) Multi-Out, 4-Bus EQ & Digital Booster:** Real-time hardware per-voice routing to `Mix 1/2`, `Multi 3/4`, `5/6`, and `7/8`, 4-bus bilinear shelving EQ (`-12..+12 dB`, controllable via MIDI `CC 16`/`17`), and 8-slot IC30 Digital Booster (`-6` / `0` / `+6` / `+12 dB`).
  - **Hardware Clock, MIDI & 93C46 EEPROM Persistence:** Live `44.1` / `48.0` / `32.0 kHz` Master Frequency switching, Output Focus (`PERFORM` / `OMNI SOLO`), MIDI Thru, Roland DT1 & MIDI SDS SysEx TX/RX, and automatic 93C46 EEPROM save/recall (`0x30`–`0x37`, leaving IC15 Boot ROM words untouched).
  - **Multi-Format Disk Browser & Sample/DSP Studio:** Reads Roland S-760/S-770 Volumes, Akai S1000 `.PRG` multisample keygroups, FAT16 `.WAV`, ISO9660 CD-ROM, and BlueSCSI drives; exports Roland samples/partials and FAT16 `.WAV` files; includes stereo ADC sampling with Trigger Gate & live VU meter, on-screen `RENAME:`, direct `KEY:` / 7-mode `LOOP:` / `LP:` / `LE:` editing, Zero-Snap, Auto-Slice, Normalize, Crossfade, Truncate, 8-Bit, Rate Convert, Time Stretch, Compress, Splice Cut, Reverse, Mix, Live Loop Scrub, and Wave RAM Defrag.
  - **Dual Control & Themes:** Seamless Mouse / GB-6 pointer editing (`Left = -1`, `Right = +1`, `Left-drag = sweep`, `L+R = Quick Jump`) and full Rack Panel-Only navigation, plus Dark & Light CRT themes (`Shift + F3`).

### 2. S-760FX — Standalone Realtime Hardware Effects Processor
- **Bootable Image:** [releases/os-images/S760FX.IMG](releases/os-images/S760FX.IMG) (`1,474,560` bytes, 1.44 MB HD floppy / Gotek image)
- **Signal Path:** `AUDIO IN (ADC) -> [LO-FI BIT/RATE/DRIVE] -> [IC29 TVF FILTER + TVA GATE] -> [STEREO DELAY / CHORUS / GRANULAR FREEZE] -> [IC30 2-BAND EQ + 4-BUS OUT 1/2..7/8]`
- **Key Features:**
  - **250 Hz DSP Modulation & Duplex Wave-RAM Ring:** Continuous real-time audio processing over a 2,048-frame stereo Wave-RAM ring buffer with assembly burst transfers.
  - **Live IC30 2-Band Shelving EQ & 4-Bus Multi-Out:** Routes stereo TVF and Delay/Chorus pairs to `Out 1/2`, `3/4`, `5/6`, or `7/8` with `-12..+12 dB` Low/High hardware EQ (MIDI `CC 16`/`17`/`18`).
  - **93C46 EEPROM Auto-Recall & 16-Slot User Bank:** Automatically recalls active preset, MIDI channel, Output Bus, and EQ from onboard 93C46 EEPROM (`0x28`–`0x2C`) alongside 16 CRC32 floppy/SCSI User Slots (`U01–U16`).
  - **Hardware Converter Clock:** Switches physical sample rate between `44.1`, `48.0`, and `32.0 kHz`.

### 3. Clean-Room 32 KB IC15 Boot ROM (`S760BOOT.BIN`)
- **EPROM Image:** [releases/os-images/S760BOOT.BIN](releases/os-images/S760BOOT.BIN) (exact `32,768` bytes, AM27C256 EPROM / MAME `S760_ROM_BOOT`)
- **Zero Proprietary Code:** Written in clean-room C + MCS-96 assembly ([bootrom/](bootrom/)) and compiled with our own MCS-96 SDK (`python bootrom/build_bootrom.py`).
- **Full Compatibility & Enhancements:** Boots **S-760 OS Next** (`S760NEXT.IMG`), **S-760FX** (`S760FX.IMG`), and **Original Roland OS 2.24** (`S760224.IMG`) from 1.44 MB HD Floppy (112-track IC4 DMA loader with 3-attempt retry + head recalibration) or MB89352A SCSI (`0..6`, accepting both `0x40` SCSI and `0x50` `.IMG` OS headers for BlueSCSI). Uploads a clean-room 8x8 ASCII font to OP-760 VDP VRAM (`0x0000..0x07FF`), provides a full power-on **`MODE` Setup Menu** (Controller Mode `PANEL`/`MOUSE`/`RC-100`/`GB-6`, Boot Drive, Self SCSI ID, LCD Contrast, TV System, and EEPROM Factory Reset — preserving OS Next & S-760FX upper EEPROM words), and includes a built-in **`[F3]` Hardware Diagnostics** screen (1,008 KB System RAM test, live SCSI bus scan `ID 0–6`, OP-760 CRT detection, and 93C46 EEPROM verification).

---

## MCS-96 C11/C++17 Compiler & Hardware SDK

The custom toolchain in [compiler/](compiler/) compiles C11, C++17, and Intel MCS-96 (`80C196KB`) assembly into bootable Roland S-760 `.IMG` floppy disks and `.BIN` boot ROMs with automatic 16 KB fetch/data bank planning, relocating linker maps, and a freestanding hardware Board Support Package (`compiler/sysroot/include/s760/`):

| BSP Header | Subsystem |
| :--- | :--- |
| `<s760/bsp.h>`, `<s760/console.h>` | Controller detection (`GB-6`/`Mouse`/`Panel`), batched OP-760 VDP CRT, SED1335 graphical LCD, timers |
| `<s760/ic30.h>` | IC30 (`TC24SC220AF-007`) Program/Coefficient RAM, per-voice 4-bus routing, and 4-bus bilinear shelving EQ |
| `<s760/eeprom.h>` | IC15-safe onboard 93C46 Microwire EEPROM read/write/erase (`0x20`–`0x3F`) |
| `<s760/synth.h>`, `<s760/media.h>` | 24-voice IC18/IC19/IC29 synth, Wave RAM DMA, stereo ADC/DAC duplex, FDC, SCSI & BlueSCSI Toolbox |
| `<s760/roland_fs.h>`, `<s760/akai_fs.h>` | Native Roland S-760/S-770 (read/write/delete/format) and Akai S1000/S3000 filesystem drivers |
| `<s760/midi.h>` | 31,250-baud MIDI UART RX/TX and running-status / SysEx parser |

### Build Commands (from repository root, Python 3.10+)

```powershell
# Build the clean-room 32 KB IC15 Boot ROM (S760BOOT.BIN)
python bootrom/build_bootrom.py

# Build S-760 OS Next (S760NEXT.IMG)
python os/build_os.py --output temp/work/os-next --runtime temp/work/os-next/rt

# Build S-760FX (S760FX.IMG)
python -m compiler.s760_fx_build --work temp/work/s760fx-build --output temp/work/s760fx/S760FX.IMG

# Build a minimal assembly OS disk
python -m compiler.s760_os_build --project examples/minimal_os --target os_disk --output temp/work/compiler/minimal.IMG
```

See the [MCS-96 Compiler & SDK Manual](docs/manuals/compiler/README.md) for architecture details, banking layouts, and 16 MHz optimization guides.

---

## S760Studio Emulator & VST3 Plugin

S760Studio emulates the Roland S-760 on Windows 10/11 (x64) using the cycle-accurate native MAME core (`mames760`). It runs **Original Roland OS 2.24**, **S-760 OS Next**, and **S-760FX** over MIDI with full CRT, front-panel LCD, Mouse/GB-6, floppy/Gotek, and SCSI/BlueSCSI support.

> **Firmware Notice:** All three clean-room images — [S760BOOT.BIN](releases/os-images/S760BOOT.BIN) (32 KB IC15 Boot ROM), [S760NEXT.IMG](releases/os-images/S760NEXT.IMG) (S-760 OS Next), and [S760FX.IMG](releases/os-images/S760FX.IMG) (S-760FX) — are included under [releases/os-images/](releases/os-images/) so you can run a 100% open-source S-760 stack out of the box. Original Roland OS 2.24, stock IC15 v1.11, and commercial sample disks are not included.

### Standalone Windows Downloads
- **[Download the Windows standalone ZIP](https://github.com/JefroB/s760-Emulator/releases/download/standalone-acceptance-2026-10-17-v4/s760-standalone-acceptance-2026-10-17-v4.zip)**
- **[Download the PowerShell installer helper](https://github.com/JefroB/s760-Emulator/releases/download/standalone-acceptance-2026-10-17-v4/install-acceptance-v4.ps1)**
- [Release page and checksums](https://github.com/JefroB/s760-Emulator/releases/tag/standalone-acceptance-2026-10-17-v4)

Requires Windows 10/11 x64 with [Visual C++ Redistributable (x64)](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist), [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/), and [.NET Framework 4.8](https://dotnet.microsoft.com/en-us/download/dotnet-framework/net48).

### Firmware & Media Paths (relative to `S760Studio.exe`)

| File | Path |
| :--- | :--- |
| **IC15 Boot ROM v1.11** (user-supplied, raw 32 KB binary) | `roms/BOOT/Roland_S-760_v1.11.BIN` |
| **System OS Disk** (OS 2.24 `S760224.IMG`, `S760NEXT.IMG`, or `S760FX.IMG`) | `roms/System/` |
| **Sample Floppy Images** (720 KB or 1.44 MB `.IMG` / `.DSK`) | `roms/FDD/` |
| **SCSI Hard Disk / CD-ROM** (512B `.IMG` / 2048B `.ISO`) | `roms/SCSI/HD0.img`, `roms/SCSI/CD1.iso` |

For full standalone setup, Gotek/SCSI workflows, `mames760.exe` CLI options, and `Roland_S760.vst3` DAW configuration, see the [MAME Emulator & Standalone Manual](docs/manuals/mame-emulator/README.md) and [VST3 Plugin Manual](docs/manuals/vst3-plugin/README.md).

---

## Verification & Automated MAME E2E Tests

Every OS feature is qualified in live 16 MHz MAME across both **Mouse/GB-6 + CRT** and **Rack Panel-Only + LCD** profiles:

```powershell
# Clean-room 32 KB IC15 Boot ROM E2E suite (boots OS Next, S-760FX, OS 2.24, MODE setup + Rack LCD)
python -m pytest tests/test_e2e_cleanroom_bootrom.py -v

# S-760 OS Next granular UI + 22 dual Mouse/Rack native MAME E2E tests
python -m pytest tests/test_os_next_gap_closure_ui.py tests/test_e2e_os_next_gap_closure.py -v

# 1:1 Original OS 2.24 vs S-760 OS Next manual parity suite (54 native MAME tests)
python -m pytest tests/test_original_os_manual_ui_coverage.py tests/test_os_next_manual_ui_coverage.py -v

# S-760FX unit + IC30/EEPROM/MIDI native MAME E2E suite
python -m pytest tests/test_s760fx_unit.py tests/test_e2e_s760fx.py -v
```

---

## Repository Map

- `bootrom/` — **Clean-Room 32 KB IC15 Boot ROM** (`S760BOOT.BIN`) C/ASM source tree and `build_bootrom.py` builder
- `os/` — **S-760 OS Next** C/ASM source tree and `build_os.py` builder
- `compiler/` — **MCS-96 C11/C++17 Compiler, Linker, Banking Engine, BSP SDK**, and `s760_fx_build.py` (S-760FX)
- `releases/os-images/` — Ready-to-boot `S760BOOT.BIN`, `S760NEXT.IMG`, and `S760FX.IMG` images
- `docs/manuals/` — Complete Owner's Manuals and live MAME screenshot archive
- `docs/hardware/`, `docs/firmware/` — Reverse-engineered Roland S-760 hardware memory maps, IC30/IC18/IC19/IC20 specs, and bank-aware firmware analysis
- `tests/` — Granular UI unit tests and native 16 MHz MAME E2E test suites
