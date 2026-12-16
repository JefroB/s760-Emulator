"""Regression tests for Boot ROM, OS Next, S-760FX, and release artifact review fixes."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASES = ROOT / "releases" / "os-images"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_bootrom_vector_table_and_ccr():
    """S760BOOT.BIN must populate all MCS-96 vectors to boot_vec_trap and preserve CCR=0xFF at 0x2018."""
    rom_path = RELEASES / "S760BOOT.BIN"
    assert rom_path.is_file(), f"Missing {rom_path}"
    data = rom_path.read_bytes()
    assert len(data) == 32768
    assert data[0x2018] == 0xFF, "CCR byte at 0x2018 must be 0xFF"

    bmap = ROOT / "temp" / "work" / "bootrom" / "build-info.json"
    expected_vec = int(json.loads(bmap.read_text(encoding="utf-8"))["vec_trap_addr"], 16) if bmap.is_file() else None

    for off in list(range(0x2000, 0x2018, 2)) + list(range(0x2020, 0x2080, 2)):
        vec = struct.unpack_from("<H", data, off)[0]
        assert vec != 0x0000, f"Zero vector at {hex(off)} would jump to zeroed ROM"
        if expected_vec is not None:
            assert vec == expected_vec, f"Vector at {hex(off)} is {hex(vec)}, expected {hex(expected_vec)}"


def test_release_os_banners_and_readme_hashes():
    """Release OS images must carry distinct real banners (not EXMPLE) and match README SHA-256 hashes."""
    next_img = RELEASES / "S760NEXT.IMG"
    fx_img = RELEASES / "S760FX.IMG"
    boot_bin = RELEASES / "S760BOOT.BIN"
    readme = (RELEASES / "README.md").read_text(encoding="utf-8")

    for p in (next_img, fx_img):
        hdr = p.read_bytes()[:0x60]
        assert hdr[:16] == b"\x00\x00\x00\x00S770 MR25A\x00P", f"Bad IC15 signature in {p.name}"
        assert b"EXMPLE" not in hdr, f"Placeholder EXMPLE banner still present in {p.name}"

    assert b"S-760 OS Next" in next_img.read_bytes()[0x20:0x40]
    assert b"S-760FX" in fx_img.read_bytes()[0x20:0x40]
    assert "156x64" not in readme, "Stale 156x64 LCD dimension still in README.md"

    for artifact in (boot_bin, next_img, fx_img):
        h = _sha256(artifact)
        assert artifact.name in readme, f"{artifact.name} missing from releases/os-images/README.md"
        assert h in readme.lower(), f"README.md SHA-256 mismatch for {artifact.name}: expected {h}"


def test_s760fx_lba2052_metadata_integrity():
    """S760FX.IMG LBA 2052 S76DIAG1 SHA-256 must match the bannered image bytes."""
    from compiler.s760_diagnostic_disk import extract

    fx_img = RELEASES / "S760FX.IMG"
    meta = extract(fx_img)
    assert meta["valid"] is True
    assert meta["format_version"] == 1
    assert len(meta["program_sha256"]) == 64


import shutil
import subprocess
import pytest
from tests.c_line_coverage import get_msvc_env

C_REGRESSION_HARNESS = r"""
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "os_wav.h"
#include "os_gfx.h"
#include "os_engine.h"
#include "os_editor.h"
#include "fx_engine.h"

/* Host stubs for BSP/audio/IRQ symbols referenced by midi.c / os_engine.c / os_editor.c */
int s760_audio_play(s760_media m, uint32_t l, uint32_t r, unsigned n) { (void)m;(void)l;(void)r;(void)n; return S760_OK; }
int s760_audio_stop(s760_media m) { (void)m; return S760_OK; }
int s760_midi_write(s760_device d, uint8_t b, unsigned t) { (void)d;(void)b;(void)t; return S760_OK; }
uint32_t __s760_irq_save(void) { return 0U; }
void __s760_irq_restore(uint32_t f) { (void)f; }
/* This isolated editor link does not include storage; slice naming is covered
 * by the OS Next storage/UI integration harness. */
