"""Comprehensive S-760 Owner's Manual (Sections 1-7) parity verification against os/ C sources."""
from pathlib import Path
import shutil
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def msvc():
    compiler = shutil.which("cl")
    assert compiler, "MSVC C compiler required"
    setup = Path(compiler).parents[7] / "Common7/Tools/VsDevCmd.bat"
    assert setup.is_file()
    initialized = subprocess.run(
        f'cmd /d /c call "{setup}" -no_logo -arch=x64 >nul && set',
        text=True,
        capture_output=True,
        check=True,
    )
    env = dict(
        line.split("=", 1)
        for line in initialized.stdout.splitlines()
        if "=" in line and not line.startswith("=")
    )
    return compiler, env


HARNESS_C = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "os_config.h"
#include "os_gfx.h"
#include "os_lcd.h"
#include "os_input.h"
#include "os_storage.h"
#include "os_engine.h"
#include "os_editor.h"
#include "os_ui.h"

static void check(int cond, const char *msg) {
    if (!cond) { fprintf(stderr, "MANUAL PARITY FAIL: %s\n", msg); exit(1); }
}

/* Mock Wave RAM (64K words = 128 KB) + Mock SCSI disk (6000 sectors) */
static int16_t mock_wave[65536];
static uint8_t mock_disk[6000 * 512];
static int mock_audio_plays = 0;
static int mock_audio_stops = 0;
static int mock_audio_captures = 0;
static unsigned wave_read_calls = 0;
static unsigned wave_read_words = 0;
static unsigned wave_max_read_words = 0;

