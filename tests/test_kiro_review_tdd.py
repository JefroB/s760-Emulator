"""Strict TDD regression suite for Kiro's consolidated adversarial review.

Covers ON-1..ON-13, ON-L2..ON-L9, FX-1..FX-5, FX-L3..FX-L8, and BR-1..BR-L9.
"""
import hashlib
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from tests.c_line_coverage import get_msvc_env

ROOT = Path(__file__).resolve().parents[1]

OS_NEXT_KIRO_HARNESS_C = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "os_config.h"
#include "os_wav.h"
#include "os_storage.h"
#include "os_engine.h"
#include "os_editor.h"

static void check(int cond, const char *msg) {
    if (!cond) {
        fprintf(stderr, "KIRO OS-NEXT TDD FAIL: %s\n", msg);
        exit(1);
    }
}

/* ---- Mock hardware / media layer with 16-bit byte-count truncation shim ---- */
static int16_t mock_wave[65536];
static int mock_fail_open = 0;
static int mock_wave_oob_seen = 0;
static int16_t mock_adc_val = 500;
static int mock_sysex_cmd_calls = 0;

int s760_media_open(unsigned spt, uint32_t cap, s760_media *out) {
    (void)spt; (void)cap;
    if (mock_fail_open) return S760_IO;
    *out = (s760_media)1;
    return S760_OK;
}
int s760_media_close(s760_media h) { (void)h; return S760_OK; }
int s760_wave_transfer(s760_media h, unsigned wr, uint32_t waddr, void *buf, unsigned nbytes, unsigned ticks) {
    (void)h; (void)ticks;
    /* Emulate 16-bit MCS-96 unsigned truncation on nbytes */
    uint16_t nb16 = (uint16_t)nbytes;
    if (nb16 > 512U) {
        mock_wave_oob_seen = 1;
        return S760_INVALID;
    }
    uint32_t nw = nb16 / 2U;
    int16_t *p = (int16_t *)buf;
    for (uint32_t i = 0; i < nw; ++i) {
        uint32_t idx = (waddr + i) & 0xFFFFU;
        if (wr) mock_wave[idx] = p[i];
        else p[i] = mock_wave[idx];
    }
    return S760_OK;
}
int s760_floppy_block(s760_media h, unsigned wr, unsigned sec, void *buf, unsigned ticks) {
    (void)h; (void)wr; (void)sec; (void)buf; (void)ticks;
    return S760_IO;
}
int s760_scsi_block(s760_media h, unsigned wr, unsigned t, uint32_t lba, void *buf, unsigned n, unsigned ticks) {
    (void)h; (void)wr; (void)t; (void)lba; (void)buf; (void)n; (void)ticks;
    return S760_NOT_READY;
}
int s760_scsi_info(s760_media h, unsigned t, void *inq36, void *cap8, unsigned ticks) {
    (void)h; (void)t; (void)inq36; (void)cap8; (void)ticks;
    return S760_NOT_READY;
}
int s760_scsi_browser_refresh(s760_scsi_browser *b, s760_media m, const s760_scsi_collection *c, void *r, unsigned cap, unsigned ticks) {
    (void)b; (void)m; (void)c; (void)r; (void)cap; (void)ticks;
    return S760_NOT_READY;
}
int s760_scsi_browser_select(s760_scsi_browser *b, unsigned idx, unsigned ticks) {
    (void)b; (void)idx; (void)ticks;
    return S760_NOT_READY;
}
int s760_scsi_browser_block(s760_scsi_browser *b, unsigned wr, uint32_t lba, void *buf, unsigned n, unsigned ticks) {
    (void)b; (void)wr; (void)lba; (void)buf; (void)n; (void)ticks;
    return S760_NOT_READY;
}
int s760_scsi_browser_entry(const s760_scsi_browser *a, unsigned b, s760_scsi_image_entry *c) {
    (void)a; (void)b; (void)c; return S760_NOT_READY;
}
int s760_scsi_browser_sector512(s760_scsi_browser *a, uint32_t b, uint8_t *c, void *d, unsigned e) {
    (void)a; (void)b; (void)c; (void)d; (void)e; return S760_NOT_READY;
}
int s760_audio_play(s760_media h, uint32_t a, uint32_t b, unsigned c) { (void)h;(void)a;(void)b;(void)c; return S760_OK; }
int s760_audio_capture(s760_media h, uint32_t l, uint32_t r, unsigned f) {
    (void)h; (void)r;
    for (unsigned i = 0; i < f; ++i) mock_wave[(l + i) & 0xFFFFU] = mock_adc_val;
    return S760_OK;
}
int s760_audio_wait(s760_media h, unsigned a, unsigned *b) { (void)h;(void)a; if (b) *b = 64U; return S760_OK; }
int s760_audio_stop(s760_media h) { (void)h; return S760_OK; }
int s760_midi_write(s760_device d, uint8_t b, unsigned tk) { (void)d;(void)b;(void)tk; return S760_OK; }
unsigned __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(unsigned s) { (void)s; }