int os_storage_set_loaded_name(os_storage_ctx *st, uint8_t idx, const char *name) {
    (void)st; (void)idx; (void)name; return S760_OK;
}

static int16_t g_mock_wram[1024];
uint16_t os_cd_scratch_words[1024];
int s760_wave_transfer(s760_media m, unsigned to_wave, uint32_t address, void *p, unsigned bytes, unsigned ticks) {
    (void)m; (void)ticks;
    uint32_t words = bytes / 2U;
    if (address >= OS_WAVE_USER_BASE) address -= OS_WAVE_USER_BASE;
    if (address + words > 1024U) return S760_INVALID;
    if (to_wave) memcpy(&g_mock_wram[address], p, bytes);
    else memcpy(p, &g_mock_wram[address], bytes);
    return S760_OK;
}

/* ---- Mock FAT12 1.44 MB floppy (2880 sectors, 2 FAT copies, 9 sec/FAT) ---- */
static uint8_t g_fat12[2880 * 512];

static int mock_read(void *ctx, uint32_t lba, uint8_t *out) {
    (void)ctx;
    if (lba >= 2880U) return S760_IO;
    memcpy(out, g_fat12 + lba * 512U, 512U);
    return S760_OK;
}

static int mock_write(void *ctx, uint32_t lba, const uint8_t *in) {
    (void)ctx;
    if (lba >= 2880U) return S760_IO;
    memcpy(g_fat12 + lba * 512U, in, 512U);
    return S760_OK;
}

static void build_fat12_floppy(void) {
    memset(g_fat12, 0, sizeof(g_fat12));
    uint8_t *b = g_fat12;
    b[0] = 0xEB; b[1] = 0x3C; b[2] = 0x90;
    b[11] = 0x00; b[12] = 0x02; /* 512 bps */
    b[13] = 1;                  /* 1 spc */
    b[14] = 1; b[15] = 0;       /* 1 reserved */
    b[16] = 2;                  /* 2 FAT copies */
    b[17] = 224; b[18] = 0;     /* 224 root entries (14 sectors) */
    b[19] = 0x40; b[20] = 0x0B; /* 2880 total sectors */
    b[22] = 9; b[23] = 0;       /* 9 sectors per FAT */
    b[510] = 0x55; b[511] = 0xAA;

    /* FAT1 at sector 1, FAT2 at sector 10, Root at sector 19, Data at sector 33 */
    g_fat12[512 + 0] = 0xF0; g_fat12[512 + 1] = 0xFF; g_fat12[512 + 2] = 0xFF;
    g_fat12[10 * 512 + 0] = 0xF0; g_fat12[10 * 512 + 1] = 0xFF; g_fat12[10 * 512 + 2] = 0xFF;

    /* Put a 2-cluster stereo WAV with a 600-byte LIST chunk and unaligned data_offset (mod 4 == 2) */
    /* Clusters 2 -> 3 -> EOF (0xFFF) in FAT12: bytes 3..5 = 0x03, 0xF0, 0xFF */
    g_fat12[512 + 3] = 0x03; g_fat12[512 + 4] = 0xF0; g_fat12[512 + 5] = 0xFF;
    g_fat12[10 * 512 + 3] = 0x03; g_fat12[10 * 512 + 4] = 0xF0; g_fat12[10 * 512 + 5] = 0xFF;

    uint8_t *wav = g_fat12 + 33 * 512; /* cluster 2 (512B) + cluster 3 (512B) = 1024B */
    /* RIFF(12) + fmt(24) + LIST(8 + 602 = 610) + data(8 + 16 = 24) + smpl(8 + 60 = 68) => data_offset = 654 (654 % 4 == 2!) */
    uint32_t list_sz = 602U;
    uint32_t data_sz = 16U; /* 4 stereo 16-bit frames */
    uint32_t smpl_sz = 60U;
    uint32_t file_sz = 12U + 24U + 8U + list_sz + 8U + data_sz + 8U + smpl_sz;
    uint32_t riff_sz = file_sz - 8U;
    memcpy(wav + 0, "RIFF", 4);
    wav[4] = (uint8_t)riff_sz; wav[5] = (uint8_t)(riff_sz >> 8);
    memcpy(wav + 8, "WAVEfmt ", 8);
    wav[16] = 16; wav[20] = 1; wav[22] = 2; /* stereo PCM */
    wav[24] = 0x44; wav[25] = 0xAC;         /* 44100 Hz */
    wav[34] = 16;
    memcpy(wav + 36, "LIST", 4);
    wav[40] = (uint8_t)list_sz; wav[41] = (uint8_t)(list_sz >> 8);
    uint32_t dpos = 36U + 8U + list_sz;
    memcpy(wav + dpos, "data", 4);
    wav[dpos + 4] = (uint8_t)data_sz;
    /* Frame 0: L=1000, R=3000 -> downmix = 2000; Frame 1: L=-2000, R=2000 -> 0 */
    int16_t pcm[8] = { 1000, 3000, -2000, 2000, 4000, 4000, -4000, -4000 };
    memcpy(wav + dpos + 8U, pcm, sizeof(pcm));
    /* Trailing smpl chunk after data: 1 loop from frame 1 to frame 3 */
    uint32_t spos = dpos + 8U + data_sz;
    memcpy(wav + spos, "smpl", 4);
    wav[spos + 4] = (uint8_t)smpl_sz;
    wav[spos + 8U + 28U] = 1U; /* cSampleLoops = 1 */
    wav[spos + 8U + 36U + 8U] = 1U;  /* loop_start = 1 */
    wav[spos + 8U + 36U + 12U] = 3U; /* loop_end = 3 */

    uint8_t *de = g_fat12 + 19 * 512;
    memcpy(de, "STEREO  WAV", 11);
    de[11] = 0x20;
    de[26] = 2; de[27] = 0;
    de[28] = (uint8_t)file_sz; de[29] = (uint8_t)(file_sz >> 8);
}

