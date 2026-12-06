"""E2E Test Suite 3: S-760FX Real-Time Effects OS (S760FX.IMG)
Covers end-to-end user journeys in BOTH Native MAME (3 journeys) and Native VST3 (3 journeys).
"""
from pathlib import Path
import pytest

from tests.e2e_harness import (
    S760FX_IMG,
    build_vst3_journey_host,
    run_mame_lua_journey,
    run_vst3_journey,
)

S760FX_LUA_TEMPLATE = r"""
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
        if handoff and now >= 13.0 then idx = idx + 1; t0 = now end
    elseif k == 'rec' then
        if (now - t0) >= 0.80 then rec(a[2]); idx = idx + 1; t0 = now end
    elseif k == 'tap' then
        if sub == 0 and (now - t0) >= 0.25 then set_in(a[2], a[3], 1); t0 = now; sub = 1
        elseif sub == 1 and (now - t0) >= 0.25 then set_in(a[2], a[3], 0); t0 = now; idx = idx + 1; sub = 0 end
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
def s760fx_vst3_host(tmp_path_factory):
    return build_vst3_journey_host(tmp_path_factory.mktemp("vst3_s760fx"))


def test_s760fx_mame_journey_filter_mod_audition(tmp_path: Path):
    """MAME Journey 1: Boot -> Page 1 FILTER (cycle mode + adjust) -> Page 2 MOD -> F5 Audition."""
    steps = """
    {'rec', 'p1_filter'},
    {'tap', ':PANEL0', 16}, {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16}, {'rec', 'p1_edited'},
    {'tap', ':PANEL3', 1},  {'rec', 'p2_mod'},
    {'tap', ':PANEL1', 4},  {'rec', 'audition'},
    """
    data = run_mame_lua_journey(tmp_path, "fx_filter_mod", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 35)
    assert data["handoff"] is True and data["vdp"] > 1000
    for k in ("p1_filter", "p1_edited", "p2_mod", "audition"):
        assert data[k]["crt"] > 100 and data[k]["lcd"] > 50


def test_s760fx_mame_journey_fx_lofi_presets_sys(tmp_path: Path):
    """MAME Journey 2: Page 3 FX/LO-FI (Delay/Freeze/Lo-Fi) -> Page 4 PRESETS/SYS -> Return to Page 1."""
    steps = """
    {'tap', ':PANEL1', 1}, {'rec', 'p3_fx'},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16}, {'rec', 'p3_edited'},
    {'tap', ':PANEL1', 2}, {'rec', 'p4_sys'},
    {'tap', ':PANEL2', 1}, {'rec', 'p1_return'},
    """
    data = run_mame_lua_journey(tmp_path, "fx_lofi_sys", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 35)
    assert data["handoff"] is True and data["vdp"] > 1000
    for k in ("p3_fx", "p3_edited", "p4_sys", "p1_return"):
        assert data[k]["crt"] > 100 and data[k]["lcd"] > 50


def test_s760fx_mame_journey_panel_only_graphical_lcd(tmp_path: Path):
    """MAME Journey 3: Panel-Only (No OP-760 CRT) boot -> navigate Pages 1..4 purely on 156x64 LCD."""
    steps = """
    {'rec', 'lcd_p1'},
    {'tap', ':PANEL3', 1}, {'rec', 'lcd_p2'},
    {'tap', ':PANEL1', 1}, {'rec', 'lcd_p3'},
    {'tap', ':PANEL1', 2}, {'rec', 'lcd_p4'},
    """
    data = run_mame_lua_journey(
        tmp_path, "fx_panel_only", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 35,
        extra_env={"S760_POINTING_DEVICE": "none", "S760_NO_CRT": "1"},
    )
    assert data["handoff"] is True
    for k in ("lcd_p1", "lcd_p2", "lcd_p3", "lcd_p4"):
        assert data[k]["lcd"] > 50


def test_s760fx_mame_journey_gb6_filter_sweep(tmp_path: Path):
    """MAME Journey 4: GB-6 controller mode -> cycle all 4 TVF modes (LPF/BPF/HPF/BYPASS) + F5 audition."""
    steps = """
    {'rec', 'lpf'},
    {'tap', ':PANEL0', 16}, {'rec', 'bpf'},
    {'tap', ':PANEL0', 16}, {'rec', 'hpf'},
    {'tap', ':PANEL0', 16}, {'rec', 'bypass'},
    {'tap', ':PANEL1', 4},  {'rec', 'aud'},
    """
    data = run_mame_lua_journey(
        tmp_path, "fx_gb6_tvf", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 40,
        extra_env={"S760_POINTING_DEVICE": "gb6"},
    )
    assert data["handoff"] is True and data["vdp"] > 1000
    for k in ("lpf", "bpf", "hpf", "bypass", "aud"):
        assert data[k]["crt"] > 100 and data[k]["lcd"] > 50


def test_s760fx_mame_journey_freeze_lofi_clock_combo(tmp_path: Path):
    """MAME Journey 5: Page 3 FX/LO-FI -> step across Delay, Chorus, Freeze, SR Decimate, Bits, Drive, HW Clock."""
    steps = """
    {'tap', ':PANEL1', 1}, {'rec', 'p3_start'},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16},
    {'rec', 'p3_combo'},
    """
    data = run_mame_lua_journey(tmp_path, "fx_lofi_combo", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 40)
    assert data["handoff"] is True and data["vdp"] > 1000
    assert data["p3_start"]["crt"] > 100 and data["p3_combo"]["crt"] > 100
    assert data["p3_combo"]["lcd"] > 50


def test_s760fx_mame_journey_presets_user_storage_bypass(tmp_path: Path):
    """MAME Journey 6: Page 4 PRESETS/SYS -> cycle Factory Preset, User Slot, Storage (FDD/SCSI1), Master Bypass."""
    steps = """
    {'tap', ':PANEL1', 2}, {'rec', 'p4_start'},
    {'tap', ':PANEL0', 16}, {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16},
    {'tap', ':PANEL0', 4}, {'tap', ':PANEL0', 16}, {'rec', 'p4_edited'},
    """
    data = run_mame_lua_journey(tmp_path, "fx_p4_sys", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 40)
    assert data["handoff"] is True and data["vdp"] > 1000
    assert data["p4_start"]["crt"] > 100 and data["p4_edited"]["crt"] > 100
    assert data["p4_edited"]["lcd"] > 50


def test_s760fx_vst3_journey_live_fx_session_44k(tmp_path: Path, s760fx_vst3_host):
    """VST3 Journey 7: 44.1 kHz live insert audio + MIDI CC74/CC71 filter sweeps + State Round-Trip."""
    exe, env = s760fx_vst3_host
    run_vst3_journey(exe, env, tmp_path, "s760fx", S760FX_IMG, "session_44k")


def test_s760fx_vst3_journey_varblock_48k_reload(tmp_path: Path, s760fx_vst3_host):
    """VST3 Journey 8: 48 kHz variable block sizes + State Save/Reload + Resume on S760FX.IMG."""
    exe, env = s760fx_vst3_host
    run_vst3_journey(exe, env, tmp_path, "s760fx", S760FX_IMG, "varblock_48k")


def test_s760fx_vst3_journey_96k_multich_midi_stress(tmp_path: Path, s760fx_vst3_host):
    """VST3 Journey 9: 96 kHz resampling + 8-channel MIDI automation/PitchBend/CC123 + State Round-Trip."""
    exe, env = s760fx_vst3_host
    run_vst3_journey(exe, env, tmp_path, "s760fx", S760FX_IMG, "stress_96k_multich")


def test_s760fx_mame_journey_p4_user_slot_save_and_crt_change(tmp_path: Path):
    """MAME Journey 7: Page 1 -> Page 4 F5 Save User Slot -> verify distinct CRT & LCD pixel hashes."""
    steps = """
    {'rec', 'p1'},
    {'tap', ':PANEL1', 2}, {'tap', ':PANEL1', 4}, {'rec', 'p4_saved'},
    """
    data = run_mame_lua_journey(tmp_path, "fx_p4_save", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 35)
    assert data["handoff"] is True and data["p1"]["crt"] > 100 and data["p4_saved"]["crt"] > 100
    assert data["p1"]["ch"] != data["p4_saved"]["ch"], "CRT pixels did not change between Page 1 and Page 4"
    assert data["p1"]["lh"] != data["p4_saved"]["lh"], "LCD pixels did not change between Page 1 and Page 4"


def test_s760fx_mame_journey_ic30_eq_bus_and_eeprom_crt(tmp_path: Path):
    """MAME Journey 8 (CRT): Page 4 -> navigate to OUTBUS, LOW EQ, HI EQ, F5 Save EEPROM -> verify live CRT/LCD."""
    steps = """
    {'tap', ':PANEL3', 2}, {'rec', 'p4_init'},
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2},
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2},
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 8}, -- OUTBUS -> 3/4
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 8}, -- LOW EQ -> +1 dB
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 8}, -- HI EQ -> +1 dB
    {'tap', ':PANEL2', 4}, {'rec', 'p4_ic30_saved'},
    """
    data = run_mame_lua_journey(tmp_path, "fx_ic30_crt", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 45)
    assert data["handoff"] is True and data["vdp"] > 1000
    assert data["p4_init"]["crt"] > 100 and data["p4_ic30_saved"]["crt"] > 100
    assert data["p4_init"]["ch"] != data["p4_ic30_saved"]["ch"]


def test_s760fx_mame_journey_ic30_eq_bus_and_eeprom_rack(tmp_path: Path):
    """MAME Journey 9 (Rack Panel-Only): Page 4 -> OUTBUS / LOW EQ / HI EQ + F5 Save EEPROM on LCD only."""
    steps = """
    {'tap', ':PANEL3', 2}, {'rec', 'p4_init'},
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2},
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2},
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 8}, -- OUTBUS -> 3/4
    {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 2}, {'tap', ':PANEL0', 8}, -- LOW EQ -> +1 dB
    {'tap', ':PANEL2', 4}, {'rec', 'p4_ic30_saved'},
    """
    data = run_mame_lua_journey(
        tmp_path, "fx_ic30_rack", S760FX_IMG, S760FX_LUA_TEMPLATE.replace("__STEPS__", steps), 45,
        extra_env={"S760_POINTING_DEVICE": "none", "S760_NO_CRT": "1"},
    )
    assert data["handoff"] is True
    assert data["p4_init"]["lcd"] > 50 and data["p4_ic30_saved"]["lcd"] > 50


def test_s760fx_vst3_journey_corrupt_state_recovery(tmp_path: Path, s760fx_vst3_host):
    """VST3 Journey 11: Reject corrupt/truncated state cleanly, then restore valid state & resume PCM."""
    exe, env = s760fx_vst3_host
    run_vst3_journey(exe, env, tmp_path, "s760fx", S760FX_IMG, "corrupt_state_recovery")


def test_s760fx_vst3_journey_multi_instance_isolation(tmp_path: Path, s760fx_vst3_host):
    """VST3 Journey 10: 2 concurrent independent S-760FX VST3 instances with isolated child runtimes."""
    exe, env = s760fx_vst3_host
    run_vst3_journey(exe, env, tmp_path, "s760fx", S760FX_IMG, "multi_instance")
