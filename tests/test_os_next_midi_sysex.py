"""TDD test suite for S-760 OS Next Full MIDI CC Control and
2-Way Roland S-760 SysEx (DT1 TX/RX, RQ1 state sync, live UI telemetry,
and anti-feedback-loop protection).
"""
from pathlib import Path
import shutil
import subprocess
import pytest

from tests.c_line_coverage import get_msvc_env

ROOT = Path(__file__).resolve().parents[1]

MIDI_SYSEX_HARNESS_C = r"""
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

/* ---- Captured outbound MIDI / SysEx stream ---- */
#define TX_CAP 2048U
static uint8_t g_tx_buf[TX_CAP];
static unsigned g_tx_len = 0U;

static void tx_reset(void) { g_tx_len = 0U; }
static int mock_midi_tx(void *user, uint8_t b) {
    (void)user;
    if (g_tx_len < TX_CAP) g_tx_buf[g_tx_len++] = b;
    return S760_OK;
}

static void feed_cc(os_engine_ctx *eng, const os_storage_ctx *st, uint8_t ch, uint8_t cc, uint8_t val) {
    os_engine_feed_midi_byte(eng, (uint8_t)(0xB0U | (ch & 0x0FU)), st);
    os_engine_feed_midi_byte(eng, (uint8_t)(cc & 0x7FU), st);
    os_engine_feed_midi_byte(eng, (uint8_t)(val & 0x7FU), st);
}

static void feed_sysex(os_engine_ctx *eng, const os_storage_ctx *st, const uint8_t *bytes, unsigned n) {
    for (unsigned i = 0U; i < n; ++i) os_engine_feed_midi_byte(eng, bytes[i], st);
}

static uint8_t roland_checksum(const uint8_t *data, unsigned n) {
    uint8_t sum = 0U;
    for (unsigned i = 0U; i < n; ++i) sum = (uint8_t)((sum + data[i]) & 0x7FU);
    return (uint8_t)((128U - sum) & 0x7FU);
}

/* Validate every F0..F7 frame in g_tx_buf has valid Roland header + checksum and return frame count */
static unsigned verify_all_tx_dt1_frames(void) {
    unsigned frames = 0U;
    unsigned i = 0U;
    while (i < g_tx_len) {
        check(g_tx_buf[i] == 0xF0U, "expected F0 start of SysEx frame");
        unsigned start = i;
        while (i < g_tx_len && g_tx_buf[i] != 0xF7U) ++i;
        check(i < g_tx_len && g_tx_buf[i] == 0xF7U, "missing F7 end of SysEx frame");
        unsigned flen = i - start + 1U;
        check(flen >= 10U, "DT1 frame too short");
        check(g_tx_buf[start + 1U] == 0x41U, "expected Roland ID 0x41");
        check(g_tx_buf[start + 3U] == 0x57U, "expected S-760 model ID 0x57");
        check(g_tx_buf[start + 4U] == 0x12U, "expected DT1 command 0x12");
        uint8_t expected_csum = roland_checksum(g_tx_buf + start + 5U, flen - 7U);
        check(g_tx_buf[start + flen - 2U] == expected_csum, "invalid Roland SysEx checksum");
        frames++;
        i++;
    }
    return frames;
}

/* ---- Minimal BSP stubs ---- */
#define MOCK_WAVE_WORDS 4096U
static int16_t g_wave_ram[MOCK_WAVE_WORDS];
int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a;(void)b; *o = 1; return S760_OK; }
int s760_media_close(s760_media h) { (void)h; return S760_OK; }
int s760_wave_transfer(s760_media h, unsigned dir, uint32_t word_addr, void *buf, unsigned bytes, unsigned tk) {
    (void)h;(void)tk;
    uint32_t off = word_addr % MOCK_WAVE_WORDS;
    uint32_t w = bytes / 2U;
    if (off + w > MOCK_WAVE_WORDS) return S760_INVALID;
    if (dir == 0U) memcpy(buf, g_wave_ram + off, bytes);
    else memcpy(g_wave_ram + off, buf, bytes);
    return S760_OK;
}
int s760_floppy_block(s760_media h, unsigned dir, unsigned lba, void *buf, unsigned tk) { (void)h;(void)dir;(void)lba;(void)buf;(void)tk; return S760_NOT_READY; }
int s760_scsi_info(s760_media m, unsigned tgt, void *inq, void *cap, unsigned t) { (void)m;(void)tgt;(void)inq;(void)cap;(void)t; return S760_NOT_READY; }
int s760_scsi_block(s760_media m, unsigned wr, unsigned tgt, uint32_t lba, void *buf, unsigned len, unsigned t) { (void)m;(void)wr;(void)tgt;(void)lba;(void)buf;(void)len;(void)t; return S760_NOT_READY; }
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned t) { (void)b;(void)m;(void)c;(void)r;(void)cap;(void)t; return S760_UNSUPPORTED; }
int s760_scsi_browser_entry(const s760_scsi_browser *b, unsigned idx, s760_scsi_image_entry *out) { (void)b;(void)idx;(void)out; return S760_UNSUPPORTED; }
int s760_scsi_browser_select(s760_scsi_browser *b, unsigned idx, unsigned t) { (void)b;(void)idx;(void)t; return S760_UNSUPPORTED; }
int s760_scsi_browser_block(s760_scsi_browser *b, unsigned wr, uint32_t lba, void *buf, unsigned len, unsigned t) { (void)b;(void)wr;(void)lba;(void)buf;(void)len;(void)t; return S760_UNSUPPORTED; }
int s760_scsi_browser_sector512(s760_scsi_browser *b, uint32_t sec, void *buf, void *scr, unsigned t) { (void)b;(void)sec;(void)buf;(void)scr;(void)t; return S760_UNSUPPORTED; }
int s760_audio_play(s760_media h, uint32_t a, uint32_t b, unsigned n) { (void)h;(void)a;(void)b;(void)n; return S760_OK; }
int s760_audio_stop(s760_media h) { (void)h; return S760_OK; }
int s760_audio_capture(s760_media m, uint32_t l, uint32_t r, unsigned f) { (void)m;(void)l;(void)r;(void)f; return S760_OK; }
int s760_audio_wait(s760_media m, unsigned t, unsigned *out) { (void)m;(void)t;*out=256U; return S760_OK; }
int s760_midi_write(s760_device d, uint8_t v, unsigned t) { (void)d;(void)v;(void)t; return S760_OK; }
uint32_t __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(uint32_t s) { (void)s; }
static int noop_gfx_flush(void *u, uint16_t x, uint16_t y, uint16_t w, uint16_t h, const uint8_t *px) { (void)u;(void)x;(void)y;(void)w;(void)h;(void)px; return S760_OK; }
static int noop_lcd_flush(void *u, uint16_t off, const uint8_t *b, uint16_t n) { (void)u;(void)off;(void)b;(void)n; return S760_OK; }

/* ---- Test 1: Full MIDI CC Control across all parameter domains ---- */
static void test_full_midi_cc_control(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    os_storage_init(&st, 0x1000000UL);
    os_engine_init(&eng, 0U);
    os_engine_set_midi_tx(&eng, mock_midi_tx, NULL);
    tx_reset();

    /* Target Part 1 (MIDI channel 0) */
    feed_cc(&eng, &st, 0U, 7U,  92U);   /* Level */
    feed_cc(&eng, &st, 0U, 10U, 84U);   /* Pan (+20) */
    feed_cc(&eng, &st, 0U, 1U,  77U);   /* Mod depth */
    feed_cc(&eng, &st, 0U, 70U, 40U);   /* TVF Mode -> BPF (1) */
    feed_cc(&eng, &st, 0U, 73U, 22U);   /* TVA Attack */
    feed_cc(&eng, &st, 0U, 75U, 55U);   /* TVA Decay */
    feed_cc(&eng, &st, 0U, 76U, 99U);   /* TVA Sustain */
    feed_cc(&eng, &st, 0U, 72U, 44U);   /* TVA Release */
    feed_cc(&eng, &st, 0U, 77U, 60U);   /* LFO Rate */
    feed_cc(&eng, &st, 0U, 78U, 4U);    /* LFO Wave */
    feed_cc(&eng, &st, 0U, 79U, 84U);   /* TVF Env Depth (+20) */
    feed_cc(&eng, &st, 0U, 80U, 30U);   /* TVF Attack */
    feed_cc(&eng, &st, 0U, 82U, 54U);   /* LFO TVF Depth (-10) */
    feed_cc(&eng, &st, 0U, 83U, 74U);   /* LFO Pitch Depth (+10) */
    feed_cc(&eng, &st, 0U, 84U, 25U);   /* Analog Feel */
    feed_cc(&eng, &st, 0U, 85U, 18U);   /* Vel Crossfade */
    feed_cc(&eng, &st, 0U, 88U, 3U);    /* Choke Group EX03 */
    feed_cc(&eng, &st, 0U, 89U, 1U);    /* Key Assign MONO */
    feed_cc(&eng, &st, 0U, 90U, 2U);    /* Sample Slot 2 */
    feed_cc(&eng, &st, 0U, 91U, 2U);    /* Out Bus 5/6 */
    feed_cc(&eng, &st, 0U, 102U, 60U);  /* SMT L1 VelHi = 60 */
    feed_cc(&eng, &st, 0U, 103U, 127U); /* SMT L2 VelHi = 127 */
    feed_cc(&eng, &st, 0U, 106U, 1U);   /* SMT L1 Src = slot 1 */
    feed_cc(&eng, &st, 0U, 107U, 3U);   /* SMT L2 Src = slot 3 */

    const os_part_config *pt = &eng.parts[0];
    check(pt->level == 92U, "CC 7 level");
    check(pt->pan == 20, "CC 10 pan");
    check(pt->mod_depth == 77U, "CC 1 mod_depth");
    check(pt->tvf_mode == S760_TVF_BPF, "CC 70 TVF BPF");
    check(pt->tva_attack == 22U && pt->tva_decay == 55U && pt->tva_sustain == 99U && pt->tva_release == 44U, "CC 72..76 TVA ADSR");
    check(pt->lfo_rate == 60U && pt->lfo_waveform == 4U, "CC 77..78 LFO");
    check(pt->tvf_env_depth == 20 && pt->tvf_attack == 30U, "CC 79..80 TVF env/atk");
    check(pt->lfo_tvf_depth == -10 && pt->lfo_pitch_depth == 10, "CC 82..83 LFO depths");
    check(pt->analog_feel == 25U && pt->vel_xfade == 18U, "CC 84..85 feel/xfade");
    check(pt->choke_group == 3U && pt->key_assign == OS_KEY_MONO && pt->sample_slot == 2U, "CC 88..90 choke/assign/slot");
    check(pt->out_bus == 2U, "CC 91 out_bus");
    check(pt->smt_vel_hi[0] == 60U && pt->smt_vel_hi[1] == 127U, "CC 102..103 SMT VelHi");
    check(pt->smt_slots[0] == 1U && pt->smt_slots[1] == 3U, "CC 106..107 SMT Src");

    /* Anti-feedback-loop: incoming CCs must NOT emit SysEx telemetry back */
    check(g_tx_len == 0U, "incoming CC must not echo SysEx back (feedback loop)");
}

/* ---- Test 2: 2-Way Roland SysEx DT1 Write + RQ1 Query + Full Companion Sync ---- */
static void test_two_way_sysex_dt1_and_rq1(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    os_storage_init(&st, 0x1000000UL);
    os_engine_init(&eng, 0U);
    os_engine_set_midi_tx(&eng, mock_midi_tx, NULL);

    /* Populate 2 loaded sample slots so ah=0x30..0x31 can be queried & edited */
    st.loaded_count = 2U;
    st.loaded[0].in_use = 1U; st.loaded[0].root_key = 60U; st.loaded[0].low_key = 21U; st.loaded[0].high_key = 59U; st.loaded[0].zone_group = 1U;
    st.loaded[1].in_use = 1U; st.loaded[1].root_key = 72U; st.loaded[1].low_key = 60U; st.loaded[1].high_key = 108U; st.loaded[1].zone_group = 1U;

    /* 1. DT1 write to Part 2 (ah=0x02): Cutoff=88 (al=0x00), Reso=42 (al=0x01) */
    tx_reset();
    uint8_t dt1_p2[] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x02, 0x00, 88, 42, 0x00, 0xF7 };
    dt1_p2[9] = roland_checksum(dt1_p2 + 5, 4);
    feed_sysex(&eng, &st, dt1_p2, sizeof(dt1_p2));
    check(eng.parts[1].tvf_cutoff == 88U && eng.parts[1].tvf_resonance == 42U, "DT1 multi-byte Part 2 write failed");
    check(g_tx_len == 0U, "incoming DT1 must not echo back");

    /* 2. DT1 write to EQ Bus 1 (ah=0x21): low_gain=+6 dB (18), high_gain=-4 dB (8) */
    uint8_t dt1_eq[] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x21, 0x00, 18, 8, 0x00, 0xF7 };
    dt1_eq[9] = roland_checksum(dt1_eq + 5, 4);
    feed_sysex(&eng, &st, dt1_eq, sizeof(dt1_eq));
    check(eng.out_eq[1].low_gain_db == 6 && eng.out_eq[1].high_gain_db == -4, "DT1 EQ write failed");

    /* 3. RQ1 single-param query for Part 2 Cutoff (ah=0x02, al=0x00, len=1) */
    tx_reset();
    uint8_t rq1_one[] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x02, 0x00, 0x01, 0x00, 0xF7 };
    rq1_one[8] = roland_checksum(rq1_one + 5, 3);
    feed_sysex(&eng, &st, rq1_one, sizeof(rq1_one));
    check(verify_all_tx_dt1_frames() == 1U, "expected 1 DT1 reply frame for RQ1 single query");
    check(g_tx_buf[5] == 0x02U && g_tx_buf[6] == 0x00U && g_tx_buf[7] == 88U, "RQ1 reply value mismatch");

    /* 4. RQ1 Full Companion Sync (ah=0x7F, al=0x00, len=1) -> System + Active Part + 4 EQ + 2 Samples */
    tx_reset();
    uint8_t rq1_sync[] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x7F, 0x00, 0x01, 0x00, 0xF7 };
    rq1_sync[8] = roland_checksum(rq1_sync + 5, 3);
    feed_sysex(&eng, &st, rq1_sync, sizeof(rq1_sync));
    unsigned n_frames = verify_all_tx_dt1_frames();
    check(n_frames >= 8U, "Full Companion Sync should emit System + Part + 4 EQ + 2 Sample DT1 frames");
}

/* ---- Test 3: Live UI Telemetry (Sampler -> App) ---- */
static void test_live_ui_telemetry(void) {
    static os_storage_ctx st;
    static os_editor_ctx ed;
    static os_engine_ctx eng;
    static os_ui_state ui;
    static os_lcd_ctx lcd;
    static os_gfx_ctx gfx;

    os_storage_init(&st, 0x1000000UL);
    os_editor_init(&ed);
    os_engine_init(&eng, 0U);
    os_engine_set_midi_tx(&eng, mock_midi_tx, NULL);
    os_ui_init(&ui, 0U, &st, &eng, &ed);
    os_lcd_init(&lcd, noop_lcd_flush, NULL);
    os_gfx_init(&gfx, 320U, 200U, noop_gfx_flush, NULL);

    /* Edit TVF Cutoff on PATCH P1/5 -> must emit valid DT1 frame (ah=0x01, al=0x00, val) */
    ui.screen = OS_SCR_PATCH;
    ui.subpage = 0U;
    ui.focus_idx = 1U; /* CUT */
    tx_reset();
    os_input_event ev;
    memset(&ev, 0, sizeof(ev));
    ev.value_delta = -5;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(verify_all_tx_dt1_frames() >= 1U, "UI cutoff edit did not emit live DT1 telemetry");
    check(g_tx_buf[5] == 0x01U && g_tx_buf[6] == 0x00U && g_tx_buf[7] == eng.parts[0].tvf_cutoff,
          "live DT1 telemetry did not match updated Part 0 cutoff");

    /* Disable sysex_tx_echo via DT1 (ah=0x00, al=0x09, val=0) -> UI edit emits nothing */
    uint8_t dt1_mute_echo[] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x00, 0x09, 0x00, 0x00, 0xF7 };
    dt1_mute_echo[8] = roland_checksum(dt1_mute_echo + 5, 3);
    feed_sysex(&eng, &st, dt1_mute_echo, sizeof(dt1_mute_echo));
    check(eng.sysex_tx_echo == 0U, "DT1 00 09 did not disable sysex_tx_echo");
    tx_reset();
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(g_tx_len == 0U, "UI edit should not emit telemetry when sysex_tx_echo == 0");

    /* Re-enable echo and verify screen/subpage switch & MIXER edit emit live DT1 telemetry */
    eng.sysex_tx_echo = 1U;
    tx_reset();
    memset(&ev, 0, sizeof(ev));
    ev.actions = OS_ACT_AUDITION;
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(eng.ui_screen == OS_SCR_PATCH && eng.ui_subpage == 1U, "UI screen/subpage not synced to engine");
    check(verify_all_tx_dt1_frames() >= 1U, "Subpage switch did not emit live DT1 telemetry");
}

/* ---- Test 4: Full Remote Automation & Observability Purely Over 2-Way SysEx ---- */
static void send_dt1_one(os_engine_ctx *eng, const os_storage_ctx *st, uint8_t ah, uint8_t al, uint8_t val) {
    uint8_t msg[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, ah, al, val, 0x00, 0xF7 };
    msg[8] = roland_checksum(msg + 5, 3);
    feed_sysex(eng, st, msg, sizeof(msg));
}

static uint8_t query_rq1_one(os_engine_ctx *eng, const os_storage_ctx *st, uint8_t ah, uint8_t al) {
    tx_reset();
    uint8_t msg[10] = { 0xF0, 0x41, 0x10, 0x57, 0x11, ah, al, 0x01, 0x00, 0xF7 };
    msg[8] = roland_checksum(msg + 5, 3);
    feed_sysex(eng, st, msg, sizeof(msg));
    check(verify_all_tx_dt1_frames() == 1U, "RQ1 single query did not return 1 valid DT1 frame");
    check(g_tx_buf[5] == ah && g_tx_buf[6] == al, "RQ1 reply address mismatch");
    return g_tx_buf[7];
}

static void test_sysex_remote_automation_and_full_telemetry(void) {
    static os_storage_ctx st;
    static os_editor_ctx ed;
    static os_engine_ctx eng;
    static os_ui_state ui;

    os_storage_init(&st, 0x1000000UL);
    os_editor_init(&ed);
    os_engine_init(&eng, 0U);
    os_engine_set_midi_tx(&eng, mock_midi_tx, NULL);
    os_ui_init(&ui, 0U, &st, &eng, &ed);

    /* Load a 2-burst sample into Wave RAM slot 0 */
    memset(g_wave_ram, 0, sizeof(g_wave_ram));
    for (unsigned i = 0; i < 64U; ++i) {
        g_wave_ram[i] = (int16_t)((i & 1U) ? 24000 : -24000);
        g_wave_ram[512U + i] = (int16_t)((i & 1U) ? 24000 : -24000);
    }
    st.loaded_count = 1U;
    memset(&st.loaded[0], 0, sizeof(st.loaded[0]));
    check(os_storage_set_loaded_name(&st, 0U, "AUTO_LOOP") == S760_OK, "set auto loop name");
    st.loaded[0].wave_word_addr = 0U;
    st.loaded[0].frame_count = 1024U;
    st.loaded[0].loop_end = 1024U;
    st.loaded[0].root_key = 60U;
    st.loaded[0].low_key = 0U;
    st.loaded[0].high_key = 127U;
    st.loaded[0].in_use = 1U;

    /* 1. Drive screen/subpage/focus/part purely via DT1 0x40 commands */
    send_dt1_one(&eng, &st, 0x40U, 0x00U, OS_SCR_SAMPLE);
    send_dt1_one(&eng, &st, 0x40U, 0x01U, 3U); /* SAMPLE P4/4 */
    send_dt1_one(&eng, &st, 0x40U, 0x02U, 2U); /* focus = 2 */
    send_dt1_one(&eng, &st, 0x40U, 0x03U, 4U); /* selected_part = 4 */
    check(query_rq1_one(&eng, &st, 0x00U, 0x0AU) == OS_SCR_SAMPLE, "40 00 screen nav failed");
    check(query_rq1_one(&eng, &st, 0x00U, 0x0BU) == 3U, "40 01 subpage nav failed");

    /* BUG-320: TVF mode reads back as 0..3 (3 = bypass), never the internal 255 masked to 127 */
    feed_cc(&eng, &st, 0U, 70U, 100U);
    check(eng.parts[0].tvf_mode == S760_TVF_BYPASS, "CC 70 >= 96 selects bypass");
    check(query_rq1_one(&eng, &st, 0x01U, 0x02U) == 3U, "RQ1 TVF mode bypass must read back as 3");
    feed_cc(&eng, &st, 0U, 70U, 70U);
    check(query_rq1_one(&eng, &st, 0x01U, 0x02U) == 2U, "RQ1 TVF mode HPF must read back as 2");
    check(query_rq1_one(&eng, &st, 0x00U, 0x0EU) == 2U, "40 02 focus nav failed");
    check(query_rq1_one(&eng, &st, 0x00U, 0x00U) == 4U, "40 03 part select failed");

    /* 2. Edit Sample 0 Keymap via writable DT1 0x30..0x3F and read back via RQ1 */
    send_dt1_one(&eng, &st, 0x30U, 0x00U, 48U); /* root_key = 48 */
    send_dt1_one(&eng, &st, 0x30U, 0x01U, 36U); /* low_key = 36 */
    send_dt1_one(&eng, &st, 0x30U, 0x02U, 60U); /* high_key = 60 */
    send_dt1_one(&eng, &st, 0x30U, 0x03U, 3U);  /* zone_group = G03 */
    check(query_rq1_one(&eng, &st, 0x30U, 0x00U) == 48U, "DT1 30 00 root_key failed");
    check(query_rq1_one(&eng, &st, 0x30U, 0x01U) == 36U, "DT1 30 01 low_key failed");
    check(query_rq1_one(&eng, &st, 0x30U, 0x02U) == 60U, "DT1 30 02 high_key failed");
    check(query_rq1_one(&eng, &st, 0x30U, 0x03U) == 3U,  "DT1 30 03 zone_group failed");

    /* 3. Set Slice Sensitivity (40 05) and run Slice->Keys (40 06) purely via SysEx */
    send_dt1_one(&eng, &st, 0x40U, 0x05U, 80U);
    check(query_rq1_one(&eng, &st, 0x00U, 0x10U) == 80U, "40 05 slice_sens failed");
    check(query_rq1_one(&eng, &st, 0x00U, 0x11U) >= 2U,  "40 05 auto-slice count < 2");
    send_dt1_one(&eng, &st, 0x40U, 0x06U, 36U); /* Slice -> Keys at C2 */
    check(query_rq1_one(&eng, &st, 0x00U, 0x0DU) >= 2U,  "40 06 Slice->Keys did not create chops");

    /* 4. Trigger Service Self-Test (40 07 06) and read diag mask via RQ1 00 15 */
    send_dt1_one(&eng, &st, 0x40U, 0x07U, 6U);
    check(query_rq1_one(&eng, &st, 0x00U, 0x15U) > 0U, "40 07 06 Service Self-Test diag mask == 0");
}

/* ---- Test 5: 32-Sample Capacity via MIDI CC (90, 106..109) & SysEx (0x50..0x5F) ---- */
static void test_32_sample_cc_and_sysex_slots_16_to_31(void) {
    static os_storage_ctx st;
    static os_editor_ctx ed;
    static os_engine_ctx eng;
    static os_ui_state ui;

    os_storage_init(&st, 0x1000000UL);
    os_editor_init(&ed);
    os_engine_init(&eng, 0U);
    os_engine_set_midi_tx(&eng, mock_midi_tx, NULL);
    os_ui_init(&ui, 0U, &st, &eng, &ed);

    check(OS_MAX_LOADED_SAMPLES == 32U, "OS_MAX_LOADED_SAMPLES must be 32");
    st.loaded_count = 24U;
    for (uint8_t i = 0; i < 24U; ++i) {
        memset(&st.loaded[i], 0, sizeof(st.loaded[i]));
        st.loaded[i].in_use = 1U;
        st.loaded[i].root_key = 60U;
        st.loaded[i].low_key = 0U;
        st.loaded[i].high_key = 127U;
        st.loaded[i].frame_count = 256U;
        st.loaded[i].loop_end = 256U;
    }

    /* MIDI CC 90 & 106..109 must address slots 16..31 without 4-bit truncation */
    feed_cc(&eng, &st, 0U, 90U, 23U);
    feed_cc(&eng, &st, 0U, 106U, 20U);
    feed_cc(&eng, &st, 0U, 107U, 21U);
    feed_cc(&eng, &st, 0U, 108U, 22U);
    feed_cc(&eng, &st, 0U, 109U, 31U);
    check(eng.parts[0].sample_slot == 23U, "CC 90 did not select sample slot 23");
    check(eng.parts[0].smt_slots[0] == 20U && eng.parts[0].smt_slots[3] == 31U,
          "CC 106..109 did not select SMT sample slots 20..31");

    /* SysEx DT1/RQ1 on Part 0 (0x01 0x1F / 0x20..0x23) for slots 16..31 */
    send_dt1_one(&eng, &st, 0x01U, 0x1FU, 22U);
    send_dt1_one(&eng, &st, 0x01U, 0x20U, 23U);
    check(query_rq1_one(&eng, &st, 0x01U, 0x1FU) == 22U, "SysEx 01 1F did not store slot 22");
    check(query_rq1_one(&eng, &st, 0x01U, 0x20U) == 23U, "SysEx 01 20 did not store SMT slot 23");

    /* SysEx DT1/RQ1 on Sample 23 (ah = 0x50 + 7 = 0x57) */
    send_dt1_one(&eng, &st, 0x57U, 0x00U, 72U); /* root_key */
    send_dt1_one(&eng, &st, 0x57U, 0x01U, 60U); /* low_key */
    send_dt1_one(&eng, &st, 0x57U, 0x02U, 84U); /* high_key */
    send_dt1_one(&eng, &st, 0x57U, 0x03U, 24U); /* zone_group = G24 */
    send_dt1_one(&eng, &st, 0x57U, 0x04U, 2U);  /* loop_mode = 1SH */
    check(query_rq1_one(&eng, &st, 0x57U, 0x00U) == 72U, "SysEx 57 00 root_key failed");
    check(query_rq1_one(&eng, &st, 0x57U, 0x01U) == 60U, "SysEx 57 01 low_key failed");
    check(query_rq1_one(&eng, &st, 0x57U, 0x02U) == 84U, "SysEx 57 02 high_key failed");
    check(query_rq1_one(&eng, &st, 0x57U, 0x03U) == 24U, "SysEx 57 03 zone_group G24 failed");
    check(query_rq1_one(&eng, &st, 0x57U, 0x04U) == 2U,  "SysEx 57 04 loop_mode failed");

    /* Remote automation 0x40 0x04 selects active_sample = 23 */
    send_dt1_one(&eng, &st, 0x40U, 0x04U, 23U);
    check(query_rq1_one(&eng, &st, 0x00U, 0x0FU) == 23U, "SysEx 40 04 did not select active_sample 23");

    /* 7F 00 Full Companion Sync emits all 24 samples including ah=0x57 */
    tx_reset();
    uint8_t rq1_sync[] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x7F, 0x00, 0x01, 0x00, 0xF7 };
    rq1_sync[8] = roland_checksum(rq1_sync + 5, 3);
    feed_sysex(&eng, &st, rq1_sync, sizeof(rq1_sync));
    unsigned n_frames = verify_all_tx_dt1_frames();
    check(n_frames >= 30U, "7F 00 Full Sync should emit System + Part + 4 EQ + 24 Sample frames");
    int saw_57 = 0;
    for (unsigned i = 0; i + 6U < g_tx_len; ++i) {
        if (g_tx_buf[i] == 0xF0U && g_tx_buf[i + 4U] == 0x12U && g_tx_buf[i + 5U] == 0x57U) {
            saw_57 = 1; break;
        }
    }
    check(saw_57, "7F 00 Full Sync did not emit ah=0x57 for sample slot 23");
}

int main(void) {
    test_full_midi_cc_control();
    test_two_way_sysex_dt1_and_rq1();
    test_live_ui_telemetry();
    test_sysex_remote_automation_and_full_telemetry();
    test_32_sample_cc_and_sysex_slots_16_to_31();
    puts("OS_NEXT_MIDI_SYSEX_TDD_OK");
    return 0;
}
"""


def test_os_next_midi_cc_and_two_way_sysex_tdd(tmp_path: Path):
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    inc_s760 = tmp_path / "inc" / "s760"
    inc_s760.mkdir(parents=True, exist_ok=True)
    for h in (ROOT / "compiler/sysroot/include/s760").glob("*.h"):
        shutil.copyfile(h, inc_s760 / h.name)

    harness = tmp_path / "midi_sysex_tdd.c"
    harness.write_text(MIDI_SYSEX_HARNESS_C, encoding="utf-8")
    exe = tmp_path / "midi_sysex_tdd.exe"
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
    assert "OS_NEXT_MIDI_SYSEX_TDD_OK" in ran.stdout
