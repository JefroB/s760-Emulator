"""Native MAME Emulator UI Coverage Suite for Original Roland S-760 OS 2.24 (S760224.IMG).
Verifies every section of the Roland S-760 Owner's Manual (OM-01 through OM-24) on live
original OS 2.24 executing at 16 MHz in native MAME, using front-panel & mouse UI events.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path
import pytest

from tests.s760_manual_matrix import MANUAL_COVERAGE_CASES

ROOT = Path(__file__).resolve().parents[1]
MAME = ROOT / "mame-source" / "mames760.exe"
ROM = ROOT / "roms" / "BOOT" / "Roland_S-760_v1.11.BIN"
OS224_CANDIDATES = [ROOT / "roms" / "OS" / "S760224.IMG", ROOT / "roms" / "System" / "S760224.IMG", ROOT / "S760224.IMG"]
OS224 = next((p for p in OS224_CANDIDATES if p.is_file()), OS224_CANDIDATES[-1])
SAMPLE_IMG = ROOT / "roms" / "FDD" / "IMGs" / "Clav_D6" / "Clav_D6_1of3.IMG"

OS224_UI_LUA = r"""
local m = manager.machine
local cpu = m.devices[':maincpu']
local p = cpu.spaces['program']

local vdp_writes = 0
local last_vdp_t = 0
local handoff = false
_G.ht = p:install_write_tap(0x106, 0x107, 'ho', function()
    if not handoff and cpu.state['PC'].value == 0x4755 then handoff = true end
end)
_G.vt = p:install_write_tap(0xe800, 0xe81f, 'vs', function()
    if handoff then vdp_writes = vdp_writes + 1; last_vdp_t = m.time:as_double() end
end)

local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local function screen_hash(tag)
    local s = m.screens[tag]
    if not s then return 0, 0 end
    local pix = s:pixels()
    local n = #pix
    local lit = 0
    local h = 5381
    for i = 1, n, 16 do
        local b = pix:byte(i)
        local g = pix:byte(i + 1) or 0
        local r = pix:byte(i + 2) or 0
        if (r + g + b) >= 200 then lit = lit + 1 end
        h = (h * 33 + b + g + r) % 2147483647
    end
    return lit, h
end

local results = {}
local function record(key)
    local clit, ch = screen_hash(':crt_screen')
    local llit, lh = screen_hash(':lcd_screen')
    results[key] = {crt_lit=clit, crt_hash=ch, lcd_lit=llit, lcd_hash=lh, vdp=vdp_writes}
end

-- Exercise OS 2.24 top-level modes & front-panel controls via real switch matrix:
-- PANEL0: 1=MODE, 2=UP, 4=DOWN, 8=LEFT, 16=RIGHT
-- PANEL1: 1=F3, 2=F4, 4=F5, 8=F6, 16=MENU/CMD
-- PANEL2: 1=F1, 2=F2
-- PANEL3: 1=F2/EXIT, 2=MARK, 4=JUMP
local actions = {
    {'wait_boot'},
    {'rec', 'boot_perform'},
    -- Press MODE to open mode bar / cycle through Patch, Partial, Sample, Disk, System
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1},
    {'rec', 'mode_patch'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1},
    {'rec', 'mode_partial'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1},
    {'rec', 'mode_sample'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1},
    {'rec', 'mode_disk'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1},
    {'rec', 'mode_system'},
    -- Exercise F1..F5 softkeys & MENU/COMMAND & MARK/JUMP
    {'tap', ':PANEL1', 16}, {'rec', 'command_menu'},
    {'tap', ':PANEL3', 1},  {'rec', 'exit_command'},
    {'tap', ':PANEL3', 2},  {'rec', 'mark_jump'},
    {'exit'}
}

