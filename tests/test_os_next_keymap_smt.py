"""TDD test suite for S-760 OS Next Keymap, Auto-Slice (with Sensitivity) to Keys,
Custom 4-Layer SMT Velocity Layers (single samples & sample sets),
and backwards-compatible Roland Patch key-to-partial volume loading.
"""
from pathlib import Path
import shutil
import subprocess
import pytest

from tests.c_line_coverage import get_msvc_env

ROOT = Path(__file__).resolve().parents[1]

TDD_HARNESS_C = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "os_config.h"
#include "os_gfx.h"
#include "os_lcd.h"
#include "os_input.h"
#include "os_wav.h"
#include "os_storage.h"
#include "os_engine.h"
#include "os_editor.h"
#include "os_ui.h"
#include "os_text.h"

static void check(int cond, const char *msg) {
    if (!cond) { fprintf(stderr, "FAIL: %s\n", msg); exit(1); }
}

/* ---- In-memory hardware, Wave RAM & Roland floppy mocks ---- */
#define MOCK_WAVE_WORDS 131072U
static int16_t g_wave_ram[MOCK_WAVE_WORDS];
static uint8_t g_roland_fdd[2880 * 512];
static uint32_t g_last_play_addr = 0;
static unsigned g_last_play_frames = 0;
static char g_crt_rows[OS_TXT_ROWS][OS_TXT_COLS + 1U];

static int capture_crt_row(void *user, uint8_t row, const uint16_t cells[OS_TXT_COLS]) {
    (void)user;
    if (row < OS_TXT_ROWS) {
        for (unsigned c = 0; c < OS_TXT_COLS; ++c) {
            uint8_t ch = (uint8_t)(cells[c] & 0xFFU);
            g_crt_rows[row][c] = (ch >= 32U && ch < 127U) ? (char)ch : ' ';
        }
        g_crt_rows[row][OS_TXT_COLS] = '\0';
    }
    return S760_OK;
}

static void wr16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void wr32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24);
}

static void build_mock_roland_floppy_with_patch_splits(void) {
    memset(g_roland_fdd, 0, sizeof(g_roland_fdd));
    memcpy(g_roland_fdd + 4, "S770 MR25A", 10);
    g_roland_fdd[0x0F] = '2'; /* 1.44MB HD floppy sample disk */
    memcpy(g_roland_fdd + 0x20, "PATCH SPLIT TEST", 16);
    wr16(g_roland_fdd + 0x106, 1); /* volume_count */
    wr16(g_roland_fdd + 0x108, 1); /* perf_count */
    wr16(g_roland_fdd + 0x10A, 1); /* patch_count */
    wr16(g_roland_fdd + 0x10C, 3); /* partial_count */
    wr16(g_roland_fdd + 0x10E, 3); /* sample_count */

    /* Patch 0 at sector 71 (offset 0): explicit non-midpoint key_to_partial[88]
     * MIDI 21..47 -> partial 0, MIDI 48..71 -> partial 1, MIDI 72..108 -> partial 2 */
    uint8_t *patch = g_roland_fdd + 71U * 512U;
    memcpy(patch, "TEST SPLIT PATCH", 16);
    for (unsigned k = 0; k < 88U; ++k) {
        uint8_t note = (uint8_t)(21U + k);
        if (note <= 47U) patch[0x20U + k] = 0U;
        else if (note <= 71U) patch[0x20U + k] = 1U;
        else patch[0x20U + k] = 2U;
    }

    for (unsigned i = 0; i < 3U; ++i) {
        uint8_t *pt = g_roland_fdd + 135U * 512U + i * 128U;
        memcpy(pt, "PARTIAL         ", 16);
        pt[0x15U] = 0U;
        pt[0x4BU] = 0U;
        pt[0x4CU] = 100U;
        pt[0x4DU] = 12U;
        pt[0x5AU] = 64U;
    }

    uint8_t *fat = g_roland_fdd + 3U * 512U;
    wr16(fat + 2U * 2U, 0x7FFFU);
    wr16(fat + 3U * 2U, 0x7FFFU);
    wr16(fat + 4U * 2U, 0x7FFFU);

    /* Deliberately give root_keys 60, 62, 64 so midpoint splits would differ
     * from the on-disk Patch key_to_partial[] (21..47, 48..71, 72..108)! */
    static const uint8_t roots[3] = { 60U, 62U, 64U };
    static const char *const names[3] = { "BASS_LOW        ", "MID_LEAD        ", "HIGH_TOP        " };
    for (unsigned i = 0; i < 3U; ++i) {
        uint8_t *sp = g_roland_fdd + 199U * 512U + i * 48U;
        memcpy(sp, names[i], 16);
        wr32(sp + 0x10U, 0UL << 8);
        wr32(sp + 0x14U, 0UL << 8);
        wr32(sp + 0x18U, 512UL << 8);
        sp[0x24U] = 2U;
        wr16(sp + 0x28U, (uint16_t)(2U + i));
        wr16(sp + 0x2AU, 1U);
        sp[0x2CU] = 0U;
        sp[0x2DU] = roots[i];
    }
}

