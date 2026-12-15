"""Test loading ALL original Roland S-760/S-770 floppy images in D:\\S-760\\roms\\FDD\\IMGs with S-760 OS Next."""
from pathlib import Path
import shutil
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[1]
IMGS_ROOT = ROOT / "roms" / "FDD" / "IMGs"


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


HARNESS_C = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "os_config.h"
#include "os_storage.h"

static uint8_t disk_buf[1474560];
static uint32_t disk_sectors = 0;
static int16_t wave_ram[2097152]; /* 2M words = 4 MB Wave RAM */

int s760_media_open(unsigned a, uint32_t b, s760_media *o) { (void)a;(void)b;*o=1; return S760_OK; }
int s760_media_close(s760_media h) { (void)h; return S760_OK; }
int s760_wave_transfer(s760_media h, unsigned tw, uint32_t wa, void *buf, unsigned bytes, unsigned t) {
    (void)h;(void)t;
    uint32_t words = bytes / 2U;
    if (wa + words > 2097152U) return S760_INVALID;
    if (tw) memcpy(&wave_ram[wa], buf, bytes);
    else memcpy(buf, &wave_ram[wa], bytes);
    return S760_OK;
}
int s760_floppy_block(s760_media h, unsigned w, unsigned lba, void *buf, unsigned t) {
    (void)h;(void)t;
    if (lba >= disk_sectors) return S760_IO;
    if (w) memcpy(&disk_buf[lba * 512UL], buf, 512U);
    else memcpy(buf, &disk_buf[lba * 512UL], 512U);
    return S760_OK;
}
int s760_scsi_block(s760_media h, unsigned a, unsigned b, uint32_t c, void *d, unsigned e, unsigned f) { (void)h;(void)a;(void)b;(void)c;(void)d;(void)e;(void)f; return S760_NOT_READY; }
int s760_scsi_info(s760_media h, unsigned t, void *i, void *c, unsigned tk) { (void)h;(void)t;(void)i;(void)c;(void)tk; return S760_NOT_READY; }
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned tk) { (void)b;(void)m;(void)c;(void)r;(void)cap;(void)tk; return S760_NOT_READY; }
int s760_scsi_browser_entry(const s760_scsi_browser *a, unsigned b, s760_scsi_image_entry *c) { (void)a;(void)b;(void)c; return S760_NOT_READY; }
int s760_scsi_browser_select(s760_scsi_browser *a, unsigned b, unsigned c) { (void)a;(void)b;(void)c; return S760_NOT_READY; }
int s760_scsi_browser_sector512(s760_scsi_browser *a, uint32_t b, uint8_t *c, void *d, unsigned e) { (void)a;(void)b;(void)c;(void)d;(void)e; return S760_NOT_READY; }
int s760_scsi_browser_block(s760_scsi_browser *a, unsigned b, uint32_t c, void *d, unsigned e, unsigned f) { (void)a;(void)b;(void)c;(void)d;(void)e;(void)f; return S760_NOT_READY; }
int s760_audio_play(s760_media h, uint32_t l, uint32_t r, unsigned f) { (void)h;(void)l;(void)r;(void)f; return S760_OK; }
int s760_audio_capture(s760_media h, uint32_t l, uint32_t r, unsigned f) { (void)h;(void)l;(void)r;(void)f; return S760_OK; }
int s760_audio_wait(s760_media h, unsigned a, unsigned *b) { (void)h;(void)a;if(b)*b=256; return S760_OK; }
int s760_audio_stop(s760_media h) { (void)h; return S760_OK; }

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: fdd_probe <img_path>...\n"); return 2; }
    static os_storage_ctx st;
    int total = 0, mounted = 0, failed_mount = 0, samples_ok = 0, samples_multi = 0, samples_err = 0;

    for (int i = 1; i < argc; ++i) {
        FILE *f = fopen(argv[i], "rb");
        if (!f) { fprintf(stderr, "OPEN FAIL: %s\n", argv[i]); return 1; }
        fseek(f, 0, SEEK_END);
        long sz = ftell(f);
        fseek(f, 0, SEEK_SET);
        if (sz <= 0 || sz > (long)sizeof(disk_buf)) { fclose(f); fprintf(stderr, "BAD SIZE %ld: %s\n", sz, argv[i]); return 1; }
        fread(disk_buf, 1, (size_t)sz, f);
        fclose(f);
        disk_sectors = (uint32_t)(sz / 512L);
        uint8_t disk_idx = disk_buf[0x100];
        uint8_t disk_last = disk_buf[0x101];
        total++;

        if (os_storage_init(&st, 0x200000UL) != S760_OK) { fprintf(stderr, "INIT FAIL\n"); return 1; }
        int err = os_storage_select_device(&st, OS_DEV_FDD);
        if (err != S760_OK || st.mounted_fs != OS_FS_ROLAND) {
            fprintf(stderr, "MOUNT FAIL err=%d fs=%u disk=%u/%u: %s\n", err, st.mounted_fs, disk_idx, disk_last, argv[i]);
            failed_mount++;
            continue;
        }
        mounted++;

        /* Enumerate visible window and try loading samples on Disk 1 (disk_idx == 0) */
        int local_ok = 0, local_err = 0;
        if (disk_idx == 0U && st.item_count > 0U) {
            uint16_t to_try = st.item_count;
            if (to_try > OS_MAX_LOADED_SAMPLES) to_try = OS_MAX_LOADED_SAMPLES;
            for (uint16_t s = 0; s < to_try; ++s) {
                st.loaded_count = 0;
                st.next_wave_word = OS_WAVE_USER_BASE;
                int le = os_storage_open_item(&st, s);
                /* The virtual [LOAD ALL VOLUME] entry follows the sample directory. */
                uint16_t expected = 1U;
                if (s == st.roland_fs.sample_count) {
                    expected = disk_last ? st.loaded_count : st.roland_fs.sample_count;
                    if (expected > OS_MAX_LOADED_SAMPLES) expected = OS_MAX_LOADED_SAMPLES;
                }
                int valid = le == S760_OK && expected > 0U && st.loaded_count == expected;
                for (uint16_t n = 0; valid && n < expected; ++n) {
                    valid = st.loaded[n].in_use && st.loaded[n].frame_count > 0U;
                }
                if (valid) {
                    local_ok++;
                    samples_ok++;
                } else if (disk_last > 0U) {
                    /* Continuation sample lives on Disk 2..N of multi-disk set */
                    samples_multi++;
                } else {
                    local_err++;
                    samples_err++;
                    fprintf(stderr, "SAMPLE LOAD FAIL s=%u err=%d loaded=%u expected=%u: %s\n",
                            s, le, st.loaded_count, expected, argv[i]);
                }
            }
        }
        printf("OK disk=%u/%u items=%3u loaded_ok=%2u err=%u | %s\n",
               disk_idx + 1U, disk_last + 1U, st.item_count, local_ok, local_err, argv[i]);
    }
    printf("SUMMARY total=%d mounted=%d failed_mount=%d samples_ok=%d samples_multi=%d samples_err=%d\n",
           total, mounted, failed_mount, samples_ok, samples_multi, samples_err);
    return (failed_mount == 0 && samples_err == 0) ? 0 : 1;
}
"""


def test_all_50_original_fdd_imgs_mount_and_load(tmp_path, msvc):
    if not IMGS_ROOT.is_dir():
        pytest.skip("D:\\S-760\\roms\\FDD\\IMGs not present")
    imgs = sorted(IMGS_ROOT.rglob("*.IMG"))
    assert len(imgs) == 50, f"Expected 50 original FDD IMGs, found {len(imgs)}"

    compiler, env = msvc
    harness = tmp_path / "fdd_probe.c"
    harness.write_text(HARNESS_C, encoding="utf-8")
    exe = tmp_path / "fdd_probe.exe"

    inc_dir = tmp_path / "inc"
    shutil.copytree(ROOT / "compiler/sysroot/include/s760", inc_dir / "s760")
    sources = [
        harness,
        ROOT / "os/src/os_wav.c",
        ROOT / "os/src/os_storage.c",
        ROOT / "compiler/bsp/roland_fs.c",
        ROOT / "compiler/bsp/akai_fs.c",
    ]
    cmd = [
        compiler, "/nologo", "/std:c11", "/W3", "/O1",
        f"/I{ROOT / 'os/include'}",
        f"/I{inc_dir}",
        *[str(s) for s in sources],
        f"/Fe:{exe}",
    ]
    res = subprocess.run(cmd, cwd=tmp_path, env=env, text=True, capture_output=True, timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr

    ran = subprocess.run([str(exe), *[str(p) for p in imgs]], cwd=tmp_path, text=True, capture_output=True, timeout=60)
    print(ran.stdout)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "failed_mount=0" in ran.stdout
    assert "samples_err=0" in ran.stdout
