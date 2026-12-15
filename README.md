# Roland S-760 — Emulator, Custom Operating Systems, and MCS-96 Compiler SDK

This project preserves and extends the **Roland S-760 Digital Sampler**. It covers the 16 MHz Intel S80C196KB CPU, IC18/IC19/IC29 synth, IC30 multi-out DSP, CRT, LCD, SCSI, and 93C46 EEPROM.

This repository has:
- **Clean-Room 32 KB IC15 Boot ROM (`S760BOOT.BIN`):** Boots OS Next, S-760FX, and Original OS 2.24 from floppy or SCSI.
- **Two Custom Operating Systems:** `S-760 OS Next` and `S-760FX` boot on real S-760 hardware and in MAME.
- **Intel MCS-96 C11/C++17 Compiler & SDK:** Builds bare-metal `.IMG` OS disks and `.BIN` boot ROMs with 16 KB banking.
- **S760Studio Emulator & VST3 Plugin:** Runs as a Windows standalone app, native MAME driver (`mames760`), and VST3 plugin.
- **Five Illustrated Manuals:** Live 16 MHz MAME CRT and LCD screenshots with automated Mouse and Rack E2E tests.

| S-760 Clean-Room Boot ROM (CRT) | S-760 OS Next (CRT) | S-760FX Processor (CRT) |
| :---: | :---: | :---: |
| ![TH3RDWAVE Boot ROM Splash CRT](docs/manuals/screenshots/bootrom-splash-crt.png) | ![S-760 OS Next Patch CRT](docs/manuals/screenshots/osnext-patch-crt.png) | ![S-760FX Filter CRT](docs/manuals/screenshots/s760fx-page1-flt-crt.png) |
| ![TH3RDWAVE Boot ROM Splash LCD](docs/manuals/screenshots/bootrom-splash-lcd.png) | ![S-760 OS Next Sample LCD](docs/manuals/screenshots/osnext-sample-lcd.png) | ![S-760FX Filter LCD](docs/manuals/screenshots/s760fx-page1-flt-lcd.png) |

---

## Documentation & Owner's Manuals

All manuals live in [docs/manuals/README.md](docs/manuals/README.md). The archive has 79 live CRT, graphical LCD, and UI screenshots:

| Manual | Entry Point | Highlights |
| :--- | :--- | :--- |
| **S-760 OS Next Owner's Manual** | [Markdown](docs/manuals/os-next/README.md) · [PDF](docs/manuals/pdf/Roland-S760-OS-Next-Manual.pdf) | 6 chapters covering all 6 screens, all 16 subpages, Browser, 16-Part Performance & 4-Bus EQ, Patch/TVF/SMT/Env/Mod, Sample Recording & DSP, Mixer, System/EEPROM/SysEx, and the 1:1 Original Owner's Manual Parity Matrix. |
| **S-760FX Owner's Manual** | [Markdown](docs/manuals/s760fx/README.md) · [PDF](docs/manuals/pdf/Roland-S760FX-Manual.pdf) | 4 chapters covering realtime TVF filter topologies, 250 Hz LFO & ADSR modulation, Stereo Delay / Chorus / Granular Freeze / Hardware Converter Lo-Fi, IC30 2-Band EQ & 4-Bus Multi-Out, 93C46 EEPROM auto-recall, User Bank `U01–U16`, MIDI CC/SysEx map, and [11 Live Hardware Audio Demos](docs/manuals/s760fx/README.md#3-live-hardware-audio-demos). |
| **MCS-96 Compiler & SDK Manual** | [docs/manuals/compiler/README.md](docs/manuals/compiler/README.md) | 3 chapters covering the C11/C++17 + MCS-96 assembly toolchain, 16 KB banking architecture, build commands, hardware BSP APIs (`ic30.h`, `eeprom.h`, `synth.h`, `media.h`, `roland_fs.h`, `akai_fs.h`, `midi.h`), and 16 MHz optimization. |
| **MAME Emulator & Standalone Manual** | [docs/manuals/mame-emulator/README.md](docs/manuals/mame-emulator/README.md) | 3 chapters covering `S760Studio.exe` installation, firmware setup, BlueSCSI & floppy workflows, and native `mames760.exe` CLI usage. |
| **VST3 Plugin Manual** | [docs/manuals/vst3-plugin/README.md](docs/manuals/vst3-plugin/README.md) | 2 chapters covering `Roland_S760.vst3` installation, persistent DAW configuration, audio/MIDI routing, and diagnostics. |

---

## Custom Operating Systems (Real Hardware, Gotek & MAME)

Both custom operating systems boot from the stock Roland IC15 Boot EPROM or the clean-room `S760BOOT.BIN`. They drive the OP-760 CRT and the 160x64 graphical LCD at the same time. Units without an OP-760 video board get full graphical LCD control on every screen.