/* ---- BSP hardware stubs ---- */
int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a; (void)b; *o = 1; return S760_OK; }
int s760_media_close(s760_media h) { (void)h; return S760_OK; }
int s760_wave_transfer(s760_media h, unsigned dir, uint32_t word_addr, void *buf, unsigned bytes, unsigned tk) {
    (void)h; (void)tk;
    uint32_t off = word_addr % MOCK_WAVE_WORDS;
    uint32_t words = bytes / 2U;
    if (off + words > MOCK_WAVE_WORDS) return S760_INVALID;
    if (dir == 0U) memcpy(buf, g_wave_ram + off, bytes);
    else memcpy(g_wave_ram + off, buf, bytes);
    return S760_OK;
}
int s760_floppy_block(s760_media h, unsigned dir, unsigned lba, void *buf, unsigned tk) {
    (void)h; (void)tk;
    if (lba >= 2880U) return S760_IO;
    if (dir == 0U) memcpy(buf, g_roland_fdd + (size_t)lba * 512U, 512U);
    else memcpy(g_roland_fdd + (size_t)lba * 512U, buf, 512U);
    return S760_OK;
}
int s760_scsi_info(s760_media m, unsigned tgt, void *inq, void *cap, unsigned t) {
    (void)m;(void)tgt;(void)inq;(void)cap;(void)t; return S760_NOT_READY;
}
int s760_scsi_block(s760_media m, unsigned wr, unsigned tgt, uint32_t lba, void *buf, unsigned len, unsigned t) {
    (void)m;(void)wr;(void)tgt;(void)lba;(void)buf;(void)len;(void)t; return S760_NOT_READY;
}
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned t) {
    (void)b;(void)m;(void)c;(void)r;(void)cap;(void)t; return S760_UNSUPPORTED;
}
int s760_scsi_browser_entry(const s760_scsi_browser *b, unsigned idx, s760_scsi_image_entry *out) { (void)b;(void)idx;(void)out; return S760_UNSUPPORTED; }
int s760_scsi_browser_select(s760_scsi_browser *b, unsigned idx, unsigned t) { (void)b;(void)idx;(void)t; return S760_UNSUPPORTED; }
int s760_scsi_browser_block(s760_scsi_browser *b, unsigned wr, uint32_t lba, void *buf, unsigned len, unsigned t) { (void)b;(void)wr;(void)lba;(void)buf;(void)len;(void)t; return S760_UNSUPPORTED; }
int s760_scsi_browser_sector512(s760_scsi_browser *b, uint32_t sec, void *buf, void *scr, unsigned t) { (void)b;(void)sec;(void)buf;(void)scr;(void)t; return S760_UNSUPPORTED; }
int s760_audio_play(s760_media h, uint32_t a, uint32_t b, unsigned n) {
    (void)h; (void)b;
    g_last_play_addr = a;
    g_last_play_frames = n;
    return S760_OK;
}
int s760_audio_stop(s760_media h) { (void)h; return S760_OK; }
int s760_audio_capture(s760_media m, uint32_t l, uint32_t r, unsigned f) { (void)m;(void)l;(void)r;(void)f; return S760_OK; }
int s760_audio_wait(s760_media m, unsigned t, unsigned *out) { (void)m;(void)t;*out=256U;return S760_OK; }
int s760_midi_write(s760_device d, uint8_t v, unsigned t) { (void)d;(void)v;(void)t; return S760_OK; }
uint32_t __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(uint32_t s) { (void)s; }
int s760_console_write_n(const char *s, unsigned n) { (void)s;(void)n; return S760_OK; }
int s760_console_set_cursor(unsigned x, unsigned y) { (void)x;(void)y; return S760_OK; }
int s760_console_clear(void) { return S760_OK; }
int s760_vdp_text_write_row(unsigned r, const uint8_t *t, const uint8_t *a, unsigned n) { (void)r;(void)t;(void)a;(void)n; return S760_OK; }
int s760_vdp_set_palette_entry(unsigned idx, uint8_t r, uint8_t g, uint8_t b) { (void)idx;(void)r;(void)g;(void)b; return S760_OK; }
int s760_lcd_init(void) { return S760_OK; }
int s760_lcd_write_bytes(const uint8_t *b, unsigned n) { (void)b;(void)n; return S760_OK; }
int s760_lcd_set_cursor(unsigned a) { (void)a; return S760_OK; }
int s760_lcd_set_contrast(uint8_t c) { (void)c; return S760_OK; }
int s760_eeprom_read_word(uint8_t a, uint16_t *o) { (void)a; *o = 0; return S760_OK; }
int s760_eeprom_write_word(uint8_t a, uint16_t v) { (void)a;(void)v; return S760_OK; }
int s760_midi_read_byte(uint8_t *o) { (void)o; return S760_NOT_READY; }
int s760_midi_write_byte(uint8_t b) { (void)b; return S760_OK; }
int s760_input_poll(uint8_t *p, int8_t *dx, int8_t *dy, uint8_t *b) { (void)p;(void)dx;(void)dy;(void)b; return S760_OK; }
uint16_t s760_ticks_read(void) { return 0; }
static int noop_gfx_flush(void *u, uint16_t x, uint16_t y, uint16_t w, uint16_t h, const uint8_t *px) {
    (void)u;(void)x;(void)y;(void)w;(void)h;(void)px; return S760_OK;
}
static int noop_lcd_flush(void *u, uint16_t off, const uint8_t *b, uint16_t n) {
    (void)u;(void)off;(void)b;(void)n; return S760_OK;
}

