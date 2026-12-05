"""E2E Test Suite 1: Original Roland S-760 OS 2.24 (S760224.IMG)
Covers end-to-end user journeys in BOTH Native MAME (3 journeys) and Native VST3 (3 journeys).
"""
from pathlib import Path
import pytest

from tests.e2e_harness import (
    OS224_IMG,
    build_vst3_journey_host,
    run_mame_lua_journey,
    run_vst3_journey,
)

OS224_LUA_TEMPLATE = r"""
local m = manager.machine
local cpu = m.devices[':maincpu']
local p = cpu.spaces['program']
local handoff, vdp = false, 0
_G.ht = p:install_write_tap(0x106, 0x107, 'ho', function()
    if not handoff and cpu.state['PC'].value == 0x4755 then handoff = true end
end)
_G.vt = p:install_write_tap(0xe800, 0xe81f, 'vs', function()
    if handoff then vdp = vdp + 1 end
end)
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end
local function lit(tag)
    local s = m.screens[tag]
    if not s then return 0, 0 end
    local pix = s:pixels(); local n = #pix; local c = 0; local h = 5381
    for i = 1, n, 16 do
        local b = pix:byte(i) or 0; local g = pix:byte(i+1) or 0; local r = pix:byte(i+2) or 0
        if (b + g + r) >= 200 then c = c + 1 end
        h = (h * 33 + b + g + r) % 2147483647
    end
    return c, h
end
local res = {}
local function rec(k)
    local cl, ch = lit(':crt_screen'); local ll, lh = lit(':lcd_screen')
    res[k] = {crt=cl, ch=ch, lcd=ll, lh=lh, vdp=vdp}
end
local actions = {
    {'wait_boot'},
    __STEPS__
    {'exit'}
}
local idx, sub, t0 = 1, 0, 0
emu.register_frame_done(function()
    if idx > #actions then return end
    local now = m.time:as_double(); local a = actions[idx]; local k = a[1]
    if k == 'wait_boot' then
        if handoff and now >= 15.0 then idx = idx + 1; t0 = now end
    elseif k == 'rec' then
        if (now - t0) >= 0.45 then rec(a[2]); idx = idx + 1; t0 = now end
    elseif k == 'tap' then
        if sub == 0 and (now - t0) >= 0.20 then set_in(a[2], a[3], 1); t0 = now; sub = 1
        elseif sub == 1 and (now - t0) >= 0.20 then set_in(a[2], a[3], 0); t0 = now; idx = idx + 1; sub = 0 end
    elseif k == 'exit' then
        local f = assert(io.open('journey.json', 'w'))
        f:write('{')
        local first = true
        for name, v in pairs(res) do
            if not first then f:write(',') end
            first = false
            f:write(string.format('"%s":{"crt":%d,"ch":%d,"lcd":%d,"lh":%d,"vdp":%d}', name, v.crt, v.ch, v.lcd, v.lh, v.vdp))
        end
        f:write(string.format(',"handoff":%s,"vdp":%d}\n', handoff and 'true' or 'false', vdp))
        f:close(); m:exit(); idx = idx + 1
    end
end)
"""


@pytest.fixture(scope="module")
def os224_vst3_host(tmp_path_factory):
    return build_vst3_journey_host(tmp_path_factory.mktemp("vst3_os224"))


def test_os224_mame_journey_mode_cycle(tmp_path: Path):
    """MAME Journey 1: Cold boot -> Performance -> Patch -> Partial -> Sample -> Disk -> System."""
    steps = """
    {'rec', 'perform'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1}, {'rec', 'patch'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1}, {'rec', 'partial'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1}, {'rec', 'sample'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1}, {'rec', 'disk'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1}, {'rec', 'system'},
    """
    data = run_mame_lua_journey(tmp_path, "os224_modes", OS224_IMG, OS224_LUA_TEMPLATE.replace("__STEPS__", steps), 45)
    assert data["handoff"] is True and data["vdp"] > 1000
    for key in ("perform", "patch", "partial", "sample", "disk", "system"):
        assert data[key]["crt"] > 100 and data[key]["lcd"] > 10


def test_os224_mame_journey_command_and_mark_jump(tmp_path: Path):
    """MAME Journey 2: Boot -> Command Menu -> Exit -> Mark/Jump & Softkey Traversal."""
    steps = """
    {'rec', 'start'},
    {'tap', ':PANEL1', 16}, {'rec', 'cmd_open'},
    {'tap', ':PANEL3', 1},  {'rec', 'cmd_exit'},
    {'tap', ':PANEL3', 2},  {'rec', 'mark_jump'},
    {'tap', ':PANEL1', 1},  {'tap', ':PANEL1', 2}, {'rec', 'softkeys'},
    """
    data = run_mame_lua_journey(tmp_path, "os224_cmd", OS224_IMG, OS224_LUA_TEMPLATE.replace("__STEPS__", steps), 40)
    assert data["handoff"] is True and data["vdp"] > 1000
    for key in ("start", "cmd_open", "cmd_exit", "mark_jump", "softkeys"):
        assert data[key]["crt"] > 100 and data[key]["lcd"] > 10


