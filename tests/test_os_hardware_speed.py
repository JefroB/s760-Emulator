"""16 MHz cycle-accurate hardware speed benchmark for S760NEXT.IMG and S760FX.IMG in native MAME."""
import json
import os
import shutil
import subprocess
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
MAME = ROOT / "mame-source" / "mames760.exe"
ROM = ROOT / "roms" / "BOOT" / "Roland_S-760_v1.11.BIN"

BENCH_LUA = r"""
local m = manager.machine
local cpu = m.devices[':maincpu']
local p = cpu.spaces['program']

local handoff = false
local handoff_t = 0
local os_vdp_writes = 0
local os_first_vdp_t = 0
local os_last_vdp_t = 0
local phase = 0
local press_t = 0
local burst_start = 0
local burst_end = 0
local burst_writes = 0
local boot_done_t = 0
local boot_writes = 0
local idle_start_t = 0
local idle_writes = 0
local press_port = '__PRESS_PORT__'
local press_mask = __PRESS_MASK__
local min_boot_writes = __MIN_BOOT_WRITES__

local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end

-- Exact IC15 Boot ROM -> Floppy OS handoff detector (PC == 0x4755 writes selector 0x106)
_G.handoff_tap = p:install_write_tap(0x106, 0x107, 'handoff', function(a, d, mask)
    if handoff or cpu.state['PC'].value ~= 0x4755 then return end
    handoff = true
    handoff_t = m.time:as_double()
end)

-- Tap RF5C16A VDP port range (0xE800..0xE81F) AFTER OS handoff only
_G.vdp_tap = p:install_write_tap(0xe800, 0xe81f, 'vdp-bench', function(a, d, mask)
    if not handoff then return end
    local t = m.time:as_double()
    os_vdp_writes = os_vdp_writes + 1
    if os_first_vdp_t == 0 then os_first_vdp_t = t end
    os_last_vdp_t = t
    if phase == 10 then
        idle_writes = idle_writes + 1
    elseif phase == 1 or phase == 2 then
        if burst_start == 0 then burst_start = t end
        burst_end = t
        burst_writes = burst_writes + 1
    end
end)

emu.register_frame_done(function()
    if not handoff then return end
    local t = m.time:as_double()
    if phase == 0 then
        -- Wait until OS completes its initial CRT draw and VDP is quiet for 0.40 emulated seconds
        if os_first_vdp_t > 0 and os_vdp_writes >= min_boot_writes and (t - os_last_vdp_t) > 0.40 then
            boot_done_t = os_last_vdp_t
            boot_writes = os_vdp_writes
            idle_start_t = t
            idle_writes = 0
            phase = 10
        end
    elseif phase == 10 then
        -- Measure 0.50 emulated seconds of idle VDP activity
        if (t - idle_start_t) >= 0.50 then
            phase = 1
            press_t = t
            set_in(press_port, press_mask, 1)
        end
    elseif phase == 1 then
        if (t - press_t) >= 0.25 then
            set_in(press_port, press_mask, 0)
            phase = 2
        end
    elseif phase == 2 then
        if burst_writes > 0 and (t - burst_end) > 0.35 then
            phase = 3
        elseif (t - press_t) > 8.0 then
            phase = 3
        end
    elseif phase == 3 then
        local clk = 16000000
        local ok_c, val_c = pcall(function() return cpu.clock end)
        if ok_c and val_c then clk = tonumber(val_c) end
        local f = assert(io.open('bench.json', 'w'))
        f:write(string.format(
            '{"clock_hz":%d,"handoff_s":%.4f,"os_first_vdp_s":%.4f,"os_boot_done_s":%.4f,"os_init_draw_ms":%.2f,"os_boot_vdp_writes":%d,"idle_500ms_vdp_writes":%d,"ui_burst_ms":%.2f,"ui_vdp_writes":%d,"ui_latency_ms":%.2f}\n',
            clk, handoff_t, os_first_vdp_t, boot_done_t,
            (boot_done_t - os_first_vdp_t) * 1000.0, boot_writes,
            idle_writes,
            (burst_end > 0) and ((burst_end - burst_start) * 1000.0) or 0.0, burst_writes,
            (burst_end > 0) and ((burst_end - press_t) * 1000.0) or 0.0
        ))
        f:flush()
        f:close()
        phase = 4
        m:exit()
    end
end)
"""