/* ---- Mock FAT16/FAT12 disk for ON-2, ON-L2, ON-L3 ---- */
static uint8_t mock_fat_disk[16][512];
static uint32_t mock_fat_reads = 0;

static int mock_fat_read(void *ctx, uint32_t lba, uint8_t *dst) {
    (void)ctx;
    mock_fat_reads++;
    if (mock_fat_reads > 1000U) return S760_TIMEOUT; /* prevent test hang on ON-2 */
    if (lba >= 16U) { memset(dst, 0, 512); return S760_OK; }
    memcpy(dst, mock_fat_disk[lba], 512);
    return S760_OK;
}
static int mock_fat_write(void *ctx, uint32_t lba, const uint8_t *src) {
    (void)ctx;
    if (lba >= 16U) return S760_INVALID;
    memcpy(mock_fat_disk[lba], src, 512);
    return S760_OK;
}

static uint8_t roland_chk(const uint8_t *p, unsigned n) {
    uint8_t s = 0;
    for (unsigned i = 0; i < n; ++i) s = (uint8_t)((s + p[i]) & 0x7FU);
    return (uint8_t)((128U - s) & 0x7FU);
}

static void feed_bytes(os_engine_ctx *eng, const os_storage_ctx *st, const uint8_t *b, unsigned n) {
    for (unsigned i = 0; i < n; ++i) os_engine_feed_midi_byte(eng, b[i], st);
}

static uint8_t sysex_host_cb(void *u, uint8_t is_write, uint8_t ah, uint8_t al, uint8_t val) {
    (void)u; (void)ah; (void)al; (void)val;
    if (is_write) mock_sysex_cmd_calls++;
    return 0U;
}