int s760_media_open(unsigned sectors_per_track, uint32_t wave_words, s760_media *out) {
    (void)sectors_per_track; (void)wave_words;
    *out = 1;
    return S760_OK;
}
int s760_media_close(s760_media h) { (void)h; return S760_OK; }
int s760_wave_transfer(s760_media h, unsigned to_wave, uint32_t word_addr, void *buf, unsigned bytes, unsigned ticks) {
    (void)h; (void)ticks;
    uint32_t words = bytes / 2U;
    uint32_t off = word_addr & 0xFFFFU;
    if (off + words > 65536U) return S760_INVALID;
    if (to_wave) memcpy(&mock_wave[off], buf, bytes);
    else {
        memcpy(buf, &mock_wave[off], bytes);
        ++wave_read_calls;
        wave_read_words += words;
        if (words > wave_max_read_words) wave_max_read_words = words;
    }
    return S760_OK;
}
int s760_floppy_block(s760_media h, unsigned write, unsigned lba, void *buf, unsigned ticks) {
    (void)h; (void)ticks;
    if (lba >= 2880U) return S760_IO;
    if (write) memcpy(&mock_disk[lba * 512UL], buf, 512U);
    else memcpy(buf, &mock_disk[lba * 512UL], 512U);
    return S760_OK;
}
int s760_scsi_block(s760_media h, unsigned write, unsigned target, uint32_t lba, void *buf, unsigned bytes, unsigned ticks) {
    (void)h; (void)target; (void)ticks;
    if (lba >= 6000U || bytes != 512U) return S760_IO;
    if (write) memcpy(&mock_disk[lba * 512UL], buf, 512U);
    else memcpy(buf, &mock_disk[lba * 512UL], 512U);
    return S760_OK;
}
int s760_scsi_inquiry(s760_media h, unsigned target, void *buf, unsigned bytes, unsigned ticks) {
    (void)h; (void)target; (void)buf; (void)bytes; (void)ticks;
    return S760_NOT_READY;
}
int s760_scsi_read_capacity(s760_media h, unsigned target, void *buf, unsigned ticks) {
    (void)h; (void)target; (void)ticks;
    uint8_t *p = (uint8_t *)buf;
    uint32_t last = 5999U;
    p[0] = (uint8_t)(last >> 24); p[1] = (uint8_t)(last >> 16); p[2] = (uint8_t)(last >> 8); p[3] = (uint8_t)last;
    p[4] = 0; p[5] = 0; p[6] = 2; p[7] = 0; /* 512 bytes/sector */
    return S760_OK;
}
int s760_scsi_browser_open(s760_scsi_browser *b, s760_media m, unsigned t, void *r, unsigned c, unsigned tk) {
    (void)b;(void)m;(void)t;(void)r;(void)c;(void)tk; return S760_NOT_READY;
}
int s760_scsi_browser_entry(const s760_scsi_browser *b, unsigned i, s760_scsi_image_entry *e) {
    (void)b;(void)i;(void)e; return S760_NOT_READY;
}
int s760_scsi_browser_select(s760_scsi_browser *b, unsigned i, unsigned tk) {
    (void)b;(void)i;(void)tk; return S760_NOT_READY;
}
int s760_scsi_browser_sector512(s760_scsi_browser *b, uint32_t s, uint8_t *o, void *sc, unsigned tk) {
    (void)b;(void)s;(void)o;(void)sc;(void)tk; return S760_NOT_READY;
}
int s760_scsi_browser_block(s760_scsi_browser *b, unsigned w, uint32_t s, void *buf, unsigned n, unsigned tk) {
    (void)b;(void)w;(void)s;(void)buf;(void)n;(void)tk; return S760_NOT_READY;
}
int s760_audio_play(s760_media h, uint32_t l, uint32_t r, unsigned f) {
    (void)h;
    if (!f || f > 2048U || (l < r + f && r < l + f)) return S760_INVALID;
    mock_audio_plays++;
    return S760_OK;
}
int s760_audio_capture(s760_media h, uint32_t l, uint32_t r, unsigned f) {
    (void)h;
    if (!f || f > 2048U || !l || !r || (l < r + f && r < l + f)) return S760_INVALID;
    mock_audio_captures++;
    for (unsigned i = 0; i < f; ++i) {
        mock_wave[(l + i) & 0xFFFFU] = (int16_t)(((i & 15U) < 8U) ? 12000 : -12000);
    }
    return S760_OK;
}
int s760_audio_wait(s760_media h, unsigned t, unsigned *f) { (void)h; (void)t; if (f) *f = 256U; return S760_OK; }
int s760_audio_stop(s760_media h) { (void)h; mock_audio_stops++; return S760_OK; }
int s760_scsi_info(s760_media h, unsigned t, void *inq36, void *cap8, unsigned tk) { (void)h;(void)t;(void)inq36;(void)cap8;(void)tk; return S760_NOT_READY; }
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned tk) { (void)b;(void)m;(void)c;(void)r;(void)cap;(void)tk; return S760_NOT_READY; }
int s760_midi_write(s760_device d, uint8_t b, unsigned tk) { (void)d;(void)b;(void)tk; return S760_OK; }
unsigned __s760_irq_save(void) { return 0; }
void __s760_irq_restore(unsigned s) { (void)s; }

static void send_midi3(os_engine_ctx *eng, const os_storage_ctx *st, uint8_t b0, uint8_t b1, uint8_t b2) {
    os_engine_feed_midi_byte(eng, b0, st);
    os_engine_feed_midi_byte(eng, b1, st);
    os_engine_feed_midi_byte(eng, b2, st);
}