/* ---- Test 1: Auto-Slice Sensitivity + Slice -> Keys (zero-copy Wave RAM chops) ---- */
static void test_auto_slice_sensitivity_and_slice_to_keys(void) {
    static os_storage_ctx st;
    static os_editor_ctx ed;
    static os_engine_ctx eng;
    os_storage_init(&st, 0x1000000UL);
    os_editor_init(&ed);
    os_engine_init(&eng, 0U);

    /* 4096-frame loop: 2 LOUD hits (amp 24000 at 0 & 2048) + 2 SOFT ghost hits (amp 4500 at 1024 & 3072) */
    uint32_t base = OS_WAVE_USER_BASE;
    memset(g_wave_ram, 0, sizeof(g_wave_ram));
    static const int16_t amps[4] = { 24000, 4500, 24000, 4500 };
    for (unsigned burst = 0; burst < 4U; ++burst) {
        uint32_t start = base + burst * 1024U;
        for (unsigned i = 0; i < 160U; ++i) {
            g_wave_ram[start + i] = (int16_t)((i & 1U) ? amps[burst] : -amps[burst]);
        }
    }

    st.loaded_count = 1U;
    os_loaded_sample *s0 = &st.loaded[0];
    memset(s0, 0, sizeof(*s0));
    check(os_storage_set_loaded_name(&st, 0U, "BREAK_LOOP") == S760_OK, "set break name");
    s0->wave_word_addr = base;
    s0->frame_count = 4096U;
    s0->loop_start = 0U;
    s0->loop_end = 4096U;
    s0->sample_rate_hz = 44100U;
    s0->loop_mode = 0U;
    s0->root_key = 60U;
    s0->low_key = 0U;
    s0->high_key = 127U;
    s0->in_use = 1U;

    /* Low sensitivity (15) -> detects only the 2 loud hits (slice 0 + loud hit at 2048) */
    ed.slice_sens = 15U;
    check(os_editor_auto_slice(&ed, &st, 0U) == S760_OK, "low-sens auto_slice failed");
    uint8_t low_count = ed.slice_count;
    check(low_count == 2U, "low sensitivity should detect only the 2 loud hits");

    /* High sensitivity (95) -> detects all 4 hits (loud + soft ghost hits) */
    ed.slice_sens = 95U;
    check(os_editor_auto_slice(&ed, &st, 0U) == S760_OK, "high-sens auto_slice failed");
    check(ed.slice_count >= 4U, "high sensitivity should detect all 4 hits (loud + ghost)");

    /* Map all detected chops chromatically starting at C2 (MIDI 36), zero extra Wave RAM */
    uint8_t grp = 0U;
    int err = os_editor_slice_to_keys(&ed, &st, 0U, 36U, &grp);
    check(err == S760_OK, "os_editor_slice_to_keys failed");
    check(grp > 0U, "slice_to_keys did not assign zone_group");
    check(st.loaded_count >= 4U, "expected at least 4 chromatic chop slots");

    uint32_t prev_start = 0U;
    for (uint8_t k = 0; k < 4U; ++k) {
        const os_loaded_sample *ch = &st.loaded[k];
        check(ch->in_use == 1U, "chop not marked in_use");
        check(ch->wave_word_addr == base, "chop must share wave_word_addr (zero-copy)");
        check(ch->zone_group == grp, "chop zone_group mismatch");
        check(ch->root_key == (uint8_t)(36U + k), "chop root_key mismatch");
        check(ch->low_key == (uint8_t)(36U + k), "chop low_key mismatch");
        check(ch->high_key == (uint8_t)(36U + k), "chop high_key mismatch");
        check(ch->loop_mode == 2U, "chop must be 1SH (loop_mode == 2)");
        if (k > 0U) check(ch->sample_start > prev_start, "chop sample_start not strictly increasing");
        check(ch->loop_end > ch->sample_start, "chop loop_end must exceed sample_start");
        prev_start = ch->sample_start;

        uint8_t resolved = os_engine_resolve_note_slot(&eng.parts[0], &st, (uint8_t)(36U + k), 100U);
        check(resolved == k, "engine did not resolve chop key to chop slot");
    }

    /* Verify Note-On polyphonic synth voice uses chop 2's wave offset (base + sample_start) */
    os_engine_feed_midi_byte(&eng, 0x90U, &st);
    os_engine_feed_midi_byte(&eng, 38U, &st);
    os_engine_feed_midi_byte(&eng, 100U, &st);
    check(eng.active_voices >= 1U && eng.synth.voices[0].active,
          "Note-On did not trigger polyphonic synth voice");
    check(eng.synth.voices[0].patch.wave_start == base &&
          eng.synth.voices[0].patch.start_frame == st.loaded[2].sample_start,
          "Note-On synth voice did not use chop sample_start offset");
}