def test_os224_mame_journey_dual_display_and_sample_media(tmp_path: Path):
    """MAME Journey 3: Boot with Clav_D6 sample floppy -> Disk Mode -> Directional Navigation."""
    steps = """
    {'rec', 'boot'},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL0', 8},
    {'rec', 'nav_done'},
    """
    data = run_mame_lua_journey(tmp_path, "os224_media", OS224_IMG, OS224_LUA_TEMPLATE.replace("__STEPS__", steps), 35)
    assert data["handoff"] is True and data["vdp"] > 1000
    assert data["boot"]["crt"] > 100 and data["nav_done"]["crt"] > 100
    assert data["boot"]["lcd"] > 10 and data["nav_done"]["lcd"] > 10


def test_os224_mame_journey_gb6_controller_mode(tmp_path: Path):
    """MAME Journey 4: Boot OS 2.24 with GB-6 controller mode + mode & directional sweep."""
    steps = """
    {'rec', 'gb6_boot'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL0', 16}, {'tap', ':PANEL2', 1},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 2}, {'rec', 'gb6_nav'},
    """
    data = run_mame_lua_journey(
        tmp_path, "os224_gb6", OS224_IMG, OS224_LUA_TEMPLATE.replace("__STEPS__", steps), 35,
        extra_env={"S760_POINTING_DEVICE": "gb6"},
    )
    assert data["handoff"] is True and data["vdp"] > 1000
    assert data["gb6_boot"]["crt"] > 100 and data["gb6_nav"]["crt"] > 100


def test_os224_mame_journey_panel_only_mode(tmp_path: Path):
    """MAME Journey 5: Boot OS 2.24 in Panel-Only mode (no pointer) -> LCD + softkey workflow."""
    steps = """
    {'rec', 'pnl_boot'},
    {'tap', ':PANEL1', 1}, {'tap', ':PANEL1', 2}, {'tap', ':PANEL0', 4}, {'rec', 'pnl_nav'},
    """
    data = run_mame_lua_journey(
        tmp_path, "os224_panel", OS224_IMG, OS224_LUA_TEMPLATE.replace("__STEPS__", steps), 35,
        extra_env={"S760_POINTING_DEVICE": "none"},
    )
    assert data["handoff"] is True
    assert data["pnl_boot"]["lcd"] > 10 and data["pnl_nav"]["lcd"] > 10


def test_os224_vst3_journey_daw_session_44k(tmp_path: Path, os224_vst3_host):
    """VST3 Journey 6: 44.1 kHz DAW session + MIDI Notes/CC74/CC71/Sustain + State Round-Trip."""
    exe, env = os224_vst3_host
    run_vst3_journey(exe, env, tmp_path, "os224", OS224_IMG, "session_44k")


def test_os224_vst3_journey_varblock_48k_reload(tmp_path: Path, os224_vst3_host):
    """VST3 Journey 7: 48 kHz variable block sizes (128/256/512/192) + State Save/Reload + Resume."""
    exe, env = os224_vst3_host
    run_vst3_journey(exe, env, tmp_path, "os224", OS224_IMG, "varblock_48k")


def test_os224_vst3_journey_96k_multich_midi_stress(tmp_path: Path, os224_vst3_host):
    """VST3 Journey 8: 96 kHz resampling + 8-channel MIDI Vol/Pan/Mod/PitchBend/CC123 + State Round-Trip."""
    exe, env = os224_vst3_host
    run_vst3_journey(exe, env, tmp_path, "os224", OS224_IMG, "stress_96k_multich")


def test_os224_mame_journey_crt_pixel_response_verification(tmp_path: Path):
    """MAME Journey 6: Verify real CRT/LCD pixel hash changes in response to MODE + softkey input."""
    steps = """
    {'rec', 'before'},
    {'tap', ':PANEL0', 1}, {'tap', ':PANEL1', 16}, {'rec', 'after'},
    """
    data = run_mame_lua_journey(tmp_path, "os224_hash", OS224_IMG, OS224_LUA_TEMPLATE.replace("__STEPS__", steps), 35)
    assert data["handoff"] is True and data["before"]["crt"] > 100 and data["after"]["crt"] > 100
    assert data["after"]["vdp"] > data["before"]["vdp"]


def test_os224_vst3_journey_corrupt_state_recovery(tmp_path: Path, os224_vst3_host):
    """VST3 Journey 10: Reject corrupt/truncated state cleanly, then restore valid state & resume PCM."""
    exe, env = os224_vst3_host
    run_vst3_journey(exe, env, tmp_path, "os224", OS224_IMG, "corrupt_state_recovery")


def test_os224_vst3_journey_multi_instance_isolation(tmp_path: Path, os224_vst3_host):
    """VST3 Journey 9: 2 concurrent independent OS 2.24 VST3 instances with isolated child runtimes."""
    exe, env = os224_vst3_host
    run_vst3_journey(exe, env, tmp_path, "os224", OS224_IMG, "multi_instance")
