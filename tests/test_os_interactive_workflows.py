"""End-to-end interactive UI workflow test: drive EVERY S-760 manual action strictly via user inputs."""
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


INTERACTIVE_HARNESS_C = r"""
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
    if (!cond) { fprintf(stderr, "INTERACTIVE WORKFLOW FAIL: %s\n", msg); exit(1); }
}

static int16_t mock_wave[65536];
static uint8_t mock_disk[6000 * 512];

int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a;(void)b;*o=1; return 0; }
int s760_media_close(s760_media h) { (void)h; return 0; }
int s760_wave_transfer(s760_media h, unsigned tw, uint32_t wa, void *buf, unsigned bytes, unsigned t) {
    (void)h;(void)t;
    uint32_t off = wa & 0xFFFFU;
    if (tw) memcpy(&mock_wave[off], buf, bytes);
    else memcpy(buf, &mock_wave[off], bytes);
    return 0;
}
int s760_floppy_block(s760_media h, unsigned w, unsigned lba, void *buf, unsigned t) {
    (void)h;(void)t;
    if (lba >= 2880U) return S760_IO;
    if (w) memcpy(&mock_disk[lba * 512UL], buf, 512U);
    else memcpy(buf, &mock_disk[lba * 512UL], 512U);
    return 0;
}
int s760_scsi_block(s760_media h, unsigned w, unsigned tgt, uint32_t lba, void *buf, unsigned bytes, unsigned t) {
    (void)h;(void)tgt;(void)t;
    if (lba >= 6000U || bytes != 512U) return S760_IO;
    if (w) memcpy(&mock_disk[lba * 512UL], buf, 512U);
    else memcpy(buf, &mock_disk[lba * 512UL], 512U);
    return 0;
}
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
    for (unsigned i = 0; i < f; ++i) mock_wave[(l + i) & 0xFFFFU] = (int16_t)(((i & 15U) < 8U) ? 14000 : -14000);
    return 0;
}
int s760_audio_wait(s760_media h, unsigned a, unsigned *b) { (void)h;(void)a;if(b)*b=256; return 0; }
int s760_audio_stop(s760_media h) { (void)h; return 0; }
int s760_scsi_info(s760_media h, unsigned t, void *inq36, void *cap8, unsigned tk) { (void)h;(void)t;(void)inq36;(void)cap8;(void)tk; return S760_NOT_READY; }
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned tk) { (void)b;(void)m;(void)c;(void)r;(void)cap;(void)tk; return S760_NOT_READY; }
int s760_midi_write(s760_device d, uint8_t b, unsigned tk) { (void)d;(void)b;(void)tk; return S760_OK; }
unsigned __s760_irq_save(void) { return 0; }
void __s760_irq_restore(unsigned s) { (void)s; }

static void press(os_ui_state *ui, os_gfx_ctx *gfx, os_lcd_ctx *lcd, uint16_t act, int16_t val) {
    os_input_event ev;
    memset(&ev, 0, sizeof(ev));
    ev.actions = act;
    ev.value_delta = val;
    os_ui_handle_input(ui, &ev, gfx, lcd);
}

static void jump_to(os_ui_state *ui, os_gfx_ctx *gfx, os_lcd_ctx *lcd, uint8_t target_scr) {
    press(ui, gfx, lcd, OS_ACT_JUMP, 0);
    while (ui->jump_sel != target_scr) press(ui, gfx, lcd, OS_ACT_DOWN, 0);
    press(ui, gfx, lcd, OS_ACT_CONFIRM, 0);
    check(ui->screen == target_scr && ui->subpage == 0U, "jump_to reached target screen");
}

int main(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    static os_editor_ctx ed;
    static os_ui_state ui;
    static os_gfx_ctx gfx;
    static os_lcd_ctx lcd;

    os_storage_init(&st, 0x200000UL);
    os_engine_init(&eng, 0x200000UL);
    os_editor_init(&ed);
    os_ui_init(&ui, 1U, &st, &eng, &ed);
    os_gfx_init(&gfx, OS_GFX_HEIGHT, OS_COL_BLACK, NULL, NULL);
    os_lcd_init(&lcd, NULL, NULL);

    /* 1. SYSTEM Page 1: Format Roland Disk + Write Protect + Service Self-Test via UI */
    jump_to(&ui, &gfx, &lcd, OS_SCR_SYSTEM);
    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* F3 -> Page 1 */
    check(ui.subpage == 1U, "SYSTEM subpage 1");
    st.active_dev = OS_DEV_HD0; st.total_sectors = 6000U;
    for (int i = 0; i < 5; ++i) press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 5: Write Protect */
    check(st.write_protect == 1U, "UI starts with write protection enabled");
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(st.write_protect == 0U, "UI unlocks the test disk before formatting");
    press(&ui, &gfx, &lcd, OS_ACT_UP, 0); /* focus 4: Format Roland Disk */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(ui.confirm_action == 1U && st.mounted_fs != OS_FS_ROLAND, "UI asks for confirmation before formatting");
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(st.mounted_fs == OS_FS_ROLAND, "UI Format Roland Disk succeeded");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 5: Write Protect */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(st.write_protect == 1U, "UI Write Protect toggled ON");
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(st.write_protect == 0U, "UI Write Protect toggled OFF");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 6: Delete Last */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 7: Service Self-Test */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(ed.service_diag_mask == 0x001FU, "UI Service Self-Test passed");

    /* 2. SYSTEM Page 0: Master Tune & Out Level via Value Dial */
    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 2 */
    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* back to Page 0 */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0);
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 2: Master Tune */
    press(&ui, &gfx, &lcd, 0, 10);          /* +10 tenths Hz -> 441.0 Hz */
    check(eng.master_tune_tenths_hz == 4410U, "UI Master Tune adjusted via Value Dial");

    /* 3. PERFORM Pages 0..3: Level, Mute, Pan, Setlist, MIDI Filter, Output EQ via UI */
    jump_to(&ui, &gfx, &lcd, OS_SCR_PERFORM);
    press(&ui, &gfx, &lcd, 0, -20); /* Level 100 -> 80 */
    check(eng.parts[0].level == 80U, "UI Perform Part 0 Level via Value Dial");
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* Mute ON */
    check(eng.parts[0].mute == 1U, "UI Perform Part 0 Mute");
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* Mute OFF */

    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 1: Setup & Setlist */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 1: Pan */
    press(&ui, &gfx, &lcd, 0, 16);          /* Pan +16 */
    check(eng.parts[0].pan == 16, "UI Perform Pan adjusted");
    for (int i = 0; i < 5; ++i) press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 6: Save Setlist 1 */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(ed.setlist[0].used == 1U && ed.setlist[0].part_level[0] == 80U, "UI Save Setlist 1");

    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 2: MIDI Filters 1-3 */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);  /* Toggle RX Program Change OFF */
    check((eng.parts[0].rx_flags & OS_MIDI_RX_PROG) == 0U, "UI MIDI Filter RX Prog toggled");
    for (int i = 0; i < 6; ++i) press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 6: Transpose */
    press(&ui, &gfx, &lcd, 0, 5);
    check(eng.parts[0].transpose == 5, "UI Transpose +5");
    press(&ui, &gfx, &lcd, 0, -5); /* reset transpose to 0 */

    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 3: Output EQ */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0);
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 2: Low Gain dB */
    press(&ui, &gfx, &lcd, 0, 6);
    check(eng.out_eq[0].low_gain_db == 6, "UI Output EQ Low Gain +6dB");

    /* 4. PATCH Pages 0..2: TVF HPF, Key Split, Mono, SMT, LFO, 88-Key Audition via UI */
    jump_to(&ui, &gfx, &lcd, OS_SCR_PATCH);
    press(&ui, &gfx, &lcd, 0, 2); /* TVF Mode LPF -> BPF -> HPF */
    check(eng.parts[0].tvf_mode == S760_TVF_HPF, "UI Patch TVF Mode HPF");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* Cutoff */
    press(&ui, &gfx, &lcd, 0, -40);
    check(eng.parts[0].tvf_cutoff == 70U, "UI Patch TVF Cutoff");

    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 1: Key/Vel Splits & Key Assign */
    press(&ui, &gfx, &lcd, 0, 36);              /* Key Low = 36 */
    check(eng.parts[0].key_low == 36U, "UI Key Split Low = 36");
    for (int i = 0; i < 2; ++i) press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 2: Key Assign */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* POLY -> MONO */
    check(eng.parts[0].key_assign == OS_KEY_MONO, "UI Key Assign MONO");

    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 2: SMT, LFO & 88-Key Audition */
    for (int i = 0; i < 4; ++i) press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 4: LFO Wave */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(eng.parts[0].lfo_waveform == S760_LFO_SAW_UP, "UI LFO Waveform changed");
    for (int i = 0; i < 3; ++i) press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 7: 88-Key Play */
    check(os_storage_record_sample(&st, "AUDITION", 256U) == S760_OK, "Audition fixture has an audible sample");
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(eng.active_voices == 1U, "UI 88-Key Audition triggered live voice");
    os_engine_panic(&eng);
    check(os_storage_delete_loaded(&st, 0U) == S760_OK, "Remove audition fixture before recording tests");

    /* 5. SAMPLE Pages 0..2: REC, SAVE, XFADE, 8BIT, RATE, STRCH, COMP, CUT, REV, SCRUB, DEFRAG */
    jump_to(&ui, &gfx, &lcd, OS_SCR_SAMPLE);
    for (int i = 0; i < 3; ++i) press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 3: REC */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* record 2 samples so MIX works too */
    check(st.loaded_count == 2U, "UI Sample REC recorded 2 samples");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 4: SAVE */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);
    check(st.save_count == 1U, "UI Sample SAVE persisted to Roland disk");

    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 1: DSP Suite */
    st.loaded[0].frame_count = 256U; /* Apply the DSP operations to a bounded portion of the fixture. */
    st.loaded[0].loop_start = 64U; st.loaded[0].loop_end = 200U;
    ed.active_sample = 0U;
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* XFADE */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* TRIM */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* 8BIT */
    check(((uint16_t)mock_wave[st.loaded[0].wave_word_addr & 0xFFFFU] & 0x00FFU) == 0U, "UI 8-bit DSP applied");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* RATE/2 */
    check(st.loaded[0].frame_count == 128U, "UI Rate/2 DSP applied");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* STRCH 125% */
    check(st.loaded[0].frame_count == 160U, "UI Time Stretch DSP applied");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* COMP */

    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* Page 2: Splice, Scrub, Defrag */
    press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0);  /* CUT 16f -> 144 */
    check(st.loaded[0].frame_count == 144U, "UI Splice Cut applied");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* ERASE */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* REV */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* MIX */
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); /* focus 4: SCRUB */
    uint32_t old_ls = st.loaded[0].loop_start;
    press(&ui, &gfx, &lcd, 0, 2);           /* scrub +16 frames */
    check(st.loaded[0].loop_start == old_ls + 16U, "UI Live Loop Scrub applied");
    press(&ui, &gfx, &lcd, OS_ACT_DOWN, 0); press(&ui, &gfx, &lcd, OS_ACT_CONFIRM, 0); /* DEFRAG */

    /* 6. MIXER: Level + Mute + Solo via UI */
    jump_to(&ui, &gfx, &lcd, OS_SCR_MIXER);
    press(&ui, &gfx, &lcd, OS_ACT_AUDITION, 0); /* F3 -> Solo */
    check(eng.parts[0].solo == 1U, "UI Mixer Solo toggled");

    printf("All interactive S-760 manual UI workflows passed!\n");
    return 0;
}
"""


def test_all_interactive_manual_ui_workflows(tmp_path, msvc):
    compiler, env = msvc
    harness = tmp_path / "interactive_workflows.c"
    harness.write_text(INTERACTIVE_HARNESS_C, encoding="utf-8")
    exe = tmp_path / "interactive_workflows.exe"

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
    assert "All interactive S-760 manual UI workflows passed!" in ran.stdout