/* ---- Test 2: Custom 4-Layer SMT Velocity Routing (Single Samples & Sample Sets) ---- */
static void test_smt_velocity_layers_and_sample_sets(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    os_storage_init(&st, 0x1000000UL);
    os_engine_init(&eng, 0U);

    /* Set G01 (Soft Piano): slot 0 (keys 21..59), slot 1 (keys 60..108)
     * Set G02 (Hard Piano): slot 2 (keys 21..59), slot 3 (keys 60..108) */
    st.loaded_count = 4U;
    for (uint8_t i = 0; i < 4U; ++i) {
        os_loaded_sample *ls = &st.loaded[i];
        memset(ls, 0, sizeof(*ls));
        ls->in_use = 1U;
        ls->wave_word_addr = OS_WAVE_USER_BASE + (uint32_t)i * 4096U;
        ls->frame_count = 1024U;
        ls->loop_end = 1024U;
        ls->zone_group = (i < 2U) ? 1U : 2U;
        ls->low_key = (i % 2U == 0U) ? 21U : 60U;
        ls->high_key = (i % 2U == 0U) ? 59U : 108U;
        ls->root_key = (i % 2U == 0U) ? 48U : 72U;
    }

    os_part_config *pt = &eng.parts[0];
    pt->smt_slots[0] = 0U; pt->smt_vel_hi[0] = 60U;
    pt->smt_slots[1] = 2U; pt->smt_vel_hi[1] = 127U;
    pt->smt_slots[2] = 0U; pt->smt_vel_hi[2] = 0U;
    pt->smt_slots[3] = 0U; pt->smt_vel_hi[3] = 0U;
    check(os_engine_smt_vel_lo(pt, 0U) == 1U, "L1 vel_lo should be 1");
    check(os_engine_smt_vel_lo(pt, 1U) == 61U, "L2 vel_lo should auto-chain to 61");
    check(os_engine_smt_vel_lo(pt, 2U) == 0U, "L3 vel_lo should be 0 when OFF");

    check(os_engine_resolve_note_slot(pt, &st, 48U, 40U) == 0U, "soft low -> slot 0");
    check(os_engine_resolve_note_slot(pt, &st, 72U, 40U) == 1U, "soft high -> slot 1");
    check(os_engine_resolve_note_slot(pt, &st, 48U, 100U) == 2U, "hard low -> slot 2");
    check(os_engine_resolve_note_slot(pt, &st, 72U, 100U) == 3U, "hard high -> slot 3");
    check(os_engine_resolve_note_slot(pt, &st, 48U, 60U) == 0U, "vel 60 boundary -> Layer 1");
    check(os_engine_resolve_note_slot(pt, &st, 48U, 61U) == 2U, "vel 61 boundary -> Layer 2");
}

