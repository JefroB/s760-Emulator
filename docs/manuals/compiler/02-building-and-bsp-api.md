# Chapter 2 — Build Commands and BSP API Reference

[Previous: Chapter 1 — Architecture and Banking](01-architecture-and-banking.md) | [Index](README.md) | [Next: Chapter 3 — Optimization and Qualification](03-optimization-and-qualification.md)

---

## 1. Standard Build Commands

Run all commands from the `D:\S-760` workspace root with Python 3.10 or newer.

### Build a Minimal Assembly OS Disk

```powershell
python -m compiler.s760_os_build --project examples/minimal_os --target os_disk --output temp/work/compiler/minimal.IMG
```

### Build S-760 OS Next (`S760NEXT.IMG`)

```powershell
python os/build_os.py --output temp/work/os-next --runtime temp/work/os-next/rt
```

### Build S-760FX (`S760FX.IMG`)

```powershell
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue temp/work/s760fx-build/fixture, temp/work/s760fx/S760FX.IMG
python -m compiler.s760_fx_build --work temp/work/s760fx-build --output temp/work/s760fx/S760FX.IMG
```

---

## 2. Board Support Package (BSP) Headers

Include headers from `compiler/sysroot/include/s760/`:

| Header | Hardware Subsystem | Key Entry Points |
| :--- | :--- | :--- |
| `<s760/bsp.h>` | Controller, LCD, CRT, Panel, Pointer, Timer | `s760_bsp_configure`, `s760_bsp_open`, `s760_display_init`, `s760_lcd_write`, `s760_panel_read`, `s760_timer_now` |
| `<s760/console.h>` | Batched VDP + `FX=6` SED1335 LCD | `s760_console_open`, `__s760_console_batch`, `s760_console_input` |
| `<s760/media.h>` | Floppy, SCSI, BlueSCSI, Wave DMA, ADC/DAC | `s760_media_open`, `s760_floppy_block`, `s760_scsi_block`, `s760_wave_transfer`, `s760_audio_capture`, `s760_audio_play`, `s760_audio_duplex` |
| `<s760/midi.h>` | 31,250 Baud MIDI RX/TX Parser | `s760_midi_read`, `s760_midi_parser_init`, `s760_midi_parser_feed` |
| `<s760/roland_fs.h>` | Roland S-760/S-770 Filesystem | `s760_roland_fs_open`, `s760_roland_fs_read_sample_pcm`, `s760_roland_fs_save_sample`, `s760_roland_fs_format` |
| `<s760/akai_fs.h>` | Akai S1000 Filesystem | `s760_akai_fs_open`, `s760_akai_fs_volume_info`, `s760_akai_fs_read_sample_pcm` |
| `<s760/synth.h>` | 24-Voice IC29 Synth + TVF/TVA/LFO | `s760_synth_init`, `s760_synth_note_on`, `s760_synth_note_off`, `s760_synth_set_channel_tvf`, `s760_synth_tick` |

### Audio DMA Safety Rules

- Keep Left and Right Wave RAM buffers non-overlapping when calling `s760_audio_capture` or `s760_audio_play`.
- Keep single capture or playback transfer length at or below `2,048` frames per call.
- Align stack buffers passed to SCSI or DMA APIs with `_Alignas(2)`.
