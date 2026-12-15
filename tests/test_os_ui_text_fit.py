"""UI text fit, field-bounds, overlap, contrast, and LCD readability tests for S-760 OS Next."""
from pathlib import Path
import re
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


UI_FIT_HARNESS_C = r"""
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
    if (!cond) { fprintf(stderr, "UI FIT FAIL: %s\n", msg); exit(1); }
}

/* Stubs for linking os_ui.c + os_gfx.c + os_lcd.c */
static unsigned wave_reads;
static unsigned fail_wave_read;

int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a;(void)b;*o=1; return 0; }
int s760_media_close(s760_media h) { (void)h; return 0; }
int s760_wave_transfer(s760_media h, unsigned write, uint32_t address, void *buffer, unsigned bytes, unsigned ticks) {
    (void)h; (void)ticks;
    check(!write && bytes == 16U, "CRT reads bounded waveform chunks");
    check(address == OS_WAVE_CACHE_BASE + 8UL * wave_reads, "CRT reads waveform columns in order");
    if (++wave_reads == fail_wave_read) return S760_IO;
    memset(buffer, 0, bytes);
    if (address == OS_WAVE_CACHE_BASE) ((uint16_t *)buffer)[0] = 0x64A0U;
    return S760_OK;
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
int s760_audio_play(s760_media h, uint32_t a, uint32_t b, unsigned c) { (void)h;(void)a;(void)b;(void)c; return 0; }
int s760_audio_capture(s760_media h, uint32_t a, uint32_t b, unsigned c) { (void)h;(void)a;(void)b;(void)c; return 0; }
int s760_audio_wait(s760_media h, unsigned a, unsigned *b) { (void)h;(void)a;if(b)*b=256; return 0; }
int s760_audio_stop(s760_media h) { (void)h; return 0; }
int s760_scsi_info(s760_media h, unsigned t, void *inq36, void *cap8, unsigned tk) { (void)h;(void)t;(void)inq36;(void)cap8;(void)tk; return S760_NOT_READY; }
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned tk) { (void)b;(void)m;(void)c;(void)r;(void)cap;(void)tk; return S760_NOT_READY; }
int s760_midi_write(s760_device d, uint8_t b, unsigned tk) { (void)d;(void)b;(void)tk; return S760_OK; }
unsigned __s760_irq_save(void) { return 0; }
void __s760_irq_restore(unsigned s) { (void)s; }

static uint8_t crt_fb[200][320];
static uint8_t lcd_fb[1280];
static int oob_crt_writes = 0;
static int oob_lcd_writes = 0;

static int capture_crt(void *user, uint16_t word_addr, const uint16_t *words, uint16_t count) {
    (void)user;
    if (word_addr < OS_GFX_BASE_WORD || count > OS_GFX_WORDS_ROW) { oob_crt_writes++; return 0; }
    uint16_t rel = (uint16_t)(word_addr - OS_GFX_BASE_WORD);
    uint16_t y = rel / OS_GFX_WORDS_ROW;
    uint16_t cell0 = (rel % OS_GFX_WORDS_ROW) / 2U;
    uint16_t ncells = count / 2U;
    if (y >= OS_GFX_HEIGHT || cell0 + ncells > OS_GFX_CELLS_X) { oob_crt_writes++; return 0; }
    for (uint16_t c = 0; c < ncells; ++c) {
        uint16_t w0 = words[c * 2U];
        uint16_t w1 = words[c * 2U + 1U];
        for (uint8_t b = 0; b < 8U; ++b) {
            uint8_t mask = (uint8_t)(0x80U >> b);
            uint8_t col = 0;
            if (w0 & mask) col |= 1U;
            if ((w0 >> 8) & mask) col |= 2U;
            if (w1 & mask) col |= 4U;
            if ((w1 >> 8) & mask) col |= 8U;
            crt_fb[y][(cell0 + c) * 8U + b] = col;
        }
    }
    return 0;
}

static int capture_lcd(void *user, uint16_t offset, const uint8_t *data, uint16_t count) {
    (void)user;
    if ((uint32_t)offset + count > 1280U) { oob_lcd_writes++; return 0; }
    memcpy(&lcd_fb[offset], data, count);
    return 0;
}

static unsigned count_distinct_colors(uint16_t x0, uint16_t y0, uint16_t w, uint16_t h) {
    uint16_t seen = 0;
    for (uint16_t y = y0; y < y0 + h; ++y) {
        for (uint16_t x = x0; x < x0 + w; ++x) {
            seen |= (uint16_t)(1U << (crt_fb[y][x] & 0x0FU));
        }
    }
    unsigned n = 0;
    for (unsigned i = 0; i < 16U; ++i) if (seen & (1U << i)) n++;
    return n;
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

    /* Populate worst-case long strings for overflow stress testing */
    st.mounted_fs = OS_FS_ROLAND;
    st.browse_level = OS_BROWSE_ENTRIES;
    st.item_count = 100U;
    st.window_count = 6U;
    for (uint8_t i = 0; i < 6U; ++i) {
        strcpy(st.window_items[i].name, "VERYLONG_BLUESCSI_IMAGE_NAME_33CH");
        strcpy(st.window_items[i].tag, "ROL");
    }
    strcpy(st.summary, "This is an intentionally long 39-char!!");
    eng.log_count = 4U;
    for (uint8_t i = 0; i < 4U; ++i) {
        eng.log[i].type = S760_MIDI_NOTE_ON; eng.log[i].ch = i; eng.log[i].d1 = 60; eng.log[i].d2 = 127;
    }

    os_ui_init(&ui, 1U, &st, &eng, &ed);
    strcpy(ui.status_msg, "OVERLONG_STATUS_MESSAGE_35_CHARS!!!");
    os_lcd_init(&lcd, capture_lcd, NULL);

    /* Test all 6 screens + Quick-Jump overlay in both DARK and LIGHT themes */
    for (uint8_t theme = 0; theme < OS_THEME_COUNT; ++theme) {
        const os_palette *pal = os_ui_palette(theme);
        /* Verify palette readability: foregrounds must differ from backgrounds */
        check(pal->text != pal->bg && pal->text != pal->surface, "text contrast vs bg/surface");
        check(pal->accent_text != pal->accent, "accent_text contrast vs accent");
        check(pal->text_dim != pal->bg && pal->text_dim != pal->surface, "text_dim contrast");

        ui.theme = theme;
        os_gfx_init(&gfx, OS_GFX_HEIGHT, pal->bg, capture_crt, NULL);

        static const uint8_t subpages[OS_SCR_COUNT] = { 1, 4, 3, 3, 1, 2 };
        for (uint8_t scr = 0; scr < OS_SCR_COUNT; ++scr) {
            for (uint8_t sp = 0; sp < subpages[scr]; ++sp) {
                ui.screen = scr;
                ui.subpage = sp;
                ui.jump_open = 0;
                ui.focus_idx = (scr == OS_SCR_BROWSER) ? 99U : 0U; /* stress "100/100" pill */
                os_gfx_invalidate_all(&gfx);
                check(os_ui_present_gfx(&gfx, &ui) == 0, "present screen/subpage");
                check(oob_crt_writes == 0, "zero OOB CRT writes");

                /* PATCH P1 (TVF/TVA curves) and SAMPLE P1 (waveform) draw multi-color pixel graphics;
                 * all other screens render via the 40x25 hardware text plane in os_text.c. */
                if ((scr == OS_SCR_PATCH || scr == OS_SCR_SAMPLE) && sp == 0U) {
                    check(count_distinct_colors(4, 22, 312, 150) >= 3U, "main screen/subpage readable");
                }
            }
        }

        /* Quick-Jump overlay renders via os_text.c hardware text plane; verify no OOB pixel writes */
        ui.jump_open = 1;
        os_gfx_invalidate_all(&gfx);
        check(os_ui_present_gfx(&gfx, &ui) == 0, "present jump overlay");
        check(oob_crt_writes == 0, "zero OOB CRT writes on jump overlay");
    }

    ui.screen = OS_SCR_SAMPLE;
    ui.subpage = 0U;
    ui.jump_open = 0U;
    ed.wave_valid = 1U;
    st.loaded_count = 1U;
    st.loaded[0].source_fs = OS_SOURCE_WAVE_CACHE_VALID;
    st.cached_cd_valid = 1U;
    os_gfx_invalidate(&gfx, 0U, 48U, OS_GFX_WIDTH, 72U);
    check(os_ui_present_gfx(&gfx, &ui) == 0, "present cached waveform");
    check(wave_reads == OS_WAVE_COLS / 8U, "read each waveform column once per paint");
    check(!st.cached_cd_valid, "waveform paint invalidates borrowed CD buffer");
    const os_palette *pal = os_ui_palette(ui.theme);
    check(crt_fb[60][16] == pal->text && crt_fb[60][17] == pal->bg, "preserve CRT column detail");

    wave_reads = 0U;
    fail_wave_read = 2U;
    ed.wave_max[0] = 100;
    os_gfx_invalidate(&gfx, 0U, 48U, OS_GFX_WIDTH, 72U);
    check(os_ui_present_gfx(&gfx, &ui) == 0, "present waveform after read error");
    check(wave_reads == 2U, "stop reading waveform on first error");
    check(crt_fb[60][16] == pal->text && crt_fb[60][17] == pal->text, "LCD envelope fallback covers entire CRT waveform");

    /* Verify LCD 20-col fit + punctuation glyph rendering */
    os_lcd_set_line(&lcd, 0, "S-760 OS NEXT");
    os_lcd_set_line(&lcd, 1, "VER 2.24:OK/16=100+");
    os_lcd_set_line(&lcd, 2, "THIS_STRING_EXCEEDS_20_COLUMNS");
    os_lcd_set_line(&lcd, 3, "CTRL:GB6 > F1:OK");
    check(strlen(lcd.lines[2]) == 20U, "LCD enforces 20-col max width");
    check(lcd.lines[2][18] == '.' && lcd.lines[2][19] == '.', "LCD truncates cleanly with ..");
    check(os_lcd_flush(&lcd) == 0 && oob_lcd_writes == 0, "LCD flush within 1280 bytes");

    /* Check punctuation columns on row 1 ('.' at col 5, ':' at col 8, '/' at col 11, '=' at col 14, '+' at col 18) */
    uint8_t cols[5] = { 5, 8, 11, 14, 18 };
    for (int i = 0; i < 5; ++i) {
        uint8_t any = 0;
        for (int gy = 0; gy < 7; ++gy) {
            any |= lcd_fb[(1 * 16 + gy) * 20 + cols[i]];
        }
        check(any != 0, "LCD punctuation glyph must render non-blank pixels");
    }

    printf("All UI text fit, contrast, and LCD readability tests passed!\n");
    return 0;
}
"""


def test_os_ui_text_fit_and_readability(tmp_path, msvc):
    compiler, env = msvc
    harness = tmp_path / "ui_fit.c"
    harness.write_text(UI_FIT_HARNESS_C, encoding="utf-8")
    exe = tmp_path / "ui_fit.exe"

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
    assert "All UI text fit, contrast, and LCD readability tests passed!" in ran.stdout


def test_builtin_status_strings_fit_crt_and_lcd():
    """Every built-in status_msg string in os_ui.c must fit within 20 chars (CRT bottom bar & LCD row 2)."""
    text = (ROOT / "os/src/os_ui.c").read_text(encoding="utf-8")
    matches = re.findall(r'copy_str\(ui->status_msg,\s*sizeof\(ui->status_msg\),\s*"([^"]+)"\)', text)
    assert matches, "expected status_msg assignments in os_ui.c"
    too_long = [(s, len(s)) for s in matches if len(s) > 20]
    assert not too_long, f"Built-in status_msg strings exceed 20 chars (LCD/CRT bar width): {too_long}"
