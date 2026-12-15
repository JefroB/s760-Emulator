"""Comprehensive host C11 unit test & line-coverage suite for S-760 OS Next (os/src/*.c).
Exercises every module, API, UI screen/subpage/row, DSP operation, MIDI handler,
storage format (Roland, Akai, FAT16/WAV, BlueSCSI), and graphical LCD/CRT renderer.
"""
from pathlib import Path
import pytest

from tests.c_line_coverage import ROOT, get_msvc_env, run_instrumented_suite

OS_NEXT_HARNESS_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "s760_cov_rt.h"
#include "os_config.h"
#include "os_gfx.h"
#include "os_lcd.h"
#include "os_input.h"
#include "os_wav.h"
#include "os_storage.h"
#include "os_engine.h"
#include "os_editor.h"
#include "os_ui.h"

/* ---- In-memory hardware & media mocks ---- */
#define MOCK_WAVE_WORDS 131072U
static int16_t g_wave_ram[MOCK_WAVE_WORDS];
static uint8_t g_mock_fat[256 * 512];
static uint8_t g_mock_rol[64 * 512];
static int g_mock_mode = 0; /* 0=not ready, 1=roland, 2=fat16, 3=bluescsi */
static int g_fail_wave_cache_write = 0;
static unsigned g_max_sample_write_words = 0;
static unsigned g_max_cache_write_words = 0;

static void build_mock_roland_disk(void) {
    memset(g_mock_rol, 0, sizeof(g_mock_rol));
    memcpy(g_mock_rol + 0, "S760", 4);
    memcpy(g_mock_rol + 4, "S770 MR25A", 10);
    memcpy(g_mock_rol + 0x20, " S-760 TEST DISK", 16);
}

static void build_mock_fat16_disk(void) {
    memset(g_mock_fat, 0, sizeof(g_mock_fat));
    uint8_t *b = g_mock_fat;
    b[0] = 0xEB; b[1] = 0x3C; b[2] = 0x90;
    memcpy(b + 3, "MSDOS5.0", 8);
    b[11] = 0x00; b[12] = 0x02; /* 512 bytes/sector */
    b[13] = 1;                  /* 1 sector/cluster */
    b[14] = 1; b[15] = 0;       /* 1 reserved sector */
    b[16] = 1;                  /* 1 FAT */
    b[17] = 16; b[18] = 0;      /* 16 root entries (1 sector) */
    b[19] = 0; b[20] = 1;       /* 256 total sectors */
    b[22] = 1; b[23] = 0;       /* 1 FAT sector */
    memcpy(b + 54, "FAT16   ", 8);
    b[510] = 0x55; b[511] = 0xAA;

    /* FAT at sector 1 */
    uint8_t *fat = g_mock_fat + 512;
    fat[0] = 0xF8; fat[1] = 0xFF; fat[2] = 0xFF; fat[3] = 0xFF;
    fat[4] = 0xFF; fat[5] = 0xFF; /* cluster 2 EOF */

    /* Root dir at sector 2 */
    uint8_t *dir = g_mock_fat + 1024;
    memcpy(dir, "PIANO_C3WAV", 11);
    dir[11] = 0x20;
    dir[26] = 2; dir[27] = 0;   /* cluster 2 */
    /* 16-bit mono WAV + smpl chunk inside cluster 2 (sector 3) */
    uint8_t *wav = g_mock_fat + 1536;
    uint32_t data_bytes = 64U;
    uint32_t smpl_bytes = 60U;
    uint32_t riff_size = 4U + 24U + 8U + data_bytes + 8U + smpl_bytes;
    memcpy(wav + 0, "RIFF", 4);
    wav[4] = (uint8_t)(riff_size & 0xFF); wav[5] = (uint8_t)((riff_size >> 8) & 0xFF);
    memcpy(wav + 8, "WAVEfmt ", 8);
    wav[16] = 16; wav[20] = 1; wav[22] = 1; /* PCM mono */
    wav[24] = 0x44; wav[25] = 0xAC;         /* 44100 Hz */
    wav[34] = 16;                           /* 16-bit */
    memcpy(wav + 36, "data", 4);
    wav[40] = (uint8_t)data_bytes;
    for (unsigned i = 0; i < 32U; ++i) {
        int16_t s = (int16_t)((i < 16U ? (int)i : (int)(32U - i)) * 900 - 4000);
        wav[44 + i * 2] = (uint8_t)(s & 0xFF);
        wav[44 + i * 2 + 1] = (uint8_t)((s >> 8) & 0xFF);
    }
    unsigned sp = 44U + data_bytes;
    memcpy(wav + sp, "smpl", 4);
    wav[sp + 4] = (uint8_t)smpl_bytes;
    wav[sp + 8 + 12] = 60; /* MIDI unity note */
    wav[sp + 8 + 28] = 1;  /* 1 loop */
    wav[sp + 8 + 36 + 8] = 4;  /* loop start */
    wav[sp + 8 + 36 + 12] = 28; /* loop end */
    uint32_t fsz = sp + 8U + smpl_bytes;
    dir[28] = (uint8_t)(fsz & 0xFF); dir[29] = (uint8_t)((fsz >> 8) & 0xFF);
}