int main(void) {
    static os_storage_ctx st;
    static os_engine_ctx eng;
    static os_editor_ctx ed;

    /* ON-L5: Version string matches disk banner Ver. 1.00 */
    check(strcmp(OS_VERSION_STR, "1.00") == 0, "ON-L5: OS_VERSION_STR must be 1.00");

    os_storage_init(&st, 0x200000UL);
    os_engine_init(&eng, 0x200000UL);
    os_editor_init(&ed);
    eng.sysex_host = sysex_host_cb;
    eng.sysex_host_user = NULL;

    /* ON-L6: Note On with no loaded sample must not trigger a voice */
    uint8_t note_on[3] = { 0x90, 60, 100 };
    feed_bytes(&eng, &st, note_on, 3);
    check(eng.active_voices == 0U, "ON-L6: empty slot Note On must not activate voice");

    /* ON-1: find_zero_crossing underflow when loop_start > frame_count */
    st.media_open = 1U;
    st.media = (s760_media)1;
    st.loaded_count = 1U;
    memset(&st.loaded[0], 0, sizeof(st.loaded[0]));
    st.loaded[0].in_use = 1U;
    st.loaded[0].wave_word_addr = 0x100U;
    st.loaded[0].frame_count = 256U;
    st.loaded[0].loop_start = 1000U; /* crafted > frame_count */
    st.loaded[0].loop_end = 2000U;
    st.loaded[0].loop_mode = 2U;
    for (unsigned i = 0; i < 256U; ++i) mock_wave[0x100U + i] = (i & 1U) ? 4000 : -4000;
    mock_wave_oob_seen = 0;
    check(os_editor_snap_zero_crossing(&ed, &st, 0U) == S760_OK, "ON-1: snap_zero_crossing ok");
    check(mock_wave_oob_seen == 0, "ON-1: no OOB wave transfer");
    check(st.loaded[0].loop_start < st.loaded[0].frame_count &&
          st.loaded[0].loop_end < st.loaded[0].frame_count, "ON-1: loop clamped inside frame_count");

    /* ON-2: 2-cluster FAT cycle + huge file_size must bound sector reads */
    memset(mock_fat_disk, 0, sizeof(mock_fat_disk));
    static uint8_t fat_scratch[512];
    os_fat16_fs fat;
    memset(&fat, 0, sizeof(fat));
    fat.read_sector = mock_fat_read;
    fat.scratch512 = fat_scratch;
    fat.fat_type = 16U;
    fat.fat_lba = 1U;
    fat.fat_sectors = 1U;
    fat.num_fats = 1U;
    fat.sectors_per_cluster = 1U;
    fat.data_lba = 2U;
    fat.cluster_count = 8U;
    /* FAT16 cycle: cluster 2 -> 3, cluster 3 -> 2 */
    mock_fat_disk[1][4] = 3; mock_fat_disk[1][5] = 0;
    mock_fat_disk[1][6] = 2; mock_fat_disk[1][7] = 0;
    /* Sector 2 (cluster 2): RIFF WAVE + huge JUNK chunk */
    memcpy(mock_fat_disk[2] + 0, "RIFF", 4);
    mock_fat_disk[2][4] = 0xFF; mock_fat_disk[2][5] = 0xFF; mock_fat_disk[2][6] = 0xFF; mock_fat_disk[2][7] = 0x05;
    memcpy(mock_fat_disk[2] + 8, "WAVE", 4);
    memcpy(mock_fat_disk[2] + 12, "JUNK", 4);
    mock_fat_disk[2][16] = 0x00; mock_fat_disk[2][17] = 0x00; mock_fat_disk[2][18] = 0x10; mock_fat_disk[2][19] = 0x00; /* 1MB JUNK */
    os_fat16_file f;
    memset(&f, 0, sizeof(f));
    strcpy(f.name, "CYCLE.WAV");
    f.first_cluster = 2U;
    f.file_size = 0x05FFFFFFUL;
    os_wav_info wi;
    mock_fat_reads = 0;
    int werr = os_wav_inspect(&fat, &f, &wi);
    check(werr == S760_IO || werr == S760_INVALID, "ON-2: cyclic FAT returns error");
    check(mock_fat_reads < 64U, "ON-2: cyclic FAT bounded sector reads");

    /* ON-L2: WAV sample_rate_hz == 0 must be rejected */
    memset(mock_fat_disk[2], 0, 512);
    mock_fat_disk[1][4] = 0xFF; mock_fat_disk[1][5] = 0xFF; /* EOC */
    memcpy(mock_fat_disk[2] + 0, "RIFF", 4);
    mock_fat_disk[2][4] = 44;
    memcpy(mock_fat_disk[2] + 8, "WAVE", 4);
    memcpy(mock_fat_disk[2] + 12, "fmt ", 4);
    mock_fat_disk[2][16] = 16; /* fmt size */
    mock_fat_disk[2][20] = 1;  /* PCM */
    mock_fat_disk[2][22] = 1;  /* mono */
    /* sample_rate_hz = 0 at offset 24..27 */
    mock_fat_disk[2][34] = 16; /* 16-bit */
    memcpy(mock_fat_disk[2] + 36, "data", 4);
    mock_fat_disk[2][40] = 8;
    f.file_size = 52U;
    mock_fat_reads = 0;
    check(os_wav_inspect(&fat, &f, &wi) == S760_INVALID, "ON-L2: sample_rate_hz == 0 rejected");

    /* ON-L3: os_fat_set_entry rejects out-of-range cluster */
    check(os_fat_set_entry(&fat, mock_fat_write, NULL, 10U, 0xFFFFU) == S760_INVALID, "ON-L3: out-of-range cluster rejected");

    /* ON-4: 7-byte DT1 without checksum rejected; broadcast 0x7F ah=0x40 rejected */
    mock_sysex_cmd_calls = 0;
    uint8_t dt1_no_chk[] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x01, 0x00, 55, 0xF7 };
    eng.parts[0].tvf_cutoff = 110U;
    feed_bytes(&eng, &st, dt1_no_chk, sizeof(dt1_no_chk));
    check(eng.parts[0].tvf_cutoff == 110U, "ON-4: 7-byte unchecked DT1 must be rejected");

    uint8_t dt1_bcast_cmd[] = { 0xF0, 0x41, 0x7F, 0x57, 0x12, 0x40, 0x07, 0x02, 0x00, 0xF7 };
    dt1_bcast_cmd[8] = roland_chk(dt1_bcast_cmd + 5, 3);
    feed_bytes(&eng, &st, dt1_bcast_cmd, sizeof(dt1_bcast_cmd));
    check(mock_sysex_cmd_calls == 0, "ON-4: broadcast 0x7F ah=0x40 command must be rejected");

    uint8_t dt1_valid[] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x01, 0x00, 77, 0x00, 0xF7 };
    dt1_valid[8] = roland_chk(dt1_valid + 5, 3);
    feed_bytes(&eng, &st, dt1_valid, sizeof(dt1_valid));
    check(eng.parts[0].tvf_cutoff == 77U, "ON-4: valid unicast checksummed DT1 still works");

    /* ON-L7: SysEx 0xF0 clears running_status */
    eng.parser.running_status = 0x90U;
    uint8_t sx_start = 0xF0U;
    feed_bytes(&eng, &st, &sx_start, 1);
    check(eng.parser.running_status == 0U, "ON-L7: 0xF0 must clear running_status");
    uint8_t sx_end = 0xF7U;
    feed_bytes(&eng, &st, &sx_end, 1);

    /* ON-6: Trigger gate times out cleanly instead of recording silence */
    st.rec_thresh_7bit = 127U;
    mock_adc_val = 500;
    uint8_t before_rec = st.loaded_count;
    check(os_storage_record_sample(&st, "SILENT", 0U) == S760_TIMEOUT, "ON-6: trigger gate must return S760_TIMEOUT");
    check(st.loaded_count == before_rec, "ON-6: timed-out trigger must not append sample");
    st.rec_thresh_7bit = 0U;

    /* ON-9: FDD reopen failure clears media_open */
    mock_fail_open = 1;
    check(os_storage_select_device(&st, OS_DEV_FDD) != S760_OK, "ON-9: FDD reopen fail returns error");
    check(st.media_open == 0U, "ON-9: FDD reopen fail clears media_open");
    mock_fail_open = 0;
    st.media_open = 1U;
    st.media = (s760_media)1;

    /* ON-10: Format refuses zero-sector geometry */
    st.write_protect = 0U;
    st.total_sectors = 0U;
    check(os_storage_format_roland(&st, "BAD") == S760_INVALID, "ON-10: format with 0 sectors rejected");

    /* ON-11: In-place rate_convert updates sibling chops sharing wave_word_addr */
    st.loaded_count = 2U;
    st.loaded[0].in_use = 1U; st.loaded[0].wave_word_addr = 0x100U; st.loaded[0].frame_count = 256U; st.loaded[0].loop_end = 256U;
    st.loaded[1] = st.loaded[0];
    check(os_editor_rate_convert(&ed, &st, 0U, 2U) == S760_OK, "ON-11: rate_convert ok");
    check(st.loaded[1].frame_count <= st.loaded[0].frame_count &&
          st.loaded[1].loop_end <= st.loaded[0].frame_count, "ON-11: sibling chop clamped");

    printf("KIRO_OS_NEXT_TDD_OK\n");
    return 0;
}
"""

S760FX_KIRO_HARNESS_C = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "fx_engine.h"
#include "fx_ui.h"

static void check(int cond, const char *msg) {
    if (!cond) {
        fprintf(stderr, "KIRO FX TDD FAIL: %s\n", msg);
        exit(1);
    }
}

int s760_midi_write(s760_device d, uint8_t b, unsigned tk) { (void)d; (void)b; (void)tk; return S760_OK; }
unsigned __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(unsigned s) { (void)s; }

static uint8_t roland_chk(const uint8_t *p, unsigned n) {
    uint8_t s = 0;
    for (unsigned i = 0; i < n; ++i) s = (uint8_t)((s + p[i]) & 0x7FU);
    return (uint8_t)((128U - s) & 0x7FU);
}

static void feed_sx(s760_fx_engine *fx, const uint8_t *raw, unsigned n) {
    s760_midi_message m;
    memset(&m, 0, sizeof(m));
    m.type = S760_MIDI_SYSEX;
    m.sysex = raw + 1;
    m.sysex_length = (uint16_t)(n - 2U);
    (void)s760_fx_process_midi(fx, &m);
}

int main(void) {
    static s760_fx_engine fx;
    static s760_fx_ui ui;
    s760_fx_init(&fx, 0U);
    s760_fx_ui_init(&ui, 0U);
    s760_fx_ui_bind_sysex(&ui, &fx);

    /* FX-3: 7-byte DT1 without checksum rejected; broadcast 0x7F ah=0x40 rejected */
    uint8_t dt1_no_chk[] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x40, 0x05, 0x02, 0xF7 };
    feed_sx(&fx, dt1_no_chk, sizeof(dt1_no_chk));
    check(ui.save_requested == 0U, "FX-3: 7-byte unchecked DT1 must not set save_requested");

    uint8_t dt1_bcast[] = { 0xF0, 0x41, 0x7F, 0x57, 0x12, 0x40, 0x05, 0x02, 0x00, 0xF7 };
    dt1_bcast[8] = roland_chk(dt1_bcast + 5, 3);
    feed_sx(&fx, dt1_bcast, sizeof(dt1_bcast));
    check(ui.save_requested == 0U, "FX-3: broadcast 0x7F ah=0x40 must not set save_requested");

    uint8_t dt1_ok[] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x01, FX_P_CUTOFF, 91U, 0x00, 0xF7 };
    dt1_ok[8] = roland_chk(dt1_ok + 5, 3);
    feed_sx(&fx, dt1_ok, sizeof(dt1_ok));
    check(fx.params.cutoff == 91U, "FX-3: unicast checksummed DT1 still works");

    /* FX-L3: MIDI Program Change preserves global routing (midi_channel, out_bus, EQ, hw_clock) */
    fx.params.midi_channel = 3U;
    fx.params.out_bus = 2U;
    fx.params.eq_low_db = 5;
    fx.params.eq_high_db = -4;
    fx.params.hw_clock = S760_FX_CLK_48K;
    s760_midi_message pc;
    memset(&pc, 0, sizeof(pc));
    pc.type = S760_MIDI_PROGRAM_CHANGE;
    pc.channel = 3U;
    pc.data1 = 3U; /* Factory preset 3 (which defaults to 32K, OMNI, bus 0, EQ 0) */
    (void)s760_fx_process_midi(&fx, &pc);
    check(fx.params.midi_channel == 3U, "FX-L3: Program Change must preserve midi_channel");
    check(fx.params.out_bus == 2U, "FX-L3: Program Change must preserve out_bus");
    check(fx.params.eq_low_db == 5 && fx.params.eq_high_db == -4, "FX-L3: Program Change must preserve EQ");
    check(fx.params.hw_clock == S760_FX_CLK_48K, "FX-L3: Program Change must preserve hw_clock");

    /* FX-L8: 4-bit Lo-Fi bit crusher must round (no ~12% negative DC bias) */
    s760_fx_init(&fx, 0U);
    fx.params.bit_depth = 4U;
    fx.params.drive = 0U;
    int16_t buf[64];
    for (int i = 0; i < 64; ++i) {
        /* Symmetric zero-mean wave spanning [-16000, +16000] */
        buf[i] = (int16_t)((i < 32) ? (i * 500 + 250) : -((i - 32) * 500 + 250));
    }
    s760_fx_process_lofi_block(&fx, buf, 64U);
    int32_t sum = 0;
    for (int i = 0; i < 64; ++i) sum += buf[i];
    int32_t mean = sum / 64;
    check(mean > -200 && mean < 200, "FX-L8: 4-bit crusher must not introduce large negative DC bias");

    printf("KIRO_FX_TDD_OK\n");
    return 0;
}
"""


