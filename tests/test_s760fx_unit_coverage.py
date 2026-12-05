"""Comprehensive host C11 unit test & line-coverage suite for S-760FX
(compiler/examples/realtime_fx/{fx_engine,fx_ui,fx_ui_gfx,fx_lcd_gfx}.c).
Exercises every preset, user slot, parameter (0..28), UI virtual control (29..34),
MIDI handler, Lo-Fi DSP, freeze mode, hardware clock, CRT chrome/scope/meters,
pointer/mouse/GB-6 input, and 156x64 graphical LCD rendering.
"""
from pathlib import Path
import pytest

from tests.c_line_coverage import ROOT, get_msvc_env, run_instrumented_suite

S760FX_HARNESS_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "s760_cov_rt.h"
#include "fx_engine.h"
#include "fx_ui.h"

int s760_midi_write(uint16_t dev, const void *buf, unsigned len, unsigned tk) { (void)dev;(void)buf;(void)len;(void)tk; return S760_OK; }
uint16_t __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(uint16_t s) { (void)s; }

static int mock_crt_row(void *ctx, unsigned row, const uint16_t cells[FX_CRT_COLS]) {
    (void)ctx;(void)row;(void)cells; return 0;
}
static int mock_gfx_span(void *ctx, unsigned vram_addr, const uint16_t *words, unsigned count) {
    (void)ctx;(void)vram_addr;(void)words;(void)count; return 0;
}
static int mock_lcd_row(void *ctx, unsigned row, const char *text26) {
    (void)ctx;(void)row;(void)text26; return 0;
}
static int mock_lcd_scan(void *ctx, unsigned y, const uint8_t row26[26]) {
    (void)ctx;(void)y;(void)row26; return 0;
}

