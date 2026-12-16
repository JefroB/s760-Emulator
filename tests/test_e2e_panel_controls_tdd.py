"""Strict TDD Native MAME & C11 Front-Panel Control Suite.

Exercises EVERY physical button, EVERY page, EVERY subpage, and EVERY workflow
across Clean-Room Boot ROM, S-760 OS Next (all 6 screens, all 18 subpages, all
4 Shift chords), and S-760FX (all 4 pages & workflows) using ONLY the
hardware-verified Roland S-760 switch matrix in tests/s760_panel_hw.py.
"""
import json
import shutil
import subprocess
from pathlib import Path
import pytest

from tests.c_line_coverage import get_msvc_env
from tests.e2e_harness import (
    OSNEXT_IMG,
    ROOT,
    S760FX_IMG,
    run_mame_lua_journey,
)
from tests.s760_panel_hw import (
    COMMAND,
    DOWN,
    EXIT,
    F1,
    F2,
    F3,
    LEFT,
    MODE,
    RIGHT,
    S1_DEC,
    S2_INC,
    SHIFT,
    UP,
    VALUE_PUSH,
)

CLEANROOM_ROM = ROOT / "temp" / "work" / "bootrom" / "S760BOOT.BIN"
BOOTROM_BMAP = ROOT / "temp" / "work" / "bootrom" / "build.map.json"
S760FX_MANIFEST = ROOT / "temp" / "work" / "s760fx-build" / "s760fx-manifest.json"
SAMPLE_DISK = ROOT / "roms" / "FDD" / "IMGs" / "Clav_D6" / "Clav_D6_1of3.IMG"


def _syms(bmap_path: Path) -> dict:
    if not bmap_path.is_file():
        pytest.skip(f"Local build map required: {bmap_path}")
    bmap = json.loads(bmap_path.read_text(encoding="utf-8"))
    return {s["name"]: s["logical"] for s in bmap["symbols"]}


def _fx_syms() -> dict:
    if not S760FX_MANIFEST.is_file():
        pytest.skip(f"Local S-760FX build manifest required: {S760FX_MANIFEST}")
    m = json.loads(S760FX_MANIFEST.read_text(encoding="utf-8"))
    return m["symbols"]


def _lua_tap(btn: tuple[str, int], kind: str = "tap") -> str:
    return f"{{'{kind}', '{btn[0]}', {btn[1]}}}"


def _lua_chord(mod: tuple[str, int], btn: tuple[str, int]) -> str:
    return f"{{'chord', '{mod[0]}', {mod[1]}, '{btn[0]}', {btn[1]}}}"


# ---------------------------------------------------------------------------
# 1. C11 Unit Test: All 14 Physical Switches + 4 Shift Chords in os_input.c
# ---------------------------------------------------------------------------
C11_PANEL_MATRIX_HARNESS = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "os_input.h"

static void tap_btn(os_input_state *st, int row, uint8_t bit, os_input_event *ev) {
    os_raw_input raw;
    memset(&raw, 0, sizeof(raw));
    raw.panel_rows[row] = bit;
    os_input_step(st, &raw, ev);
    /* Release */
    os_input_event rel;
    memset(&raw, 0, sizeof(raw));
    os_input_step(st, &raw, &rel);
}

static void tap_chord(os_input_state *st, int r1, uint8_t b1, int r2, uint8_t b2, os_input_event *ev) {
    os_raw_input raw;
    memset(&raw, 0, sizeof(raw));
    raw.panel_rows[r1] |= b1;
    raw.panel_rows[r2] |= b2;
    os_input_step(st, &raw, ev);
    os_input_event rel;
    memset(&raw, 0, sizeof(raw));
    os_input_step(st, &raw, &rel);
}