static int mock_fat_read(void *ctx, uint32_t lba, uint8_t *buf512) {
    (void)ctx;
    if (lba >= 256U) return S760_IO;
    memcpy(buf512, g_mock_fat + lba * 512U, 512U);
    return S760_OK;
}
static int mock_fat_write(void *ctx, uint32_t lba, const uint8_t *buf512) {
    (void)ctx;
    if (lba >= 256U) return S760_IO;
    memcpy(g_mock_fat + lba * 512U, buf512, 512U);
    return S760_OK;
}

int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a;(void)b; *o = 1; return S760_OK; }
int s760_media_close(s760_media h) { (void)h; return S760_OK; }
int s760_wave_transfer(s760_media h, unsigned dir, uint32_t word_addr, void *buf, unsigned bytes, unsigned tk) {
    /* Same contract as s760/media.h: the length is in bytes, not words. */
    (void)h; (void)tk;
    if (g_fail_wave_cache_write && dir && word_addr >= OS_WAVE_CACHE_BASE &&
        word_addr < OS_WAVE_CACHE_END) return S760_IO;
    unsigned words = bytes / 2U;
    if (dir && word_addr >= OS_WAVE_USER_BASE && words > g_max_sample_write_words)
        g_max_sample_write_words = words;
    if (dir && word_addr >= OS_WAVE_CACHE_BASE && word_addr < OS_WAVE_CACHE_END &&
        words > g_max_cache_write_words) g_max_cache_write_words = words;
    uint32_t off = word_addr % MOCK_WAVE_WORDS;
    if (off + words > MOCK_WAVE_WORDS) words = (unsigned)(MOCK_WAVE_WORDS - off);
    if (dir == 0U) memcpy(buf, g_wave_ram + off, words * 2U);
    else memcpy(g_wave_ram + off, buf, words * 2U);
    return S760_OK;
}
int s760_floppy_block(s760_media h, unsigned dir, unsigned lba, void *buf, unsigned tk) {
    (void)h; (void)tk;
    if (g_mock_mode == 2 && lba < 256U) {
        if (dir == 0U) memcpy(buf, g_mock_fat + lba * 512U, 512U);
        else memcpy(g_mock_fat + lba * 512U, buf, 512U);
        return S760_OK;
    }
    if (g_mock_mode == 1 && lba < 64U) {
        if (dir == 0U) memcpy(buf, g_mock_rol + lba * 512U, 512U);
        else memcpy(g_mock_rol + lba * 512U, buf, 512U);
        return S760_OK;
    }
    return S760_NOT_READY;
}
int s760_scsi_block(s760_media h, unsigned dir, unsigned t, uint32_t lba, void *buf, unsigned cnt, unsigned tk) {
    (void)h;(void)t;(void)cnt;(void)tk;
    if (g_mock_mode == 1 && lba >= 64U && lba < 8192U) {
        if (dir == 0U) memset(buf, 0, 512U);
        return S760_OK;
    }
    return s760_floppy_block(h, dir, (unsigned)lba, buf, tk);
}
int s760_scsi_inquiry(s760_media h, unsigned a, void *b, unsigned c, unsigned d) { (void)h;(void)a;(void)b;(void)c;(void)d; return g_mock_mode ? S760_OK : S760_NOT_READY; }
int s760_scsi_read_capacity(s760_media h, unsigned a, void *b, unsigned c) { (void)h;(void)a;(void)b;(void)c; return g_mock_mode ? S760_OK : S760_NOT_READY; }
int s760_scsi_info(s760_media h, unsigned t, void *inq36, void *cap8, unsigned tk) {
    (void)h;(void)t;(void)tk;
    if (!g_mock_mode) return S760_NOT_READY;
    if (inq36) memset(inq36, 0, 36);
    if (cap8) {
        uint8_t *c = (uint8_t *)cap8;
        c[0]=0; c[1]=0; c[2]=0x1F; c[3]=0xFF; c[4]=0; c[5]=0; c[6]=2; c[7]=0;
    }
    return S760_OK;
}
int s760_scsi_browser_open(s760_scsi_browser *a, s760_media b, unsigned c, void *d, unsigned e, unsigned f) {
    (void)b;(void)c;(void)d;(void)e;(void)f;
    if (g_mock_mode != 3) return S760_NOT_READY;
    memset(a, 0, sizeof(*a)); a->count = 2U;
    return S760_OK;
}
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned tk) {
    (void)m;(void)c;(void)r;(void)cap;(void)tk;
    if (g_mock_mode != 3) return S760_NOT_READY;
    memset(b, 0, sizeof(*b)); b->count = 2U;
    return S760_OK;
}
int s760_scsi_browser_entry(const s760_scsi_browser *a, unsigned b, s760_scsi_image_entry *c) {
    (void)a;
    if (g_mock_mode != 3 || b >= 2U) return S760_NOT_READY;
    memset(c, 0, sizeof(*c));
    c->index = (uint8_t)b;
    memcpy(c->name, b == 0U ? "01_FAT16_WAV.IMG" : "02_ROLAND.IMG", 16);
    return S760_OK;
}
int s760_scsi_browser_select(s760_scsi_browser *a, unsigned b, unsigned c) { (void)a;(void)b;(void)c; return g_mock_mode == 3 ? S760_OK : S760_NOT_READY; }
int s760_scsi_browser_sector512(s760_scsi_browser *a, uint32_t lba, uint8_t *buf, void *d, unsigned e) {
    (void)a;(void)d;(void)e;
    if (g_mock_mode == 3 && lba < 256U) { memcpy(buf, g_mock_fat + lba * 512U, 512U); return S760_OK; }
    return S760_NOT_READY;
}
int s760_scsi_browser_block(s760_scsi_browser *a, unsigned b, uint32_t c, void *d, unsigned e, unsigned f) { (void)a;(void)b;(void)c;(void)d;(void)e;(void)f; return g_mock_mode == 3 ? S760_OK : S760_NOT_READY; }
int s760_audio_play(s760_media h, uint32_t a, uint32_t b, unsigned c) { (void)h;(void)a;(void)b;(void)c; return S760_OK; }
int s760_audio_capture(s760_media h, uint32_t addr, uint32_t frames, unsigned c) {
    (void)h;(void)c;
    uint32_t off = addr % MOCK_WAVE_WORDS;
    for (uint32_t i = 0; i < frames && (off + i) < MOCK_WAVE_WORDS; ++i) {
        g_wave_ram[off + i] = (int16_t)(((i & 15U) < 8U ? (int)(i & 15U) : (int)(16U - (i & 15U))) * 1500 - 6000);
    }
    return S760_OK;
}
int s760_audio_wait(s760_media h, unsigned a, unsigned *b) { (void)h;(void)a; if (b) *b = 256; return S760_OK; }
int s760_audio_stop(s760_media h) { (void)h; return S760_OK; }
int s760_midi_write(uint16_t dev, const void *buf, unsigned len, unsigned tk) { (void)dev;(void)buf;(void)len;(void)tk; return S760_OK; }
uint16_t __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(uint16_t s) { (void)s; }