int main(int argc, char **argv) {
    const char *cov_path = (argc > 1) ? argv[1] : "cov.json";
    s760_fx_engine fx;
    s760_fx_hw_frame hw;
    s760_fx_ui ui;

    /* 1. fx_engine.c: all 4 factory presets, apply_loaded_preset, all 29 params (+ and -) */
    for (uint8_t p = 0; p < S760_FX_FACTORY_COUNT; ++p) {
        s760_fx_init(&fx, p);
        s760_fx_load_preset(&fx, p);
        s760_fx_preset copy = fx.params;
        s760_fx_apply_loaded_preset(&fx, &copy);
        s760_fx_tick(&fx, &hw);
    }

    s760_fx_init(&fx, 0U);
    for (uint8_t pid = 0; pid < S760_FX_PARAM_COUNT; ++pid) {
        (void)s760_fx_get_param(&fx, pid);
        s760_fx_adjust_param(&fx, pid, 5);
        s760_fx_adjust_param(&fx, pid, -10);
        s760_fx_adjust_param(&fx, pid, 200);
        s760_fx_adjust_param(&fx, pid, -200);
        (void)s760_fx_get_param(&fx, pid);
    }
    (void)s760_fx_get_param(&fx, 99U); /* invalid param id */
    s760_fx_adjust_param(&fx, 99U, 1);

    /* All LFO sync modes (FREE..1/16) + MIDI clock + audio peak + Gate MIDI + Bypass */
    for (uint8_t sm = 0; sm <= S760_FX_SYNC_1_16; ++sm) {
        fx.params.lfo_sync = sm;
        s760_midi_message clk; memset(&clk, 0, sizeof(clk));
        clk.type = S760_MIDI_CLOCK;
        for (int i = 0; i < 6; ++i) {
            (void)s760_fx_process_midi(&fx, &clk);
            s760_fx_tick(&fx, &hw);
        }
    }
    fx.params.gate_mode = S760_FX_GATE_MIDI;
    fx.params.autowah_depth = 40;
    fx.params.key_track = 64;
    fx.params.chorus_depth = 32;
    fx.params.delay_mix = 64;
    fx.params.lfo_cut_depth = 20;
    fx.params.lfo_res_depth = 20;
    fx.params.lfo_lvl_depth = 20;
    fx.params.env_cut_depth = 20;
    fx.params.env_res_depth = 20;
    for (uint8_t fm = 0; fm <= 6U; ++fm) {
        fx.params.freeze_mode = fm;
        fx.params.hw_clock = fm % 3U;
        s760_fx_feed_audio_peak(&fx, 24000U);
        s760_fx_tick(&fx, &hw);
        s760_fx_feed_audio_peak(&fx, 0U);
        s760_fx_tick(&fx, &hw);
    }

    /* MIDI messages: Start, wrong channel filter, Note On/Off, CC, Prog, Bend, AT */
    s760_midi_message msg;
    memset(&msg, 0, sizeof(msg)); msg.type = S760_MIDI_START;
    (void)s760_fx_process_midi(&fx, &msg);
    fx.params.midi_channel = 3U;
    memset(&msg, 0, sizeof(msg)); msg.type = S760_MIDI_NOTE_ON; msg.channel = 0; msg.data1 = 60; msg.data2 = 100;
    (void)s760_fx_process_midi(&fx, &msg);
    fx.params.midi_channel = 16U; /* OMNI */
    memset(&msg, 0, sizeof(msg));
    msg.type = S760_MIDI_NOTE_ON; msg.channel = 0; msg.data1 = 60; msg.data2 = 100;
    (void)s760_fx_process_midi(&fx, &msg);
    s760_fx_tick(&fx, &hw);
    static const uint8_t ccs[] = {1, 7, 10, 16, 17, 64, 71, 74, 91, 93, 120, 123};
    for (unsigned i = 0; i < sizeof(ccs); ++i) {
        memset(&msg, 0, sizeof(msg));
        msg.type = S760_MIDI_CONTROL_CHANGE; msg.channel = 0; msg.data1 = ccs[i]; msg.data2 = 80;
        (void)s760_fx_process_midi(&fx, &msg);
    }
    memset(&msg, 0, sizeof(msg)); msg.type = S760_MIDI_PROGRAM_CHANGE; msg.data1 = 2;
    (void)s760_fx_process_midi(&fx, &msg);
    memset(&msg, 0, sizeof(msg)); msg.type = S760_MIDI_PITCH_BEND; msg.data1 = 0; msg.data2 = 96;
    (void)s760_fx_process_midi(&fx, &msg);
    memset(&msg, 0, sizeof(msg)); msg.type = S760_MIDI_CHANNEL_PRESSURE; msg.data1 = 90;
    (void)s760_fx_process_midi(&fx, &msg);
    memset(&msg, 0, sizeof(msg)); msg.type = S760_MIDI_NOTE_OFF; msg.data1 = 60;
    (void)s760_fx_process_midi(&fx, &msg);
    fx.master_bypass = 1U;
    s760_fx_tick(&fx, &hw);
    fx.master_bypass = 0U;

    /* Lo-Fi DSP block: bypass + decimate + bitcrush + overdrive (positive & negative clip) */
    int16_t pcm[64];
    for (int i = 0; i < 64; ++i) pcm[i] = (int16_t)((i - 32) * 900);
    fx.params.sr_decimate = 1U; fx.params.bit_depth = 16U; fx.params.drive = 0U;
    s760_fx_process_lofi_block(&fx, pcm, 64U);
    fx.params.sr_decimate = 4U; fx.params.bit_depth = 6U; fx.params.drive = 110U;
    s760_fx_process_lofi_block(&fx, pcm, 64U);

    /* 2. fx_ui.c + fx_ui_gfx.c + fx_lcd_gfx.c: all 4 pages, all buttons, pointer, all TVF modes */
    s760_fx_ui_init(&ui, 0U);
    uint16_t btns[] = {FX_BTN_F1, FX_BTN_F2, FX_BTN_F3, FX_BTN_F4, FX_BTN_F5,
                       FX_BTN_UP, FX_BTN_DOWN, FX_BTN_LEFT, FX_BTN_RIGHT};
    for (uint8_t pg = 0; pg < FX_PAGE_COUNT; ++pg) {
        s760_fx_ui_set_page(&ui, pg);
        for (unsigned b = 0; b < sizeof(btns)/sizeof(btns[0]); ++b) {
            s760_fx_ui_handle_input(&ui, &fx, btns[b], 2, 16);
            s760_fx_ui_handle_input(&ui, &fx, 0U, -2, -16);
        }
        /* Step through every parameter on this page */
        for (int step = 0; step < 14; ++step) {
            s760_fx_ui_handle_input(&ui, &fx, FX_BTN_DOWN, 1, 0);
            s760_fx_ui_handle_input(&ui, &fx, 0U, -1, 0);
        }
        s760_fx_ui_set_page(&ui, pg);
        s760_fx_ui_render(&ui, &fx);
        (void)s760_fx_ui_draw_chrome(&ui, mock_gfx_span, NULL);
        (void)s760_fx_ui_draw_scope(&ui, &fx, 1U, mock_gfx_span, NULL);
        (void)s760_fx_ui_draw_scope(&ui, &fx, 0U, mock_gfx_span, NULL); /* dirty-hash skip */
        (void)s760_fx_ui_draw_meters(&ui, &fx, mock_gfx_span, NULL);
        (void)s760_fx_ui_draw_lcd_gfx(&ui, &fx, 1U, mock_lcd_scan, NULL);
        (void)s760_fx_ui_draw_lcd_gfx(&ui, &fx, 0U, mock_lcd_scan, NULL); /* dirty-hash skip */
        (void)s760_fx_ui_flush(&ui, mock_crt_row, mock_lcd_row, NULL);
        (void)s760_fx_ui_flush(&ui, mock_crt_row, mock_lcd_row, NULL); /* idle skip */
    }

    /* All 4 TVF modes on CRT scope + LCD gfx (including high resonance peak color!) */
    static const uint8_t tmodes[4] = {S760_TVF_LPF, S760_TVF_BPF, S760_TVF_HPF, S760_TVF_BYPASS};
    s760_fx_ui_set_page(&ui, FX_PAGE_FILTER);
    fx.params.cutoff = 64U; fx.params.resonance = 120U;
    for (int m = 0; m < 4; ++m) {
        fx.params.tvf_mode = tmodes[m];
        for (int t = 0; t < 16; ++t) s760_fx_tick(&fx, &hw);
        s760_fx_ui_render(&ui, &fx);
        (void)s760_fx_ui_draw_scope(&ui, &fx, 1U, mock_gfx_span, NULL);
        (void)s760_fx_ui_draw_lcd_gfx(&ui, &fx, 1U, mock_lcd_scan, NULL);
    }

    /* Pointer clicks across top tabs, parameter rows on all 4 pages, and Page 4 controls */
    static const struct { uint8_t pg; int16_t x; int16_t y; uint8_t btn; } pclicks[] = {
        {FX_PAGE_FILTER, 10, 4, 1}, {FX_PAGE_FILTER, 90, 4, 1}, {FX_PAGE_FILTER, 170, 4, 1}, {FX_PAGE_FILTER, 250, 4, 1},
        {FX_PAGE_FILTER, 40, 40, 1}, {FX_PAGE_FILTER, 40, 40, 2},
        {FX_PAGE_MOD, 40, 40, 1}, {FX_PAGE_MOD, 200, 40, 1},
        {FX_PAGE_FX, 40, 40, 1}, {FX_PAGE_FX, 200, 40, 1},
        {FX_PAGE_SYS, 40, 32, 1}, {FX_PAGE_SYS, 40, 48, 1}, {FX_PAGE_SYS, 40, 56, 1},
        {FX_PAGE_SYS, 40, 72, 1}, {FX_PAGE_SYS, 220, 72, 1},
        {FX_PAGE_SYS, 40, 104, 1}, {FX_PAGE_SYS, 40, 112, 1}, {FX_PAGE_SYS, 40, 128, 1},
    };
    for (unsigned i = 0; i < sizeof(pclicks)/sizeof(pclicks[0]); ++i) {
        s760_fx_ui_set_page(&ui, pclicks[i].pg);
        ui.cursor_x = pclicks[i].x; ui.cursor_y = pclicks[i].y;
        s760_fx_ui_handle_pointer(&ui, &fx, 0, 0, pclicks[i].btn);
        s760_fx_ui_handle_pointer(&ui, &fx, 0, 0, 0U);
    }
    /* Page 4 virtual params: Factory, User Slot, Storage, Load, Save, Bypass */
    s760_fx_ui_set_page(&ui, FX_PAGE_SYS);
    uint8_t p4_ids[] = {FX_UI_P_FACTORY, FX_UI_P_USER_SLOT, FX_UI_P_STORAGE, FX_UI_P_LOAD, FX_UI_P_SAVE, FX_UI_P_BYPASS};
    for (unsigned i = 0; i < sizeof(p4_ids); ++i) {
        ui.selected_param = p4_ids[i];
        s760_fx_ui_handle_input(&ui, &fx, FX_BTN_RIGHT, 1, 0);
        s760_fx_ui_handle_input(&ui, &fx, 0U, -1, 0);
    }
    fx.save_blink = 2U; fx.load_blink = 2U; fx.midi_blink = 2U;
    s760_fx_ui_render(&ui, &fx);
    (void)s760_fx_ui_draw_lcd_gfx(&ui, &fx, 1U, mock_lcd_scan, NULL);

    s760_cov_dump(cov_path);
    printf("S760FX_UNIT_COV_OK\n");
    return 0;
}
"""


def test_s760fx_unit_line_coverage(tmp_path: Path):
    if get_msvc_env() is None:
        pytest.skip("MSVC cl.exe not found")
    fx_dir = ROOT / "compiler/examples/realtime_fx"
    target_files = [
        fx_dir / "fx_engine.c",
        fx_dir / "fx_ui.c",
        fx_dir / "fx_ui_gfx.c",
        fx_dir / "fx_lcd_gfx.c",
    ]
    extra_srcs = [
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
    ]
    report = run_instrumented_suite(
        tmp_path=tmp_path,
        target_files=target_files,
        extra_srcs=extra_srcs,
        harness_c=S760FX_HARNESS_C,
        include_dirs=[fx_dir],
    )
    tot_exec = sum(r["total"] for r in report.values())
    tot_cov = sum(r["covered"] for r in report.values())
    overall = 100.0 * tot_cov / tot_exec if tot_exec else 100.0
    for name, r in report.items():
        print(f"S760FX_COV {name:16s}: {r['covered']:3d}/{r['total']:3d} ({r['pct']:5.1f}%) missed={r['missed'][:12]}")
    print(f"S760FX_COV TOTAL           : {tot_cov:3d}/{tot_exec:3d} ({overall:5.1f}%)")
    assert overall >= 75.0, f"S760FX line coverage too low: {overall:.1f}%"