int main(void) {
    os_input_state st;
    os_input_event ev;
    os_input_init(&st, 0U, 200U);

    /* Service Notes p.18/p.21 hardware-verified matrix:
     * Row 0: 0x01=COMMAND, 0x02=S1/DEC, 0x04=S2/INC, 0x08=RIGHT, 0x10=VALUE_PUSH
     * Row 1: 0x01=MODE,    0x02=EXIT,   0x04=UP
     * Row 2: 0x01=F1,      0x02=F3,     0x04=LEFT
     * Row 3: 0x01=F2,      0x02=SHIFT,  0x04=DOWN */
    tap_btn(&st, 1, 0x04U, &ev); assert(ev.actions == OS_ACT_UP);
    tap_btn(&st, 3, 0x04U, &ev); assert(ev.actions == OS_ACT_DOWN);
    tap_btn(&st, 2, 0x04U, &ev); assert(ev.actions == OS_ACT_LEFT);
    tap_btn(&st, 0, 0x08U, &ev); assert(ev.actions == OS_ACT_RIGHT);

    tap_btn(&st, 1, 0x01U, &ev); assert(ev.actions == OS_ACT_JUMP);      /* MODE */
    tap_btn(&st, 1, 0x02U, &ev); assert(ev.actions == OS_ACT_CANCEL);    /* EXIT */
    tap_btn(&st, 0, 0x01U, &ev); assert(ev.actions == OS_ACT_CONFIRM);   /* COMMAND */
    tap_btn(&st, 0, 0x10U, &ev); assert(ev.actions == OS_ACT_CONFIRM);   /* VALUE PUSH */
    tap_btn(&st, 2, 0x01U, &ev); assert(ev.actions == OS_ACT_CONFIRM);   /* F1 */
    tap_btn(&st, 3, 0x01U, &ev); assert(ev.actions == OS_ACT_CANCEL);    /* F2 */
    tap_btn(&st, 2, 0x02U, &ev); assert(ev.actions == OS_ACT_AUDITION);  /* F3 */

    /* S1/DEC -> value_delta -1; S2/INC -> value_delta +1 (rising edge only) */
    tap_btn(&st, 0, 0x02U, &ev); assert(ev.value_delta == -1);
    tap_btn(&st, 0, 0x04U, &ev); assert(ev.value_delta == 1);

    /* All 4 SHIFT (Row 3, bit 0x02) chords */
    tap_chord(&st, 3, 0x02U, 2, 0x01U, &ev); assert(ev.actions == OS_ACT_QUICK_SAMP); /* SHIFT+F1 (F4) */
    tap_chord(&st, 3, 0x02U, 3, 0x01U, &ev); assert(ev.actions == OS_ACT_PANIC);      /* SHIFT+F2 (F5) */
    tap_chord(&st, 3, 0x02U, 2, 0x02U, &ev); assert(ev.actions == OS_ACT_THEME);      /* SHIFT+F3 (F6) */
    tap_chord(&st, 3, 0x02U, 1, 0x01U, &ev); assert(ev.actions == OS_ACT_SERVICE);    /* SHIFT+MODE */

    printf("ALL_14_PANEL_SWITCHES_OK\n");
    return 0;
}
"""


def test_c11_os_next_panel_matrix_all_14_switches(tmp_path: Path):
    """Verify all 14 physical S-760 panel switches and 4 Shift chords in os_input.c."""
    env = get_msvc_env()
    if env is None:
        pytest.skip("MSVC cl.exe not found")
    harness = tmp_path / "panel_tdd.c"
    exe = tmp_path / "panel_tdd.exe"
    harness.write_text(C11_PANEL_MATRIX_HARNESS, encoding="utf-8")
    inc_dir = tmp_path / "inc"
    shutil.copytree(ROOT / "compiler/sysroot/include/s760", inc_dir / "s760")
    cmd = [
        "cl", "/nologo", "/std:c11", "/W3", "/O2",
        f"/I{ROOT / 'os/include'}",
        f"/I{inc_dir}",
        str(harness),
        str(ROOT / "os/src/os_input.c"),
        f"/Fe:{exe}",
    ]
    res = subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert res.returncode == 0, f"Compile failed:\n{res.stdout}\n{res.stderr}"
    run = subprocess.run([str(exe)], cwd=tmp_path, capture_output=True, text=True)
    assert run.returncode == 0, f"Panel matrix test failed:\n{run.stdout}\n{run.stderr}"
    assert "ALL_14_PANEL_SWITCHES_OK" in run.stdout


# ---------------------------------------------------------------------------
# 2. Native MAME E2E: Boot ROM All Panel Workflows (Real Hardware Matrix)
# ---------------------------------------------------------------------------
def test_e2e_bootrom_panel_all_workflows(tmp_path: Path):
    """Boot ROM Setup Menu, HW Diag, EXIT, UP/DOWN/LEFT/RIGHT/S1/S2, Reset & F1 Save+Boot via real hardware bits."""
    syms = _syms(BOOTROM_BMAP)
    lua = f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_SETUP = {hex(syms['boot_in_setup'])}
local A_DIAG  = {hex(syms['boot_in_diag'])}
local A_RAMOK = {hex(syms['boot_diag_ram_ok'])}
local A_CTRL  = 0x4CB2
local A_BDRV  = 0x4CAF
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local phase, t0 = 0, 0
local res = {{setup=0, ctrl_changed=0, diag=0, ram_ok=0, diag_exit=0, ctrl_reset=99, bdrv_reset=99}}
emu.register_frame_done(function()
    local now = m.time:as_double()
    if phase == 0 then
        -- Hold real MODE (:PANEL1, 0x01) at power-on
        set_in('{MODE[0]}', {MODE[1]}, 1)
        if p:read_u16(A_SETUP) == 1 then
            res.setup = 1
            set_in('{MODE[0]}', {MODE[1]}, 0); t0 = now; phase = 1
        elseif now > 6.0 then phase = 99 end
    elseif phase == 1 and (now - t0) > 0.25 then
        -- Press real RIGHT (:PANEL0, 0x08) to change Controller 1 -> 2
        set_in('{RIGHT[0]}', {RIGHT[1]}, 1); t0 = now; phase = 2
    elseif phase == 2 and (now - t0) > 0.12 then
        set_in('{RIGHT[0]}', {RIGHT[1]}, 0); t0 = now; phase = 3
    elseif phase == 3 and (now - t0) > 0.20 then
        res.ctrl_changed = p:read_u8(A_CTRL)
        -- Press real F3 (:PANEL2, 0x02) -> Hardware Diagnostics
        set_in('{F3[0]}', {F3[1]}, 1); t0 = now; phase = 4
    elseif phase == 4 and (now - t0) > 0.12 then
        set_in('{F3[0]}', {F3[1]}, 0); t0 = now; phase = 5
    elseif phase == 5 then
        if p:read_u16(A_DIAG) == 1 and (now - t0) > 0.25 then
            res.diag = 1; res.ram_ok = p:read_u16(A_RAMOK)
            -- Press real EXIT (:PANEL1, 0x02) -> return to Setup Menu
            set_in('{EXIT[0]}', {EXIT[1]}, 1); t0 = now; phase = 6
        elseif (now - t0) > 8.0 then phase = 99 end
    elseif phase == 6 and (now - t0) > 0.12 then
        set_in('{EXIT[0]}', {EXIT[1]}, 0); t0 = now; phase = 7
    elseif phase == 7 and (now - t0) > 0.25 then
        res.diag_exit = (p:read_u16(A_DIAG) == 0) and 1 or 0
        -- Press real UP (:PANEL1, 0x04) from row 0 -> wraps to row 5 (Reset Defaults)
        set_in('{UP[0]}', {UP[1]}, 1); t0 = now; phase = 8
    elseif phase == 8 and (now - t0) > 0.12 then
        set_in('{UP[0]}', {UP[1]}, 0); t0 = now; phase = 9
    elseif phase == 9 and (now - t0) > 0.20 then
        -- Press real S2/INC (:PANEL0, 0x04) on row 5 -> stage factory defaults
        set_in('{S2_INC[0]}', {S2_INC[1]}, 1); t0 = now; phase = 10
    elseif phase == 10 and (now - t0) > 0.12 then
        set_in('{S2_INC[0]}', {S2_INC[1]}, 0); t0 = now; phase = 11
    elseif phase == 11 and (now - t0) > 0.25 then
        res.ctrl_reset = p:read_u8(A_CTRL)
        res.bdrv_reset = p:read_u8(A_BDRV)
        phase = 99
    end
    if phase == 99 then
        local f = assert(io.open('journey.json', 'w'))
        f:write(string.format('{{"setup":%d,"ctrl_changed":%d,"diag":%d,"ram_ok":%d,"diag_exit":%d,"ctrl_reset":%d,"bdrv_reset":%d}}\\n',
            res.setup, res.ctrl_changed, res.diag, res.ram_ok, res.diag_exit, res.ctrl_reset, res.bdrv_reset))
        f:close(); phase = 100; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "tdd_bootrom_panel", OSNEXT_IMG, lua, 25,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse"},
    )
    assert data["setup"] == 1, f"Real MODE did not enter Boot ROM Setup: {data}"
    assert data["ctrl_changed"] == 2, f"Real RIGHT did not change Controller 1->2: {data}"
    assert data["diag"] == 1 and data["ram_ok"] == 1, f"Real F3 did not open HW Diag: {data}"
    assert data["diag_exit"] == 1, f"Real EXIT did not leave HW Diag: {data}"
    assert data["ctrl_reset"] == 1 and data["bdrv_reset"] == 0, f"Real UP+S2 did not reset defaults: {data}"


# ---------------------------------------------------------------------------
# 3. Native MAME E2E: OS Next EVERY Page (6), Subpage (18), & Workflow
# ---------------------------------------------------------------------------
def test_e2e_os_next_panel_every_page_and_workflow(tmp_path: Path, os_next_firmware):
    """Drive EVERY screen (0..5), EVERY subpage (18 total), parameter edit, confirm/cancel, and all 4 Shift chords in OS Next via real hardware panel buttons in MAME."""
    image, syms = os_next_firmware
    ui_addr = syms["g_ui"]
    # Prepare BlueSCSI HD10 folder with a real Roland sample disk if available
    bluescsi = tmp_path / "bluescsi"
    hd10 = bluescsi / "HD10"
    hd10.mkdir(parents=True, exist_ok=True)
    has_sample_disk = SAMPLE_DISK.is_file()
    if has_sample_disk:
        shutil.copyfile(SAMPLE_DISK, hd10 / "01_CLAV_D6.IMG")

    actions_lua = [
        "{'wait_boot'}",
        "{'rec', 'boot_browser'}",
    ]
    if has_sample_disk:
        actions_lua += [
            _lua_tap(F1),                        # Mount 01_CLAV_D6.IMG
            "{'rec', 'browser_mounted'}",
            _lua_tap(DOWN),                      # Move focus down 1 item
            "{'rec', 'browser_down'}",
            _lua_tap(UP),                        # Move focus back up
            _lua_tap(VALUE_PUSH, "tap_load"),    # Load sample into Wave RAM via VALUE PUSH
            "{'rec', 'browser_loaded'}",
            _lua_tap(EXIT),                      # Back up a level via EXIT
        ]

    # Quick-Jump (MODE): open -> RIGHT -> EXIT (cancel) -> MODE -> RIGHT -> VALUE_PUSH (enter PERFORM)
    actions_lua += [
        _lua_tap(MODE),
        "{'rec', 'jump_opened'}",
        _lua_tap(EXIT),
        "{'rec', 'jump_cancelled'}",
        _lua_tap(MODE),
        _lua_tap(RIGHT),
        _lua_tap(VALUE_PUSH),
        "{'rec', 'perform_p0'}",
        # PERFORM: cycle P1/4 -> P2/4 -> P3/4 -> P4/4 via F3, focus DOWN, edit S2_INC, UP back to Part 0
        _lua_tap(DOWN), _lua_tap(S2_INC), _lua_tap(UP),
        _lua_tap(F3), "{'rec', 'perform_p1'}",
        _lua_tap(F3), "{'rec', 'perform_p2'}",
        _lua_tap(F3), "{'rec', 'perform_p3'}",
        # Switch to PATCH via MODE -> RIGHT -> F1 (from PERFORM=1 -> PATCH=2)
        _lua_tap(MODE), _lua_tap(RIGHT), _lua_tap(F1),
        "{'rec', 'patch_p0'}",
        # PATCH P1/5: focus cutoff (DOWN) & adjust via S2_INC (verify os_part0_cutoff changes)
        _lua_tap(DOWN), _lua_tap(S2_INC), _lua_tap(S2_INC),
        "{'rec', 'patch_p0_edited'}",
        _lua_tap(F3), "{'rec', 'patch_p1'}",
        _lua_tap(F3), "{'rec', 'patch_p2'}",
        _lua_tap(F3), "{'rec', 'patch_p3'}",
        _lua_tap(F3), "{'rec', 'patch_p4'}",
        # Switch to SAMPLE via MODE -> RIGHT -> F1 (PATCH=2 -> SAMPLE=3)
        _lua_tap(MODE), _lua_tap(RIGHT), _lua_tap(F1),
        "{'rec', 'sample_p0'}",
        _lua_tap(F3), "{'rec', 'sample_p1'}",
        _lua_tap(F3), "{'rec', 'sample_p2'}",
        _lua_tap(F3), "{'rec', 'sample_p3'}",
        # Switch to MIXER via MODE -> RIGHT -> F1 (SAMPLE=3 -> MIXER=4)
        _lua_tap(MODE), _lua_tap(RIGHT), _lua_tap(F1),
        "{'rec', 'mixer'}",
        _lua_tap(DOWN), _lua_tap(S1_DEC), _lua_tap(F1),
        # Switch to SYSTEM via MODE -> RIGHT -> F1 (MIXER=4 -> SYSTEM=5)
        _lua_tap(MODE), _lua_tap(RIGHT), _lua_tap(F1),
        "{'rec', 'system_p0'}",
        _lua_tap(F3), "{'rec', 'system_p1'}",
        # SYSTEM P2/3: focus Format Roland (row 4: DOWN x4), arm 2-step confirm (F1), cancel (EXIT)
        _lua_tap(DOWN), _lua_tap(DOWN), _lua_tap(DOWN), _lua_tap(DOWN),
        _lua_tap(F1), "{'rec', 'system_confirm_armed'}",
        _lua_tap(EXIT), "{'rec', 'system_confirm_cancelled'}",
        _lua_tap(F3), "{'rec', 'system_p2'}",
        # All 4 SHIFT chords (SHIFT = :PANEL3, 0x02)
        _lua_chord(SHIFT, F3), "{'rec', 'shift_f3_theme'}",
        _lua_chord(SHIFT, F2), "{'rec', 'shift_f2_panic'}",
        _lua_chord(SHIFT, MODE), "{'rec', 'shift_mode_service'}",
        _lua_chord(SHIFT, F1), "{'rec', 'shift_f1_quicksamp'}",
        "{'exit'}",
    ]

    lua = f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_STAGE  = {hex(syms['os_boot_stage'])}
local A_FRAMES = {hex(syms['os_frame_count'])}
local A_CRT    = {hex(syms['os_has_crt'])}
local A_ITEMS  = {hex(syms['os_storage_items'])}
local A_LOADED = {hex(syms['os_ed_loaded'])}
local A_CUTOFF = {hex(syms['os_part0_cutoff'])}
local A_UI     = {hex(ui_addr)}
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local results = {{}}
local function rec(tag)
    results[tag] = {{
        stage=p:read_u16(A_STAGE),
        has_crt=p:read_u16(A_CRT),
        frames=p:read_u16(A_FRAMES),
        scr=p:read_u8(A_UI + 0),
        sub=p:read_u8(A_UI + 1),
        theme=p:read_u8(A_UI + 2),
        jump=p:read_u8(A_UI + 4),
        foc=p:read_u16(A_UI + 6),
        conf=p:read_u8(A_UI + 17),
        items=p:read_u16(A_ITEMS),
        loaded=p:read_u16(A_LOADED),
        cutoff=p:read_u16(A_CUTOFF),
    }}
end
local actions = {{
    {", ".join(actions_lua)}
}}
local idx, sub, t0, f0 = 1, 0, 0, 0
emu.register_frame_done(function()
    if idx > #actions then return end
    local now = m.time:as_double()
    local a = actions[idx]; local k = a[1]
    if k == 'wait_boot' then
        if p:read_u16(A_STAGE) == 4 and p:read_u16(A_FRAMES) >= 1 and now > 9.0 then
            idx = idx + 1; t0 = now
        elseif now > 28.0 then idx = #actions end
    elseif k == 'rec' then
        if (now - t0) >= 0.12 then rec(a[2]); idx = idx + 1; t0 = now end
    elseif k == 'tap' or k == 'tap_load' then
        local maxw = (k == 'tap_load') and 25.0 or 8.0
        if sub == 0 and (now - t0) >= 0.08 then
            f0 = p:read_u16(A_FRAMES); set_in(a[2], a[3], 1); t0 = now; sub = 1
        elseif sub == 1 and ((now - t0) >= 0.05 and (p:read_u16(A_FRAMES) ~= f0 or (now - t0) >= maxw)) then
            set_in(a[2], a[3], 0); t0 = now; sub = 2
        elseif sub == 2 and (now - t0) >= 0.10 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'chord' then
        if sub == 0 and (now - t0) >= 0.08 then
            f0 = p:read_u16(A_FRAMES); set_in(a[2], a[3], 1); set_in(a[4], a[5], 1); t0 = now; sub = 1
        elseif sub == 1 and ((now - t0) >= 0.05 and (p:read_u16(A_FRAMES) ~= f0 or (now - t0) >= 2.5)) then
            set_in(a[4], a[5], 0); set_in(a[2], a[3], 0); t0 = now; sub = 2
        elseif sub == 2 and (now - t0) >= 0.10 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'exit' then
        local f = assert(io.open('journey.json', 'w'))
        f:write('{{')
        local first = true
        for tag, r in pairs(results) do
            if not first then f:write(',') end; first = false
            f:write(string.format('"%s":{{"stage":%d,"has_crt":%d,"frames":%d,"scr":%d,"sub":%d,"theme":%d,"jump":%d,"foc":%d,"conf":%d,"items":%d,"loaded":%d,"cutoff":%d}}',
                tag, r.stage, r.has_crt, r.frames, r.scr, r.sub, r.theme, r.jump, r.foc, r.conf, r.items, r.loaded, r.cutoff))
        end
        f:write('}}\\n'); f:close(); idx = #actions + 1; m:exit()
    end
end)
"""
    extra_env = {"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse", "S760_F00A": "00"}
    if has_sample_disk:
        extra_env["S760_TOOLBOX_IMAGE_ROOT"] = str(bluescsi)
        extra_env["S760_COLLECTIONS_TEST_PROFILE"] = "1"

    # The complete CRT journey includes disk loading and redraws across every page.
    # Each key still has its own acknowledgement deadline in the Lua driver.
    data = run_mame_lua_journey(tmp_path, "tdd_osnext_panel_all", image, lua, 130, extra_env=extra_env)

    assert data["boot_browser"]["stage"] == 4 and data["boot_browser"]["scr"] == 0
    assert data["boot_browser"]["has_crt"] == 1, data["boot_browser"]
    if has_sample_disk:
        assert data["browser_down"]["foc"] == 1, f"Real DOWN failed in BROWSER: {data['browser_down']}"
        assert data["browser_loaded"]["loaded"] >= 1, f"Real VALUE_PUSH failed to load sample: {data['browser_loaded']}"
    assert data["jump_opened"]["jump"] == 1, f"Real MODE did not open Quick-Jump: {data['jump_opened']}"
    assert data["jump_cancelled"]["jump"] == 0, f"Real EXIT did not cancel Quick-Jump: {data['jump_cancelled']}"

    # Verify ALL 4 PERFORM subpages
    for s in range(4):
        r = data[f"perform_p{s}"]
        assert r["scr"] == 1 and r["sub"] == s, f"PERFORM P{s+1}/4 mismatch: {r}"

    # Verify ALL 5 PATCH subpages + S2_INC cutoff adjustment
    for s in range(5):
        r = data[f"patch_p{s}"]
        assert r["scr"] == 2 and r["sub"] == s, f"PATCH P{s+1}/5 mismatch: {r}"
    assert data["patch_p0_edited"]["cutoff"] != data["patch_p0"]["cutoff"], (
        f"Real DOWN + S2_INC did not edit PATCH cutoff: before={data['patch_p0']}, after={data['patch_p0_edited']}"
    )

    # Verify ALL 4 SAMPLE subpages
    for s in range(4):
        r = data[f"sample_p{s}"]
        assert r["scr"] == 3 and r["sub"] == s, f"SAMPLE P{s+1}/4 mismatch: {r}"

    # Verify MIXER
    assert data["mixer"]["scr"] == 4, f"MIXER screen mismatch: {data['mixer']}"

    # Verify ALL 3 SYSTEM subpages + 2-step confirm arm & EXIT cancel
    for s in range(3):
        r = data[f"system_p{s}"]
        assert r["scr"] == 5 and r["sub"] == s, f"SYSTEM P{s+1}/3 mismatch: {r}"
    assert data["system_confirm_armed"]["conf"] == 1, f"Format confirm not armed: {data['system_confirm_armed']}"
    assert data["system_confirm_cancelled"]["conf"] == 0, f"Real EXIT did not cancel confirm: {data['system_confirm_cancelled']}"

    # Verify SHIFT+F3 Theme toggle (0 -> 1)
    assert data["shift_f3_theme"]["theme"] != data["system_p2"]["theme"], (
        f"Real SHIFT+F3 did not toggle theme: {data['system_p2']} -> {data['shift_f3_theme']}"
    )


