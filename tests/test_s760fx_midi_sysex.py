"""TDD suite for S-760FX full MIDI CC, 2-way Roland SysEx (DT1/RQ1),
live UI telemetry, 7F 00 Full Companion Sync, and 0x40 Remote Automation.
"""
from pathlib import Path
import shutil
import subprocess
import pytest

from tests.c_line_coverage import ROOT, get_msvc_env

FX_MIDI_SYSEX_HARNESS_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "fx_engine.h"
#include "fx_ui.h"

int s760_midi_write(s760_device d, uint8_t b, unsigned t) { (void)d;(void)b;(void)t; return S760_OK; }
uint32_t __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(uint32_t s) { (void)s; }

static void check(int cond, const char *msg) {
    if (!cond) {
        fprintf(stderr, "FAIL: %s\n", msg);
        exit(1);
    }
}

/* ---- Mock MIDI TX capture buffer ---- */
static uint8_t g_tx_buf[512];
static unsigned g_tx_len = 0;

static void tx_reset(void) { g_tx_len = 0; }
static int mock_midi_tx(void *user, uint8_t b) {
    (void)user;
    if (g_tx_len < sizeof(g_tx_buf)) g_tx_buf[g_tx_len++] = b;
    return S760_OK;
}

static uint8_t roland_checksum(const uint8_t *data, unsigned n) {
    unsigned sum = 0;
    for (unsigned i = 0; i < n; ++i) sum += data[i];
    return (uint8_t)((128U - (sum & 0x7FU)) & 0x7FU);
}

static void feed_bytes(s760_midi_parser *p, s760_fx_engine *fx, const uint8_t *buf, unsigned n) {
    for (unsigned i = 0; i < n; ++i) {
        s760_midi_message msg;
        if (s760_midi_parser_feed(p, buf[i], &msg) > 0) {
            (void)s760_fx_process_midi(fx, &msg);
        }
    }
}

static void feed_cc(s760_midi_parser *p, s760_fx_engine *fx, uint8_t ch, uint8_t cc, uint8_t val) {
    uint8_t b[3] = { (uint8_t)(0xB0U | (ch & 0x0FU)), (uint8_t)(cc & 0x7FU), (uint8_t)(val & 0x7FU) };
    feed_bytes(p, fx, b, 3U);
}

static void send_dt1_one(s760_midi_parser *p, s760_fx_engine *fx, uint8_t ah, uint8_t al, uint8_t val) {
    uint8_t msg[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, ah, al, val, 0x00, 0xF7 };
    msg[8] = roland_checksum(msg + 5, 3U);
    feed_bytes(p, fx, msg, sizeof(msg));
}

static unsigned verify_all_tx_dt1_frames(void) {
    unsigned count = 0;
    unsigned i = 0;
    while (i < g_tx_len) {
        check(g_tx_buf[i] == 0xF0U, "TX frame did not start with 0xF0");
        unsigned end = i + 1U;
        while (end < g_tx_len && g_tx_buf[end] != 0xF7U) ++end;
        check(end < g_tx_len && g_tx_buf[end] == 0xF7U, "TX frame missing 0xF7");
        unsigned flen = end - i + 1U;
        check(flen >= 10U, "TX DT1 frame too short");
        check(g_tx_buf[i + 1U] == 0x41U && g_tx_buf[i + 3U] == 0x57U && g_tx_buf[i + 4U] == 0x12U,
              "TX frame header not Roland S-760 DT1");
        uint8_t want_cs = roland_checksum(g_tx_buf + i + 5U, flen - 7U);
        check(g_tx_buf[end - 1U] == want_cs, "TX DT1 Roland checksum mismatch");
        count++;
        i = end + 1U;
    }
    return count;
}

