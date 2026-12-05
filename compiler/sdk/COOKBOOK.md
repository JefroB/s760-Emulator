# Roland S-760 Application SDK Cookbook

> Target: `roland-s760-s80c196kb-v1` (Intel S80C196KB, 16-bit little-endian, banked memory, `s760-abi-v1`).
> Evidence scope: Host contract suites and MCS-96 C11/C++17 compilation (`O0` and `O2`) plus native MAME execution verify all recipes below. Physical S-760 hardware acceptance for new Task 26 application services remains tracked separately under Task 26.10 and `BUG-313` hardware sign-off.

## 1. Public SDK Header & BSP Inventory

| Subsystem | Header | BSP Implementation | Verification Suite |
| --- | --- | --- | --- |
| Core BSP (LCD/CRT, Panel, Mouse/GB-6, Timer, Raw MIDI) | `<s760/bsp.h>` | `compiler/bsp/basic.c`, `io.asm` | `tests/toolchain/test_bsp_basic.py` |
| Console / Text UI | `<s760/console.h>` | `compiler/bsp/console.c`, `console_io.asm` | `tests/toolchain/test_console_sdk.py` |
| Floppy, SCSI, BlueSCSI Collections, Wave RAM & Audio | `<s760/media.h>` | `compiler/bsp/media.c`, `audio_global.c`, `wave.asm` | `tests/toolchain/test_bsp_media.py`, `test_scsi_handshake.py`, `test_collection_stock*.py` |
| MIDI Parser, TX Encoder, CC Bindings & Channel State | `<s760/midi.h>` | `compiler/bsp/midi.c` | `tests/toolchain/test_midi_sdk.py` |
| Roland Floppy/HDD/CD Reader & Failure-Safe Writer | `<s760/roland_fs.h>` | `compiler/bsp/roland_fs.c` | `tests/toolchain/test_roland_fs_sdk.py`, `test_roland_write_sdk.py` |
| Akai S1000 ISO Reader, Linear Resampler & Roland Converter | `<s760/akai_fs.h>` | `compiler/bsp/akai_fs.c` | `tests/toolchain/test_akai_fs_sdk.py` |
| Synth Voices, Pitch, Pan, TVF, ADSR Envelopes & LFO | `<s760/synth.h>` | `compiler/bsp/synth.c` | `tests/toolchain/test_synth_sdk.py` |
| Application Services (Confirm Gate, IRQ Work Ring, CRC32 Persist) | `<s760/app.h>` | `compiler/bsp/app.c` | `tests/toolchain/test_app_services_sdk.py` |

All new APIs follow four strict S-760 rules:
1. **No heap allocation:** Every parser, volume handle, synth engine, and queue lives in caller-owned near/static storage.
2. **Checked units:** Disk I/O uses 512-byte logical sectors (floppy/HDD/ISO translation), sample positions use PCM frames, wave RAM addresses use 16-bit words (`<= 0x1000000`).
3. **Explicit write authorization:** Read-only optical targets (`is_read_only_target = 1`) and read-only persistence stores (`writable = 0`) reject writes with `S760_READ_ONLY` without mutating media.
4. **Error preservation:** Underlying `s760_bsp_error` and `s760_media_error` codes (`S760_TIMEOUT`, `S760_IO`, `S760_NO_DEVICE`, `S760_READ_ONLY`, `S760_SHORT`) are propagated unchanged.

---

## 2. Recipe: MIDI RX Parsing, CC Binding & Synth Control

Use `s760_midi_rx_queue` in an IRQ/polling loop, drain into `s760_midi_parser` in foreground, bind CCs to parameters with `s760_midi_binding`, and feed decoded messages directly into `s760_synth_process_midi()`.