int main(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    static os_editor_ctx ed;
    static os_ui_state ui;
    static os_gfx_ctx gfx;
    static os_lcd_ctx lcd;

    /* ===== SECTION 1: Setup, Dual-Display & Input ===== */
    check(os_storage_init(&st, 0x200000UL) == S760_OK, "S1: storage init");
    check(os_engine_init(&eng, 0x200000UL) == S760_OK, "S1: engine init");
    os_editor_init(&ed);
    os_ui_init(&ui, 1U, &st, &eng, &ed);
    os_gfx_init(&gfx, OS_GFX_HEIGHT, OS_COL_BLACK, NULL, NULL);
    os_lcd_init(&lcd, NULL, NULL);
    os_ui_sync_lcd(&ui, &lcd);
    check(strcmp(lcd.lines[0], OS_NAME_STR) == 0, "S1: LCD header");
    check(strcmp(lcd.lines[1], "BROWSER") == 0, "S1: LCD screen mirror");

    /* ===== SECTION 2: Performance Mode (Multi-Timbral, EQ, MIDI Filters) ===== */
    os_engine_init_performance(&eng);
    os_engine_set_eq(&eng, 0U, 100U, 6, 8000U, -3, 4U);
    check(eng.out_eq[0].low_freq_hz == 100U && eng.out_eq[0].low_gain_db == 6, "S2: EQ low band");
    check(eng.out_eq[0].high_freq_hz == 8000U && eng.out_eq[0].high_gain_db == -3, "S2: EQ high band");

    /* Part Mute / Solo / Delete */
    eng.parts[0].mute = 1U;
    send_midi3(&eng, &st, 0x90, 60, 100);
    check(eng.active_voices == 0U, "S2: muted part blocks Note-On");
    eng.parts[0].mute = 0U;
    eng.parts[1].solo = 1U;
    send_midi3(&eng, &st, 0x90, 60, 100);
    check(eng.active_voices == 0U, "S2: solo on part 1 blocks part 0");
    eng.parts[1].solo = 0U;
    os_engine_delete_part(&eng, 2U);
    check(eng.parts[2].mute == 1U && eng.parts[2].level == 0U, "S2: delete part");

    /* MIDI Filters 1-3: Transpose + Velocity Curve + RX Gate (NULL storage for pure MIDI routing) */
    eng.parts[0].transpose = 12;
    eng.parts[0].vel_curve = 1U; /* Soft */
    send_midi3(&eng, NULL, 0x90, 60, 64);
    check(eng.active_voices == 1U, "S2: Note-On active");
    check(eng.synth.voices[0].note == 72U, "S2: transpose +12 applied");
    os_engine_panic(&eng);
    eng.parts[0].transpose = 0;

    /* ===== SECTION 3: Patch Mode (Key Split, Vel Split, Mono/Legato, Aftertouch) ===== */
    eng.parts[0].key_low = 48U;
    eng.parts[0].key_high = 72U;
    send_midi3(&eng, NULL, 0x90, 36, 100); /* below key split */
    check(eng.active_voices == 0U, "S3: key split filters out-of-range note");
    eng.parts[0].key_assign = OS_KEY_MONO;
    send_midi3(&eng, NULL, 0x90, 60, 100);
    send_midi3(&eng, NULL, 0x90, 64, 100);
    check(eng.active_voices == 1U, "S3: MONO key assign steals/releases previous note");
    eng.parts[0].key_assign = OS_KEY_POLY;
    os_engine_panic(&eng);

    /* Channel Aftertouch -> Cutoff */
    eng.parts[0].at_target = OS_CC_TGT_CUTOFF;
    os_engine_feed_midi_byte(&eng, 0xD0, &st);
    os_engine_feed_midi_byte(&eng, 77, &st);
    check(eng.parts[0].tvf_cutoff == 77U, "S3: Aftertouch modulates cutoff");

    /* ===== SECTION 4: Partial Mode (4-Layer SMT, TVF/TVA, Multi-Wave LFO) ===== */
    check(os_storage_record_sample(&st, "SOFT_LAY", 256U) == S760_OK, "S4: rec layer 0");
    check(os_storage_record_sample(&st, "HARD_LAY", 256U) == S760_OK, "S4: rec layer 1");
    eng.parts[0].smt_slots[0] = 0U; eng.parts[0].smt_vel_hi[0] = 63U;
    eng.parts[0].smt_slots[1] = 1U; eng.parts[0].smt_vel_hi[1] = 127U;
    eng.parts[0].tvf_mode = S760_TVF_HPF;
    eng.parts[0].lfo_waveform = S760_LFO_SQUARE;
    send_midi3(&eng, &st, 0x90, 60, 110); /* high velocity -> SMT slot 1 */
    check(eng.synth.voices[0].patch.wave_start == st.loaded[1].wave_word_addr, "S4: SMT selects layer 1");
    check(eng.synth.voices[0].patch.tvf.mode == S760_TVF_HPF, "S4: TVF HPF applied");
    check(eng.synth.voices[0].patch.lfo.waveform == S760_LFO_SQUARE, "S4: LFO square applied");
    check(eng.active_voices >= 1U, "S4: hardware synth voice triggered");
    os_engine_panic(&eng);

    /* ===== SECTION 5: Sample Mode & DSP Manipulation Suite ===== */
    check(os_editor_build_waveform(&ed, &st, 0U) == S760_OK && ed.peak_abs == 12000U, "S5: waveform overview");
    check(os_editor_auto_slice(&ed, &st, 0U) == S760_OK && ed.slice_count >= 1U, "S5: auto-slice");
    check(os_editor_snap_zero_crossing(&ed, &st, 0U) == S760_OK, "S5: zero-cross loop snap");
    st.loaded[0].loop_start = 64U; st.loaded[0].loop_end = 200U;
    check(os_editor_crossfade_loop(&ed, &st, 0U, 32U) == S760_OK, "S5: crossfade loop");
    check(os_editor_normalize(&ed, &st, 0U) == S760_OK && ed.peak_abs > 29000U, "S5: peak normalize");
    check(os_editor_compress(&ed, &st, 0U, 10000U, 4U) == S760_OK, "S5: compressor");
    check(os_editor_bit_reduce(&ed, &st, 0U, 8U) == S760_OK, "S5: 8-bit reduction");
    check(((uint16_t)mock_wave[st.loaded[0].wave_word_addr & 0xFFFFU] & 0x00FFU) == 0U, "S5: low 8 bits zeroed");
    check(os_editor_reverse(&ed, &st, 0U) == S760_OK, "S5: reverse");
    check(os_editor_mix(&ed, &st, 0U, 1U) == S760_OK, "S5: mix");
    check(os_editor_splice_erase(&ed, &st, 0U, 10U, 20U) == S760_OK, "S5: splice erase");
    check(mock_wave[(st.loaded[0].wave_word_addr + 15U) & 0xFFFFU] == 0, "S5: erased frames silent");
    check(os_editor_splice_cut(&ed, &st, 0U, 10U, 20U) == S760_OK && st.loaded[0].frame_count == 246U, "S5: splice cut");
    check(os_editor_time_stretch(&ed, &st, 0U, 150U) == S760_OK && st.loaded[0].frame_count == 369U, "S5: time stretch 150%");
    check(os_editor_auto_trim(&ed, &st, 0U, 100U) == S760_OK, "S5: auto_trim pushes undo");
    check(os_editor_undo(&ed, &st, 0U) == S760_OK && st.loaded[0].frame_count == 369U, "S5: undo restores frame_count");
    check(os_editor_rate_convert(&ed, &st, 0U, 2U) == S760_OK && st.loaded[0].sample_rate_hz == 22050UL, "S5: rate convert 2x");
    check(os_editor_undo(&ed, &st, 0U) == S760_NOT_READY, "S5: destructive rate_convert invalidates metadata undo");
    check(os_editor_defrag_wave_ram(&st) == S760_OK, "S5: wave RAM defrag");

    /* ===== SECTION 6: Disk & Media Storage (Format, Save, Write Protect, Delete) ===== */
    st.active_dev = OS_DEV_HD0;
    st.total_sectors = 6000U;
    st.write_protect = 0U;
    check(os_storage_format_roland(&st, "MANUAL_TEST     ") == S760_OK, "S6: format Roland HDD");
    check(st.mounted_fs == OS_FS_ROLAND, "S6: mounted formatted Roland FS");
    st.write_protect = 1U;
    check(os_storage_save_roland_sample(&st, 0U, 0U) == S760_READ_ONLY, "S6: write protect blocks save");
    st.write_protect = 0U;
    check(os_storage_save_roland_sample(&st, 0U, 0U) == S760_OK && st.item_count == 1U, "S6: save sample to Roland HDD");
    check(os_storage_delete_loaded(&st, 1U) == S760_OK && st.loaded_count == 1U, "S6: delete workspace sample");

    /* ===== SECTION 7: System Config, Mark/Jump (01-10), Setlists ===== */
    check(eng.master_tune_tenths_hz == 4400U, "S7: master tune 440.0Hz");
    check(eng.control_ch == 15U && eng.sysex_device_id == 17U, "S7: MIDI control ch & SysEx ID");
    check(sizeof(os_mark_bookmark) == 4U, "S7: packed bookmark occupies 4 bytes");
    check(os_editor_jump(&ed, 9U, 0, 0, 0) == S760_NOT_READY, "S7: empty mark remains invalid");
    check(os_editor_mark(&ed, 9U, OS_SCR_PATCH, 3U, 4U) == S760_OK, "S7: Mark slot 10");
    uint8_t jscr = 0, jpart = 0; uint16_t jfoc = 0;
    check(os_editor_jump(&ed, 9U, &jscr, &jfoc, &jpart) == S760_OK &&
          jscr == OS_SCR_PATCH && jfoc == 3U && jpart == 4U, "S7: Jump slot 10");
    check(sizeof(os_setlist_slot) == 48U, "S7: packed setlist occupies 48 bytes");
    for (uint8_t slot = 0U; slot < OS_SETLIST_SLOTS; ++slot) {
        for (uint8_t p = 0U; p < OS_MAX_PARTS; ++p) {
            eng.parts[p].mute = (uint8_t)((p + slot) & 1U);
            eng.parts[p].level = (uint8_t)(40U + p + slot);
            eng.parts[p].tvf_cutoff = (uint8_t)(60U + p + slot);
        }
        os_editor_save_setlist(&ed, slot, "LIVE", &eng);
    }
    for (uint8_t slot = 0U; slot < OS_SETLIST_SLOTS; ++slot) {
        for (uint8_t p = 0U; p < OS_MAX_PARTS; ++p) {
            eng.parts[p].mute = 0U;
            eng.parts[p].level = 0U;
            eng.parts[p].tvf_cutoff = 0U;
        }
        os_editor_recall_setlist(&ed, slot, &eng);
        for (uint8_t p = 0U; p < OS_MAX_PARTS; ++p) {
            check(eng.parts[p].mute == (uint8_t)((p + slot) & 1U) &&
                  eng.parts[p].level == (uint8_t)(40U + p + slot) &&
                  eng.parts[p].tvf_cutoff == (uint8_t)(60U + p + slot),
                  "S7: all setlist parts recall independently");
        }
    }

    /* A cache-less sample must inspect beyond each bin's leading words while
     * keeping Wave RAM reads bounded to two eight-word slices per LCD bin. */
    memset(mock_wave, 0, sizeof(mock_wave));
    mock_wave[20] = 28000;
    static os_storage_ctx fallback_st;
    static os_editor_ctx fallback_ed;
    os_editor_init(&fallback_ed);
    fallback_st.media_open = 1U;
    fallback_st.loaded_count = 1U;
    fallback_st.loaded[0].in_use = 1U;
    fallback_st.loaded[0].frame_count = 4096U;
    fallback_st.loaded[0].wave_word_addr = OS_WAVE_USER_BASE;
    fallback_st.loaded[0].source_fs = OS_FS_ROLAND;
    wave_read_calls = wave_read_words = wave_max_read_words = 0U;
    check(os_editor_build_waveform(&fallback_ed, &fallback_st, 0U) == S760_OK,
          "S5: bounded fallback builds");
    check(fallback_ed.wave_valid && fallback_ed.peak_abs == 28000U &&
          fallback_ed.wave_max[0] >= 109,
          "S5: spread fallback preserves a late-bin impulse");
    check(wave_read_calls <= 2U * OS_WAVE_LCD_COLS &&
          wave_read_words <= 16U * OS_WAVE_LCD_COLS && wave_max_read_words <= 8U,
          "S5: fallback read budget and burst bound");

    /* LCD projection must combine both CRT extrema, even when their signs
     * occur in adjacent source columns. */
    static os_storage_ctx cache_st;
    static os_editor_ctx cache_ed;
    os_editor_init(&cache_ed);
    cache_st.media_open = 1U;
    cache_st.loaded_count = 1U;
    cache_st.loaded[0].in_use = 1U;
    cache_st.loaded[0].frame_count = 4096U;
    cache_st.loaded[0].source_fs = OS_FS_ROLAND | OS_SOURCE_WAVE_CACHE_VALID;
    mock_wave[OS_WAVE_CACHE_BASE] = (int16_t)0x6400U;
    mock_wave[OS_WAVE_CACHE_BASE + 1U] = (int16_t)0x009CU;
    mock_wave[OS_WAVE_CACHE_BASE + OS_WAVE_COLS] = 28000;
    check(os_editor_build_waveform(&cache_ed, &cache_st, 0U) == S760_OK &&
          cache_ed.wave_valid && cache_ed.peak_abs == 28000U &&
          cache_ed.wave_min[0] == -100 && cache_ed.wave_max[0] == 100,
          "S5: LCD pair projection keeps both signed extrema");

    /* A chop has a different visible range from its source. It must not
     * inherit the source's full-sample waveform cache identity. */
    static os_storage_ctx chop_st;
    static os_editor_ctx chop_ed;
    os_editor_init(&chop_ed);
    chop_st.media_open = 1U;
    chop_st.loaded_count = 1U;
    chop_st.loaded[0].in_use = 1U;
    chop_st.loaded[0].frame_count = 1024U;
    chop_st.loaded[0].wave_word_addr = OS_WAVE_USER_BASE;
    chop_st.loaded[0].source_fs = OS_FS_ROLAND | OS_SOURCE_WAVE_CACHE_VALID;
    chop_ed.active_sample = 0U;
    chop_ed.slice_count = 3U;
    chop_ed.slices[0] = 0U;
    chop_ed.slices[1] = 256U;
    chop_ed.slices[2] = 512U;
    check(os_editor_slice_to_keys(&chop_ed, &chop_st, 0U, 60U, 0) == S760_OK,
          "S5: slice source into three keys");
    check(chop_st.loaded_count == 3U, "S5: three chop views created");
    for (uint8_t i = 0U; i < chop_st.loaded_count; ++i) {
        check(!OS_SOURCE_WAVE_CACHE_HAS(&chop_st.loaded[i]),
              "S5: narrowed chop cannot reuse full-sample waveform cache");
    }

    printf("All S-760 Manual Sections 1-7 parity tests passed!\n");
    return 0;
}
"""


def test_s760_manual_sections_1_to_7_parity(tmp_path, msvc):
    compiler, env = msvc
    harness = tmp_path / "manual_parity.c"
    harness.write_text(HARNESS_C, encoding="utf-8")
    exe = tmp_path / "manual_parity.exe"

    sources = [
        harness,
        ROOT / "os/src/os_gfx.c",
        ROOT / "os/src/os_lcd.c",
        ROOT / "os/src/os_input.c",
        ROOT / "os/src/os_wav.c",
        ROOT / "os/src/os_storage.c",
        ROOT / "os/src/os_engine.c",
        ROOT / "os/src/os_editor.c",
        ROOT / "os/src/os_ui.c",
        ROOT / "os/src/os_ota.c",
        ROOT / "tests/fixtures/os_next_ota_bsp.c",
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
        ROOT / "compiler/bsp/roland_fs.c",
        ROOT / "compiler/bsp/akai_fs.c",
    ]
    inc_dir = tmp_path / "inc"
    shutil.copytree(ROOT / "compiler/sysroot/include/s760", inc_dir / "s760")
    cmd = [
        compiler, "/nologo", "/std:c11", "/W3", "/O1",
        f"/I{ROOT / 'os/include'}",
        f"/I{inc_dir}",
        *[str(s) for s in sources],
        f"/Fe:{exe}",
    ]
    res = subprocess.run(cmd, cwd=tmp_path, env=env, text=True, capture_output=True, timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr

    ran = subprocess.run([str(exe)], cwd=tmp_path, text=True, capture_output=True, timeout=30)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "All S-760 Manual Sections 1-7 parity tests passed!" in ran.stdout