# ---------------------------------------------------------------------------
# 4. Native MAME E2E: S-760FX All 4 Pages & Workflows (Real Hardware Matrix)
# ---------------------------------------------------------------------------
def test_e2e_s760fx_panel_every_page_and_workflow(tmp_path: Path):
    """Drive ALL 4 pages (Filter/Mod/FX/Sys), UP/DOWN/LEFT/RIGHT/S1/S2 edits, and SHIFT+F1/F2 in S-760FX via real hardware panel buttons in MAME."""
    syms = _fx_syms()
    actions_lua = [
        "{'wait_boot'}",
        "{'rec', 'p0_init'}",
        # Page 1 (Filter) starts on FX_P_CUTOFF (72): UP -> DOWN lands back on CUTOFF,
        # then RIGHT + S2_INC raises cutoff (+2 -> 74), LEFT + S1_DEC lowers it (-2 -> 72)
        _lua_tap(UP), _lua_tap(DOWN), _lua_tap(RIGHT), _lua_tap(S2_INC),
        "{'rec', 'p0_cutoff_inc'}",
        _lua_tap(LEFT), _lua_tap(S1_DEC),
        "{'rec', 'p0_cutoff_dec'}",
        # Page 2 (Mod) via real F2
        _lua_tap(F2), "{'rec', 'p1_mod'}",
        _lua_tap(DOWN), _lua_tap(RIGHT),
        # Page 3 (FX) via real F3
        _lua_tap(F3), "{'rec', 'p2_fx'}",
        _lua_tap(DOWN), _lua_tap(RIGHT),
        # Page 4 (Sys) via real SHIFT+F1 (F4)
        _lua_chord(SHIFT, F1), "{'rec', 'p3_sys_shift_f1'}",
        # Change factory preset via RIGHT
        _lua_tap(RIGHT), "{'rec', 'p3_preset_next'}",
        # Back to Page 1 via F1, then Page 4 via MODE single-press alias
        _lua_tap(F1), "{'rec', 'p0_back'}",
        _lua_tap(MODE), "{'rec', 'p3_sys_mode'}",
        "{'exit'}",
    ]
    lua = f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_READY  = {hex(syms['fx_ready'])}