static uint8_t query_rq1_one(s760_midi_parser *p, s760_fx_engine *fx, uint8_t ah, uint8_t al) {
    tx_reset();
    uint8_t msg[10] = { 0xF0, 0x41, 0x10, 0x57, 0x11, ah, al, 0x01, 0x00, 0xF7 };
    msg[8] = roland_checksum(msg + 5, 3U);
    feed_bytes(p, fx, msg, sizeof(msg));
    check(verify_all_tx_dt1_frames() == 1U, "RQ1 single query did not return 1 valid DT1 frame");
    check(g_tx_buf[5] == ah && g_tx_buf[6] == al, "RQ1 reply address mismatch");
    return g_tx_buf[7];
}

/* ---- Test 1: Full MIDI CC Control + Program Change + All Notes Off ---- */
static void test_fx_full_midi_cc_and_pc(void) {
    s760_fx_engine fx;
    s760_fx_ui ui;
    s760_midi_parser parser;
    uint8_t sbuf[64];

    s760_fx_init(&fx, 0U);
    s760_fx_ui_init(&ui, 0U);
    s760_fx_ui_bind_sysex(&ui, &fx);
    s760_midi_parser_init(&parser, sbuf, sizeof(sbuf));

    /* Filter P1 */
    feed_cc(&parser, &fx, 0U, 70U, 2U);   /* HPF */
    feed_cc(&parser, &fx, 0U, 74U, 88U);  /* Cutoff */
    feed_cc(&parser, &fx, 0U, 71U, 55U);  /* Reso */
    feed_cc(&parser, &fx, 0U, 7U, 102U);  /* Level */
    feed_cc(&parser, &fx, 0U, 10U, 96U);  /* Pan = +32 */
    feed_cc(&parser, &fx, 0U, 65U, 127U); /* Gate = MIDI */
    feed_cc(&parser, &fx, 0U, 20U, 84U);  /* Auto-Wah = +20 */
    check(fx.params.tvf_mode == S760_TVF_HPF, "CC 70 TVF mode failed");
    check(fx.params.cutoff == 88U && fx.params.resonance == 55U, "CC 74/71 failed");
    check(fx.params.level == 102U && fx.params.pan == 32, "CC 7/10 failed");
    check(fx.params.gate_mode == S760_FX_GATE_MIDI, "CC 65 Gate mode failed");
    check(fx.params.autowah_depth == 20, "CC 20 Auto-Wah failed");

    /* Mod P2 */
    feed_cc(&parser, &fx, 0U, 21U, 3U);   /* LFO Wave */
    feed_cc(&parser, &fx, 0U, 76U, 42U);  /* LFO Rate */
    feed_cc(&parser, &fx, 0U, 22U, 4U);   /* LFO Sync 1/8 */
    feed_cc(&parser, &fx, 0U, 23U, 44U);  /* LFO->Cut = -20 */
    feed_cc(&parser, &fx, 0U, 24U, 84U);  /* LFO->Res = +20 */
    feed_cc(&parser, &fx, 0U, 25U, 74U);  /* LFO->Lvl = +10 */
    feed_cc(&parser, &fx, 0U, 73U, 15U);  /* Env Atk */
    feed_cc(&parser, &fx, 0U, 75U, 45U);  /* Env Dec */
    feed_cc(&parser, &fx, 0U, 79U, 90U);  /* Env Sus */
    feed_cc(&parser, &fx, 0U, 72U, 30U);  /* Env Rel */
    feed_cc(&parser, &fx, 0U, 26U, 94U);  /* Env->Cut = +30 */
    feed_cc(&parser, &fx, 0U, 27U, 54U);  /* Env->Res = -10 */
    check(fx.params.lfo_wave == 3U && fx.params.lfo_rate == 42U && fx.params.lfo_sync == 4U, "Mod LFO CCs failed");
    check(fx.params.lfo_cut_depth == -20 && fx.params.lfo_res_depth == 20 && fx.params.lfo_lvl_depth == 10, "Mod LFO depth CCs failed");
    check(fx.params.env.attack == 15U && fx.params.env.decay == 45U &&
          fx.params.env.sustain == 90U && fx.params.env.release == 30U, "Mod ADSR CCs failed");
    check(fx.params.env_cut_depth == 30 && fx.params.env_res_depth == -10, "Mod Env depth CCs failed");

    /* FX / Lo-Fi P3 */
    feed_cc(&parser, &fx, 0U, 28U, 30U);  /* Delay ms */
    feed_cc(&parser, &fx, 0U, 91U, 77U);  /* Delay Mix */
    feed_cc(&parser, &fx, 0U, 93U, 60U);  /* Chorus Depth = 30 */
    feed_cc(&parser, &fx, 0U, 29U, 50U);  /* Chorus Rate */
    feed_cc(&parser, &fx, 0U, 30U, 3U);   /* Freeze = 64f */
    feed_cc(&parser, &fx, 0U, 31U, 8U);   /* SR Decimate = 8x */
    feed_cc(&parser, &fx, 0U, 80U, 10U);  /* Bit Depth = 10 bit */
    feed_cc(&parser, &fx, 0U, 81U, 64U);  /* Drive */
    feed_cc(&parser, &fx, 0U, 82U, 2U);   /* HW Clock = 32K */
    check(fx.params.delay_ms == 30U && fx.params.delay_mix == 77U, "Delay CCs failed");
    check(fx.params.chorus_depth == 30U && fx.params.chorus_rate == 50U, "Chorus CCs failed");
    check(fx.params.freeze_mode == 3U && fx.params.sr_decimate == 8U &&
          fx.params.bit_depth == 10U && fx.params.drive == 64U && fx.params.hw_clock == 2U, "Lo-Fi/Clock CCs failed");

    /* System P4 + Bypass + PC */
    feed_cc(&parser, &fx, 0U, 16U, 127U); /* EQ Low = +12 */
    feed_cc(&parser, &fx, 0U, 17U, 0U);   /* EQ High = -12 */
    feed_cc(&parser, &fx, 0U, 18U, 96U);  /* Out Bus = 3 */
    feed_cc(&parser, &fx, 0U, 83U, 70U);  /* Key Track */
    feed_cc(&parser, &fx, 0U, 84U, 127U); /* Master Bypass ON */
    check(fx.params.eq_low_db == 12 && fx.params.eq_high_db == -12 && fx.params.out_bus == 3U, "EQ/Bus CCs failed");
    check(fx.params.key_track == 70U && fx.master_bypass == 1U, "KeyTrack/Bypass CCs failed");

    /* Program Change: 0..3 loads factory preset, 4..19 requests user slot load */
    uint8_t pc2[2] = { 0xC0U, 2U };
    feed_bytes(&parser, &fx, pc2, 2U);
    check(fx.preset_index == 2U, "PC 2 did not load factory preset 2");
    ui.load_requested = 0U;
    uint8_t pc7[2] = { 0xC0U, 7U }; /* User slot 3 (U04) */
    feed_bytes(&parser, &fx, pc7, 2U);
    check(fx.user_slot == 3U && ui.load_requested == 1U, "PC 7 did not select/request user slot 3");

    /* All Notes Off (CC 123) clears held_notes */
    uint8_t note_on[3] = { 0x90U, 60U, 100U };
    feed_bytes(&parser, &fx, note_on, 3U);
    check(fx.held_notes >= 1U, "Note-On did not increment held_notes");
    feed_cc(&parser, &fx, 0U, 123U, 0U);
    check(fx.held_notes == 0U, "CC 123 did not clear held_notes");
}

