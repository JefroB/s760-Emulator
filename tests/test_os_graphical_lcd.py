"""Verify graphical 160x64 SED1335 LCD rendering in both S760NEXT and S760FX,
including standalone Panel-Only (no OP-760 CRT display board) native MAME boots.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
MAME = ROOT / "mame-source" / "mames760.exe"
ROM = ROOT / "roms" / "BOOT" / "Roland_S-760_v1.11.BIN"

HOST_LCD_TEST_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "os_ui.h"
#include "os_lcd.h"
#include "os_gfx.h"
#include "os_engine.h"
#include "os_editor.h"
#include "os_storage.h"

/* Minimal BSP stubs for host C11 linking */
int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a;(void)b;*o=1; return 0; }
int s760_media_close(s760_media h) { (void)h; return 0; }
int s760_wave_transfer(s760_media h, unsigned a, uint32_t b, void *c, unsigned d, unsigned e) { (void)h;(void)a;(void)b;(void)c;(void)d;(void)e; return 0; }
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

static unsigned g_writes = 0;
static uint8_t g_vram[1280];

static int mock_lcd_write(void *u, uint16_t off, const uint8_t *d, uint16_t n) {
    (void)u;
    if (off + n > 1280U) return -1;
    memcpy(&g_vram[off], d, n);
    g_writes += n;
    return 0;
}

static unsigned count_on_pixels(unsigned y0, unsigned y1) {
    unsigned cnt = 0;
    for (unsigned y = y0; y < y1; ++y) {
        for (unsigned c = 0; c < 20U; ++c) {
            uint8_t b = g_vram[y * 20U + c];
            while (b) { cnt += (b & 1U); b >>= 1; }
        }
    }
    return cnt;
}

int main(void) {
    static os_lcd_ctx lcd;
    static os_storage_ctx st;
    static os_engine_ctx eng;
    static os_editor_ctx ed;
    static os_ui_state ui;

    memset(&st, 0, sizeof(st));
    memset(&eng, 0, sizeof(eng));
    memset(&ed, 0, sizeof(ed));
    os_engine_init(&eng, 0x200000UL);
    os_editor_init(&ed);
    ed.wave_valid = 1U;
    for (unsigned i = 0; i < OS_WAVE_LCD_COLS; ++i) {
        ed.wave_max[i] = (int8_t)(10 + (i % 20U));
        ed.wave_min[i] = (int8_t)(-(int)(10 + (i % 20U)));
    }
    st.item_count = 4U;
    st.window_count = 4U;
    strcpy(st.summary, "HD0 ROL 4 ITEMS");
    for (unsigned i = 0; i < 4U; ++i) {
        strcpy(st.window_items[i].name, "PIANO SAMPLE");
    }

    os_lcd_init(&lcd, mock_lcd_write, NULL);
    os_ui_init(&ui, 0U, &st, &eng, &ed);

    static const uint8_t subs[OS_SCR_COUNT] = { 4U, 3U, 3U, 1U, 1U, 2U };
    for (uint8_t scr = 0; scr < OS_SCR_COUNT; ++scr) {
        for (uint8_t sub = 0; sub < subs[scr]; ++sub) {
            ui.screen = scr;
            ui.subpage = sub;
            ui.jump_open = 0U;
            os_ui_sync_lcd(&ui, &lcd);
            if (os_lcd_flush(&lcd) != 0) return 1;

            unsigned hdr_px = count_on_pixels(0, 9);
            unsigned body_px = count_on_pixels(9, 54);
            unsigned sk_px = count_on_pixels(54, 64);
            if (hdr_px < 400U || body_px < 100U || sk_px < 400U) {
                fprintf(stderr, "Sparse LCD on scr=%u sub=%u: hdr=%u body=%u sk=%u\n",
                        scr, sub, hdr_px, body_px, sk_px);
                return 2;
            }
            /* Idle flush must write 0 bytes! */
            g_writes = 0U;
            if (os_lcd_flush(&lcd) != 0 || g_writes != 0U) {
                fprintf(stderr, "Idle LCD flush wrote %u bytes!\n", g_writes);
                return 3;
            }
        }
    }

    /* Quick Jump 2x3 overlay */
    ui.jump_open = 1U;
    ui.jump_sel = 2U;
    os_ui_sync_lcd(&ui, &lcd);
    if (os_lcd_flush(&lcd) != 0) return 4;
    if (count_on_pixels(10, 53) < 400U) return 5;

    printf("OS_NEXT_GRAPHICAL_LCD_HOST_OK\n");
    return 0;
}
"""

LCD_PANEL_ONLY_LUA = r"""
local m = manager.machine
local done = false
local start_t = 0
local frames = 0
emu.register_frame_done(function()
    if done then return end
    frames = frames + 1
    local t = m.time:as_double()
    if t < 14.0 then return end
    local scr = m.screens[':lcd_screen']
    if not scr then return end
    local pix = scr:pixels()
    local len = #pix
    local on_px = 0
    local hdr_on = 0
    local body_on = 0
    local bot_on = 0
    local w = 160
    for y = 0, 63 do
        for x = 0, w - 1 do
            local idx = (y * w + x) * 4 + 1
            if idx + 2 <= len then
                local b = pix:byte(idx)
                local g = pix:byte(idx + 1)
                local r = pix:byte(idx + 2)
                -- Bright pixel on SED1335 LCD = lit LCD dot (bit = 1)
                if (r + g + b) >= 300 then
                    on_px = on_px + 1
                    if y < 9 then hdr_on = hdr_on + 1
                    elseif y < 54 then body_on = body_on + 1
                    else bot_on = bot_on + 1 end
                end
            end
        end
    end
    local f = assert(io.open('lcd_stats.json', 'w'))
    f:write(string.format('{"t":%.2f,"on_px":%d,"hdr_on":%d,"body_on":%d,"bot_on":%d}\n',
        t, on_px, hdr_on, body_on, bot_on))
    f:close()
    done = true
    m:exit()
end)
"""