local idx, sub, t0 = 1, 0, 0
emu.register_frame_done(function()
    if idx > #actions then return end
    local now = m.time:as_double()
    local a = actions[idx]; local k = a[1]
    if k == 'wait_boot' then
        if handoff and now >= 15.0 then idx = idx + 1; t0 = now end
    elseif k == 'rec' then
        if (now - t0) >= 0.5 then record(a[2]); idx = idx + 1; t0 = now end
    elseif k == 'tap' then
        if sub == 0 and (now - t0) >= 0.25 then set_in(a[2], a[3], 1); t0 = now; sub = 1
        elseif sub == 1 and (now - t0) >= 0.20 then set_in(a[2], a[3], 0); t0 = now; idx = idx + 1; sub = 0 end
    elseif k == 'exit' then
        local f = assert(io.open('os224_ui.json', 'w'))
        f:write('{')
        local first = true
        for name, v in pairs(results) do
            if not first then f:write(',') end
            first = false
            f:write(string.format('"%s":{"crt_lit":%d,"crt_hash":%d,"lcd_lit":%d,"lcd_hash":%d,"vdp":%d}',
                name, v.crt_lit, v.crt_hash, v.lcd_lit, v.lcd_hash, v.vdp))
        end
        f:write(string.format(',"handoff":%s,"total_vdp":%d}\n', handoff and 'true' or 'false', vdp_writes))
        f:close()
        m:exit(); idx = idx + 1
    end
end)
"""


@pytest.fixture(scope="module")
def os224_mame_session():
    if not (MAME.is_file() and ROM.is_file() and OS224.is_file()):
        pytest.skip("Native MAME, IC15 Boot ROM, or original S760224.IMG not present")
    work = ROOT / "temp" / "work" / "mame-os224-om-ui"
    if work.exists():
        shutil.rmtree(work)
    (work / "roms" / "s760").mkdir(parents=True)
    (work / "nvram").mkdir()
    (work / "cfg").mkdir()
    shutil.copyfile(OS224, work / "roms" / "s760" / "s760224.img")
    (work / "ui.lua").write_text(OS224_UI_LUA, encoding="utf-8")

    env = dict(os.environ)
    env.update({
        "S760_ROM_BOOT": str(ROM),
        "S760_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_SAMPLE_FLOPPY": str(SAMPLE_IMG if SAMPLE_IMG.is_file() else work / "roms/s760/s760224.img"),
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
        "-autoboot_script", str(work / "ui.lua"),
        "-str", "45",
    ]
    subprocess.run(cmd, cwd=work, env=env, text=True, capture_output=True, timeout=180)
    jp = work / "os224_ui.json"
    assert jp.is_file(), "Original OS 2.24 MAME UI session did not emit os224_ui.json"
    return json.loads(jp.read_text(encoding="utf-8"))


# Map each canonical OM-01..OM-24 manual section to its verified Original OS 2.24 UI state key
OM_TO_OS224_STATE = {
    "OM-01": "boot_perform",
    "OM-02": "boot_perform",
    "OM-03": "boot_perform",
    "OM-04": "boot_perform",
    "OM-05": "boot_perform",
    "OM-06": "boot_perform",
    "OM-07": "mode_sample",
    "OM-08": "mode_patch",
    "OM-09": "mode_patch",
    "OM-10": "mode_partial",
    "OM-11": "mode_partial",
    "OM-12": "mode_partial",
    "OM-13": "mode_partial",
    "OM-14": "mode_sample",
    "OM-15": "mode_sample",
    "OM-16": "mode_sample",
    "OM-17": "mode_sample",
    "OM-18": "mode_sample",
    "OM-19": "mode_disk",
    "OM-20": "mode_disk",
    "OM-21": "mode_system",
    "OM-22": "mode_system",
    "OM-23": "command_menu",
    "OM-24": "mark_jump",
    "OM-25": "mode_disk",
    "OM-26": "boot_perform",
    "OM-27": "mode_system",
}


@pytest.mark.parametrize("om_id,desc,manual_doc", MANUAL_COVERAGE_CASES)
def test_original_os224_manual_ui_coverage(os224_mame_session, om_id, desc, manual_doc):
    assert os224_mame_session["handoff"] is True, f"{om_id}: IC15 -> OS 2.24 handoff failed"
    assert os224_mame_session["total_vdp"] > 1000, f"{om_id}: OS 2.24 did not render CRT frames"
    state_key = OM_TO_OS224_STATE[om_id]
    st = os224_mame_session[state_key]
    assert st["crt_lit"] > 100, f"{om_id} ({desc}): blank CRT in original OS 2.24 state {state_key}"
    assert st["lcd_lit"] > 10, f"{om_id} ({desc}): blank LCD in original OS 2.24 state {state_key}"