/* ---- Test 2: 2-Way SysEx DT1/RQ1 + Bulk + 7F 00 Full Sync ---- */
static void test_fx_two_way_sysex_and_full_sync(void) {
    s760_fx_engine fx;
    s760_fx_ui ui;
    s760_midi_parser parser;
    uint8_t sbuf[64];

    s760_fx_init(&fx, 0U);
    s760_fx_ui_init(&ui, 0U);
    s760_fx_set_midi_tx(&fx, mock_midi_tx, NULL);
    s760_fx_ui_bind_sysex(&ui, &fx);
    s760_midi_parser_init(&parser, sbuf, sizeof(sbuf));

    /* OS Identity query (0x00 0x16 -> 0x01 for S-760FX) */
    check(query_rq1_one(&parser, &fx, 0x00U, 0x16U) == 0x01U, "OS Identity 00 16 must be 0x01 for S-760FX");

    /* Write & read back all 32 FX params via ah=0x01 */
    send_dt1_one(&parser, &fx, 0x01U, FX_P_CUTOFF, 99U);
    send_dt1_one(&parser, &fx, 0x01U, FX_P_RESO, 77U);
    send_dt1_one(&parser, &fx, 0x01U, FX_P_EQ_LOW, 18U);  /* +6 dB */
    send_dt1_one(&parser, &fx, 0x01U, FX_P_EQ_HIGH, 6U);  /* -6 dB */
    send_dt1_one(&parser, &fx, 0x01U, FX_P_BITS, 8U);     /* 8-bit */
    check(query_rq1_one(&parser, &fx, 0x01U, FX_P_CUTOFF) == 99U, "SysEx 01 CUTOFF roundtrip failed");
    check(query_rq1_one(&parser, &fx, 0x01U, FX_P_RESO) == 77U, "SysEx 01 RESO roundtrip failed");
    check(query_rq1_one(&parser, &fx, 0x01U, FX_P_EQ_LOW) == 18U && fx.params.eq_low_db == 6, "SysEx 01 EQ_LOW failed");
    check(query_rq1_one(&parser, &fx, 0x01U, FX_P_EQ_HIGH) == 6U && fx.params.eq_high_db == -6, "SysEx 01 EQ_HIGH failed");
    check(query_rq1_one(&parser, &fx, 0x01U, FX_P_BITS) == 8U && fx.params.bit_depth == 8U, "SysEx 01 BITS failed");

    /* 7F 00 Full Companion Sync emits 2 checksummed DT1 frames (0x00 + 0x01) */
    tx_reset();
    uint8_t rq1_sync[] = { 0xF0, 0x41, 0x10, 0x57, 0x11, 0x7F, 0x00, 0x01, 0x00, 0xF7 };
    rq1_sync[8] = roland_checksum(rq1_sync + 5, 3U);
    feed_bytes(&parser, &fx, rq1_sync, sizeof(rq1_sync));
    check(verify_all_tx_dt1_frames() == 2U, "7F 00 Full Sync must emit 2 DT1 frames (0x00 + 0x01)");
}

