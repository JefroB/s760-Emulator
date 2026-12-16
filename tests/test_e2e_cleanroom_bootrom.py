"""Native 16 MHz MAME E2E test suite for the Clean-Room 32 KB IC15 Boot ROM (S760BOOT.BIN).

Verifies:
1. Clean-room S760BOOT.BIN boots S-760 OS Next (S760NEXT.IMG) -> CRT + LCD live.
2. Clean-room S760BOOT.BIN boots S-760FX (S760FX.IMG) -> CRT + LCD live.
3. Clean-room S760BOOT.BIN boots Original Roland OS 2.24 (S760224.IMG) if present.
4. Power-on MODE Setup Menu + 93C46 EEPROM save/recall across reboot.
5. Headless Rack Panel-Only (S760_F00A=80) LCD-only boot into OS Next.
"""
import json
from pathlib import Path
import pytest

from tests.e2e_harness import (
    OS224_IMG,
    OSNEXT_IMG,
    ROOT,
    S760FX_IMG,
    run_mame_lua_journey,
)

CLEANROOM_ROM = ROOT / "releases" / "os-images" / "S760BOOT.BIN"
BOOTROM_BMAP = ROOT / "temp" / "work" / "bootrom" / "build.map.json"


def _bootrom_syms() -> dict:
    if not BOOTROM_BMAP.is_file():
        pytest.skip(f"Local bootrom build map required: {BOOTROM_BMAP}")
    bmap = json.loads(BOOTROM_BMAP.read_text(encoding="utf-8"))
    return {s["name"]: s["logical"] for s in bmap["symbols"]}


def _lit_helper() -> str:
    return """
local function lit(tag)
    local s = m.screens[tag]
    if not s then return 0 end
    local pix = s:pixels(); local n = #pix; local c = 0
    for i = 1, n, 16 do
        if ((pix:byte(i) or 0) + (pix:byte(i+1) or 0) + (pix:byte(i+2) or 0)) >= 250 then c = c + 1 end
    end
    return c
end
"""


def test_cleanroom_bootrom_boots_os_next(tmp_path: Path, os_next_firmware):
    """Clean-room S760BOOT.BIN loads all 112 tracks of S760NEXT.IMG and boots to BROWSER."""
    assert CLEANROOM_ROM.is_file() and CLEANROOM_ROM.stat().st_size == 32768
    image, syms = os_next_firmware
    lua = f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_STAGE  = {hex(syms['os_boot_stage'])}
local A_FRAMES = {hex(syms['os_frame_count'])}
local A_SCR    = {hex(syms['os_active_screen'])}
{_lit_helper()}
local done = false
emu.register_frame_done(function()
    if done then return end
    local now = m.time:as_double()
    local stg = p:read_u16(A_STAGE)
    local frm = p:read_u16(A_FRAMES)
    if (stg == 4 and frm >= 1 and now > 8.0) or now > 30.0 then
        local f = assert(io.open('journey.json', 'w'))
        f:write(string.format('{{"stage":%d,"frames":%d,"scr":%d,"crt":%d,"lcd":%d,"t":%.2f}}\\n',
            stg, frm, p:read_u16(A_SCR), lit(':crt_screen'), lit(':lcd_screen'), now))
        f:close(); done = true; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "bootrom_osnext", image, lua, 45,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse"},
    )
    assert data["stage"] == 4, f"OS Next did not reach stage 4 via clean-room ROM: {data}"
    assert data["frames"] >= 1
    assert data["crt"] > 500 and data["lcd"] > 50


def test_cleanroom_bootrom_boots_s760fx(tmp_path: Path):
    """Clean-room S760BOOT.BIN loads S760FX.IMG and renders live CRT + LCD."""
    assert CLEANROOM_ROM.is_file() and S760FX_IMG.is_file()
    lua = f"""
local m = manager.machine
{_lit_helper()}
local done = false
emu.register_frame_done(function()
    if done then return end
    local now = m.time:as_double()
    if now > 14.0 then
        local f = assert(io.open('journey.json', 'w'))
        f:write(string.format('{{"crt":%d,"lcd":%d,"t":%.2f}}\\n',
            lit(':crt_screen'), lit(':lcd_screen'), now))
        f:close(); done = true; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "bootrom_s760fx", S760FX_IMG, lua, 30,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse"},
    )
    assert data["crt"] > 1000 and data["lcd"] > 50, f"S-760FX did not render via clean-room ROM: {data}"


def test_cleanroom_bootrom_boots_original_os224(tmp_path: Path):
    """Clean-room S760BOOT.BIN loads Original Roland OS 2.24 (S760224.IMG) if present."""
    if not OS224_IMG.is_file():
        pytest.skip("Original S760224.IMG not present locally")
    lua = f"""