/* ---- Test 3: Interactive UI on SAMPLE P4/4 (with Slice Sens) and PATCH P5/5 ---- */
static void test_ui_sample_p4_and_patch_p5(void) {
    static os_storage_ctx st;
    static os_editor_ctx ed;
    static os_engine_ctx eng;
    static os_ui_state ui;
    static os_text_ctx txt;
    static os_lcd_ctx lcd;
    static os_gfx_ctx gfx;

    os_storage_init(&st, 0x1000000UL);
    os_editor_init(&ed);
    os_engine_init(&eng, 0U);
    os_ui_init(&ui, 0U, &st, &eng, &ed);
    os_text_init(&txt, capture_crt_row, NULL);
    os_lcd_init(&lcd, noop_lcd_flush, NULL);
    os_gfx_init(&gfx, 320U, 200U, noop_gfx_flush, NULL);

    st.loaded_count = 2U;
    for (uint8_t i = 0; i < 2U; ++i) {
        os_loaded_sample *ls = &st.loaded[i];
        memset(ls, 0, sizeof(*ls));
        check(os_storage_set_loaded_name(&st, i, i == 0U ? "KICK_01" : "SNARE_01") == S760_OK, "set drum name");
        ls->wave_word_addr = OS_WAVE_USER_BASE + (uint32_t)i * 4096U;
        ls->frame_count = 1024U;
        ls->loop_end = 1024U;
        ls->root_key = 60U;
        ls->low_key = 0U;
        ls->high_key = 127U;
        ls->in_use = 1U;
    }

    ui.screen = OS_SCR_SAMPLE;
    ui.subpage = 3U;
    os_input_event ev;

    /* f=1: Slice Sens (+15 from default 50 -> 65) */
    ui.focus_idx = 1U;
    memset(&ev, 0, sizeof(ev)); ev.value_delta = 15;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(ed.slice_sens == 65U, "SAMPLE P4 slice_sens did not update");

    /* f=2: Slice Start Key (+2 from default 36 -> 38) */
    ui.focus_idx = 2U;
    memset(&ev, 0, sizeof(ev)); ev.value_delta = 2;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(ui.slice_start_key == 38U, "SAMPLE P4 slice_start_key did not update");

    /* f=3: Sample Key Low (+36 -> 36), f=4: Sample Key High (-80 -> 47) */
    ui.focus_idx = 3U;
    memset(&ev, 0, sizeof(ev)); ev.value_delta = 36;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    ui.focus_idx = 4U;
    memset(&ev, 0, sizeof(ev)); ev.value_delta = -80;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(st.loaded[0].low_key == 36U && st.loaded[0].high_key == 47U,
          "SAMPLE P4 low_key/high_key did not update");

    /* f=6: Sample Set (zone_group) +1 -> 1 */
    ui.focus_idx = 6U;
    memset(&ev, 0, sizeof(ev)); ev.value_delta = 1;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(st.loaded[0].zone_group == 1U, "SAMPLE P4 zone_group did not update");

    /* Render SAMPLE P4/4 on CRT text + graphical LCD */
    os_text_present(&txt, &ui);
    os_ui_sync_lcd(&ui, &lcd);
    check(strstr(g_crt_rows[3], "P4/4 KEY/SLICE") != NULL, "SAMPLE P4/4 CRT badge missing");

    /* Navigate to PATCH P5/5 (subpage 4) and configure custom SMT L1/L2 velocity thresholds */
    ui.screen = OS_SCR_PATCH;
    ui.subpage = 4U;

    /* f=1: SMT L2 Slot -> 1 */
    ui.focus_idx = 1U;
    memset(&ev, 0, sizeof(ev)); ev.value_delta = 1;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(eng.parts[0].smt_slots[1] == 1U, "PATCH P5 SMT L2 slot did not update");

    /* f=4: SMT L1 VelHi -> adjust from 48 to 50 and verify L2 VelLo auto-chains to 51 */
    eng.parts[0].smt_vel_hi[0] = 48U;
    eng.parts[0].smt_vel_hi[1] = 127U;
    ui.focus_idx = 4U;
    memset(&ev, 0, sizeof(ev)); ev.value_delta = 2;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(eng.parts[0].smt_vel_hi[0] == 50U, "PATCH P5 SMT L1 VelHi did not update");
    check(os_engine_smt_vel_lo(&eng.parts[0], 1U) == 51U, "PATCH P5 SMT L2 VelLo did not auto-chain");

    /* Render PATCH P5/5 on CRT text + graphical LCD */
    txt.prev_valid = 0U;
    os_text_present(&txt, &ui);
    os_ui_sync_lcd(&ui, &lcd);
    check(strstr(g_crt_rows[3], "P5/5 SMT VEL") != NULL, "PATCH P5/5 CRT badge missing");
}