### 1. S-760 OS Next — Full Replacement Sampler OS
- **Bootable Image:** [releases/os-images/S760NEXT.IMG](releases/os-images/S760NEXT.IMG) (`1,474,560` bytes, 1.44 MB HD floppy / Gotek image) · **Manual:** [Markdown](docs/manuals/os-next/README.md) · [PDF](docs/manuals/pdf/Roland-S760-OS-Next-Manual.pdf).
- **16-Part / 16-Voice Synth Engine:** Drives IC18/IC19 across 16 parts (`Bank 1–8` / `9–16`), 4-layer SMT, and `Exc1..16` choke groups.
- **Deep Patch Editing (`PATCH P1/4`–`P4/4`):** Edits TVF, 8-shape LFO, Templates `A`–`J`, `TVA Sustain`, `TVF KeyFollow`, `Analog Feel`, and `Vel Crossfade`.
- **IC30 Multi-Out, 4-Bus EQ & Booster:** Routes voices to `Mix 1/2`–`Multi 7/8` with 4-bus shelving EQ (`CC 16`/`17`) and `-6..+12 dB` Digital Booster.
- **Clock, MIDI & 93C46 EEPROM:** Switches `44.1`/`48.0`/`32.0 kHz` clock, Output Focus, MIDI Thru, and DT1/SDS SysEx. Saves settings in EEPROM (`0x30`–`0x37`).
- **Multi-Format Disk Browser:** Loads Roland Volumes, Akai S1000 `.PRG` keygroups, FAT16 `.WAV`, ISO9660 CD-ROM, and BlueSCSI images.
- **Sample & DSP Studio:** Records stereo ADC audio with Trigger Gate, `RENAME:`, `KEY:`/`LOOP:`/`LP:`/`LE:`, Zero-Snap, and Auto-Slice.
- **Dual Control & Themes:** Supports Mouse/GB-6 pointer editing, full Rack Panel-Only control, and Dark/Light CRT themes (`Shift + F3`).