```c
#include <s760/midi.h>
#include <s760/synth.h>

static s760_midi_rx_queue g_rx;
static s760_midi_parser g_parser;
static uint8_t g_sysex_buf[64];
static s760_synth g_synth;
static s760_midi_binding g_cutoff_bind;

static void on_midi_msg(void *ctx, const s760_midi_message *msg) {
 s760_synth *synth = (s760_synth *)ctx;
 int32_t cutoff = 0;
 /* Route CC 74 (brightness) on channel 0 to TVF cutoff 0..127 with smoothing */
 if (s760_midi_binding_apply(&g_cutoff_bind, msg, &cutoff)) {
  synth->default_patch.tvf.cutoff = (uint8_t)cutoff;
 }
 /* Route Note On/Off, Sustain (CC 64), Pitch Bend, and All Notes Off (CC 123) */
 s760_synth_process_midi(synth, msg);
}

void midi_synth_setup(s760_synth_dsp_sink sink, void *sink_ctx) {
 s760_midi_rx_init(&g_rx);
 s760_midi_parser_init(&g_parser, g_sysex_buf, sizeof(g_sysex_buf));
 s760_midi_binding_init(&g_cutoff_bind, 0, S760_MIDI_BIND_CC, 74, 0, 127, 4);
 s760_synth_init(&g_synth, 0x100000UL, 16, S760_STEAL_OLDEST_RELEASING, 0, sink, sink_ctx);
}

void midi_synth_poll(void) {
 uint8_t byte;
 s760_midi_message msg;
 while (s760_midi_rx_pop(&g_rx, &byte) == S760_OK) {
  if (s760_midi_parser_feed(&g_parser, byte, &msg) > 0) {
   on_midi_msg(&g_synth, &msg);
  }
 }
 s760_synth_tick(&g_synth);
}
```

- **Running status & Real-Time interleaving:** `0xF8..0xFF` bytes fire immediately without corrupting running status or an in-progress SysEx.
- **Overflow recovery:** If `s760_midi_rx_push_isr` overflows, `s760_midi_rx_pop` flags resynchronization so partial messages never trigger spurious notes.

---

## 3. Recipe: Reading & Writing Genuine Roland Floppy, HDD & CD-ROM Media

Roland S-760/S-770 volumes are identified by `"S770 MR25A\0"` at sector 0 offset `4..14` (never offset 0):
- Byte `15 == 'P'`: System Disk (rejected by `s760_roland_open` so OS disks are never mistaken for sample volumes).
- Byte `15 == '3'` / `'2'`: 720 KB DD / 1.44 MB HD floppy (contiguous PCM pool starting at sector `252`).
- Byte `15 == 0x00`: SCSI HDD or CD-ROM library (FAT at sector `0x0404`, directories at `0x0504..0x066C`, 48-byte sample parameter records at `0x12AC`, 18-sector PCM clusters starting at `0x15AC`).

```c
#include <s760/roland_fs.h>

static uint8_t g_sec512[512];

int load_first_sample(s760_sector512_read reader, void *io_ctx, uint32_t total_secs,
 s760_media media, uint32_t wave_addr, uint32_t max_words, uint32_t *loaded_words) {
 s760_roland_fs fs;
 s760_roland_sample_info info;
 int rc = s760_roland_open(&fs, reader, io_ctx, total_secs, g_sec512);
 if (rc != S760_OK) return rc;
 rc = s760_roland_read_sample(&fs, 0, &info);
 if (rc != S760_OK) return rc;
 return s760_roland_load_sample_to_wave(&fs, &info, media, wave_addr, max_words, 2000, loaded_words);
}
```

For writable floppy or SCSI HDD sessions:
1. Call `s760_roland_enable_write(&fs, writer, io_ctx, /*is_read_only_target=*/0)`.
2. Call `s760_roland_write_sample(...)`. Writes execute in failure-safe order (**PCM -> FAT -> parameter record -> directory -> header count**), preserving all untouched objects and unknown parameter bytes.
3. For read-only CD-ROM targets, pass `is_read_only_target = 1`; `s760_roland_enable_write` returns `S760_READ_ONLY` with zero writes.