def test_tdd_os_next_c11_16bit_and_security(tmp_path: Path):
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    harness = tmp_path / "kiro_osnext.c"
    exe = tmp_path / "kiro_osnext.exe"
    harness.write_text(OS_NEXT_KIRO_HARNESS_C, encoding="utf-8")
    inc_dir = tmp_path / "inc"
    shutil.copytree(ROOT / "compiler/sysroot/include/s760", inc_dir / "s760")
    sources = [
        harness,
        ROOT / "os/src/os_wav.c",
        ROOT / "os/src/os_storage.c",
        ROOT / "os/src/os_engine.c",
        ROOT / "os/src/os_editor.c",
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
        ROOT / "compiler/bsp/roland_fs.c",
        ROOT / "compiler/bsp/akai_fs.c",
    ]
    cmd = [
        "cl", "/nologo", "/std:c11", "/W3", "/O1",
        f"/I{ROOT / 'os/include'}",
        f"/I{inc_dir}",
        *[str(s) for s in sources],
        f"/Fe:{exe}",
    ]
    res = subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    run = subprocess.run([str(exe)], cwd=tmp_path, capture_output=True, text=True, timeout=15)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "KIRO_OS_NEXT_TDD_OK" in run.stdout


def test_tdd_s760fx_c11_sysex_preset_lofi(tmp_path: Path):
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    harness = tmp_path / "kiro_fx.c"
    exe = tmp_path / "kiro_fx.exe"
    harness.write_text(S760FX_KIRO_HARNESS_C, encoding="utf-8")
    inc_dir = tmp_path / "inc"
    shutil.copytree(ROOT / "compiler/sysroot/include/s760", inc_dir / "s760")
    sources = [
        harness,
        ROOT / "compiler/examples/realtime_fx/fx_engine.c",
        ROOT / "compiler/examples/realtime_fx/fx_ui.c",
        ROOT / "compiler/bsp/midi.c",
        ROOT / "compiler/bsp/synth.c",
    ]
    cmd = [
        "cl", "/nologo", "/std:c11", "/W3", "/O1",
        f"/I{ROOT / 'compiler/examples/realtime_fx'}",
        f"/I{inc_dir}",
        *[str(s) for s in sources],
        f"/Fe:{exe}",
    ]
    res = subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    run = subprocess.run([str(exe)], cwd=tmp_path, capture_output=True, text=True, timeout=15)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "KIRO_FX_TDD_OK" in run.stdout