### 2. S-760FX — Standalone Realtime Hardware Effects Processor
- **Bootable Image:** [releases/os-images/S760FX.IMG](releases/os-images/S760FX.IMG) (`1,474,560` bytes, 1.44 MB HD floppy / Gotek image) · **Manual:** [Markdown](docs/manuals/s760fx/README.md) · [PDF](docs/manuals/pdf/Roland-S760FX-Manual.pdf) · [Audio Demos](docs/manuals/s760fx/README.md#3-live-hardware-audio-demos).
- **Signal Path:** `AUDIO IN -> [CS5339-K ADC @ 44.1/48/32 kHz] -> [IC20 Rate Decimation] -> [IC29 TVF + TVA GATE] -> [DELAY / CHORUS / FREEZE] -> [IC30 EQ] -> [AK4328 DAC @ 44.1/48/32 kHz] -> 4-BUS OUT`.
- **250 Hz Modulation & Duplex Ring:** Processes live audio through a 2,048-frame stereo Wave-RAM ring buffer with assembly burst DMA.
- **IC30 2-Band EQ & 4-Bus Multi-Out:** Routes TVF and FX pairs to `Out 1/2`–`7/8` with `-12..+12 dB` EQ (`CC 16`/`17`/`18`).
- **93C46 EEPROM & User Bank:** Recalls preset, MIDI channel, bus, and EQ at boot (`0x28`–`0x2C`), plus 16 CRC32 slots (`U01–U16`).
- **Hardware Converter Clock:** Switches physical sample rate between `44.1`, `48.0`, and `32.0 kHz`.

### 3. Clean-Room 32 KB IC15 Boot ROM (`S760BOOT.BIN`)
- **EPROM Image:** [releases/os-images/S760BOOT.BIN](releases/os-images/S760BOOT.BIN) (exact `32,768` bytes, AM27C256 EPROM / MAME `S760_ROM_BOOT`).
- **Zero Proprietary Code:** Written in clean-room C and MCS-96 assembly ([bootrom/](bootrom/)) and built with our MCS-96 SDK.
- **Universal OS Boot:** Boots OS Next, S-760FX, and Original OS 2.24 from floppy or SCSI. Supports 3-try floppy retry and `0x40`/`0x50` headers.
- **Power-On `MODE` Setup Menu:** Sets Controller (`PANEL`/`MOUSE`/`RC-100`/`GB-6`), Boot Drive, SCSI ID, Contrast, TV System, and EEPROM Defaults.
- **Built-In `[F3]` Hardware Diagnostics:** Tests 1,008 KB System RAM, scans SCSI `0–6`, detects OP-760 CRT, and verifies EEPROM.

---

## MCS-96 C11/C++17 Compiler & Hardware SDK

The toolchain in [compiler/](compiler/) compiles C11, C++17, and Intel MCS-96 (`80C196KB`) assembly into bootable `.IMG` disks and `.BIN` ROMs. It includes a 16 KB bank planner, relocating linker, freestanding runtime, and hardware BSP (`compiler/sysroot/include/s760/`):

| BSP Header | Subsystem |
| :--- | :--- |
| `<s760/bsp.h>`, `<s760/console.h>` | Controller detection (`PANEL`/`MOUSE`/`RC-100`/`GB-6`), batched OP-760 VDP CRT, SED1335 graphical LCD, timers |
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

S760Studio emulates the Roland S-760 on Windows 10/11 (x64) with the native MAME core (`mames760`). It runs Original Roland OS 2.24, S-760 OS Next, and S-760FX over MIDI. Full CRT, front-panel LCD, Mouse/GB-6, floppy/Gotek, and SCSI/BlueSCSI interfaces are supported.

> **Firmware Notice:** All three clean-room images — [S760BOOT.BIN](releases/os-images/S760BOOT.BIN) (32 KB IC15 Boot ROM), [S760NEXT.IMG](releases/os-images/S760NEXT.IMG) (S-760 OS Next), and [S760FX.IMG](releases/os-images/S760FX.IMG) (S-760FX) — are included under [releases/os-images/](releases/os-images/) so you can run a 100% open-source S-760 stack out of the box. Original Roland OS 2.24, stock IC15 v1.11, and commercial sample disks are not included.

### Standalone Windows Downloads
- **[Download the Windows standalone ZIP](https://github.com/JefroB/s760-Emulator/releases/download/standalone-acceptance-2026-10-17-v4/s760-standalone-acceptance-2026-10-17-v4.zip)**
- **[Download the PowerShell installer helper](https://github.com/JefroB/s760-Emulator/releases/download/standalone-acceptance-2026-10-17-v4/install-acceptance-v4.ps1)**
- [Release page and checksums](https://github.com/JefroB/s760-Emulator/releases/tag/standalone-acceptance-2026-10-17-v4)

Requires Windows 10/11 x64 with [Visual C++ Redistributable (x64)](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist), [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/), and [.NET Framework 4.8](https://dotnet.microsoft.com/en-us/download/dotnet-framework/net48).

### Firmware & Media Paths (relative to `S760Studio.exe`)

| File | Path |
| :--- | :--- |
| **IC15 Boot ROM** (`S760BOOT.BIN` or user-supplied v1.11, raw 32 KB binary) | `roms/BOOT/` |
| **System OS Disk** (`S760NEXT.IMG`, `S760FX.IMG`, or OS 2.24 `S760224.IMG`) | `roms/System/` |
| **Sample Floppy Images** (720 KB or 1.44 MB `.IMG` / `.DSK`) | `roms/FDD/` |
| **SCSI Hard Disk / CD-ROM** (512B `.IMG` / 2048B `.ISO`) | `roms/SCSI/HD0.img`, `roms/SCSI/CD1.iso` |

For standalone setup, Gotek/SCSI workflows, `mames760.exe` CLI options, and `Roland_S760.vst3` DAW setup, see the [MAME Emulator Manual](docs/manuals/mame-emulator/README.md) and [VST3 Plugin Manual](docs/manuals/vst3-plugin/README.md).

---

## Verification & Automated MAME E2E Tests

Every OS feature is qualified in live 16 MHz MAME across both **Mouse/GB-6 + CRT** and **Rack Panel-Only + LCD** profiles:

```powershell
# Clean-room 32 KB IC15 Boot ROM E2E suite (6 tests: OS Next, S-760FX, OS 2.24, MODE setup, HW Diag, Rack LCD)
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

- `bootrom/` — **Clean-Room 32 KB IC15 Boot ROM** (`S760BOOT.BIN`) C/ASM source and builder.
- `os/` — **S-760 OS Next** C/ASM source tree and `build_os.py` builder.
- `compiler/` — **MCS-96 C11/C++17 Compiler, Linker, Banking Engine, BSP SDK**, and S-760FX builder.
- `releases/os-images/` — Ready-to-boot `S760BOOT.BIN`, `S760NEXT.IMG`, and `S760FX.IMG` images.
- `docs/manuals/` — Complete Owner's Manuals and live MAME screenshot archive.
- `docs/hardware/`, `docs/firmware/` — S-760 hardware memory maps, IC30/IC18/IC19/IC20 specs, and firmware analysis.
- `tests/` — Granular UI unit tests and native 16 MHz MAME E2E test suites.
