"""Granular UI & Engine unit tests for S-760 OS Next gap-closing features.

Compiles the real OS Next C sources (os_ui.c, os_text.c, os_engine.c, os_storage.c,
os_editor.c, os_gfx.c, os_lcd.c, os_input.c, os_wav.c + BSP synth/midi/akai/roland)
on the host with MSVC and verifies every added feature under BOTH pointer (Mouse/GB-6)
and Rack Panel-Only controls.
"""
from pathlib import Path
import shutil
import subprocess
import pytest

from tests.c_line_coverage import get_msvc_env

ROOT = Path(__file__).resolve().parents[1]

HARNESS_C = r"""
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

_Static_assert(sizeof(os_loaded_sample) <= 36U, "loaded sample names must leave near RAM");

static void check(int cond, const char *msg) {
    if (!cond) { fprintf(stderr, "FAIL: %s\n", msg); exit(1); }
}

/* ---- Minimal in-memory BSP & media mocks ---- */
#define MOCK_WAVE_WORDS 131072U
static int16_t g_wave_ram[MOCK_WAVE_WORDS];
static int g_wave_unavailable;
static uint8_t g_akai_iso[16 * 8192];

static void wr16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void wr24(uint8_t *p, uint32_t v) { p[0]=(uint8_t)v; p[1]=(uint8_t)(v>>8); p[2]=(uint8_t)(v>>16); }
static void wr32(uint8_t *p, uint32_t v) { p[0]=(uint8_t)v; p[1]=(uint8_t)(v>>8); p[2]=(uint8_t)(v>>16); p[3]=(uint8_t)(v>>24); }
static void enc_akai(uint8_t dst[12], const char *s) {
    static const char alpha[41] = "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ#+-.";
    for (unsigned i = 0; i < 12U; ++i) {
        char c = s[i] ? s[i] : ' ';
        uint8_t code = 10U;
        for (uint8_t k = 0; k < 41U; ++k) if (alpha[k] == c) { code = k; break; }
        dst[i] = code;
        if (!s[i]) { for (unsigned j = i + 1U; j < 12U; ++j) dst[j] = 10U; break; }
    }
}

static void build_mock_akai_iso(void) {
    memset(g_akai_iso, 0, sizeof(g_akai_iso));
    wr16(g_akai_iso + 0, 16);
    enc_akai(g_akai_iso + 0x00CA, "3001 G.PF 2 ");
    wr16(g_akai_iso + 0x00CA + 12, 1);
    wr16(g_akai_iso + 0x00CA + 14, 3);
    wr16(g_akai_iso + 0x070A + 3 * 2, 0xC000); /* dir */
    wr16(g_akai_iso + 0x070A + 4 * 2, 0xC000); /* PRG */
    wr16(g_akai_iso + 0x070A + 5 * 2, 0xC000); /* sample low */
    wr16(g_akai_iso + 0x070A + 6 * 2, 0xC000); /* sample high */

    uint8_t *dir = g_akai_iso + 3 * 8192;
    /* Entry 0: Akai Program B-GRAND PF (2 keygroups) with high-bit 0xF0 */
    enc_akai(dir + 0 * 24, "B-GRAND PF  ");
    dir[0 * 24 + 16] = (uint8_t)('p' | 0x80);
    wr24(dir + 0 * 24 + 17, 450);
    wr16(dir + 0 * 24 + 20, 4);

    /* Entries 1..8 (8 entries > 6 rows to test PG+/PG- paging!) */
    for (unsigned i = 1; i <= 8; ++i) {
        uint8_t *de = dir + i * 24;
        char nm[13];
        snprintf(nm, sizeof(nm), "PF ZONE %u   ", i);
        enc_akai(de, nm);
        de[16] = (uint8_t)('s' | 0x80); /* real S1000 high-bit 0xF3 */
        wr24(de + 17, 150 + 512 * 2);
        wr16(de + 20, (i <= 4) ? 5 : 6);
    }

    /* Program header + 2 keygroups at block 4 */
    uint8_t *ph = g_akai_iso + 4 * 8192;
    ph[0] = 1; enc_akai(ph + 3, "B-GRAND PF  "); ph[42] = 2;
    uint8_t *kg0 = ph + 150;
    kg0[0] = 2; kg0[3] = 21; kg0[4] = 59; enc_akai(kg0 + 34, "PF ZONE 1   ");
    uint8_t *kg1 = ph + 300;
    kg1[0] = 2; kg1[3] = 60; kg1[4] = 108; enc_akai(kg1 + 34, "PF ZONE 5   ");

    /* Sample headers at blocks 5 and 6 */
    for (unsigned b = 5; b <= 6; ++b) {
        uint8_t *sh = g_akai_iso + b * 8192;
        sh[0] = 3; sh[1] = 1; sh[2] = (b == 5) ? 48 : 72;
        enc_akai(sh + 3, (b == 5) ? "PF ZONE 1   " : "PF ZONE 5   ");
        wr32(sh + 26, 512); wr32(sh + 34, 512); wr32(sh + 38, 400); wr32(sh + 44, 100);
        wr16(sh + 138, 44100);
    }
}

int s760_media_open(unsigned spt, uint32_t words, s760_media *out) { (void)spt;(void)words;*out=1;return S760_OK; }
int s760_media_close(s760_media m) { (void)m; return S760_OK; }
int s760_floppy_block(s760_media m, unsigned wr, unsigned sec, void *buf, unsigned t) {
    (void)m;(void)t;
    if (wr || sec >= sizeof(g_akai_iso)/512U) return S760_IO;
    memcpy(buf, g_akai_iso + sec * 512U, 512U);
    return S760_OK;
}
int s760_scsi_info(s760_media m, unsigned tgt, void *inq, void *cap, unsigned t) {
    (void)m;(void)tgt;(void)inq;(void)t;
    uint8_t *c = (uint8_t *)cap;
    uint32_t last = (sizeof(g_akai_iso) / 2048U) - 1U;
    c[0]=(uint8_t)(last>>24); c[1]=(uint8_t)(last>>16); c[2]=(uint8_t)(last>>8); c[3]=(uint8_t)last;
    c[4]=0; c[5]=0; c[6]=8; c[7]=0; /* 2048B CD */
    return S760_OK;
}
int s760_scsi_block(s760_media m, unsigned wr, unsigned tgt, uint32_t lba, void *buf, unsigned len, unsigned t) {
    (void)m;(void)tgt;(void)t;
    if (wr || (lba + 1U) * len > sizeof(g_akai_iso)) return S760_IO;
    memcpy(buf, g_akai_iso + lba * len, len);
    return S760_OK;
}
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned t) {
    (void)b;(void)m;(void)c;(void)r;(void)cap;(void)t; return S760_UNSUPPORTED;
}
int s760_scsi_browser_entry(const s760_scsi_browser *b, unsigned idx, s760_scsi_image_entry *out) { (void)b;(void)idx;(void)out; return S760_UNSUPPORTED; }
int s760_scsi_browser_select(s760_scsi_browser *b, unsigned idx, unsigned t) { (void)b;(void)idx;(void)t; return S760_UNSUPPORTED; }
int s760_scsi_browser_block(s760_scsi_browser *b, unsigned wr, uint32_t lba, void *buf, unsigned len, unsigned t) { (void)b;(void)wr;(void)lba;(void)buf;(void)len;(void)t; return S760_UNSUPPORTED; }
int s760_scsi_browser_sector512(s760_scsi_browser *b, uint32_t sec, void *buf, void *scr, unsigned t) { (void)b;(void)sec;(void)buf;(void)scr;(void)t; return S760_UNSUPPORTED; }
int s760_wave_transfer(s760_media m, unsigned dir, uint32_t addr, void *buf, unsigned bytes, unsigned t) {
    (void)m;(void)t;
    if (g_wave_unavailable) return S760_IO;
    uint32_t off = addr % MOCK_WAVE_WORDS;
    uint32_t w = bytes / 2U;
    if (off + w > MOCK_WAVE_WORDS) return S760_INVALID;
    if (dir == 0U) memcpy(buf, g_wave_ram + off, bytes);
    else memcpy(g_wave_ram + off, buf, bytes);
    return S760_OK;
}
int s760_audio_play(s760_media m, uint32_t l, uint32_t r, unsigned f) { (void)m;(void)l;(void)r;(void)f; return S760_OK; }
int s760_audio_stop(s760_media m) { (void)m; return S760_OK; }
int s760_audio_capture(s760_media m, uint32_t l, uint32_t r, unsigned f) { (void)m;(void)l;(void)r;(void)f; return S760_OK; }
int s760_audio_wait(s760_media m, unsigned t, unsigned *out) { (void)m;(void)t;*out=256U;return S760_OK; }
int s760_midi_write(s760_device d, uint8_t v, unsigned t) { (void)d;(void)v;(void)t; return S760_OK; }
uint32_t __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(uint32_t s) { (void)s; }

/* ---- Observers ---- */
static uint16_t g_crt_grid[OS_TXT_ROWS][OS_TXT_COLS];
static int mock_text_flush(void *u, uint8_t r, const uint16_t cells[OS_TXT_COLS]) {
    (void)u; memcpy(g_crt_grid[r], cells, sizeof(g_crt_grid[r])); return 0;
}
static int g_dsp_frames = 0;
static s760_voice_dsp_frame g_last_dsp;
static void mock_dsp_sink(void *ctx, const s760_voice_dsp_frame *f) {
    (void)ctx; g_dsp_frames++; g_last_dsp = *f;
}
static int g_eeprom_saves = 0, g_eeprom_loads = 0;
static uint16_t g_saved_tune = 4400U;
static int g_sysex_tx_bytes = 0;
static int mock_midi_tx(void *u, uint8_t b) { (void)u; (void)b; g_sysex_tx_bytes++; return S760_OK; }
static int mock_eeprom_io(void *u, uint8_t is_save) {
    os_engine_ctx *eng = (os_engine_ctx *)u;
    if (is_save) { g_eeprom_saves++; g_saved_tune = eng->master_tune_tenths_hz; return S760_OK; }
    g_eeprom_loads++; eng->master_tune_tenths_hz = g_saved_tune; return S760_OK;
}

static void click_cell(os_ui_state *ui, os_gfx_ctx *gfx, os_lcd_ctx *lcd, uint8_t col, uint8_t row, uint8_t right) {
    os_input_event ev;
    memset(&ev, 0, sizeof(ev));
    ev.actions = right ? OS_ACT_PTR_RCLICK : OS_ACT_PTR_CLICK;
    ev.cursor_x = (int16_t)(col * 8U + 2U);
    ev.cursor_y = (int16_t)(row * 8U + 2U);
    os_ui_handle_input(ui, &ev, gfx, lcd);
}

static void send_act(os_ui_state *ui, os_gfx_ctx *gfx, os_lcd_ctx *lcd, uint16_t act, int16_t vdelta) {
    os_input_event ev;
    memset(&ev, 0, sizeof(ev));
    ev.actions = act;
    ev.value_delta = vdelta;
    os_ui_handle_input(ui, &ev, gfx, lcd);
}

int main(void) {
    build_mock_akai_iso();
    os_storage_ctx *st = &g_storage;
    os_engine_ctx *eng = os_engine_global();
    os_editor_ctx *ed = os_editor_global();
    os_gfx_ctx gfx; os_lcd_ctx lcd; os_text_ctx txt; os_ui_state ui;

    check(os_storage_init(st, MOCK_WAVE_WORDS) == S760_OK, "storage_init");
    check(os_engine_init(eng, MOCK_WAVE_WORDS) == S760_OK, "engine_init");
    os_engine_set_dsp_sink(eng, mock_dsp_sink, eng);
    os_editor_init(ed);
    os_gfx_init(&gfx, OS_GFX_HEIGHT, OS_COL_BLACK, 0, 0);
    os_lcd_init(&lcd, 0, 0);
    os_text_init(&txt, mock_text_flush, 0);
    os_ui_init(&ui, S760_GB6, st, eng, ed);
    ui.on_sys_eeprom = mock_eeprom_io;
    ui.sys_eeprom_user = eng;
    ui.on_midi_tx = mock_midi_tx;
    ui.midi_tx_user = eng;

    /* 1. Browser: Mount Akai CD2, verify 9 items (>6), test PG+ and PG- pointer paging */
    check(os_storage_select_device(st, OS_DEV_CD2) == S760_OK, "mount akai cd2");
    check(st->item_count == 9U, "9 akai entries");
    check(st->window_start == 0U, "initial window 0");
    click_cell(&ui, &gfx, &lcd, 35U, 21U, 0U); /* PG+ */
    check(st->window_start == 3U, "PG+ shifted window to 3");
    click_cell(&ui, &gfx, &lcd, 29U, 21U, 0U); /* PG- */
    check(st->window_start == 0U, "PG- restored window to 0");

    /* 2. Browser: Click Akai PRG (row 6 = B-GRAND PF) -> loads 2 multisample key-zones! */
    click_cell(&ui, &gfx, &lcd, 10U, 6U, 0U);
    check(st->loaded_count == 2U, "Akai PRG loaded 2 keygroups");
    check(st->loaded[0].zone_group > 0U && st->loaded[0].low_key == 21U && st->loaded[0].high_key == 59U, "zone 0 range 21..59");
    check(st->loaded[1].zone_group == st->loaded[0].zone_group && st->loaded[1].low_key == 60U, "zone 1 range 60..108");
    check(OS_SOURCE_WAVE_CACHE_HAS(&st->loaded[0]) && OS_SOURCE_WAVE_CACHE_HAS(&st->loaded[1]),
          "Akai samples retain exact waveform caches");
    check(OS_SOURCE_WAVE_CACHE_SLOT(&st->loaded[0]) != OS_SOURCE_WAVE_CACHE_SLOT(&st->loaded[1]),
          "Akai samples use distinct waveform cache slots");

    /* 3. MIDI Note On -> Real DSP Sink + Key-Zone Lookup */
    g_dsp_frames = 0;
    uint8_t n_on[3] = { 0x90U, 48U, 100U };
    for (int i = 0; i < 3; ++i) os_engine_feed_midi_byte(eng, n_on[i], st);
    check(g_dsp_frames > 0 && g_last_dsp.active == 1U, "MIDI Note On triggered DSP sink");
    check(eng->synth.voices[0].patch.root_key == 48U, "Low note picked zone 0 (root 48)");
    uint8_t n_hi[3] = { 0x90U, 72U, 100U };
    for (int i = 0; i < 3; ++i) os_engine_feed_midi_byte(eng, n_hi[i], st);
    check(eng->synth.voices[1].patch.root_key == 72U, "High note picked zone 1 (root 72)");

    /* 4. PERFORM P1/4: Direct Part->Sample assignment + MIDI CH + Mute */
    ui.screen = OS_SCR_PERFORM; ui.subpage = 0U; ui.focus_idx = 0U;
    uint8_t prev_slot = eng->parts[0].sample_slot;
    click_cell(&ui, &gfx, &lcd, 5U, 6U, 0U); /* click P1:<Sample> -> cycles sample_slot */
    check(eng->parts[0].sample_slot != prev_slot, "PERFORM P1 click cycled assigned sample");

    /* 5. PATCH P1/3: Part/Sample row 3 selector + 1-step TVF CUT + Factory Templates A-J */
    ui.screen = OS_SCR_PATCH; ui.subpage = 0U; ui.focus_idx = 1U;
    uint8_t cut0 = eng->parts[0].tvf_cutoff;
    click_cell(&ui, &gfx, &lcd, 9U, 16U, 0U); /* Left-click CUT -> -1 */
    check(eng->parts[0].tvf_cutoff == cut0 - 1U, "PATCH CUT stepped by exact -1");
    click_cell(&ui, &gfx, &lcd, 9U, 16U, 1U); /* Right-click CUT -> +1 */
    check(eng->parts[0].tvf_cutoff == cut0, "PATCH CUT stepped by exact +1");
    click_cell(&ui, &gfx, &lcd, 27U, 20U, 0U); /* Click TMPL:A-J */
    check(strcmp(ui.status_msg, "Applied Template") == 0, "PATCH Factory Template applied");
    click_cell(&ui, &gfx, &lcd, 2U, 3U, 0U); /* Click P1 -> P2 */
    check(eng->selected_part == 1U, "PATCH row 3 switched active Part to P2");

    /* 6. MIXER: 8-ch numeric LVL, PAN, BUS, MUTE (Pointer + Rack Panel) */
    ui.screen = OS_SCR_MIXER; ui.subpage = 0U; ui.focus_idx = 0U;
    uint8_t lvl0 = eng->parts[0].level;
    click_cell(&ui, &gfx, &lcd, 7U, 9U, 0U); /* P1 LVL Left-click (-1) */
    check(eng->parts[0].level == lvl0 - 1U, "MIXER pointer LVL -1");
    click_cell(&ui, &gfx, &lcd, 7U, 12U, 1U); /* P1 PAN Right-click (+1) */
    check(eng->parts[0].pan == 1, "MIXER pointer PAN +1");
    click_cell(&ui, &gfx, &lcd, 7U, 15U, 0U); /* P1 BUS click -> B2 */
    check(eng->parts[0].out_bus == 1U, "MIXER pointer BUS -> B2");
    click_cell(&ui, &gfx, &lcd, 7U, 18U, 0U); /* P1 OUT click -> Mute */
    check(eng->parts[0].mute == 1U, "MIXER pointer MUTE");
    /* Rack-panel BUS edit via focus_idx = OS_MAX_PARTS * 2 */
    ui.focus_idx = OS_MAX_PARTS * 2U;
    send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->parts[0].out_bus == 2U, "MIXER rack BUS -> B3");
    /* 16-Part Bank switch (BNK:1-8 -> BNK:9-16) */
    click_cell(&ui, &gfx, &lcd, 32U, 3U, 0U);
    check(ui.part_bank == 1U && eng->selected_part == 8U, "MIXER switched to Bank 9-16");
    click_cell(&ui, &gfx, &lcd, 32U, 3U, 0U);
    check(ui.part_bank == 0U && eng->selected_part == 0U, "MIXER switched back to Bank 1-8");

    /* 7. PATCH P2/3 (Fine Tune, Octave Shift, TVA Decay, Choke Group) & P3/3 (4-SMT, 8 LFO) */
    ui.screen = OS_SCR_PATCH; ui.subpage = 1U;
    ui.focus_idx = 4U; send_act(&ui, &gfx, &lcd, 0U, 12);
    check(eng->parts[0].fine_tune == 12, "PATCH P2 Fine Tune -> +12");
    ui.focus_idx = 5U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->parts[0].octave_shift == 1, "PATCH P2 Octave Shift -> +1");
    ui.focus_idx = 7U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->parts[0].choke_group == 1U, "PATCH P2 Choke Group -> EX01");
    /* Verify Exc1 choke group stops active voice on another part in group 1 */
    eng->parts[0].mute = 0U; eng->parts[1].mute = 0U;
    eng->parts[1].choke_group = 1U;
    os_engine_panic(eng);
    uint8_t ch0_on[3] = { 0x90U, 60U, 100U };
    for (int i = 0; i < 3; ++i) os_engine_feed_midi_byte(eng, ch0_on[i], st);
    check(eng->active_voices == 1U, "Choke group part 0 voice active");
    uint8_t ch1_on[3] = { 0x91U, 62U, 100U };
    for (int i = 0; i < 3; ++i) os_engine_feed_midi_byte(eng, ch1_on[i], st);
    check(eng->active_voices == 1U, "Choke group part 1 choked part 0 voice");
    ui.subpage = 2U;
    ui.focus_idx = 3U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->parts[0].smt_slots[3] == 1U && eng->parts[0].smt_vel_hi[3] == 127U, "PATCH P3 SMT Layer 4");
    ui.focus_idx = 4U; send_act(&ui, &gfx, &lcd, 0U, 5);
    check(eng->parts[0].lfo_waveform < 8U, "PATCH P3 8-shape LFO");

    /* 8. SAMPLE P1/3 (7 Loop Modes, KEY, LP:), P2/3 (REC Rate/Mode/Len), P3/3 (ST/MN, Start Trim) */
    ui.screen = OS_SCR_SAMPLE; ui.subpage = 0U; ui.focus_idx = 0U;
    ed->active_sample = 0U;
    uint8_t rk0 = st->loaded[0].root_key;
    click_cell(&ui, &gfx, &lcd, 5U, 19U, 0U); /* KEY: +1 */
    check(st->loaded[0].root_key == rk0 + 1U, "SAMPLE pointer Root Key +1");
    uint8_t lm0 = st->loaded[0].loop_mode;
    click_cell(&ui, &gfx, &lcd, 15U, 19U, 0U); /* LOOP: cycle 7 modes */
    check(st->loaded[0].loop_mode == (uint8_t)((lm0 + 1U) % 7U), "SAMPLE pointer 7-mode Loop cycled");
    ui.subpage = 1U;
    ui.focus_idx = 6U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(st->rec_rate_idx == 1U, "SAMPLE P2 REC Rate -> 48kHz");
    ui.focus_idx = 7U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(st->rec_stereo == 1U, "SAMPLE P2 REC Mode -> STEREO");
    ui.subpage = 2U;
    ui.focus_idx = 6U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(st->loaded[0].is_stereo == 1U, "SAMPLE P3 Format -> STEREO");
    ui.focus_idx = 7U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(st->loaded[0].sample_start == 16U, "SAMPLE P3 Start Trim -> 16f");
    /* ADC Trigger Threshold (SAMPLE P2/3 focus 8) & On-Screen Rename (SAMPLE P3/3 focus 8) */
    ui.subpage = 1U;
    click_cell(&ui, &gfx, &lcd, 6U, 22U, 0U); /* TRIG: +4 */
    check(st->rec_thresh_7bit == 4U, "SAMPLE P2 REC Trig -> 4");
    ui.subpage = 2U;
    char before_name[17], after_name[17];
    check(os_storage_get_loaded_name(st, 0U, before_name) == S760_OK, "read loaded name");
    char c0 = before_name[0];
    click_cell(&ui, &gfx, &lcd, 12U, 22U, 0U); /* RENAME char +1 */
    check(os_storage_get_loaded_name(st, 0U, after_name) == S760_OK && after_name[0] != c0,
          "SAMPLE P3 On-Screen Rename mutated char 0");
    click_cell(&ui, &gfx, &lcd, 5U, 22U, 0U); /* RENAME cursor +1 */
    check(ui.rename_pos == 1U, "SAMPLE P3 Rename cursor -> 1");

    /* 9. SYSTEM P1/2: Live settings + SAVE EEPROM / RELOAD & P2/2 MIDI SysEx/SDS TX & RX */
    ui.screen = OS_SCR_SYSTEM; ui.subpage = 0U; ui.focus_idx = 2U;
    eng->master_tune_tenths_hz = 4400U;
    send_act(&ui, &gfx, &lcd, 0U, 5); /* Rack Value +5 -> 440.5 Hz */
    check(eng->master_tune_tenths_hz == 4405U, "SYSTEM Master Tune -> 440.5");
    click_cell(&ui, &gfx, &lcd, 5U, 22U, 0U); /* Pointer click SAVE EEPROM */
    check(g_eeprom_saves == 1 && g_saved_tune == 4405U, "SYSTEM pointer SAVE EEPROM");
    eng->master_tune_tenths_hz = 4400U;
    ui.focus_idx = 9U; /* Rack focus RELOAD */
    send_act(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(g_eeprom_loads == 1 && eng->master_tune_tenths_hz == 4405U, "SYSTEM rack RELOAD EEPROM");
    /* SysEx DT1 RX + SDS RX + SysEx Dump TX */
    const uint8_t sx_dt1[] = { 0xF0U, 0x41U, 17U, 0x57U, 0x12U, 0x01U, 0x00U, 0x55U, 0x2AU, 0xF7U };
    for (unsigned i = 0U; i < sizeof(sx_dt1); ++i) os_engine_feed_midi_byte(eng, sx_dt1[i], st);
    check(eng->parts[0].tvf_cutoff == 0x55U && eng->sysex_rx_count == 1U, "Roland SysEx DT1 RX");
    uint8_t sx_sds[7] = { 0xF0U, 0x7EU, 0x00U, 0x01U, 0x00U, 0x00U, 0xF7U };
    for (int i = 0; i < 7; ++i) os_engine_feed_midi_byte(eng, sx_sds[i], st);
    check(eng->sysex_rx_count == 2U, "MIDI SDS RX");
    ui.subpage = 1U;
    click_cell(&ui, &gfx, &lcd, 6U, 22U, 0U); /* Click SYSEX DUMP */
    check(eng->sysex_tx_count == 2U && g_sysex_tx_bytes == 24, "SYSTEM P2 System and TVF DT1 dumps TX");

    /* 10. PATCH P4/4 (TVA Sus, TVF KF, Analog Feel, Bend, AT, LFO Pitch, Vel XFade) & SYSTEM P3/3 */
    ui.screen = OS_SCR_PATCH; ui.subpage = 3U;
    ui.focus_idx = 0U; send_act(&ui, &gfx, &lcd, 0U, -5);
    check(eng->parts[0].tva_sustain == 100U, "PATCH P4 TVA Sustain -> 100");
    ui.focus_idx = 3U; send_act(&ui, &gfx, &lcd, 0U, 15);
    check(eng->parts[0].analog_feel == 15U, "PATCH P4 Analog Feel -> 15");
    ui.screen = OS_SCR_SYSTEM; ui.subpage = 2U;
    ui.focus_idx = 0U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->master_freq_idx == 1U, "SYSTEM P3 Master Freq -> 48kHz");
    ui.focus_idx = 1U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->digital_booster == 2U, "SYSTEM P3 Digital Boost -> +6 dB");
    ui.focus_idx = 3U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->preview_chord == 1U, "SYSTEM P3 Preview Mode -> CHORD");
    ui.focus_idx = 4U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->output_focus == 1U, "SYSTEM P3 Output Focus -> OMNI SOLO");
    ui.focus_idx = 5U; send_act(&ui, &gfx, &lcd, 0U, 1);
    check(eng->midi_thru_en == 1U, "SYSTEM P3 MIDI Thru -> ON");

    /* 9. Verify os_text_present renders all 6 screens cleanly without crashing */
    for (uint8_t s = 0; s < OS_SCR_COUNT; ++s) {
        ui.screen = s; ui.subpage = 0U;
        check(os_text_present(&txt, &ui) == 0, "os_text_present ok");
    }

    /* Unloading changes ownership only; it must work while Wave RAM I/O is unavailable. */
    check(os_storage_init(st, MOCK_WAVE_WORDS) == S760_OK, "reinit for name lifetime");
    st->loaded_count = 3U;
    for (uint8_t i = 0U; i < 3U; ++i)
        st->loaded[i].source_fs = (uint8_t)(OS_FS_AKAI | OS_SOURCE_WAVE_CACHE_VALID | (i << 2));
    check(os_storage_set_loaded_name(st, 0U, "KICK") == S760_OK, "set name 0");
    check(os_storage_set_loaded_name(st, 1U, "SNARE") == S760_OK, "set name 1");
    check(os_storage_set_loaded_name(st, 2U, "HAT") == S760_OK, "set name 2");
    g_wave_unavailable = 1;
    check(os_storage_delete_loaded(st, 0U) == S760_OK, "delete without Wave RAM I/O");
    g_wave_unavailable = 0;
    check(st->loaded_count == 2U, "delete shifts loaded count");
    check(OS_SOURCE_WAVE_CACHE_SLOT(&st->loaded[0]) == 1U &&
          OS_SOURCE_WAVE_CACHE_SLOT(&st->loaded[1]) == 2U,
          "delete preserves surviving waveform cache identities");
    check(os_storage_get_loaded_name(st, 0U, after_name) == S760_OK && strcmp(after_name, "SNARE") == 0,
          "delete preserves shifted first name");
    check(os_storage_get_loaded_name(st, 1U, after_name) == S760_OK && strcmp(after_name, "HAT") == 0,
          "delete preserves shifted second name");
    check(os_storage_set_loaded_name(st, 2U, "BASS") == S760_OK, "reuse freed name slot");
    check(os_storage_get_loaded_name(st, 0U, after_name) == S760_OK && strcmp(after_name, "SNARE") == 0,
          "reused name slot does not alias surviving sample");

    puts("OS_NEXT_GAP_CLOSURE_UI_OK");
    return 0;
}
"""


def test_os_next_gap_closure_granular_ui(tmp_path: Path):
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    inc_s760 = tmp_path / "inc" / "s760"
    inc_s760.mkdir(parents=True, exist_ok=True)
    for h in (ROOT / "compiler/sysroot/include/s760").glob("*.h"):
        shutil.copyfile(h, inc_s760 / h.name)

    harness = tmp_path / "gap_ui_test.c"
    harness.write_text(HARNESS_C, encoding="utf-8")
    exe = tmp_path / "gap_ui_test.exe"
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
    assert "OS_NEXT_GAP_CLOSURE_UI_OK" in ran.stdout