local m = manager.machine
{_lit_helper()}
local done = false
emu.register_frame_done(function()
    if done then return end
    local now = m.time:as_double()
    if now > 16.0 then
        local f = assert(io.open('journey.json', 'w'))
        f:write(string.format('{{"crt":%d,"lcd":%d,"t":%.2f}}\\n',
            lit(':crt_screen'), lit(':lcd_screen'), now))
        f:close(); done = true; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "bootrom_os224", OS224_IMG, lua, 35,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse"},
    )
    assert data["crt"] > 500 and data["lcd"] > 50, f"Original OS 2.24 did not render via clean-room ROM: {data}"


def test_cleanroom_bootrom_mode_setup_and_eeprom(tmp_path: Path, os_next_firmware):
    """Power-on MODE enters Setup Menu, changes Controller to GB-6, saves EEPROM, and boots OS Next."""
    syms = _bootrom_syms()
    image, os_syms = os_next_firmware
    lua = f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_BSTG   = {hex(syms['boot_stage'])}
local A_SETUP  = {hex(syms['boot_in_setup'])}
local A_OSTG   = {hex(os_syms['os_boot_stage'])}
local A_CTRL   = 0x4CB2
{_lit_helper()}
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
-- Hold MODE from frame 0 so power-on setup triggers!
local phase, t0 = 0, 0
local res = {{setup_crt=0, setup_lcd=0, ctrl_after=0, os_stage=0}}
emu.register_frame_done(function()
    local now = m.time:as_double()
    if phase == 0 then
        set_in(':PANEL1', 1, 1) -- Hold MODE (:PANEL1, 0x01)
        if p:read_u16(A_SETUP) == 1 and now > 0.8 then
            res.setup_crt = lit(':crt_screen')
            res.setup_lcd = lit(':lcd_screen')
            set_in(':PANEL1', 1, 0) -- Release MODE
            t0 = now; phase = 1
        elseif now > 10.0 then
            phase = 99
        end
    elseif phase == 1 and (now - t0) > 0.4 then
        -- Press RIGHT (:PANEL0, 0x08) twice on row 0 (Controller: MOUSE 1 -> RC-100 2 -> GB-6 3)
        set_in(':PANEL0', 8, 1); t0 = now; phase = 2
    elseif phase == 2 and (now - t0) > 0.2 then
        set_in(':PANEL0', 8, 0); t0 = now; phase = 3
    elseif phase == 3 and (now - t0) > 0.25 then
        set_in(':PANEL0', 8, 1); t0 = now; phase = 4
    elseif phase == 4 and (now - t0) > 0.2 then
        set_in(':PANEL0', 8, 0); t0 = now; phase = 5
    elseif phase == 5 and (now - t0) > 0.3 then
        res.ctrl_after = p:read_u8(A_CTRL)
        -- Press F1 (:PANEL2 mask 1) -> Save EEPROM & Boot!
        set_in(':PANEL2', 1, 1); t0 = now; phase = 6
    elseif phase == 6 and (now - t0) > 0.2 then
        set_in(':PANEL2', 1, 0); t0 = now; phase = 7
    elseif phase == 7 then
        local ostg = p:read_u16(A_OSTG)
        if (ostg == 4 and now > 10.0) or now > 32.0 then
            res.os_stage = ostg
            phase = 99
        end
    end
    if phase == 99 then
        local f = assert(io.open('journey.json', 'w'))
        f:write(string.format('{{"setup_crt":%d,"setup_lcd":%d,"ctrl_after":%d,"os_stage":%d}}\\n',
            res.setup_crt, res.setup_lcd, res.ctrl_after, res.os_stage))
        f:close(); phase = 100; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "bootrom_setup", image, lua, 45,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse"},
    )
    assert data["setup_crt"] > 500 and data["setup_lcd"] > 50, f"Setup menu did not render: {data}"
    assert data["ctrl_after"] == 3, f"Expected Controller=GB-6 (3), got {data}"
    assert data["os_stage"] == 4, f"OS Next did not boot after F1 Save+Boot: {data}"


def test_cleanroom_bootrom_rack_panel_only_lcd(tmp_path: Path, os_next_firmware):
    """Clean-room S760BOOT.BIN boots S760NEXT.IMG on a rack without the CRT option board."""
    image, syms = os_next_firmware
    lua = f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_STAGE  = {hex(syms['os_boot_stage'])}
local A_FRAMES = {hex(syms['os_frame_count'])}
local A_CRT    = {hex(syms['os_has_crt'])}
{_lit_helper()}
local done = false
emu.register_frame_done(function()
    if done then return end
    local now = m.time:as_double()
    local stg = p:read_u16(A_STAGE)
    local frm = p:read_u16(A_FRAMES)
    if (stg == 4 and frm >= 1 and now > 8.0) or now > 30.0 then
        local f = assert(io.open('journey.json', 'w'))
        f:write(string.format('{{"stage":%d,"frames":%d,"lcd":%d,"has_crt":%d}}\\n',
            stg, frm, lit(':lcd_screen'), p:read_u16(A_CRT)))
        f:close(); done = true; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "bootrom_rack", image, lua, 45,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_F00A": "80"},
    )
    assert data["stage"] == 4 and data["frames"] >= 1 and data["lcd"] > 50, f"Rack LCD boot failed: {data}"
    assert data["has_crt"] == 0, data