/* ---- Test 3: Live UI Telemetry & Anti-Feedback Loop ---- */
static void test_fx_live_ui_telemetry(void) {
    s760_fx_engine fx;
    s760_fx_ui ui;
    s760_midi_parser parser;
    uint8_t sbuf[64];

    s760_fx_init(&fx, 0U);
    s760_fx_ui_init(&ui, 0U);
    s760_fx_set_midi_tx(&fx, mock_midi_tx, NULL);
    s760_fx_ui_bind_sysex(&ui, &fx);
    s760_midi_parser_init(&parser, sbuf, sizeof(sbuf));

    /* Front-panel value edit on CUTOFF must emit DT1 01 01 <val> */
    tx_reset();
    s760_fx_ui_handle_input(&ui, &fx, 0U, -10, 0);
    check(verify_all_tx_dt1_frames() >= 1U, "UI value edit did not emit live DT1 telemetry");
    check(g_tx_buf[5] == 0x01U && g_tx_buf[6] == FX_P_CUTOFF && g_tx_buf[7] == fx.params.cutoff,
          "Live DT1 did not match updated CUTOFF");

    /* Disable sysex_tx_echo via DT1 00 05 00 -> UI edit emits nothing */
    send_dt1_one(&parser, &fx, 0x00U, 0x05U, 0U);
    check(fx.sysex_tx_echo == 0U, "DT1 00 05 00 did not disable sysex_tx_echo");
    tx_reset();
    s760_fx_ui_handle_input(&ui, &fx, 0U, 5, 0);
    check(g_tx_len == 0U, "UI edit echoed when sysex_tx_echo == 0");

    /* Incoming DT1 write never echoes even when sysex_tx_echo == 1 */
    send_dt1_one(&parser, &fx, 0x00U, 0x05U, 1U);
    tx_reset();
    send_dt1_one(&parser, &fx, 0x01U, FX_P_CUTOFF, 42U);
    check(g_tx_len == 0U, "Incoming DT1 should never echo back");
}

