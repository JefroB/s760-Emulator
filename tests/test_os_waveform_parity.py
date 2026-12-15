"""Host reducer and native display checks for the OS Next waveform envelope."""

import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _impulse_floppy(tmp_path: Path):
    fixture = runpy.run_path(str(ROOT / "docs/investigations/waveform-442/make_impulse_fixtures.py"))
    sample_spec = tmp_path / "impulse-spec.json"
    sample_spec.write_text(json.dumps(fixture["make_spec"](28000)), encoding="utf-8")
    floppy = tmp_path / "IMPULSES.IMG"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/build_sample_disk.py"),
         "--spec", str(sample_spec), "--out", str(floppy)],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    return floppy, fixture["POSITIONS"]

HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "os_waveform.h"

static uint16_t table[OS_WAVE_COLS];
static uint16_t next_column;
static int errors;

static void collect(void *unused, uint16_t first, const uint16_t *pairs, uint8_t count) {
    (void)unused;
    if (first != next_column || count > 8U || first + count > OS_WAVE_COLS) ++errors;
    memcpy(table + first, pairs, (size_t)count * sizeof(uint16_t));
    next_column = (uint16_t)(first + count);
}

static int check(int condition, const char *message) {
    if (!condition) { fprintf(stderr, "%s\n", message); return 0; }
    return 1;
}