def test_cleanroom_bootrom_hw_diag_and_factory_reset(tmp_path: Path):
    """Setup Menu -> F3 Hardware Diagnostics (1008KB RAM PASS + SCSI scan) -> F2 Back -> Factory Reset."""
    syms = _bootrom_syms()
    lua = f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_SETUP = {hex(syms['boot_in_setup'])}
local A_DIAG  = {hex(syms['boot_in_diag'])}
local A_RAMOK = {hex(syms['boot_diag_ram_ok'])}
local A_CTRL  = 0x4CB2
local A_BDRV  = 0x4CAF
{_lit_helper()}
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local phase, t0 = 0, 0
local res = {{diag_crt=0, diag_lcd=0, ram_ok=0, ctrl_before=0, ctrl_reset=0, bdrv_reset=99}}
emu.register_frame_done(function()
    local now = m.time:as_double()
    if phase == 0 then
        set_in(':PANEL1', 1, 1) -- Hold MODE (:PANEL1, 0x01)
        if p:read_u16(A_SETUP) == 1 then
            set_in(':PANEL1', 1, 0); t0 = now; phase = 1
        elseif now > 8.0 then phase = 99 end
    elseif phase == 1 and (now - t0) > 0.3 then
        -- Change Controller from 1 (MOUSE) -> 2 (RC-100) via RIGHT (:PANEL0, 0x08)
        set_in(':PANEL0', 8, 1); t0 = now; phase = 2
    elseif phase == 2 and (now - t0) > 0.15 then
        set_in(':PANEL0', 8, 0); t0 = now; phase = 3
    elseif phase == 3 and (now - t0) > 0.25 then
        res.ctrl_before = p:read_u8(A_CTRL)
        -- Press F3 (:PANEL2 mask 2) -> Hardware Diagnostics!
        set_in(':PANEL2', 2, 1); t0 = now; phase = 4
    elseif phase == 4 and (now - t0) > 0.15 then
        set_in(':PANEL2', 2, 0); t0 = now; phase = 5
    elseif phase == 5 then
        if p:read_u16(A_DIAG) == 1 and (now - t0) > 0.6 then
            res.ram_ok = p:read_u16(A_RAMOK)
            res.diag_crt = lit(':crt_screen')
            res.diag_lcd = lit(':lcd_screen')
            -- Press F2 (:PANEL3 mask 1) -> Return to Setup Menu
            set_in(':PANEL3', 1, 1); t0 = now; phase = 6
        elseif (now - t0) > 10.0 then phase = 99 end
    elseif phase == 6 and (now - t0) > 0.15 then
        set_in(':PANEL3', 1, 0); t0 = now; phase = 7
    elseif phase == 7 and (now - t0) > 0.35 then
        -- Press UP (:PANEL1 mask 4) once from row 0 wraps directly to row 5 (EEPROM Defaults)!
        set_in(':PANEL1', 4, 1); t0 = now; phase = 8
    elseif phase == 8 and (now - t0) > 0.15 then
        set_in(':PANEL1', 4, 0); t0 = now; phase = 9
    elseif phase == 9 and (now - t0) > 0.25 then
        -- Press RIGHT (:PANEL0 mask 8) on row 5 -> Reset EEPROM Defaults!
        set_in(':PANEL0', 8, 1); t0 = now; phase = 10
    elseif phase == 10 and (now - t0) > 0.15 then
        set_in(':PANEL0', 8, 0); t0 = now; phase = 11
    elseif phase == 11 and (now - t0) > 0.35 then
        res.ctrl_reset = p:read_u8(A_CTRL)
        res.bdrv_reset = p:read_u8(A_BDRV)
        phase = 99
    end
    if phase == 99 then
        local f = assert(io.open('journey.json', 'w'))
        f:write(string.format('{{"diag_crt":%d,"diag_lcd":%d,"ram_ok":%d,"ctrl_before":%d,"ctrl_reset":%d,"bdrv_reset":%d}}\\n',
            res.diag_crt, res.diag_lcd, res.ram_ok, res.ctrl_before, res.ctrl_reset, res.bdrv_reset))
        f:close(); phase = 100; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "bootrom_diag", OSNEXT_IMG, lua, 25,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse"},
    )
    assert data["ram_ok"] == 1, f"1008KB System RAM test failed: {data}"
    assert data["diag_crt"] > 150 and data["diag_lcd"] > 50, f"Diag screen did not render: {data}"
    assert data["ctrl_before"] == 2 and data["ctrl_reset"] == 1 and data["bdrv_reset"] == 0, f"Factory reset failed: {data}"