For host-side Roland SCSI/ISO image mastering and inspection (using only Python's standard library inside the installed SDK):

```powershell
python -m compiler.s760_roland_image create D:/projects/my_lib.iso --label "MY S760 LIB"
python -m compiler.s760_roland_image add-sample D:/projects/my_lib.iso D:/projects/my_lib_v2.iso --name "LEAD SAW" --wav D:/projects/lead.wav --root-key 60
python -m compiler.s760_roland_image inspect D:/projects/my_lib_v2.iso
```

Source images are never modified in-place, and `--read-only-target` rejects optical target writes without touching disk.

---

## 4. Recipe: Importing & Converting Akai S1000 CD/ISO Libraries

`s760_akai_open` reads genuine Akai S1000 partitions (8 KB blocks, 16-byte volume directory at `0x00CA`, FAT at `0x070A`, 24-byte file directory, 150-byte sample/program/keygroup headers, 41-character Akai alphabet).

```c
#include <s760/akai_fs.h>

int inspect_and_convert_akai(s760_sector512_read reader, void *io_ctx, uint32_t total_secs,
 s760_roland_sample_info *out_sample, s760_akai_convert_report *report) {
 s760_akai_fs akai;
 s760_akai_volume vol;
 s760_akai_entry ent;
 s760_akai_sample smp;
 int rc = s760_akai_open(&akai, reader, io_ctx, total_secs);
 if (rc != S760_OK) return rc;
 rc = s760_akai_read_volume(&akai, 0, &vol);
 if (rc != S760_OK) return rc;
 rc = s760_akai_read_entry(&akai, &vol, 0, &ent);
 if (rc != S760_OK) return rc;
 rc = s760_akai_read_sample(&akai, &ent, &smp);
 if (rc != S760_OK) return rc;
 return s760_akai_sample_to_roland(&smp, out_sample, report);
}
```

- If `smp.sample_rate_hz != 44100`, use `s760_akai_resample_linear(...)` to convert to 44.1 kHz before writing to wave RAM or Roland media.
- Check `report->flags` for explicit loss reporting (`S760_AKAI_LOSS_RESAMPLED`, `S760_AKAI_LOSS_LOOP_CLAMPED`, `S760_AKAI_LOSS_FILTER_APPROX`, etc.). Source Akai bytes are never modified.

---

## 5. Recipe: Release-Gated Confirmations, IRQ Work Ring & CRC32 Persistence

```c
#include <s760/app.h>

static s760_confirm_dialog g_confirm;
static s760_work_queue g_work;
static s760_persist_store g_store;

void enter_save_dialog(uint16_t current_buttons, uint16_t ok_bit, uint16_t cancel_bit) {
 /* Any button held on entry MUST be released before a rising edge confirms! */
 s760_confirm_init(&g_confirm, current_buttons, ok_bit, cancel_bit);
}

int save_user_settings(s760_sector512_read r, s760_sector512_write w, void *ctx,
 uint32_t owned_lba, const void *cfg, uint16_t len) {
 /* Ping-pong across 2 explicitly owned sectors so power loss preserves prior record */
 int rc = s760_persist_init(&g_store, r, w, ctx, owned_lba, 2, 1);
 if (rc != S760_OK) return rc;
 return s760_persist_save(&g_store, 0x0100, cfg, len);
}
```

- Use `s760_work_push_isr` inside interrupts and drain with `s760_work_pop` in foreground; monitor `s760_work_overflows(&g_work)`.
- Use `s760_app_save_and_reload_sample` to commit recorded PCM into Roland storage, verify exact PCM readback, and produce an `s760_voice_patch` ready for `s760_synth_note_on`.

---

## 6. Building & Verifying from an Installed SDK

See [README.md](README.md) and [EXAMPLES.md](EXAMPLES.md) for packaging and installation commands. To compile the combined Task 26/27 C11 and C++17 sampler client example against the installed SDK:

```powershell
python -I -S D:/SDK/installed/compiler/sdk/s760.py compile D:/SDK/installed/compiler/examples/sampler_sdk/project.json -o D:/projects/sampler-sdk-out
```