def test_os_next_graphical_lcd_all_screens_host(tmp_path: Path):
    cl = shutil.which("cl")
    if not cl:
        pytest.skip("MSVC cl.exe not found")
    setup = Path(cl).parents[7] / "Common7/Tools/VsDevCmd.bat"
    init = subprocess.run(
        f'cmd /d /c call "{setup}" -no_logo -arch=x64 >nul && set',
        text=True, capture_output=True, check=True,
    )
    env = dict(line.split("=", 1) for line in init.stdout.splitlines() if "=" in line and not line.startswith("="))

    inc_s760 = tmp_path / "inc" / "s760"
    inc_s760.mkdir(parents=True)
    for h in (ROOT / "compiler/sysroot/include/s760").glob("*.h"):
        shutil.copyfile(h, inc_s760 / h.name)

    harness = tmp_path / "lcd_test.c"
    harness.write_text(HOST_LCD_TEST_C, encoding="utf-8")
    exe = tmp_path / "lcd_test.exe"
    srcs = [
        harness,
        ROOT / "os/src/os_lcd.c",
        ROOT / "os/src/os_ui.c",
        ROOT / "os/src/os_ota.c",
        ROOT / "tests/fixtures/os_next_ota_bsp.c",
        ROOT / "os/src/os_gfx.c",
        ROOT / "os/src/os_wav.c",
        ROOT / "os/src/os_engine.c",
        ROOT / "os/src/os_editor.c",
        ROOT / "os/src/os_storage.c",
        ROOT / "os/src/os_input.c",
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
        ROOT / "compiler/bsp/roland_fs.c",
        ROOT / "compiler/bsp/akai_fs.c",
    ]
    cmd = [cl, "/nologo", "/std:c11", "/O2", f"/I{ROOT / 'os/include'}", f"/I{tmp_path / 'inc'}"] + [str(s) for s in srcs] + [f"/Fe:{exe}"]
    r = subprocess.run(cmd, cwd=tmp_path, env=env, text=True, capture_output=True)
    assert r.returncode == 0, f"Compile failed:\n{r.stdout}\n{r.stderr}"
    run = subprocess.run([str(exe)], cwd=tmp_path, text=True, capture_output=True)
    assert run.returncode == 0, f"Host LCD test failed:\n{run.stdout}\n{run.stderr}"
    assert "OS_NEXT_GRAPHICAL_LCD_HOST_OK" in run.stdout


@pytest.mark.parametrize("name,rel_img", [
    ("s760next", "temp/work/os-next/S760NEXT.IMG"),
    ("s760fx", "temp/work/s760fx/S760FX.IMG"),
])
def test_panel_only_no_crt_graphical_lcd_native_mame(name: str, rel_img: str):
    img = ROOT / rel_img
    if not (MAME.is_file() and ROM.is_file() and img.is_file()):
        pytest.skip("Native MAME, Boot ROM, or OS image not present")
    work = ROOT / "temp" / "work" / f"lcd-panel-only-{name}"
    if work.exists():
        shutil.rmtree(work)
    (work / "roms" / "s760").mkdir(parents=True)
    (work / "nvram").mkdir()
    (work / "cfg").mkdir()
    shutil.copyfile(img, work / "roms" / "s760" / "s760224.img")
    (work / "lcd_obs.lua").write_text(LCD_PANEL_ONLY_LUA, encoding="utf-8")

    env = dict(os.environ)
    env.update({
        "S760_ROM_BOOT": str(ROM),
        "S760_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_SAMPLE_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_POINTING_DEVICE": "panel",
    })
    cmd = [
        str(MAME), "s760",
        "-rompath", str(work / "roms"),
        "-nvram_directory", str(work / "nvram"),
        "-cfg_directory", str(work / "cfg"),
        "-video", "none", "-sound", "none", "-samplerate", "44100",
        "-skip_gameinfo", "-nothrottle", "-autoboot_delay", "0",
        "-autoboot_script", str(work / "lcd_obs.lua"),
        "-str", "30",
    ]
    subprocess.run(cmd, cwd=work, env=env, text=True, capture_output=True, timeout=120)
    sp = work / "lcd_stats.json"
    assert sp.is_file(), f"{name} panel-only boot did not emit lcd_stats.json"
    stats = json.loads(sp.read_text(encoding="utf-8"))
    print(f"\n{name} Panel-Only (no CRT) 160x64 LCD stats:", stats)
    assert stats["on_px"] >= 800, f"{name} LCD should render rich graphics: {stats}"
    assert stats["hdr_on"] >= 200, f"{name} LCD missing inverted header bar: {stats}"
    assert stats["body_on"] >= 100, f"{name} LCD missing graphical workspace: {stats}"
    assert stats["bot_on"] >= 200, f"{name} LCD missing softkey pill bar: {stats}"