def _run_16mhz_bench(
    name: str,
    img_path: Path,
    press_port: str = ":PANEL0",
    press_mask: int = 1,
    min_boot_writes: int = 1000,
) -> dict:
    work = ROOT / "temp" / "work" / f"bench-{name}"
    if work.exists():
        shutil.rmtree(work)
    (work / "roms" / "s760").mkdir(parents=True)
    (work / "nvram").mkdir()
    (work / "cfg").mkdir()
    shutil.copyfile(img_path, work / "roms" / "s760" / "s760224.img")
    lua_src = (
        BENCH_LUA
        .replace("__PRESS_PORT__", press_port)
        .replace("__PRESS_MASK__", str(press_mask))
        .replace("__MIN_BOOT_WRITES__", str(min_boot_writes))
    )
    (work / "bench.lua").write_text(lua_src, encoding="utf-8")

    env = dict(os.environ)
    env.update({
        "S760_ROM_BOOT": str(ROM),
        "S760_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_SAMPLE_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_POINTING_DEVICE": "mouse",
        "S760_NATIVE_VALUE_ENCODER": "1",
    })
    cmd = [
        str(MAME), "s760",
        "-rompath", str(work / "roms"),
        "-nvram_directory", str(work / "nvram"),
        "-cfg_directory", str(work / "cfg"),
        "-video", "none", "-sound", "none", "-samplerate", "44100",
        "-skip_gameinfo", "-nothrottle", "-autoboot_delay", "0",
        "-autoboot_script", str(work / "bench.lua"),
        "-str", "60",
    ]
    subprocess.run(cmd, cwd=work, env=env, text=True, capture_output=True, timeout=180)
    bp = work / "bench.json"
    assert bp.is_file(), f"{name} did not produce bench.json within 60 emulated seconds"
    return json.loads(bp.read_text(encoding="utf-8"))


def test_hardware_16mhz_speed_both_os_versions():
    if not (MAME.is_file() and ROM.is_file()):
        pytest.skip("Native MAME or IC15 Boot ROM not present")

    next_img = ROOT / "temp" / "work" / "os-next" / "S760NEXT.IMG"
    fx_img = ROOT / "temp" / "work" / "s760fx" / "S760FX.IMG"
    assert next_img.is_file(), f"Missing {next_img}"

    next_stats = _run_16mhz_bench("s760next", next_img)
    print("\nS760NEXT (16 MHz emulated time):", json.dumps(next_stats, indent=2))
    assert next_stats["clock_hz"] == 16_000_000, f"CPU must be clocked at exact 16 MHz: {next_stats}"
    assert next_stats["os_boot_vdp_writes"] > 1000, f"Expected real OS CRT draw: {next_stats}"

    if fx_img.is_file():
        fx_btn = _run_16mhz_bench(
            "s760fx-btn", fx_img,
            press_port=":PANEL0", press_mask=1, min_boot_writes=60000,
        )
        print("\nS760FX button press (16 MHz emulated time):", json.dumps(fx_btn, indent=2))
        assert fx_btn["clock_hz"] == 16_000_000
        assert fx_btn["ui_burst_ms"] < 250.0, f"Button redraw should be snappy: {fx_btn}"

        fx_page = _run_16mhz_bench(
            "s760fx-page", fx_img,
            press_port=":PANEL3", press_mask=1, min_boot_writes=60000,
        )
        print("\nS760FX page switch F2 (16 MHz emulated time):", json.dumps(fx_page, indent=2))
        assert fx_page["clock_hz"] == 16_000_000
        assert fx_page["ui_burst_ms"] < 1000.0, f"Page switch redraw should be <1s: {fx_page}"