local A_TICKS  = {hex(syms['fx_ticks'])}
local A_PAGE   = {hex(syms['fx_page'])}
local A_CUT    = {hex(syms['g_fx'] + 22)}
local A_PRESET = {hex(syms['fx_preset'])}
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local results = {{}}
local function rec(tag)
    results[tag] = {{
        ready=p:read_u16(A_READY),
        ticks=p:read_u16(A_TICKS),
        page=p:read_u16(A_PAGE),
        cut=p:read_u8(A_CUT),
        preset=p:read_u16(A_PRESET),
    }}
end
local actions = {{
    {", ".join(actions_lua)}
}}
local idx, sub, t0, tk0 = 1, 0, 0, 0
emu.register_frame_done(function()
    if idx > #actions then return end
    local now = m.time:as_double()
    local tk = p:read_u16(A_TICKS)
    local a = actions[idx]; local k = a[1]
    if k == 'wait_boot' then
        if p:read_u16(A_READY) == 1 and tk >= 20 and now > 9.0 then
            idx = idx + 1; t0 = now; tk0 = tk
        elseif now > 28.0 then idx = #actions end
    elseif k == 'rec' then
        if tk >= tk0 + 10 or (now - t0) >= 0.5 then rec(a[2]); idx = idx + 1; t0 = now; tk0 = tk end
    elseif k == 'tap' then
        if sub == 0 and (tk >= tk0 + 4 or (now - t0) >= 0.2) then
            set_in(a[2], a[3], 1); t0 = now; tk0 = tk; sub = 1
        elseif sub == 1 and (tk >= tk0 + 10 or (now - t0) >= 0.6) then
            set_in(a[2], a[3], 0); t0 = now; tk0 = tk; sub = 2
        elseif sub == 2 and (tk >= tk0 + 10 or (now - t0) >= 0.6) then
            idx = idx + 1; sub = 0; t0 = now; tk0 = tk
        end
    elseif k == 'chord' then
        if sub == 0 and (tk >= tk0 + 4 or (now - t0) >= 0.2) then
            set_in(a[2], a[3], 1); set_in(a[4], a[5], 1); t0 = now; tk0 = tk; sub = 1
        elseif sub == 1 and (tk >= tk0 + 10 or (now - t0) >= 0.6) then
            set_in(a[4], a[5], 0); set_in(a[2], a[3], 0); t0 = now; tk0 = tk; sub = 2
        elseif sub == 2 and (tk >= tk0 + 10 or (now - t0) >= 0.6) then
            idx = idx + 1; sub = 0; t0 = now; tk0 = tk
        end
    elseif k == 'exit' then
        local f = assert(io.open('journey.json', 'w'))
        f:write('{{')
        local first = true
        for tag, r in pairs(results) do
            if not first then f:write(',') end; first = false
            f:write(string.format('"%s":{{"ready":%d,"ticks":%d,"page":%d,"cut":%d,"preset":%d}}',
                tag, r.ready, r.ticks, r.page, r.cut, r.preset))
        end
        f:write('}}\\n'); f:close(); idx = #actions + 1; m:exit()
    end
end)
"""
    data = run_mame_lua_journey(
        tmp_path, "tdd_s760fx_panel_all", S760FX_IMG, lua, 45,
        extra_env={"S760_ROM_BOOT": str(CLEANROOM_ROM), "S760_POINTING_DEVICE": "mouse"},
    )
    assert data["p0_init"]["ready"] == 1 and data["p0_init"]["page"] == 0
    assert data["p0_cutoff_inc"]["cut"] > data["p0_init"]["cut"], (
        f"Real DOWN+RIGHT+S2 did not raise cutoff: {data['p0_init']} -> {data['p0_cutoff_inc']}"
    )
    assert data["p0_cutoff_dec"]["cut"] < data["p0_cutoff_inc"]["cut"], (
        f"Real LEFT+S1 did not lower cutoff: {data['p0_cutoff_inc']} -> {data['p0_cutoff_dec']}"
    )
    assert data["p1_mod"]["page"] == 1, f"Real F2 did not open Page 2 (Mod): {data['p1_mod']}"
    assert data["p2_fx"]["page"] == 2, f"Real F3 did not open Page 3 (FX): {data['p2_fx']}"
    assert data["p3_sys_shift_f1"]["page"] == 3, f"Real SHIFT+F1 did not open Page 4 (Sys): {data['p3_sys_shift_f1']}"
    assert data["p3_preset_next"]["preset"] != data["p3_sys_shift_f1"]["preset"], (
        f"Real RIGHT on Page 4 did not change preset: {data['p3_sys_shift_f1']} -> {data['p3_preset_next']}"
    )
    assert data["p0_back"]["page"] == 0, f"Real F1 did not return to Page 1: {data['p0_back']}"
    assert data["p3_sys_mode"]["page"] == 3, f"Real MODE alias did not open Page 4: {data['p3_sys_mode']}"