/* ---- Test 4: Full Remote Automation Purely Over 0x40 SysEx ---- */
static void test_fx_remote_automation(void) {
    s760_fx_engine fx;
    s760_fx_ui ui;
    s760_midi_parser parser;
    s760_fx_hw_frame hw;
    uint8_t sbuf[64];

    s760_fx_init(&fx, 0U);
    s760_fx_ui_init(&ui, 0U);
    s760_fx_set_midi_tx(&fx, mock_midi_tx, NULL);
    s760_fx_ui_bind_sysex(&ui, &fx);
    s760_midi_parser_init(&parser, sbuf, sizeof(sbuf));

    /* Navigate pages, select param, adjust param */
    send_dt1_one(&parser, &fx, 0x40U, 0x00U, FX_PAGE_FX);
    send_dt1_one(&parser, &fx, 0x40U, 0x01U, FX_P_DRIVE);
    send_dt1_one(&parser, &fx, 0x40U, 0x02U, 64U + 25U); /* +25 */
    check(query_rq1_one(&parser, &fx, 0x00U, 0x08U) == FX_PAGE_FX, "40 00 page nav failed");
    check(query_rq1_one(&parser, &fx, 0x00U, 0x09U) == FX_P_DRIVE, "40 01 param select failed");
    check(query_rq1_one(&parser, &fx, 0x01U, FX_P_DRIVE) == 25U, "40 02 param adjust failed");

    /* Load factory preset 3, request user slot 5 save/load */
    send_dt1_one(&parser, &fx, 0x40U, 0x03U, 3U);
    check(query_rq1_one(&parser, &fx, 0x00U, 0x00U) == 3U, "40 03 factory preset load failed");
    send_dt1_one(&parser, &fx, 0x40U, 0x05U, 5U);
    check(fx.user_slot == 5U && ui.save_requested == 1U, "40 05 user slot save request failed");
    send_dt1_one(&parser, &fx, 0x40U, 0x04U, 6U);
    check(fx.user_slot == 6U && ui.load_requested == 1U, "40 04 user slot load request failed");

    /* Trigger audition note-on (40 06 60), step DSP tick, verify live telemetry via RQ1 */
    send_dt1_one(&parser, &fx, 0x40U, 0x06U, 60U);
    for (int t = 0; t < 16; ++t) s760_fx_tick(&fx, &hw);
    check(query_rq1_one(&parser, &fx, 0x00U, 0x12U) >= 1U, "40 06 held_notes telemetry failed");
    check(query_rq1_one(&parser, &fx, 0x00U, 0x13U) == 60U, "40 06 last_note telemetry failed");
    check(query_rq1_one(&parser, &fx, 0x00U, 0x10U) > 0U, "40 06 env_vis telemetry == 0");

    /* Release audition note (40 07 60) + Action commands (40 08 01..05) */
    send_dt1_one(&parser, &fx, 0x40U, 0x07U, 60U);
    check(query_rq1_one(&parser, &fx, 0x00U, 0x12U) == 0U, "40 07 note-off did not clear held_notes");
    send_dt1_one(&parser, &fx, 0x40U, 0x08U, 1U); /* Toggle bypass */
    check(query_rq1_one(&parser, &fx, 0x00U, 0x03U) == 1U, "40 08 01 toggle bypass failed");
    send_dt1_one(&parser, &fx, 0x40U, 0x08U, 2U); /* Toggle storage dest */
    check(query_rq1_one(&parser, &fx, 0x00U, 0x02U) == 1U, "40 08 02 toggle storage dest failed");
    send_dt1_one(&parser, &fx, 0x40U, 0x08U, 3U); /* Request EEPROM save */
    check(ui.eeprom_save_requested == 1U, "40 08 03 EEPROM save request failed");
}