int main(void) {
    static int16_t pcm[4096];
    static const uint16_t positions[8] = {53,411,977,1501,2089,2737,3359,3907};
    os_waveform_builder b;
    for (unsigned i = 0; i < 8U; ++i) pcm[positions[i]] = (i & 1U) ? -28000 : 28000;
    os_waveform_begin(&b, 4096U, collect, 0);
    for (unsigned pos = 0; pos < 4096U; pos += 256U) os_waveform_feed(&b, pcm + pos, 256U);
    os_waveform_finish(&b);
    if (!check(next_column == 288U && !errors && b.peak_abs == 28000U, "complete envelope")) return 1;
    for (unsigned i = 0; i < 8U; ++i) {
        unsigned col = ((unsigned)positions[i] * 288U) / 4096U;
        int8_t lo = (int8_t)(table[col] & 0xffU);
        int8_t hi = (int8_t)(table[col] >> 8);
        if (!check((i & 1U) ? (lo <= -109) : (hi >= 109), "one-word impulse lost")) return 2;
    }
    if (!check(table[20] == 0U, "silent bin")) return 3;

    memset(table, 0, sizeof(table)); next_column = 0U; errors = 0;
    pcm[0] = -32768;
    os_waveform_begin(&b, 1U, collect, 0);
    os_waveform_feed(&b, pcm, 1U);
    os_waveform_finish(&b);
    if (!check(next_column == 288U && !errors && b.peak_abs == 32768U &&
               (int8_t)(table[0] & 0xffU) == -128 && table[1] == 0U, "short negative sample")) return 4;

    memset(table, 0, sizeof(table)); next_column = 0U;
    os_waveform_begin(&b, 16777216UL, collect, 0);
    if (!check(b.quotient == 58254U && b.remainder == 64U, "32 MB boundary arithmetic")) return 5;

    memset(table, 0, sizeof(table)); next_column = 0U;
    pcm[0] = 1000;
    os_waveform_begin(&b, 1U, collect, 0);
    os_waveform_feed(&b, pcm, 1U); os_waveform_finish(&b);
    if (!check((int8_t)(table[0] >> 8) == 3 && (3 * 32 / 128) == 0, "fixed quiet scale")) return 6;

    /* For 289 source words, the first bin contains words 0 and 1. A floor
     * boundary assigns word 1 to the next bin and shifts isolated peaks. */
    memset(pcm, 0, sizeof(pcm));
    memset(table, 0, sizeof(table)); next_column = 0U; errors = 0;
    pcm[1] = 28000;
    os_waveform_begin(&b, 289U, collect, 0);
    os_waveform_feed(&b, pcm, 144U);
    os_waveform_feed(&b, pcm + 144U, 145U);
    os_waveform_finish(&b);
    if (!check(next_column == 288U && !errors &&
               (int8_t)(table[0] >> 8) >= 109 && table[1] == 0U,
               "289-word first-bin boundary")) return 7;

    /* Exercise every boundary across a range of uneven source lengths, with
     * chunking down to one word, against the independent index formula. */
    for (uint32_t total = 1U; total <= 1000U; ++total) {
        os_waveform_begin(&b, total, 0, 0);
        for (uint32_t pos = 0U; pos < total; ++pos) {
            os_waveform_feed(&b, pcm, 1U);
            if (!check(b.column == (uint16_t)((pos * OS_WAVE_COLS) / total),
                       "source-to-column mapping")) return 8;
        }
    }
    puts("OS_WAVEFORM_PARITY_OK");
    return 0;
}
'''


def test_streaming_peak_envelope(tmp_path: Path):
    cl = shutil.which("cl")
    if not cl:
        pytest.skip("MSVC cl.exe not found")
    setup = Path(cl).parents[7] / "Common7/Tools/VsDevCmd.bat"
    init = subprocess.run(
        f'cmd /d /c call "{setup}" -no_logo -arch=x64 >nul && set',
        text=True, capture_output=True, check=True,
    )
    env = dict(line.split("=", 1) for line in init.stdout.splitlines()
               if "=" in line and not line.startswith("="))
    source = tmp_path / "waveform.c"
    source.write_text(HARNESS, encoding="utf-8")
    exe = tmp_path / "waveform.exe"
    compile_result = subprocess.run(
        [cl, "/nologo", "/std:c11", "/O2", f"/I{ROOT / 'os/include'}",
         str(source), f"/Fe:{exe}"], cwd=tmp_path, env=env,
        text=True, capture_output=True,
    )
    assert compile_result.returncode == 0, compile_result.stdout + compile_result.stderr
    run = subprocess.run([str(exe)], cwd=tmp_path, text=True, capture_output=True)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "OS_WAVEFORM_PARITY_OK" in run.stdout


def test_native_impulse_waveform_keeps_eight_spikes(tmp_path: Path, os_next_firmware):
    """Load the original-OS comparison fixture through the normal OS Next panel path."""
    from compiler.s760_startup_probe import run_fixture

    image, symbols = os_next_firmware
    floppy, positions = _impulse_floppy(tmp_path)
    native = tmp_path / "native"
    observer = tmp_path / "phase4-scsi.lua"
    observer.write_text((ROOT / "os/phase4_observer.lua").read_text(encoding="utf-8") + r'''
local max_scsi_pio_bytes = 0
local prior_scsi_pio_bytes = 0
_G.scsi_pio_tap = p:install_write_tap(s.__s760_scsi_bytes,
    s.__s760_scsi_bytes + 1, 'scsi-pio-bytes', function(a, d, mask)
    -- PIO increments the counter one byte at a time. The C caller also
    -- publishes the cumulative transfer total after each bounded call.
    if d == prior_scsi_pio_bytes + 1 and d > max_scsi_pio_bytes then
        max_scsi_pio_bytes = d
    end
    prior_scsi_pio_bytes = d
end)
local prior_finish = peripheral_finish
function peripheral_finish()
    prior_finish()
    local f = assert(io.open('scsi-pio.json', 'w'))
    f:write(string.format('{"max_bytes":%d}', max_scsi_pio_bytes))
    f:close()