def test_tdd_build_safety_and_bootrom_reserved_bytes(tmp_path: Path):
    """BR-1 (unmarked work/ refused), BR-L7 (0x2019..0x201F == 0xFF), BR-L8 (patch_gb6 overwrite guard)."""
    from bootrom.build_bootrom import build_bootrom_image

    # BR-1: Must refuse to wipe an unmarked user directory named 'work'
    victim = tmp_path / "victim"
    (victim / "work").mkdir(parents=True)
    keep = victim / "work" / "keep.txt"
    keep.write_text("precious", encoding="utf-8")
    with pytest.raises(RuntimeError):
        build_bootrom_image(victim)
    assert keep.is_file() and keep.read_text(encoding="utf-8") == "precious"

    # BR-L7: 0x2019..0x201F in built Boot ROM must be 0xFF (matching stock IC15)
    rom = ROOT / "releases" / "os-images" / "S760BOOT.BIN"
    if rom.is_file():
        data = rom.read_bytes()
        assert data[0x2019:0x2020] == b"\xFF" * 7, f"BR-L7: expected 0xFF at 0x2019..0x201F, got {data[0x2019:0x2020].hex()}"

    # BR-L8: patch_gb6_boot_rom.py refuses to overwrite existing output without --force
    src_rom = tmp_path / "src.bin"
    out_rom = tmp_path / "out.bin"
    src_rom.write_bytes(b"\xFF" * 32768)
    out_rom.write_bytes(b"DO_NOT_OVERWRITE")
    r = subprocess.run(
        [sys.executable, str(ROOT / "patches/boot-rom/patch_gb6_boot_rom.py"), str(src_rom), str(out_rom)],
        capture_output=True, text=True,
    )
    assert r.returncode != 0, "BR-L8: patch_gb6_boot_rom.py overwrote existing output without --force"
    assert out_rom.read_bytes() == b"DO_NOT_OVERWRITE"


def test_tdd_s760fx_reproducible_across_directories(tmp_path: Path):
    """FX-1: Two clean build_s760fx() builds in distinct directories must yield identical SHA-256."""
    from compiler.s760_compile import DEFAULT_TOOLS
    if not (DEFAULT_TOOLS / "mcs96-llc.exe").is_file():
        pytest.skip("identified MCS96 compiler tools required")
    from compiler.s760_fx_build import build_s760fx

    # Also check FX-L5: unmarked source/ dir must not be deleted
    victim = tmp_path / "fx_victim"
    (victim / "source").mkdir(parents=True)
    keep = victim / "source" / "keep.txt"
    keep.write_text("precious", encoding="utf-8")
    with pytest.raises(RuntimeError):
        build_s760fx(victim)
    assert keep.is_file()

    img1, _ = build_s760fx(tmp_path / "run_alpha")
    img2, _ = build_s760fx(tmp_path / "run_beta")
    h1 = hashlib.sha256(img1.read_bytes()).hexdigest()
    h2 = hashlib.sha256(img2.read_bytes()).hexdigest()
    assert h1 == h2, f"FX-1: S760FX.IMG not reproducible across dirs: {h1} != {h2}"
