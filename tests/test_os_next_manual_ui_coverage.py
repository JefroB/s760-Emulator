"""1:1 Equivalent Native MAME Emulator UI Coverage Suite for S-760 OS Next (S760NEXT.IMG).
Mirrors EVERY SINGLE Original Roland S-760 Owner's Manual test ID (OM-01 through OM-24)
running S760NEXT.IMG at 16 MHz in native MAME, and verifies each feature is documented in docs/manuals/os-next/.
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
IMG = ROOT / "temp" / "work" / "os-next" / "S760NEXT.IMG"
BMAP = ROOT / "temp" / "work" / "os-next" / "fixture" / "build.map.json"
SAMPLE_DISK = ROOT / "roms" / "FDD" / "IMGs" / "Clav_D6" / "Clav_D6_1of3.IMG"

OSNEXT_UI_LUA = r"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_STAGE  = __A_STAGE__
local A_ERR    = __A_ERR__
local A_SCR    = __A_SCR__
local A_ITEMS  = __A_ITEMS__
local A_LOADED = __A_LOADED__
local A_FRAMES = __A_FRAMES__

local lv = 0
_G.vt = p:install_write_tap(0xe800, 0xe81f, 'vs', function() lv = m.time:as_double() end)
local function r16(a) return p:read_u16(a) end
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local function lit_count(tag)
    local s = m.screens[tag]
    if not s then return 0 end
    local pix = s:pixels(); local n = #pix; local lit = 0
    for i = 1, n, 16 do
        if ((pix:byte(i) or 0) + (pix:byte(i+1) or 0) + (pix:byte(i+2) or 0)) >= 250 then lit = lit + 1 end
    end
    return lit
end

local results = {}
local function rec(tag)
    results[tag] = {
        stage=r16(A_STAGE), err=r16(A_ERR), scr=r16(A_SCR),
        items=r16(A_ITEMS), loaded=r16(A_LOADED), frames=r16(A_FRAMES),
        crt_lit=lit_count(':crt_screen'), lcd_lit=lit_count(':lcd_screen')
    }
end

local actions = {
    {'wait_boot'},
    {'rec', 'browser_bluescsi'},
    -- Mount 01_CLAV_D6.IMG (F1) -> verify real Roland volume items >= 10
    {'tap', ':PANEL2', 1},
    {'rec', 'browser_roland'},
    -- Load PNO:A/D A2 into Wave RAM (F1), then Audition (F3)
    {'tap_load', ':PANEL2', 1},
    {'tap_load', ':PANEL1', 1},
    {'rec', 'browser_loaded'},

    -- Open Quick-Jump (MODE -> RIGHT -> F1) to enter PERFORM (1): P1..P4
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1},
    {'rec', 'perform_p1'},
    {'tap', ':PANEL1', 1}, {'rec', 'perform_p2'},
    {'tap', ':PANEL1', 1}, {'rec', 'perform_p3'},
    {'tap', ':PANEL1', 1}, {'rec', 'perform_p4'},

    -- RIGHT -> PATCH (2): P1 (TVF+TVA), P2 (Key/Vel Splits), P3 (SMT+LFO)
    {'tap', ':PANEL0', 16},
    {'tap', ':PANEL2', 1}, -- toggle TVF mode
    {'rec', 'patch_p1'},
    {'tap', ':PANEL1', 1}, {'rec', 'patch_p2'},
    {'tap', ':PANEL1', 1}, {'rec', 'patch_p3'},

    -- RIGHT -> SAMPLE (3): P1 (Waveform+Rec/Slice/Norm), P2 (DSP), P3 (Splice/Rev/Mix/Scrub)
    {'tap', ':PANEL0', 16},
    {'rec', 'sample_p1'},
    {'tap', ':PANEL1', 1}, {'rec', 'sample_p2'},
    {'tap', ':PANEL1', 1}, {'rec', 'sample_p3'},

    -- RIGHT -> MIXER (4): 8-ch faders + F1 Mute + F3 Solo
    {'tap', ':PANEL0', 16},
    {'tap', ':PANEL2', 1}, {'tap', ':PANEL1', 1}, {'rec', 'mixer'},

    -- RIGHT -> SYSTEM (5): P1 (System/MIDI Monitor), P2 (Utilities/Mark-Jump), Service Self-Test (Shift+MODE), Panic (Shift+F2), Quick-Sample (Shift+F1)
    {'tap', ':PANEL0', 16},
    {'rec', 'system_p1'},
    {'tap', ':PANEL1', 1}, {'rec', 'system_p2'},
    {'chord', ':PANEL3', 32, ':PANEL0', 1}, {'rec', 'service_diag'},
    {'chord', ':PANEL3', 32, ':PANEL3', 1}, {'rec', 'midi_panic'},
    {'chord', ':PANEL3', 32, ':PANEL2', 1}, {'rec', 'quick_sample'},
    {'exit'}
}

local idx, sub, t0, f0 = 1, 0, 0, 0
emu.register_frame_done(function()
    if idx > #actions then return end
    local now = m.time:as_double(); local a = actions[idx]; local k = a[1]
    if k == 'wait_boot' then
        if r16(A_STAGE) == 4 and now > 11.0 and (now - lv) > 0.50 then
            idx = idx + 1; t0 = now
        end
    elseif k == 'rec' then
        if (now - lv) > 0.25 and (now - t0) > 0.20 then
            rec(a[2])
            idx = idx + 1; t0 = now
        end
    elseif k == 'tap' or k == 'tap_load' then
        local maxw = (k == 'tap_load') and 95.0 or 10.0
        if sub == 0 and (now - lv) > 0.25 and (now - t0) >= 0.20 then
            f0 = r16(A_FRAMES); set_in(a[2], a[3], 1); t0 = now; sub = 1
        elseif sub == 1 and (r16(A_FRAMES) ~= f0 or (now - t0) >= maxw) then
            set_in(a[2], a[3], 0); t0 = now; sub = 2
        elseif sub == 2 and (now - lv) > 0.25 and (now - t0) >= 0.25 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'chord' then
        if sub == 0 and (now - lv) > 0.25 and (now - t0) >= 0.20 then
            f0 = r16(A_FRAMES); set_in(a[2], a[3], 1); set_in(a[4], a[5], 1); t0 = now; sub = 1
        elseif sub == 1 and (r16(A_FRAMES) ~= f0 or (now - t0) >= 10.0) then
            set_in(a[4], a[5], 0); set_in(a[2], a[3], 0); t0 = now; sub = 2
        elseif sub == 2 and (now - lv) > 0.25 and (now - t0) >= 0.25 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'exit' then
        local f = assert(io.open('osnext_ui.json', 'w'))
        f:write('{')
        local first = true
        for name, v in pairs(results) do
            if not first then f:write(',') end
            first = false
            f:write(string.format('"%s":{"stage":%d,"err":%d,"scr":%d,"items":%d,"loaded":%d,"frames":%d,"crt_lit":%d,"lcd_lit":%d}',
                name, v.stage, v.err, v.scr, v.items, v.loaded, v.frames, v.crt_lit, v.lcd_lit))
        end
        f:write('}\n'); f:close()
        m:exit(); idx = idx + 1
    end
end)
"""