/* ---- Test 4: Backwards-Compatible Roland Volume Load Honors Patch key_to_partial[88] ---- */
static void test_roland_volume_load_honors_patch_splits(void) {
    static os_storage_ctx st;
    build_mock_roland_floppy_with_patch_splits();
    os_storage_init(&st, 0x1000000UL);
    check(os_storage_select_device(&st, OS_DEV_FDD) == S760_OK, "mount Roland FDD failed");
    check(st.mounted_fs == OS_FS_ROLAND, "expected OS_FS_ROLAND");
    check(st.roland_fs.sample_count == 3U && st.roland_fs.patch_count == 1U, "unexpected Roland counts");

    /* Trigger [LOAD ALL VOLUME] (item_idx == sample_count) */
    int err = os_storage_open_item(&st, st.roland_fs.sample_count);
    check(err == S760_OK, "LOAD ALL VOLUME failed");
    check(st.loaded_count == 3U, "expected 3 loaded samples");
    check(st.loaded[0].low_key == 21U && st.loaded[0].high_key == 47U,
          "sample 0 did not inherit Roland Patch key_to_partial 21..47");
    check(st.loaded[1].low_key == 48U && st.loaded[1].high_key == 71U,
          "sample 1 did not inherit Roland Patch key_to_partial 48..71");
    check(st.loaded[2].low_key == 72U && st.loaded[2].high_key == 108U,
          "sample 2 did not inherit Roland Patch key_to_partial 72..108");
}