static int mock_gfx_span(void *ctx, uint16_t word_addr, const uint16_t *words, uint16_t count) {
    (void)ctx;(void)word_addr;(void)words;(void)count; return S760_OK;
}
static int mock_lcd_row(void *ctx, uint16_t offset, const uint8_t *data, uint16_t count) {
    (void)ctx;(void)offset;(void)data;(void)count; return S760_OK;
}
static int mock_wav_sink(void *ctx, const int16_t *s, uint16_t n) {
    uint32_t *tot = (uint32_t *)ctx;
    (void)s;
    *tot += n;
    return S760_OK;
}

static int mock_midi_tx_cov(void *u, uint8_t b) { (void)u; (void)b; return S760_OK; }

static void send_midi3(os_engine_ctx *eng, const os_storage_ctx *st, uint8_t s, uint8_t d1, uint8_t d2) {
    os_engine_feed_midi_byte(eng, s, st);
    os_engine_feed_midi_byte(eng, d1, st);
    os_engine_feed_midi_byte(eng, d2, st);
}

int main(int argc, char **argv) {
    const char *cov_path = (argc > 1) ? argv[1] : "cov.json";
    build_mock_roland_disk();
    build_mock_fat16_disk();

    /* 1. os_wav.c: note name parser + FAT16 open + wav inspect + stream */
    if (os_wav_parse_note_name("PIANO_C3.WAV", 60) != 48) return 10;
    if (os_wav_parse_note_name("BASS_F#4.WAV", 60) != 66) return 11;
    if (os_wav_parse_note_name("LEAD_Bb2.WAV", 60) != 46) return 12;
    if (os_wav_parse_note_name("NO_NOTE.WAV", 60) != 60) return 13;
    os_fat16_fs fat;
    uint8_t sec512[512];
    if (os_fat16_open(&fat, mock_fat_read, NULL, 256U, sec512) != S760_OK) return 14;
    os_fat16_file wf;
    if (os_fat16_read_wav_entry(&fat, 0U, &wf) != S760_OK) return 15;
    os_wav_info wi;
    if (os_wav_inspect(&fat, &wf, &wi) != S760_OK) return 16;
    uint32_t sink_cnt = 0, streamed = 0;
    if (os_wav_stream_pcm(&fat, &wf, &wi, mock_wav_sink, &sink_cnt, &streamed) != S760_OK) return 17;
    (void)os_fat_set_entry(&fat, mock_fat_write, NULL, 5U, 0xFFFFU);
    {
        uint16_t val16 = 0U;
        (void)os_fat_get_entry(&fat, 5U, &val16);
        fat.fat_type = 12U;
        (void)os_fat_set_entry(&fat, mock_fat_write, NULL, 5U, 0x05A5U);
        (void)os_fat_set_entry(&fat, mock_fat_write, NULL, 6U, 0x0A5AU);
        (void)os_fat_get_entry(&fat, 5U, &val16);
        (void)os_fat_get_entry(&fat, 6U, &val16);
        fat.fat_type = 16U;
    }

    /* 2. os_input.c: panel, shift combos, pointer chord & sweeps */
    os_input_state inp;
    os_input_init(&inp, 0U, 200U);
    os_input_require_release(&inp, OS_ACT_CONFIRM);
    os_raw_input raw; os_input_event ev;
    memset(&raw, 0, sizeof(raw));
    raw.panel_rows[0] = 0x1FU; raw.panel_rows[1] = 0x07U; raw.panel_rows[2] = 0x07U; raw.panel_rows[3] = 0x05U;
    os_input_step(&inp, &raw, &ev);
    memset(&raw, 0, sizeof(raw));
    os_input_step(&inp, &raw, &ev);
    raw.panel_rows[3] = 0x03U; raw.panel_rows[2] = 0x03U; raw.panel_rows[1] = 0x01U; raw.panel_rows[0] = 0x00U;
    os_input_step(&inp, &raw, &ev);
    memset(&raw, 0, sizeof(raw));
    raw.ptr_buttons = 3U; raw.ptr_dx = 20; raw.ptr_dy = 20;
    os_input_step(&inp, &raw, &ev);
    raw.ptr_buttons = 1U; raw.ptr_dx = -20; raw.ptr_dy = -20;
    os_input_step(&inp, &raw, &ev);
    raw.ptr_buttons = 2U; raw.ptr_dx = -500; raw.ptr_dy = -500;
    os_input_step(&inp, &raw, &ev);
    raw.ptr_dx = 500; raw.ptr_dy = 500;
    os_input_step(&inp, &raw, &ev);

    /* 3. os_storage.c: init, FAT16 mount/load/audition/back, record, save, format, delete, write_protect */
    os_storage_ctx *st = &g_storage;
    if (os_storage_init(st, MOCK_WAVE_WORDS) != S760_OK) return 20;
    g_mock_mode = 2; /* FAT16 on FDD */
    (void)os_storage_select_device(st, OS_DEV_FDD);
    os_storage_load_window(st, 0U);
    (void)os_storage_audition_item(st, 0U);
    os_storage_stop_audition(st);
    if (os_storage_open_item(st, 0U) != S760_OK || st->loaded_count != 1U ||
        !OS_SOURCE_WAVE_CACHE_HAS(&st->loaded[0])) return 21;
    if (g_max_sample_write_words > 4U) return 25;
    if (g_max_cache_write_words > 4U) return 26;
    int16_t first_wav_pcm[32];
    if (st->loaded[0].frame_count != 32U) return 22;
    memcpy(first_wav_pcm, g_wave_ram + st->loaded[0].wave_word_addr, sizeof(first_wav_pcm));
    g_fail_wave_cache_write = 1;
    if (os_storage_open_item(st, 0U) != S760_OK) return 23;
    g_fail_wave_cache_write = 0;
    if (st->loaded_count != 2U || OS_SOURCE_WAVE_CACHE_HAS(&st->loaded[1]) ||
        st->loaded[1].frame_count != 32U ||
        memcmp(first_wav_pcm, g_wave_ram + st->loaded[1].wave_word_addr,
               sizeof(first_wav_pcm)) != 0) return 24;
    (void)os_storage_back(st);
    (void)os_storage_record_sample(st, "TAKE1", 256U);
    (void)os_storage_record_sample(st, "TAKE2", 256U);
    (void)os_storage_save_wav(st, 0U);
    (void)os_storage_save_wav(st, 0U); /* exercises ~01 collision suffix */
    st->write_protect = 1U;
    (void)os_storage_save_roland_sample(st, 0U, 0U);
    (void)os_storage_format_roland(st, "PROTECTED       ");
    st->write_protect = 0U;
    g_mock_mode = 1;
    (void)os_storage_select_device(st, OS_DEV_HD0);
    (void)os_storage_format_roland(st, "S760 NEXT VOL   ");
    (void)os_storage_save_roland_sample(st, 0U, 0U);
    (void)os_storage_delete_roland_sample(st, 0U);
    (void)os_storage_delete_loaded(st, 1U);

    /* Exercise BlueSCSI Toolbox path (HD1) */
    g_mock_mode = 3;
    (void)os_storage_select_device(st, OS_DEV_HD1);
    os_storage_load_window(st, 0U);
    (void)os_storage_open_item(st, 0U); /* mounts FAT16 inside BlueSCSI */
    os_storage_load_window(st, 0U);
    (void)os_storage_open_item(st, 0U); /* appends WAV */
    (void)os_storage_back(st);

    /* 4. os_engine.c: MIDI Note/CC/Learn/EQ/Clock/Bend/AT/Prog/Panic/Scrub */
    os_engine_ctx *eng = os_engine_global();
    if (os_engine_init(eng, MOCK_WAVE_WORDS) != S760_OK) return 30;
    os_engine_set_eq(eng, 0U, 150U, 3, 5000U, -2, 6U);
    os_engine_start_cc_learn(eng, OS_CC_TGT_CUTOFF);
    send_midi3(eng, st, 0xB0U, 74U, 90U);
    send_midi3(eng, st, 0xB0U, 71U, 48U);
    send_midi3(eng, st, 0xB0U, 16U, 80U);
    send_midi3(eng, st, 0xB0U, 17U, 40U);
    send_midi3(eng, st, 0xB0U, 7U, 110U);
    send_midi3(eng, st, 0xB0U, 10U, 64U);
    send_midi3(eng, st, 0xB0U, 1U, 50U);
    send_midi3(eng, st, 0xB0U, 64U, 127U);
    /* Exercise full CC map & 2-way DT1/RQ1 SysEx */
    os_engine_set_midi_tx(eng, mock_midi_tx_cov, NULL);
    static const uint8_t ccs[] = { 18, 19, 70, 72, 73, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 102, 103, 104, 105, 106, 107, 108, 109, 123 };
    for (unsigned ci = 0; ci < sizeof(ccs); ++ci) send_midi3(eng, st, 0xB0U, ccs[ci], 40U);
    for (uint8_t al = 0U; al < 10U; ++al) {
        uint8_t sum = (uint8_t)((0x00U + al + 1U) & 0x7FU);
        uint8_t dt1[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x00, al, 1, (uint8_t)((128U - sum) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, dt1[k], st);
    }
    for (uint8_t al = 0U; al < 0x28U; ++al) {
        uint8_t sum = (uint8_t)((0x01U + al + 20U) & 0x7FU);
        uint8_t dt1[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x01, al, 20, (uint8_t)((128U - sum) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, dt1[k], st);
    }
    for (uint8_t al = 0U; al < 4U; ++al) {
        uint8_t sum = (uint8_t)((0x20U + al + 12U) & 0x7FU);
        uint8_t dt1[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x20, al, 12, (uint8_t)((128U - sum) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, dt1[k], st);
    }
    {
        uint8_t s1 = (uint8_t)((0x7FU + 0x00U + 1U) & 0x7FU);
        uint8_t rq1[10] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x7F, 0x00, 1, (uint8_t)((128U - s1) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, rq1[k], st);
        uint8_t s2 = (uint8_t)((0x01U + 0x00U + 1U) & 0x7FU);
        uint8_t rq2[10] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x01, 0x00, 1, (uint8_t)((128U - s2) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, rq2[k], st);
        uint8_t s3 = (uint8_t)((0x30U + 0x00U + 6U) & 0x7FU);
        uint8_t rq3[10] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x30, 0x00, 6, (uint8_t)((128U - s3) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, rq3[k], st);
        (void)os_engine_emit_sysex_param(eng, 0x01U, 0x00U, 64U);
        (void)os_engine_send_sysex_dump(eng, mock_midi_tx_cov, NULL);
    }
    /* Restore Part 0 channel/range after DT1 sweep, then exercise vel curves + key-zones */
    eng->parts[0].midi_ch = 0U; eng->parts[0].mute = 0U; eng->parts[0].solo = 0U;
    eng->parts[0].key_low = 0U; eng->parts[0].key_high = 127U;
    eng->parts[0].vel_low = 1U; eng->parts[0].vel_high = 127U;
    eng->parts[0].vel_curve = 1U; send_midi3(eng, st, 0x90U, 60U, 80U);
    eng->parts[0].vel_curve = 2U; send_midi3(eng, st, 0x90U, 60U, 80U);
    eng->parts[0].vel_curve = 0U;
    send_midi3(eng, st, 0x90U, 60U, 100U);
    os_engine_tick(eng);
    (void)os_engine_scrub_loop(eng, st, 0U, 16U, 200U);
    send_midi3(eng, st, 0xE0U, 0U, 96U);
    os_engine_feed_midi_byte(eng, 0xC0U, st); os_engine_feed_midi_byte(eng, 1U, st);
    os_engine_feed_midi_byte(eng, 0xD0U, st); os_engine_feed_midi_byte(eng, 64U, st);
    os_engine_feed_midi_byte(eng, 0xF8U, st);
    send_midi3(eng, st, 0x80U, 60U, 0U);
    send_midi3(eng, st, 0xB0U, 64U, 0U);
    os_engine_tick(eng);
    /* Exercise CC64 sustain hold + release */
    send_midi3(eng, st, 0x90U, 62U, 100U);
    send_midi3(eng, st, 0xB0U, 64U, 127U);
    send_midi3(eng, st, 0x80U, 62U, 0U);
    send_midi3(eng, st, 0xB0U, 64U, 0U);
    os_engine_tick(eng);
    char logbuf[32];
    if (eng->log_count > 0U) os_engine_format_log(&eng->log[0], logbuf);
    os_engine_delete_part(eng, 7U);
    os_engine_panic(eng);

    /* 5. os_editor.c: every DSP, waveform, setlist, mark/jump, service diag op */
    os_editor_ctx *ed = os_editor_global();
    os_editor_init(ed);
    (void)os_storage_record_sample(st, "MIXSRC", 256U);
    (void)os_editor_build_waveform(ed, st, 0U);
    (void)os_editor_snap_zero_crossing(ed, st, 0U);
    (void)os_editor_auto_slice(ed, st, 0U);
    uint8_t sgrp = 0U;
    (void)os_editor_slice_to_keys(ed, st, 0U, 36U, &sgrp);
    (void)os_engine_resolve_note_slot(&eng->parts[0], st, 36U, 100U);
    (void)os_editor_auto_trim(ed, st, 0U, 100U);
    (void)os_editor_normalize(ed, st, 0U);
    (void)os_editor_crossfade_loop(ed, st, 0U, 16U);
    (void)os_editor_bit_reduce(ed, st, 0U, 8U);
    (void)os_editor_rate_convert(ed, st, 0U, 2U);
    (void)os_editor_time_stretch(ed, st, 0U, 125U);
    (void)os_editor_compress(ed, st, 0U, 8000U, 4U);
    (void)os_editor_splice_cut(ed, st, 0U, 0U, 16U);
    (void)os_editor_splice_erase(ed, st, 0U, 0U, 16U);
    (void)os_editor_reverse(ed, st, 0U);
    if (st->loaded_count >= 2U) (void)os_editor_mix(ed, st, 0U, 1U);
    (void)os_editor_undo(ed, st, 0U);
    (void)os_editor_defrag_wave_ram(st);
    os_editor_save_setlist(ed, 0U, "LIVE1", eng);
    os_editor_recall_setlist(ed, 0U, eng);
    (void)os_editor_mark(ed, 0U, OS_SCR_PATCH, 2U, 0U);
    uint8_t js = 0, jp = 0; uint16_t jf = 0;
    (void)os_editor_jump(ed, 0U, &js, &jf, &jp);
    (void)os_editor_run_service_diag(ed, st, eng);

    /* 6. os_gfx.c + os_lcd.c + os_ui.c: EVERY screen, subpage, row, theme, TVF mode, shortcut */
    os_gfx_ctx gfx;
    os_gfx_init(&gfx, 200U, 0U, mock_gfx_span, NULL);
    os_lcd_ctx lcd;
    os_lcd_init(&lcd, mock_lcd_row, NULL);
    os_lcd_set_line(&lcd, 0U, "OS NEXT UNIT TEST");
    os_ui_state ui;
    os_ui_init(&ui, 0U, st, eng, ed);
    (void)os_ui_palette(OS_THEME_DARK);
    (void)os_ui_palette(OS_THEME_LIGHT);
    (void)os_ui_screen_name(OS_SCR_BROWSER);

    static const uint8_t sub_cnt[OS_SCR_COUNT] = {1, 4, 5, 4, 1, 3};
    for (uint8_t scr = 0; scr < OS_SCR_COUNT; ++scr) {
        ui.screen = scr;
        for (uint8_t sub = 0; sub < sub_cnt[scr]; ++sub) {
            ui.subpage = sub;
            for (uint16_t f = 0; f < 8U; ++f) {
                ui.focus_idx = f;
                os_input_event e1; memset(&e1, 0, sizeof(e1));
                e1.value_delta = 1;
                os_ui_handle_input(&ui, &e1, &gfx, &lcd);
                e1.value_delta = -1;
                os_ui_handle_input(&ui, &e1, &gfx, &lcd);
                e1.value_delta = 0; e1.actions = OS_ACT_CONFIRM;
                os_ui_handle_input(&ui, &e1, &gfx, &lcd);
                if (ui.confirm_action != 0U) {
                    /* Confirm 2-step destructive prompt so format/delete paths are exercised */
                    os_ui_handle_input(&ui, &e1, &gfx, &lcd);
                }
            }
            ui.screen = scr; ui.subpage = sub; ui.focus_idx = 0U;
            os_gfx_invalidate_all(&gfx);
            (void)os_ui_present_gfx(&gfx, &ui);
            os_ui_sync_lcd(&ui, &lcd);
            (void)os_lcd_flush(&lcd);
            (void)os_lcd_flush(&lcd); /* idle path */
        }
    }
    /* All 4 TVF modes on CRT + LCD */
    static const uint8_t tvf_modes[4] = {S760_TVF_LPF, S760_TVF_BPF, S760_TVF_HPF, S760_TVF_BYPASS};
    ui.screen = OS_SCR_PATCH; ui.subpage = 0U;
    for (int m = 0; m < 4; ++m) {
        eng->parts[0].tvf_mode = tvf_modes[m];
        os_gfx_invalidate_all(&gfx);
        (void)os_ui_present_gfx(&gfx, &ui);
        os_ui_sync_lcd(&ui, &lcd);
        (void)os_lcd_flush(&lcd);
    }
    /* Global shortcuts, Quick Jump, navigation, Light theme */
    /* Exercise SysEx host bridge (0x00 extended RQ1, 0x30 sample DT1, 0x40 automation commands) */
    eng->sysex_rx_enable = 1U; eng->sysex_device_id = 17U;
    for (uint8_t al = 0U; al < 6U; ++al) {
        uint8_t sum = (uint8_t)((0x30U + al + 40U) & 0x7FU);
        uint8_t d[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x30, al, 40, (uint8_t)((128U - sum) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, d[k], st);
    }
    for (uint8_t al = 0U; al < 10U; ++al) {
        uint8_t val = (uint8_t)(al == 5U ? 60U : (al == 6U ? 36U : 1U));
        uint8_t sum = (uint8_t)((0x40U + al + val) & 0x7FU);
        uint8_t d[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x40, al, val, (uint8_t)((128U - sum) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, d[k], st);
    }
    for (uint8_t op = 1U; op <= 9U; ++op) {
        uint8_t sum = (uint8_t)((0x40U + 0x07U + op) & 0x7FU);
        uint8_t d[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x40, 0x07, op, (uint8_t)((128U - sum) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, d[k], st);
    }
    {
        uint8_t sum = (uint8_t)((0x7FU + 0x00U + 1U) & 0x7FU);
        uint8_t r[10] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x7F, 0x00, 1, (uint8_t)((128U - sum) & 0x7FU), 0xF7 };
        for (unsigned k = 0; k < 10U; ++k) os_engine_feed_midi_byte(eng, r[k], st);
    }
    uint16_t acts[] = {
        OS_ACT_JUMP, OS_ACT_RIGHT, OS_ACT_LEFT, OS_ACT_CONFIRM,
        OS_ACT_JUMP, OS_ACT_CANCEL,
        OS_ACT_AUDITION, OS_ACT_DOWN, OS_ACT_UP, OS_ACT_RIGHT, OS_ACT_LEFT,
        OS_ACT_THEME, OS_ACT_PANIC, OS_ACT_SERVICE, OS_ACT_QUICK_SAMP
    };
    for (unsigned i = 0; i < sizeof(acts)/sizeof(acts[0]); ++i) {
        os_input_event e2; memset(&e2, 0, sizeof(e2));
        e2.actions = acts[i];
        os_ui_handle_input(&ui, &e2, &gfx, &lcd);
        os_gfx_invalidate_all(&gfx);
        (void)os_ui_present_gfx(&gfx, &ui);
        os_ui_sync_lcd(&ui, &lcd);
        (void)os_lcd_flush(&lcd);
    }
    /* Exercise pointer left-click and right-click spatial hit-testing on PERFORM, PATCH, MIXER, SYSTEM */
    static const uint16_t click_pts[][3] = {
        { OS_SCR_PERFORM, 40U, 56U }, { OS_SCR_PERFORM, 240U, 56U }, { OS_SCR_PERFORM, 280U, 56U },
        { OS_SCR_PATCH, 24U, 24U }, { OS_SCR_PATCH, 80U, 24U }, { OS_SCR_PATCH, 40U, 136U },
        { OS_SCR_MIXER, 64U, 72U }, { OS_SCR_MIXER, 64U, 96U }, { OS_SCR_MIXER, 64U, 120U },
        { OS_SCR_SYSTEM, 40U, 64U }, { OS_SCR_BROWSER, 40U, 64U }
    };
    for (unsigned ci = 0; ci < sizeof(click_pts)/sizeof(click_pts[0]); ++ci) {
        ui.screen = (uint8_t)click_pts[ci][0]; ui.subpage = 0U; ui.jump_open = 0U;
        os_input_event ep; memset(&ep, 0, sizeof(ep));
        ep.cursor_x = (int16_t)click_pts[ci][1]; ep.cursor_y = (int16_t)click_pts[ci][2];
        ep.actions = OS_ACT_PTR_CLICK;
        os_ui_handle_input(&ui, &ep, &gfx, &lcd);
        ep.actions = OS_ACT_PTR_RCLICK;
        os_ui_handle_input(&ui, &ep, &gfx, &lcd);
    }

    os_storage_close(st);
    s760_cov_dump(cov_path);
    printf("OS_NEXT_UNIT_COV_OK\n");
    return 0;
}
"""


def test_os_next_unit_line_coverage(tmp_path: Path):
    if get_msvc_env() is None:
        pytest.skip("MSVC cl.exe not found")
    target_files = [
        ROOT / "os/src/os_input.c",
        ROOT / "os/src/os_gfx.c",
        ROOT / "os/src/os_lcd.c",
        ROOT / "os/src/os_wav.c",
        ROOT / "os/src/os_engine.c",
        ROOT / "os/src/os_editor.c",
        ROOT / "os/src/os_storage.c",
        ROOT / "os/src/os_ui.c",
    ]
    extra_srcs = [
        ROOT / "os/src/os_ota.c",
        ROOT / "tests/fixtures/os_next_ota_bsp.c",
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
        ROOT / "compiler/bsp/roland_fs.c",
        ROOT / "compiler/bsp/akai_fs.c",
    ]
    report = run_instrumented_suite(
        tmp_path=tmp_path,
        target_files=target_files,
        extra_srcs=extra_srcs,
        harness_c=OS_NEXT_HARNESS_C,
        include_dirs=[ROOT / "os/include"],
    )
    tot_exec = sum(r["total"] for r in report.values())
    tot_cov = sum(r["covered"] for r in report.values())
    overall = 100.0 * tot_cov / tot_exec if tot_exec else 100.0
    for name, r in report.items():
        print(f"OS_NEXT_COV {name:16s}: {r['covered']:3d}/{r['total']:3d} ({r['pct']:5.1f}%) missed={r['missed'][:12]}")
    print(f"OS_NEXT_COV TOTAL           : {tot_cov:3d}/{tot_exec:3d} ({overall:5.1f}%)")
    assert overall >= 70.0, f"OS Next line coverage too low: {overall:.1f}%"