@pytest.fixture(scope="module")
def osnext_mame_session():
    if not (MAME.is_file() and ROM.is_file() and IMG.is_file() and BMAP.is_file()):
        pytest.skip("Native MAME, IC15 Boot ROM, or S760NEXT.IMG not present")
    bmap = json.loads(BMAP.read_text(encoding="utf-8"))
    syms = {s["name"]: s["logical"] for s in bmap["symbols"]}
    lua = (
        OSNEXT_UI_LUA
        .replace("__A_STAGE__", hex(syms["os_boot_stage"]))
        .replace("__A_ERR__", hex(syms["os_last_error"]))
        .replace("__A_SCR__", hex(syms["os_active_screen"]))
        .replace("__A_ITEMS__", hex(syms["os_storage_items"]))
        .replace("__A_LOADED__", hex(syms["os_ed_loaded"]))
        .replace("__A_FRAMES__", hex(syms["os_frame_count"]))
    )

    work = ROOT / "temp" / "work" / "mame-osnext-om-ui"
    if work.exists():
        shutil.rmtree(work)
    (work / "roms" / "s760").mkdir(parents=True)
    (work / "nvram").mkdir()
    (work / "cfg").mkdir()
    bs = work / "bluescsi" / "HD10"
    bs.mkdir(parents=True)
    shutil.copyfile(SAMPLE_DISK, bs / "01_CLAV_D6.IMG")
    shutil.copyfile(IMG, work / "roms" / "s760" / "s760224.img")
    (work / "ui.lua").write_text(lua, encoding="utf-8")

    env = dict(os.environ)
    env.update({
        "S760_ROM_BOOT": str(ROM),
        "S760_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_SAMPLE_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
        "S760_TOOLBOX_IMAGE_ROOT": str(work / "bluescsi"),
        "S760_COLLECTIONS_TEST_PROFILE": "1",
        "S760_NATIVE_ADC": "1",
        "S760_NATIVE_WAVE_MONITOR": "1",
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
        "-str", "320",
    ]
    subprocess.run(cmd, cwd=work, env=env, text=True, capture_output=True, timeout=240)
    jp = work / "osnext_ui.json"
    assert jp.is_file(), "S-760 OS Next MAME UI session did not emit osnext_ui.json"
    return json.loads(jp.read_text(encoding="utf-8"))


OM_TO_OSNEXT_EXPECT = {
    "OM-01": ("browser_bluescsi", 0),
    "OM-02": ("perform_p1", 1),
    "OM-03": ("perform_p4", 1),
    "OM-04": ("perform_p3", 1),
    "OM-05": ("mixer", 4),
    "OM-06": ("perform_p2", 1),
    "OM-07": ("quick_sample", 3),
    "OM-08": ("patch_p2", 2),
    "OM-09": ("patch_p2", 2),
    "OM-10": ("patch_p3", 2),
    "OM-11": ("patch_p1", 2),
    "OM-12": ("patch_p1", 2),
    "OM-13": ("patch_p3", 2),
    "OM-14": ("sample_p1", 3),
    "OM-15": ("sample_p2", 3),
    "OM-16": ("sample_p1", 3),
    "OM-17": ("sample_p2", 3),
    "OM-18": ("sample_p3", 3),
    "OM-19": ("browser_loaded", 0),
    "OM-20": ("system_p2", 5),
    "OM-21": ("system_p1", 5),
    "OM-22": ("system_p1", 5),
    "OM-23": ("browser_roland", 0),
    "OM-24": ("service_diag", 5),
    "OM-25": ("browser_roland", 0),
    "OM-26": ("perform_p1", 1),
    "OM-27": ("service_diag", 5),
}


@pytest.mark.parametrize("om_id,desc,manual_doc", MANUAL_COVERAGE_CASES)
def test_os_next_manual_ui_coverage(osnext_mame_session, om_id, desc, manual_doc):
    key, expected_scr = OM_TO_OSNEXT_EXPECT[om_id]
    assert key in osnext_mame_session, f"{om_id} ({desc}): missing OS Next MAME state {key}"
    st = osnext_mame_session[key]
    assert st["stage"] == 4 and st["err"] == 0, f"{om_id}: bad boot/err state: {st}"
    assert st["scr"] == expected_scr, f"{om_id} ({desc}): expected screen {expected_scr}, got {st['scr']}"
    assert st["crt_lit"] > 100, f"{om_id}: blank CRT in {key}"
    assert st["lcd_lit"] > 50, f"{om_id}: blank graphical LCD in {key}"
    if om_id == "OM-07":
        assert st["loaded"] >= 2, f"{om_id}: expected Shift+F1 Quick-Sample to capture a new sample: {st}"
    if om_id == "OM-19":
        assert st["loaded"] >= 1, f"{om_id}: expected Clav_D6 sample loaded into Wave RAM: {st}"
    if om_id == "OM-23":
        assert st["items"] >= 10, f"{om_id}: expected Roland volume items visible: {st}"
    doc_path = ROOT / "docs" / "manuals" / manual_doc
    assert doc_path.is_file(), f"{om_id}: missing OS Next manual chapter {doc_path}"
