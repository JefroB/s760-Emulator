"""Verification of undocumented & hidden Roland S-760 OS 2.24 features in S-760 OS Next."""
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


UNDOC_HARNESS_C = r"""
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
    if (!cond) { fprintf(stderr, "UNDOCUMENTED FEATURE FAIL: %s\n", msg); exit(1); }
}

static int16_t mock_wave[65536];
int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a;(void)b;*o=1; return 0; }
int s760_media_close(s760_media h) { (void)h; return 0; }
int s760_wave_transfer(s760_media h, unsigned tw, uint32_t wa, void *buf, unsigned bytes, unsigned t) {
    (void)h;(void)t;
    uint32_t off = wa & 0xFFFFU;
    if (tw) memcpy(&mock_wave[off], buf, bytes);
    else memcpy(buf, &mock_wave[off], bytes);
    return 0;
}
int s760_floppy_block(s760_media h, unsigned a, unsigned b, void *c, unsigned d) { (void)h;(void)a;(void)b;(void)c;(void)d; return 0; }
int s760_scsi_block(s760_media h, unsigned a, unsigned b, uint32_t c, void *d, unsigned e, unsigned f) { (void)h;(void)a;(void)b;(void)c;(void)d;(void)e;(void)f; return 0; }
int s760_scsi_inquiry(s760_media h, unsigned a, void *b, unsigned c, unsigned d) { (void)h;(void)a;(void)b;(void)c;(void)d; return S760_NOT_READY; }
int s760_scsi_read_capacity(s760_media h, unsigned a, void *b, unsigned c) { (void)h;(void)a;(void)b;(void)c; return S760_NOT_READY; }
int s760_scsi_browser_open(s760_scsi_browser *a, s760_media b, unsigned c, void *d, unsigned e, unsigned f) { (void)a;(void)b;(void)c;(void)d;(void)e;(void)f; return S760_NOT_READY; }
int s760_scsi_browser_entry(const s760_scsi_browser *a, unsigned b, s760_scsi_image_entry *c) { (void)a;(void)b;(void)c; return S760_NOT_READY; }
int s760_scsi_browser_select(s760_scsi_browser *a, unsigned b, unsigned c) { (void)a;(void)b;(void)c; return S760_NOT_READY; }
int s760_scsi_browser_sector512(s760_scsi_browser *a, uint32_t b, uint8_t *c, void *d, unsigned e) { (void)a;(void)b;(void)c;(void)d;(void)e; return S760_NOT_READY; }
int s760_scsi_browser_block(s760_scsi_browser *a, unsigned b, uint32_t c, void *d, unsigned e, unsigned f) { (void)a;(void)b;(void)c;(void)d;(void)e;(void)f; return S760_NOT_READY; }
int s760_audio_play(s760_media h, uint32_t l, uint32_t r, unsigned f) { (void)h; return (!f||f>2048||(l<r+f&&r<l+f))?S760_INVALID:0; }
int s760_audio_capture(s760_media h, uint32_t l, uint32_t r, unsigned f) {
    (void)h;
    if (!f||f>2048||!l||!r||(l<r+f&&r<l+f)) return S760_INVALID;
    for (unsigned i = 0; i < f; ++i) mock_wave[(l + i) & 0xFFFFU] = (int16_t)((i & 7U) ? 8000 : -8000);
    return 0;
}
int s760_audio_wait(s760_media h, unsigned a, unsigned *b) { (void)h;(void)a;if(b)*b=256; return 0; }
int s760_audio_stop(s760_media h) { (void)h; return 0; }
int s760_scsi_info(s760_media h, unsigned t, void *inq36, void *cap8, unsigned tk) { (void)h;(void)t;(void)inq36;(void)cap8;(void)tk; return S760_NOT_READY; }
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned tk) { (void)b;(void)m;(void)c;(void)r;(void)cap;(void)tk; return S760_NOT_READY; }
int s760_midi_write(s760_device d, uint8_t b, unsigned tk) { (void)d;(void)b;(void)tk; return S760_OK; }
unsigned __s760_irq_save(void) { return 0; }
void __s760_irq_restore(unsigned s) { (void)s; }

static void send_midi(os_engine_ctx *eng, const os_storage_ctx *st, const uint8_t *bytes, unsigned n) {
    for (unsigned i = 0; i < n; ++i) os_engine_feed_midi_byte(eng, bytes[i], st);
}

int main(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    static os_editor_ctx ed;
    static os_ui_state ui;
    static os_gfx_ctx gfx;
    static os_lcd_ctx lcd;
    static os_input_state inp;

    os_storage_init(&st, 0x200000UL);
    os_engine_init(&eng, 0x200000UL);
    os_editor_init(&ed);
    os_ui_init(&ui, 0U, &st, &eng, &ed);
    os_gfx_init(&gfx, OS_GFX_HEIGHT, OS_COL_BLACK, NULL, NULL);
    os_lcd_init(&lcd, NULL, NULL);
    os_input_init(&inp, 0U, OS_GFX_HEIGHT);

    /* 1. Undocumented Real-Time Loop Scrubbing while holding a MIDI note */
    check(os_storage_record_sample(&st, "LOOP_KICK", 256U) == S760_OK, "rec loop sample");
    uint8_t note_on[3] = { 0x90, 60, 100 };
    send_midi(&eng, &st, note_on, 3);
    check(eng.active_voices == 1U, "voice active before scrub");
    check(os_engine_scrub_loop(&eng, &st, 0U, 40U, 180U) == S760_OK, "real-time loop scrub");
    check(eng.active_voices == 1U, "voice remains active during scrub");
    check(eng.synth.voices[0].patch.loop_start_frame == 40U &&
          eng.synth.voices[0].patch.loop_end_frame == 180U, "active voice loop updated live");

    /* 2. Undocumented Resonant HPF Sub-Bass Boost Trick + Live CC74 Sweep */
    eng.parts[0].tvf_mode = S760_TVF_HPF;
    eng.parts[0].tvf_cutoff = 20U;
    eng.parts[0].tvf_resonance = 42U; /* ~33% resonance */
    eng.bindings[0].smooth_val = 20;
    eng.bindings[0].target_val = 20;
    uint8_t cc74[3] = { 0xB0, 74, 80 };
    send_midi(&eng, &st, cc74, 3);
    for (int t = 0; t < 20; ++t) os_engine_tick(&eng);
    check(eng.synth.voices[0].patch.tvf.mode == S760_TVF_HPF, "HPF mode preserved during live sweep");
    check(eng.parts[0].tvf_cutoff >= 75U, "HPF cutoff swept smoothly via CC74");
    check(eng.active_voices == 1U, "HPF sweep did not drop voice");

    /* 3. Undocumented Real-Time MIDI CC Modulation of Performance Semi-Parametric EQ */
    uint8_t cc_eq_lo[3] = { 0xB0, 16, 127 }; /* max +12 dB low boost */
    uint8_t cc_eq_hi[3] = { 0xB0, 17, 0 };   /* max -12 dB high cut */
    send_midi(&eng, &st, cc_eq_lo, 3);
    send_midi(&eng, &st, cc_eq_hi, 3);
    for (int t = 0; t < 30; ++t) os_engine_tick(&eng);
    check(eng.out_eq[0].low_gain_db >= 11, "CC16 boosted EQ low gain live");
    check(eng.out_eq[0].high_gain_db <= -11, "CC17 cut EQ high gain live");

    /* 4. Undocumented Custom Mark/Jump Bookmarks (instant hop between nested screens) */
    check(os_editor_mark(&ed, 0U, OS_SCR_PATCH, 2U, 3U) == S760_OK, "mark slot 0");
    check(os_editor_mark(&ed, 5U, OS_SCR_SAMPLE, 4U, 1U) == S760_OK, "mark slot 5");
    uint8_t s = 0, p = 0; uint16_t f = 0;
    check(os_editor_jump(&ed, 0U, &s, &f, &p) == S760_OK && s == OS_SCR_PATCH && f == 2U && p == 3U, "jump 0");
    check(os_editor_jump(&ed, 5U, &s, &f, &p) == S760_OK && s == OS_SCR_SAMPLE && f == 4U && p == 1U, "jump 5");

    /* 5. Hidden Shift Combos & Pointer L+R Chord */
    os_raw_input raw; os_input_event ev;
    /* Shift+F2 -> MIDI Panic (SHIFT = rows[3]&0x02, F2 = rows[3]&0x01) */
    memset(&raw, 0, sizeof(raw)); raw.panel_rows[3] = 0x02U | 0x01U;
    os_input_step(&inp, &raw, &ev);
    check((ev.actions & OS_ACT_PANIC) != 0U, "Shift+F2 triggers OS_ACT_PANIC");
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(eng.active_voices == 0U, "Shift+F2 silenced all voices");

    /* Release */
    memset(&raw, 0, sizeof(raw)); os_input_step(&inp, &raw, &ev);

    /* Shift+F3 -> Theme Toggle (SHIFT = rows[3]&0x02, F3 = rows[2]&0x02) */
    raw.panel_rows[3] = 0x02U; raw.panel_rows[2] = 0x02U;
    os_input_step(&inp, &raw, &ev);
    check((ev.actions & OS_ACT_THEME) != 0U, "Shift+F3 triggers OS_ACT_THEME");
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(ui.theme == OS_THEME_LIGHT, "Shift+F3 toggled to light theme");

    /* Release */
    memset(&raw, 0, sizeof(raw)); os_input_step(&inp, &raw, &ev);

    /* Shift+MODE -> Hidden Service / Diagnostic Self-Test (SHIFT = rows[3]&0x02, MODE = rows[1]&0x01) */
    raw.panel_rows[3] = 0x02U; raw.panel_rows[1] = 0x01U;
    os_input_step(&inp, &raw, &ev);
    check((ev.actions & OS_ACT_SERVICE) != 0U, "Shift+MODE triggers OS_ACT_SERVICE");
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(ed.service_diag_mask == 0x001FU, "Service diag verified all 5 subsystems");
    check(ui.screen == OS_SCR_SYSTEM, "Service diag opened SYSTEM screen");

    /* Release */
    memset(&raw, 0, sizeof(raw)); os_input_step(&inp, &raw, &ev);

    /* Shift+F1 -> Patch Quick-Sampling Shortcut (SHIFT = rows[3]&0x02, F1 = rows[2]&0x01) */
    raw.panel_rows[3] = 0x02U; raw.panel_rows[2] = 0x01U;
    os_input_step(&inp, &raw, &ev);
    check((ev.actions & OS_ACT_QUICK_SAMP) != 0U, "Shift+F1 triggers OS_ACT_QUICK_SAMP");
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(ui.screen == OS_SCR_SAMPLE && st.loaded_count == 2U, "Quick-Sample captured & opened SAMPLE");

    /* Release */
    memset(&raw, 0, sizeof(raw)); os_input_step(&inp, &raw, &ev);

    /* Pointer L+R Chord -> Quick-Jump Overlay */
    raw.ptr_buttons = 3U;
    os_input_step(&inp, &raw, &ev);
    check((ev.actions & OS_ACT_JUMP) != 0U, "Pointer L+R chord triggers Quick-Jump");
    os_ui_handle_input(&ui, &ev, &gfx, &lcd);
    check(ui.jump_open == 1U, "Quick-Jump overlay opened");

    /* 6. Release-Gated Button Protection */
    os_input_require_release(&inp, OS_ACT_CONFIRM);
    memset(&raw, 0, sizeof(raw)); raw.panel_rows[2] = 0x01U;
    os_input_step(&inp, &raw, &ev);
    check((ev.actions & OS_ACT_CONFIRM) == 0U, "Held button suppressed until released");
    memset(&raw, 0, sizeof(raw)); os_input_step(&inp, &raw, &ev);
    raw.panel_rows[2] = 0x01U; os_input_step(&inp, &raw, &ev);
    check((ev.actions & OS_ACT_CONFIRM) != 0U, "Button fires cleanly after release+repress");

    /* 7. MIDI Running Status + Zero-Velocity Note-Off + Clock/Active-Sensing Immunity */
    eng.log_count = 0;
    eng.clock_pulses = 0;
    uint8_t running_stream[] = {
        0x90, 60, 100,  /* Note-On C4 */
        0xF8,           /* Interleaved MIDI Clock */
        64, 90,         /* Running status Note-On E4 */
        0xFE,           /* Interleaved Active Sensing */
        60, 0,          /* Running status Zero-Velocity Note-Off C4 */
        64, 0           /* Running status Zero-Velocity Note-Off E4 */
    };
    send_midi(&eng, &st, running_stream, sizeof(running_stream));
    check(eng.clock_pulses == 1U, "MIDI Clock pulse counted");
    check(eng.log_count == 4U, "Clock & Active Sensing excluded from MIDI log");

    /* 8. Non-destructive Auto-Trim + Undo, then Destructive Lo-Fi Bit-Depth & Rate-Conversion */
    check(os_editor_auto_trim(&ed, &st, 1U, 100U) == S760_OK, "auto_trim pushes undo");
    check(os_editor_undo(&ed, &st, 1U) == S760_OK && st.loaded[1].frame_count == 256U, "undo restores length");
    check(os_editor_bit_reduce(&ed, &st, 1U, 8U) == S760_OK, "8-bit grunge");
    check(os_editor_rate_convert(&ed, &st, 1U, 2U) == S760_OK, "2x rate decimation");
    check(st.loaded[1].frame_count == 128U, "decimated length = 128");
    check(os_editor_undo(&ed, &st, 1U) == S760_NOT_READY, "destructive rate_convert invalidates metadata undo");

    printf("All undocumented S-760 OS features verified!\n");
    return 0;
}
"""


def test_s760_undocumented_features(tmp_path, msvc):
    compiler, env = msvc
    harness = tmp_path / "undoc.c"
    harness.write_text(UNDOC_HARNESS_C, encoding="utf-8")
    exe = tmp_path / "undoc.exe"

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
    assert "All undocumented S-760 OS features verified!" in ran.stdout