/* ---- Test 5: BUG-339 LFO Cutoff Modulation Smoothness ---- */
static void test_fx_lfo_cutoff_smoothness(void) {
    s760_fx_engine fx;
    s760_fx_hw_frame hw;
    int prev_cut7 = -1;
    int prev_flush_cut7 = -1;
    int max_tick_step = 0;
    int max_flush_step = 0;
    int min_cut7 = 127;
    int max_cut7 = 0;

    /* Preset 0: WARM LPF SWEEP (lfo_rate=28, lfo_cut_depth=34) */
    s760_fx_init(&fx, 0U);
    /* Settle de-zipper smoothers before measuring LFO sweep */
    for (int t = 0; t < 16; ++t) s760_fx_tick(&fx, &hw);

    for (int t = 0; t < 600; ++t) {
        s760_fx_tick(&fx, &hw);
        int cut7 = (int)(((int32_t)hw.tvf_cutoff_15 * 127L) / 32767L);
        if (cut7 < min_cut7) min_cut7 = cut7;
        if (cut7 > max_cut7) max_cut7 = cut7;
        if (prev_cut7 >= 0) {
            int d = cut7 - prev_cut7;
            if (d < 0) d = -d;
            if (d > max_tick_step) max_tick_step = d;
        }
        prev_cut7 = cut7;
        /* CRT text flush happens every 2nd tick in application.c */
        if ((t & 1) == 0) {
            if (prev_flush_cut7 >= 0) {
                int df = cut7 - prev_flush_cut7;
                if (df < 0) df = -df;
                if (df > max_flush_step) max_flush_step = df;
            }
            prev_flush_cut7 = cut7;
        }
    }
    check((max_cut7 - min_cut7) >= 40, "Preset 0 LFO cutoff sweep range too small");
    check(max_tick_step <= 1, "Preset 0 LFO cutoff stepped >1 per tick");
    check(max_flush_step <= 1, "Preset 0 LFO cutoff stepped >1 per 2-tick CRT flush");
}

int main(void) {
    test_fx_full_midi_cc_and_pc();
    test_fx_two_way_sysex_and_full_sync();
    test_fx_live_ui_telemetry();
    test_fx_remote_automation();
    test_fx_lfo_cutoff_smoothness();
    puts("S760FX_MIDI_SYSEX_TDD_OK");
    return 0;
}
"""


def test_s760fx_midi_cc_and_two_way_sysex_tdd(tmp_path: Path):
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    inc_s760 = tmp_path / "inc" / "s760"
    inc_s760.mkdir(parents=True, exist_ok=True)
    for h in (ROOT / "compiler/sysroot/include/s760").glob("*.h"):
        shutil.copyfile(h, inc_s760 / h.name)

    fx_dir = ROOT / "compiler/examples/realtime_fx"
    harness = tmp_path / "fx_midi_sysex_tdd.c"
    harness.write_text(FX_MIDI_SYSEX_HARNESS_C, encoding="utf-8")
    exe = tmp_path / "fx_midi_sysex_tdd.exe"
    srcs = [
        harness,
        fx_dir / "fx_engine.c",
        fx_dir / "fx_ui.c",
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
    ]
    cmd = [
        "cl", "/nologo", "/std:c11", "/W2", "/O1",
        f"/I{fx_dir}", f"/I{tmp_path / 'inc'}",
        *[str(s) for s in srcs],
        f"/Fe:{exe}",
    ]
    built = subprocess.run(cmd, cwd=tmp_path, env=env, text=True, capture_output=True)
    assert built.returncode == 0, f"Build failed:\n{built.stdout}\n{built.stderr}"
    ran = subprocess.run([str(exe)], cwd=tmp_path, env=env, text=True, capture_output=True, timeout=30)
    assert ran.returncode == 0, f"Run failed:\n{ran.stdout}\n{ran.stderr}"
    assert "S760FX_MIDI_SYSEX_TDD_OK" in ran.stdout