/* Remote sample load must prepare the same visible waveform as panel F1. */
static void test_remote_load_builds_sample_waveform(void) {
    static os_storage_ctx st;
    static os_editor_ctx ed;
    static os_engine_ctx eng;
    static os_ui_state ui;
    build_mock_roland_floppy_with_patch_splits();
    static const uint16_t hits[8] = { 53U, 411U, 977U, 1501U, 2089U, 2737U, 3359U, 3907U };
    for (unsigned i = 0U; i < 8U; ++i) {
        /* Sample 0 uses floppy cluster 2, starting at sector 252 + 2 * 18. */
        uint8_t *pcm = g_roland_fdd + 288U * 512U + hits[i] * 2U;
        wr16(pcm, (uint16_t)((i & 1U) ? -28000 : 28000));
    }
    memset(g_wave_ram, 0, sizeof(g_wave_ram));
    os_storage_init(&st, 0x1000000UL);
    os_editor_init(&ed);
    os_engine_init(&eng, 0U);
    os_ui_init(&ui, 0U, &st, &eng, &ed);
    check(eng.sysex_host(eng.sysex_host_user, 1U, 0x40U, 0x08U, OS_DEV_FDD) == 0U,
          "remote FDD selection failed");
    check(st.mounted_fs == OS_FS_ROLAND, "remote FDD mount failed");
    check(ed.wave_valid == 0U, "editor waveform should start empty");
    (void)eng.sysex_host(eng.sysex_host_user, 1U, 0x40U, 0x09U, 0U);
    check(st.loaded_count == 1U && st.loaded[0].in_use,
          "remote sample load did not fill Wave RAM slot");
    check(ed.active_sample == 0U && ed.wave_valid,
          "remote sample load did not prepare visible waveform");
    check(ed.peak_abs == 28000U, "remote sample waveform missed impulse peaks");
    check(ed.slice_count >= 8U, "remote load did not place red transient markers");
    check(eng.parts[eng.selected_part].sample_slot == 0U,
          "remote sample load did not select the loaded slot");
}

/* ---- Test 5: Full 24-Sample Roland Volume Load (waves760.sdk parity, >16 slots) ---- */
static void build_mock_roland_floppy_24_samples(void) {
    memset(g_roland_fdd, 0, sizeof(g_roland_fdd));
    memcpy(g_roland_fdd + 4, "S770 MR25A\0", 11);
    g_roland_fdd[15] = '2'; /* 1.44 MB HD floppy */
    wr16(g_roland_fdd + 0x106, 1);  /* volume_count */
    wr16(g_roland_fdd + 0x108, 1);  /* perf_count */
    wr16(g_roland_fdd + 0x10A, 1);  /* patch_count */
    wr16(g_roland_fdd + 0x10C, 24); /* partial_count */
    wr16(g_roland_fdd + 0x10E, 24); /* sample_count (>16, like 23-sample waves760.sdk) */

    /* Patch 0: map 24 chromatic zones across MIDI 36..83 (2 keys per partial 0..23) */
    uint8_t *patch = g_roland_fdd + 71U * 512U;
    memcpy(patch, "WAVES760 24SMPL ", 16);
    for (unsigned k = 0; k < 88U; ++k) patch[0x20U + k] = 0xFFU;
    for (unsigned p = 0; p < 24U; ++p) {
        unsigned k0 = (36U - 21U) + p * 2U;
        patch[0x20U + k0] = (uint8_t)p;
        patch[0x20U + k0 + 1U] = (uint8_t)p;
    }

    for (unsigned i = 0; i < 24U; ++i) {
        uint8_t *pt = g_roland_fdd + (135U + (i >> 2)) * 512U + (i & 3U) * 128U;
        memcpy(pt, "PARTIAL         ", 16);
        pt[0x15U] = 0U; pt[0x4BU] = 0U; pt[0x4CU] = 100U; pt[0x4DU] = 10U; pt[0x5AU] = 64U;
    }

    uint8_t *fat = g_roland_fdd + 3U * 512U;
    for (unsigned i = 0; i < 24U; ++i) {
        wr16(fat + (2U + i) * 2U, 0x7FFFU);
        uint8_t *sp = g_roland_fdd + (199U + (i / 10U)) * 512U + (i % 10U) * 48U;
        memcpy(sp, "WAVE_SAMPLE_00  ", 16);
        sp[12] = (uint8_t)('0' + (i / 10U));
        sp[13] = (uint8_t)('0' + (i % 10U));
        wr32(sp + 0x10U, 0UL << 8);
        wr32(sp + 0x14U, 0UL << 8);
        wr32(sp + 0x18U, 256UL << 8);
        sp[0x24U] = 2U;
        wr16(sp + 0x28U, (uint16_t)(2U + i));
        wr16(sp + 0x2AU, 1U);
        sp[0x2CU] = 0U;
        sp[0x2DU] = (uint8_t)(36U + i * 2U);
    }
}