static int16_t g_streamed[16];
static uint32_t g_stream_n = 0;
static int collect_pcm(void *ctx, const int16_t *s, uint16_t n) {
    (void)ctx;
    for (uint16_t i = 0; i < n && g_stream_n < 16U; ++i) g_streamed[g_stream_n++] = s[i];
    return S760_OK;
}

static uint8_t g_sysex_tx[64];
static unsigned g_sysex_tx_n = 0;
static int collect_sysex(void *user, uint8_t b) {
    (void)user;
    if (g_sysex_tx_n < sizeof(g_sysex_tx)) g_sysex_tx[g_sysex_tx_n++] = b;
    return S760_OK;
}

static void draw_left_clip_cb(os_gfx_ctx *g, void *u) {
    (void)u;
    os_gfx_text_fit(g, 14U, 0U, 40U, "HELLO", 7U);
}

int main(void) {
    /* 1. FAT12 detection, multi-sector LIST chunk, unaligned stereo downmix, and dual-FAT12 write */
    build_fat12_floppy();
    os_fat16_fs fs;
    uint8_t scratch[512];
    assert(os_fat16_open(&fs, mock_read, NULL, 2880U, scratch) == S760_OK);
    assert(fs.fat_type == 12U);
    assert(fs.num_fats == 2U);
    assert(fs.wav_count == 1U);

    os_fat16_file f;
    assert(os_fat16_read_wav_entry(&fs, 0U, &f) == S760_OK);
    os_wav_info wi;
    assert(os_wav_inspect(&fs, &f, &wi) == S760_OK);
    assert(wi.channels == 2U);
    assert(wi.data_offset == 654U);
    assert(wi.frame_count == 4U);
    assert(wi.has_smpl == 1U && wi.loop_start == 1U && wi.loop_end == 3U);

    uint32_t nframes = 0;
    assert(os_wav_stream_pcm(&fs, &f, &wi, collect_pcm, NULL, &nframes) == S760_OK);
    assert(nframes == 4U);
    assert(g_streamed[0] == 2000);
    assert(g_streamed[1] == 0);
    assert(g_streamed[2] == 4000);
    assert(g_streamed[3] == -4000);

    /* Test FAT12 write on cluster 341 (straddles sector boundary 511/512!) updates both FAT copies */
    assert(os_fat_set_entry(&fs, mock_write, NULL, 341U, 0x05A5U) == S760_OK);
    uint16_t rd = 0;
    assert(os_fat_get_entry(&fs, 341U, &rd) == S760_OK && rd == 0x05A5U);
    assert(memcmp(g_fat12 + 512, g_fat12 + 10 * 512, 9 * 512) == 0);
    /* Bad cluster (0xFF7) returns S760_OK with sentinel 0xFFF7U so WAV export skips it */
    assert(os_fat_set_entry(&fs, mock_write, NULL, 342U, 0x0FF7U) == S760_OK);
    assert(os_fat_get_entry(&fs, 342U, &rd) == S760_OK && rd == 0xFFF7U);

    /* 2. os_gfx_text_fit left-clip OOB regression */
    os_gfx_ctx gfx;
    os_gfx_init(&gfx, 200U, 0U, NULL, NULL);
    os_gfx_invalidate(&gfx, 16U, 0U, 48U, 8U);
    os_gfx_present(&gfx, draw_left_clip_cb, NULL);

    /* 3. S-760FX preset clamping (cutoff=255, eq=99, non-NUL name) */
    s760_fx_engine fx;
    s760_fx_init(&fx, 0U);
    s760_fx_preset bad;
    memset(&bad, 0xFF, sizeof(bad));
    s760_fx_apply_loaded_preset(&fx, &bad);
    assert(fx.params.cutoff == 127U);
    assert(fx.params.resonance == 127U);
    assert(fx.params.level == 127U);
    assert(fx.params.eq_low_db >= -12 && fx.params.eq_low_db <= 12);
    assert(fx.params.eq_high_db >= -12 && fx.params.eq_high_db <= 12);
    assert(fx.params.name[16] == '\0');
    assert(fx.smooth_cut15 == 32767U);
    assert(fx.params.tvf_mode <= 2U || fx.params.tvf_mode == S760_TVF_BYPASS);
    assert(fx.params.pan >= -64 && fx.params.pan <= 63);

    /* 3b. S-760FX tvf_mode=50 rejected, pan=-128 clamped, Random LFO advances at lfo_rate=16 */
    memset(&bad, 0, sizeof(bad));
    bad.tvf_mode = 50U;
    bad.pan = -128;
    bad.lfo_wave = S760_LFO_RANDOM;
    bad.lfo_rate = 16U;
    bad.lfo_cut_depth = 63;
    bad.cutoff = 64U;
    s760_fx_apply_loaded_preset(&fx, &bad);
    assert(fx.params.tvf_mode == 0U);
    assert(fx.params.pan == -64);
    s760_fx_hw_frame hw;
    s760_fx_tick(&fx, &hw);
    int16_t first_rnd = hw.lfo_out_15;
    int rnd_changed = 0;
    for (unsigned t = 0; t < 2500U; ++t) {
        s760_fx_tick(&fx, &hw);
        if (hw.lfo_out_15 != first_rnd) { rnd_changed = 1; break; }
    }
    assert(rnd_changed == 1);

    /* 3c. S-760FX SysEx DT1 bad checksum rejected */
    uint8_t bad_fx_sysex[12] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x00, 0x00, 0x00, 0x11, 0x22, 0x7F, 0xF7 };
    s760_midi_message fx_sm;
    memset(&fx_sm, 0, sizeof(fx_sm));
    fx_sm.type = S760_MIDI_SYSEX;
    fx_sm.sysex = bad_fx_sysex;
    fx_sm.sysex_length = sizeof(bad_fx_sysex);
    fx.params.cutoff = 64U;
    s760_fx_process_midi(&fx, &fx_sm);
    assert(fx.params.cutoff == 64U);

    /* 3d. S-760FX repeated Note-On does not leak held_notes; IC30 pan gains scale symmetrically with level */
    s760_fx_init(&fx, 0U);
    fx.params.level = 32U;
    fx.params.pan = 0;
    s760_fx_tick(&fx, &hw);
    assert(hw.gain_left == hw.gain_right && hw.gain_left > 0U && hw.gain_left < 0x7FFU);
    s760_midi_message fn_on = { S760_MIDI_NOTE_ON, 0, 60, 100, 0, 0 };
    s760_midi_message fn_off = { S760_MIDI_NOTE_OFF, 0, 60, 0, 0, 0 };
    s760_fx_process_midi(&fx, &fn_on);
    s760_fx_process_midi(&fx, &fn_on);
    assert(fx.held_notes == 1U);
    s760_fx_process_midi(&fx, &fn_off);
    assert(fx.held_notes == 0U);

    /* 4. OS Next CC 18 EQ bypass toggle & SysEx DT1 dump round-trip */
    os_engine_ctx eng;
    os_engine_init(&eng, 65536U);
    assert(eng.out_eq[1].bypass == 0U);
    os_engine_feed_midi_byte(&eng, 0xB0U, NULL);
    os_engine_feed_midi_byte(&eng, 18U, NULL);
    os_engine_feed_midi_byte(&eng, 1U, NULL);
    assert(eng.out_eq[1].bypass == 1U);

    eng.master_out_level = 99U;
    eng.master_tune_tenths_hz = 4420U;
    eng.parts[0].tvf_cutoff = 77U;
    eng.parts[0].tvf_resonance = 33U;
    g_sysex_tx_n = 0;
    assert(os_engine_send_sysex_dump(&eng, collect_sysex, NULL) == S760_OK);
    os_engine_ctx eng2;
    os_engine_init(&eng2, 65536U);
    for (unsigned i = 0; i < g_sysex_tx_n; ++i) os_engine_feed_midi_byte(&eng2, g_sysex_tx[i], NULL);
    assert(eng2.master_out_level == 99U);
    assert(eng2.master_tune_tenths_hz == 4420U);
    assert(eng2.parts[0].tvf_cutoff == 77U);
    assert(eng2.parts[0].tvf_resonance == 33U);

    /* 4b. OS Next SysEx DT1 bad checksum rejected */
    uint8_t bad_os_sysex[10] = { 0xF0, 0x41, 0x10, 0x57, 0x12, 0x00, 0x00, 99U, 0x7F, 0xF7 };
    eng2.master_out_level = 55U;
    for (unsigned i = 0; i < sizeof(bad_os_sysex); ++i) os_engine_feed_midi_byte(&eng2, bad_os_sysex[i], NULL);
    assert(eng2.master_out_level == 55U);

    /* 4c. OS Next transposed Note-On + Note-Off releases cleanly (0 stuck voices) */
    os_storage_ctx st3;
    memset(&st3, 0, sizeof(st3));
    st3.loaded[0].in_use = 1U;
    st3.loaded[0].wave_word_addr = 16U;
    st3.loaded[0].frame_count = 100U;
    st3.loaded[0].root_key = 60U;
    st3.loaded_count = 1U;
    os_engine_ctx eng3;
    os_engine_init(&eng3, 65536U);
    eng3.parts[0].smt_slots[0] = 0U;
    eng3.parts[0].smt_vel_hi[0] = 127U;
    eng3.parts[0].midi_ch = 0U;
    eng3.parts[0].transpose = 5;
    eng3.parts[0].tva_release = 0U;
    os_engine_feed_midi_byte(&eng3, 0x90U, &st3);
    os_engine_feed_midi_byte(&eng3, 60U, &st3);
    os_engine_feed_midi_byte(&eng3, 100U, &st3);
    assert(eng3.active_voices >= 1U);
    os_engine_feed_midi_byte(&eng3, 0x80U, &st3);
    os_engine_feed_midi_byte(&eng3, 60U, &st3);
    os_engine_feed_midi_byte(&eng3, 0U, &st3);
    assert(eng3.synth.voices[0].tva.stage == S760_ENV_RELEASE || eng3.synth.voices[0].active == 0U);
    for (unsigned t = 0; t < 200U; ++t) os_engine_tick(&eng3);
    assert(eng3.synth.voices[0].active == 0U);

    /* 4d. OS Next MIDI Sustain Pedal (CC64) holds Note-Off until pedal released */
    os_engine_feed_midi_byte(&eng3, 0x90U, &st3);
    os_engine_feed_midi_byte(&eng3, 60U, &st3);
    os_engine_feed_midi_byte(&eng3, 100U, &st3);
    os_engine_feed_midi_byte(&eng3, 0xB0U, &st3);
    os_engine_feed_midi_byte(&eng3, 64U, &st3);
    os_engine_feed_midi_byte(&eng3, 127U, &st3);
    os_engine_feed_midi_byte(&eng3, 0x80U, &st3);
    os_engine_feed_midi_byte(&eng3, 60U, &st3);
    os_engine_feed_midi_byte(&eng3, 0U, &st3);
    assert(eng3.synth.voices[0].active == 1U && eng3.synth.voices[0].tva.stage != S760_ENV_RELEASE);
    os_engine_feed_midi_byte(&eng3, 0xB0U, &st3);
    os_engine_feed_midi_byte(&eng3, 64U, &st3);
    os_engine_feed_midi_byte(&eng3, 0U, &st3);
    assert(eng3.synth.voices[0].tva.stage == S760_ENV_RELEASE);
    for (unsigned t = 0; t < 200U; ++t) os_engine_tick(&eng3);
    assert(eng3.synth.voices[0].active == 0U);

    /* 4e. OS Next CC79=0 & CC82=0 clamp to -63 (not -64) so Note-On still triggers cleanly */
    os_engine_feed_midi_byte(&eng3, 0xB0U, &st3);
    os_engine_feed_midi_byte(&eng3, 79U, &st3);
    os_engine_feed_midi_byte(&eng3, 0U, &st3);
    os_engine_feed_midi_byte(&eng3, 0xB0U, &st3);
    os_engine_feed_midi_byte(&eng3, 82U, &st3);
    os_engine_feed_midi_byte(&eng3, 0U, &st3);
    assert(eng3.parts[0].tvf_env_depth == -63 && eng3.parts[0].lfo_tvf_depth == -63);
    os_engine_feed_midi_byte(&eng3, 0x90U, &st3);
    os_engine_feed_midi_byte(&eng3, 60U, &st3);
    os_engine_feed_midi_byte(&eng3, 100U, &st3);
    assert(eng3.active_voices >= 1U);

    /* 5. OS Next defrag on stereo/sliced sample moves exact 256-word block without clobbering neighbor */
    os_storage_ctx st4;
    memset(&st4, 0, sizeof(st4));
    st4.media = (s760_media)1;
    st4.media_open = 1U;
    memset(g_mock_wram, 0, sizeof(g_mock_wram));
    for (int i = 0; i < 256; ++i) g_mock_wram[256 + i] = (int16_t)(1000 + i);
    for (int i = 0; i < 64; ++i) g_mock_wram[512 + i] = (int16_t)(2000 + i);
    st4.loaded[0].in_use = 1U;
    st4.loaded[0].wave_word_addr = OS_WAVE_USER_BASE + 256U;
    st4.loaded[0].sample_start = 200U;
    st4.loaded[0].frame_count = 128U;
    st4.loaded[0].is_stereo = 1U; /* 256 words total, NOT (200+128)*2=656! */
    st4.loaded[1].in_use = 1U;
    st4.loaded[1].wave_word_addr = OS_WAVE_USER_BASE + 512U;
    st4.loaded[1].sample_start = 0U;
    st4.loaded[1].frame_count = 64U;
    st4.loaded[1].is_stereo = 0U;
    st4.loaded_count = 2U;
    assert(os_editor_defrag_wave_ram(&st4) == S760_OK);
    assert(st4.loaded[0].wave_word_addr == OS_WAVE_USER_BASE);
    assert(st4.loaded[1].wave_word_addr == OS_WAVE_USER_BASE + 256U);
    for (int i = 0; i < 256; ++i) assert(g_mock_wram[i] == (int16_t)(1000 + i));
    for (int i = 0; i < 64; ++i) assert(g_mock_wram[256 + i] == (int16_t)(2000 + i));

    /* 5b. OS Next rate_convert invalidates CD sector cache; time_stretch clears is_stereo & shifts loop */
    os_editor_ctx ed4;
    os_editor_init(&ed4);
    st4.cached_cd_valid = 1U;
    assert(os_editor_rate_convert(&ed4, &st4, 1U, 2U) == S760_OK);
    assert(st4.cached_cd_valid == 0U);
    st4.loaded[0].sample_start = 16U;
    st4.loaded[0].frame_count = 64U;
    st4.loaded[0].loop_start = 24U;
    st4.loaded[0].loop_end = 48U;
    st4.loaded[0].is_stereo = 1U;
    st4.cached_cd_valid = 1U;
    st4.next_wave_word = OS_WAVE_USER_BASE + 512U;
    st4.wave_words_cap = OS_WAVE_USER_BASE + 1024U;
    assert(os_editor_time_stretch(&ed4, &st4, 0U, 100U) == S760_OK);
    assert(st4.cached_cd_valid == 0U);
    assert(st4.loaded[0].is_stereo == 0U);
    assert(st4.loaded[0].loop_start == 8U && st4.loaded[0].loop_end == 32U);

    printf("REVIEW_FIXES_C_REGRESSION_OK\n");
    return 0;
}
"""


def test_c_review_fixes_regression(tmp_path: Path):
    """Compile and execute C11 regression checks for FAT12, WAV, GFX clip, FX clamping, and SysEx."""
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    harness = tmp_path / "harness.c"
    exe = tmp_path / "harness.exe"
    harness.write_text(C_REGRESSION_HARNESS, encoding="utf-8")
    srcs = [
        str(harness),
        str(ROOT / "os/src/os_wav.c"),
        str(ROOT / "os/src/os_gfx.c"),
        str(ROOT / "os/src/os_engine.c"),
        str(ROOT / "os/src/os_editor.c"),
        str(ROOT / "compiler/examples/realtime_fx/fx_engine.c"),
        str(ROOT / "compiler/bsp/midi.c"),
        str(ROOT / "compiler/bsp/synth.c"),
    ]
    inc_dir = tmp_path / "inc"
    shutil.copytree(ROOT / "compiler/sysroot/include/s760", inc_dir / "s760")
    cmd = [
        "cl", "/nologo", "/std:c11", "/W3", "/O2",
        f"/I{ROOT / 'os/include'}",
        f"/I{inc_dir}",
        f"/I{ROOT / 'compiler/examples/realtime_fx'}",
        *srcs,
        f"/Fe:{exe}",
    ]
    res = subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert res.returncode == 0, f"Compile failed:\n{res.stdout}\n{res.stderr}"
    run = subprocess.run([str(exe)], cwd=tmp_path, capture_output=True, text=True)
    assert run.returncode == 0, f"Harness failed:\n{run.stdout}\n{run.stderr}"
    assert "REVIEW_FIXES_C_REGRESSION_OK" in run.stdout