end
''', encoding="utf-8")
    run_fixture(
        image, symbols, native,
        arrays={"os_boot_stage": 1, "os_last_error": 1, "os_active_screen": 1,
                "os_frame_count": 2, "os_ed_loaded": 1, "os_ed_peak": 1,
                "os_ed_slices": 1, "__s760_scsi_bytes": 1},
        observer_extension=observer,
        scsi_media={"HD0.img": floppy},
        environment={"S760_POINTING_DEVICE": "mouse", "S760_NATIVE_VALUE_ENCODER": "1"},
        max_frames=4800,
    )
    stats = json.loads((native / "os-phase4.json").read_text(encoding="utf-8"))
    scsi = json.loads((native / "scsi-pio.json").read_text(encoding="utf-8"))
    assert (stats["stage"], stats["err"], stats["screen"], stats["loaded"], stats["peak"]) == (4, 0, 3, 1, 28000)
    assert scsi["max_bytes"] <= 8, scsi
    assert (stats["crt_w"], stats["crt_h"]) == (640, 240)
    bgra = (native / "crt-phase4-sample.bgra").read_bytes()
    assert len(bgra) == 640 * 240 * 4

    def white_near(x: int, y: int) -> bool:
        for px in range(x - 3, x + 4):
            b, g, r, _ = bgra[4 * (y * 640 + px):4 * (y * 640 + px) + 4]
            if min(r, g, b) > 180:
                return True
        return False

    for index, position in enumerate(positions):
        expected_x = 2 * (16 + position * 287 // 4608)
        assert white_near(expected_x, 60 if index % 2 == 0 else 95), (index, position, expected_x)


def test_native_midi_receives_during_waveform_load(tmp_path: Path, os_next_firmware):
    """A 40-message CC burst overlapping sample transfer must arrive intact."""
    from compiler.s760_startup_probe import run_fixture

    image, symbols = os_next_firmware
    floppy, _ = _impulse_floppy(tmp_path)
    observer = tmp_path / "phase4-midi.lua"
    lua = (ROOT / "os/phase4_observer.lua").read_text(encoding="utf-8")
    assert "local released = 0" in lua
    lua = lua.replace("local released = 0",
                      "local phase1_frames = 0\nlocal midi_sent = false\nlocal released = 0", 1)
    marker = "    if finished or os_stage < 4 then return end"
    assert marker in lua
    lua = lua.replace(marker, marker + "\n" +
        "    if phase == 1 and not midi_sent then\n" +
        "        phase1_frames = phase1_frames + 1\n" +
        "        if phase1_frames == 15 then\n" +
        "            assert(emu.midi_send(':midiin'," +
        " string.rep(string.char(0xb0,7,100),40)))\n" +
        "            midi_sent = true\n" +
        "        end\n" +
        "    end", 1)
    lua += r'''
local prior_finish = peripheral_finish
function peripheral_finish()
    prior_finish()
    local f = assert(io.open('midi-load.json', 'w'))
    f:write(string.format('{"sent":%s,"phase1_frames":%d,"midi_rx":%d,"ring_drops":%d}',
        tostring(midi_sent), phase1_frames,
        p:read_u16(s.os_midi_rx_count), p:read_u16(s.os_midi_dbg+6)))
    f:close()
end
'''
    observer.write_text(lua, encoding="utf-8")
    native = tmp_path / "native-midi"
    run_fixture(
        image, symbols, native,
        arrays={"os_boot_stage": 1, "os_last_error": 1, "os_active_screen": 1,
                "os_frame_count": 2, "os_ed_loaded": 1, "os_ed_peak": 1,
                "os_ed_slices": 1, "os_midi_dbg": 6, "os_midi_rx_count": 1},
        observer_extension=observer,
        scsi_media={"HD0.img": floppy},
        environment={"S760_IC4_MIDI_EXPERIMENT": "1",
                     "S760_POINTING_DEVICE": "mouse",
                     "S760_NATIVE_VALUE_ENCODER": "1"},
        max_frames=4800,
    )
    stats = json.loads((native / "os-phase4.json").read_text(encoding="utf-8"))
    midi = json.loads((native / "midi-load.json").read_text(encoding="utf-8"))
    assert stats["loaded"] == 1 and stats["peak"] == 28000, stats
    assert midi == {"sent": True, "phase1_frames": 15,
                    "midi_rx": 40, "ring_drops": 0}, midi