static void test_roland_24_sample_volume_no_truncation(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    build_mock_roland_floppy_24_samples();
    os_storage_init(&st, 0x1000000UL);
    os_engine_init(&eng, 0U);
    check(os_storage_select_device(&st, OS_DEV_FDD) == S760_OK, "mount 24-sample Roland FDD failed");
    check(st.roland_fs.sample_count == 24U, "expected 24 Roland samples");

    int err = os_storage_open_item(&st, st.roland_fs.sample_count);
    check(err == S760_OK, "24-sample LOAD ALL VOLUME failed");
    check(st.loaded_count == 24U, "24-sample Roland volume was truncated (expected 24 loaded)");
    check(st.loaded[23].in_use == 1U, "sample slot 23 not in_use");
    check(st.loaded[23].low_key == 82U && st.loaded[23].high_key == 83U,
          "sample slot 23 did not inherit Patch key_to_partial 82..83");

    /* Engine resolves keys in slots 16..23 + SMT layer targeting slot 23 */
    eng.parts[0].sample_slot = 0U;
    check(os_engine_resolve_note_slot(&eng.parts[0], &st, 76U, 100U) == 20U, "note 76 did not resolve to slot 20");
    check(os_engine_resolve_note_slot(&eng.parts[0], &st, 83U, 100U) == 23U, "note 83 did not resolve to slot 23");
    eng.parts[0].smt_slots[0] = 23U;
    eng.parts[0].smt_vel_hi[0] = 127U;
    st.loaded[23].zone_group = 0U; /* Direct single-sample SMT test on slot 23 */
    check(os_engine_resolve_note_slot(&eng.parts[0], &st, 60U, 100U) == 23U, "SMT layer did not resolve slot 23");
}

int main(void) {
    test_auto_slice_sensitivity_and_slice_to_keys();
    test_smt_velocity_layers_and_sample_sets();
    test_ui_sample_p4_and_patch_p5();
    test_roland_volume_load_honors_patch_splits();
    test_remote_load_builds_sample_waveform();
    test_roland_24_sample_volume_no_truncation();
    puts("OS_NEXT_KEYMAP_SMT_TDD_OK");
    return 0;
}
"""


def test_os_next_keymap_and_smt_tdd(tmp_path: Path):
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    inc_s760 = tmp_path / "inc" / "s760"
    inc_s760.mkdir(parents=True, exist_ok=True)
    for h in (ROOT / "compiler/sysroot/include/s760").glob("*.h"):
        shutil.copyfile(h, inc_s760 / h.name)

    harness = tmp_path / "keymap_smt_tdd.c"
    harness.write_text(TDD_HARNESS_C, encoding="utf-8")
    exe = tmp_path / "keymap_smt_tdd.exe"
    srcs = [
        harness,
        ROOT / "os/src/os_input.c",
        ROOT / "os/src/os_gfx.c",
        ROOT / "os/src/os_lcd.c",
        ROOT / "os/src/os_wav.c",
        ROOT / "os/src/os_engine.c",
        ROOT / "os/src/os_editor.c",
        ROOT / "os/src/os_storage.c",
        ROOT / "os/src/os_text.c",
        ROOT / "os/src/os_ui.c",
        ROOT / "os/src/os_ota.c",
        ROOT / "tests/fixtures/os_next_ota_bsp.c",
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
        ROOT / "compiler/bsp/roland_fs.c",
        ROOT / "compiler/bsp/akai_fs.c",
    ]
    cmd = [
        "cl", "/nologo", "/std:c11", "/W2", "/O1",
        f"/I{ROOT / 'os/include'}", f"/I{tmp_path / 'inc'}",
        *[str(s) for s in srcs],
        f"/Fe:{exe}",
    ]
    built = subprocess.run(cmd, cwd=tmp_path, env=env, text=True, capture_output=True)
    assert built.returncode == 0, f"Build failed:\n{built.stdout}\n{built.stderr}"
    ran = subprocess.run([str(exe)], cwd=tmp_path, env=env, text=True, capture_output=True, timeout=30)
    assert ran.returncode == 0, f"Run failed:\n{ran.stdout}\n{ran.stderr}"
    assert "OS_NEXT_KEYMAP_SMT_TDD_OK" in ran.stdout
