"""OS Next user journeys in native MAME and the native VST3 host."""
from pathlib import Path
import pytest

from tests import s760_panel_hw as panel
from tests.e2e_harness import (
    OSNEXT_IMG,
    SAMPLE_CLAV,
    build_vst3_journey_host,
    run_mame_lua_journey,
    run_vst3_journey,
)


def _osnext_lua(syms: dict[str, int], steps: str) -> str:
    keys = ", ".join(
        f"{name}={{'{key[0]}', {key[1]}}}"
        for name, key in vars(panel).items() if isinstance(key, tuple)
    )
    return f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_STAGE, A_ERR, A_SCR = {hex(syms['os_boot_stage'])}, {hex(syms['os_last_error'])}, {hex(syms['os_active_screen'])}
local A_ITEMS, A_LOADED, A_FRAMES = {hex(syms['os_storage_items'])}, {hex(syms['os_ed_loaded'])}, {hex(syms['os_frame_count'])}
local lv = 0
_G.vt = p:install_write_tap(0xe800, 0xe81f, 'vs', function() lv = m.time:as_double() end)
local function r16(a) return p:read_u16(a) end
local keys = {{{keys}}}
local function set_in(key, val)
    local binding = assert(keys[key], key)
    local port = assert(m.ioport.ports[binding[1]], binding[1])
    port:field(binding[2]):set_value(val)
end
local function lit(tag)
    local s = m.screens[tag]
    if not s then return 0 end
    local pix = s:pixels(); local n = #pix; local c = 0
    for i = 1, n, 16 do
        if ((pix:byte(i) or 0) + (pix:byte(i+1) or 0) + (pix:byte(i+2) or 0)) >= 250 then c = c + 1 end
    end
    return c
end
local res = {{}}
local function rec(k)
    res[k] = {{stage=r16(A_STAGE), err=r16(A_ERR), scr=r16(A_SCR), items=r16(A_ITEMS), loaded=r16(A_LOADED), frames=r16(A_FRAMES), crt=lit(':crt_screen'), lcd=lit(':lcd_screen')}}
end
local actions = {{
    {{'wait_boot'}},
    {steps}
    {{'exit'}}
}}
local idx, sub, t0, f0 = 1, 0, 0, 0
emu.register_frame_done(function()
    if idx > #actions then return end
    local now = m.time:as_double(); local a = actions[idx]; local k = a[1]
    if k == 'wait_boot' then
        if r16(A_STAGE) == 4 and now > 11.0 and (now - lv) > 0.50 then idx = idx + 1; t0 = now end
    elseif k == 'rec' then
        if (now - lv) > 0.25 and (now - t0) > 0.20 then rec(a[2]); idx = idx + 1; t0 = now end
    elseif k == 'tap' or k == 'tap_load' then
        local maxw = (k == 'tap_load') and 95.0 or 10.0
        if sub == 0 and (now - lv) > 0.25 and (now - t0) >= 0.20 then
            f0 = r16(A_FRAMES); set_in(a[2], 1); t0 = now; sub = 1
        elseif sub == 1 and (now - t0) >= 0.05 and (r16(A_FRAMES) ~= f0 or (now - t0) >= maxw) then
            set_in(a[2], 0); t0 = now; sub = 2
        elseif sub == 2 and (now - lv) > 0.25 and (now - t0) >= 0.25 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'chord' then
        if sub == 0 and (now - lv) > 0.25 and (now - t0) >= 0.20 then
            f0 = r16(A_FRAMES); set_in(a[2], 1); set_in(a[3], 1); t0 = now; sub = 1
        elseif sub == 1 and (now - t0) >= 0.05 and (r16(A_FRAMES) ~= f0 or (now - t0) >= 10.0) then
            set_in(a[3], 0); set_in(a[2], 0); t0 = now; sub = 2
        elseif sub == 2 and (now - lv) > 0.25 and (now - t0) >= 0.25 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'exit' then
        local f = assert(io.open('journey.json', 'w'))
        f:write('{{')
        local first = true
        for name, v in pairs(res) do
            if not first then f:write(',') end
            first = false
            f:write(string.format('"%s":{{"stage":%d,"err":%d,"scr":%d,"items":%d,"loaded":%d,"frames":%d,"crt":%d,"lcd":%d}}',
                name, v.stage, v.err, v.scr, v.items, v.loaded, v.frames, v.crt, v.lcd))
        end
        f:write('}}\\n'); f:close(); m:exit(); idx = idx + 1
    end
end)
"""


@pytest.fixture(scope="module")
def osnext_vst3_host(tmp_path_factory):
    return build_vst3_journey_host(tmp_path_factory.mktemp("vst3_osnext"))


def test_osnext_mame_journey_media_to_sample_dsp(tmp_path: Path, os_next_firmware):
    """MAME Journey 1: BlueSCSI mount 01_CLAV_D6.IMG -> Load sample -> F3 Audition -> SAMPLE P1/P2/P3."""
    image, symbols = os_next_firmware
    steps = """
    {'rec', 'bluescsi'},
    {'tap', 'F1'}, {'rec', 'roland'},
    {'tap_load', 'F1'}, {'tap_load', 'F3'}, {'rec', 'loaded'},
    {'tap', 'MODE'}, {'tap', 'RIGHT'}, {'tap', 'RIGHT'}, {'tap', 'RIGHT'}, {'tap', 'F1'},
    {'rec', 'sample_p1'},
    {'tap', 'F3'}, {'rec', 'sample_p2'},
    {'tap', 'F3'}, {'rec', 'sample_p3'},
    """
    data = run_mame_lua_journey(tmp_path, "osnext_media", image, _osnext_lua(symbols, steps), 260, bluescsi_img=SAMPLE_CLAV)
    assert data["roland"]["items"] >= 10 and data["loaded"]["loaded"] >= 1
    for k in ("sample_p1", "sample_p2", "sample_p3"):
        assert data[k]["scr"] == 3 and data[k]["crt"] > 100 and data[k]["lcd"] > 50


def test_osnext_mame_journey_perform_patch_mixer(tmp_path: Path, os_next_firmware):
    """MAME Journey 2: Quick Jump -> PERFORM P1..P4 -> PATCH P1..P3 (LPF/BPF/HPF) -> MIXER Mute+Solo."""
    image, symbols = os_next_firmware
    steps = """
    {'tap', 'MODE'}, {'tap', 'RIGHT'}, {'tap', 'F1'}, {'rec', 'perf_p1'},
    {'tap', 'F3'}, {'rec', 'perf_p2'},
    {'tap', 'F3'}, {'rec', 'perf_p3'},
    {'tap', 'F3'}, {'rec', 'perf_p4'},
    {'tap', 'RIGHT'}, {'tap', 'F1'}, {'tap', 'F1'}, {'rec', 'patch_p1'},
    {'tap', 'F3'}, {'rec', 'patch_p2'},
    {'tap', 'F3'}, {'rec', 'patch_p3'},
    {'tap', 'RIGHT'}, {'tap', 'RIGHT'},
    {'tap', 'F1'}, {'tap', 'F3'}, {'rec', 'mixer'},
    """
    data = run_mame_lua_journey(tmp_path, "osnext_synth", image, _osnext_lua(symbols, steps), 90)
    assert data["perf_p1"]["scr"] == 1 and data["perf_p4"]["scr"] == 1
    assert data["patch_p1"]["scr"] == 2 and data["patch_p3"]["scr"] == 2
    assert data["mixer"]["scr"] == 4 and data["mixer"]["crt"] > 100 and data["mixer"]["lcd"] > 50


def test_osnext_mame_journey_system_diag_quicksample_theme(tmp_path: Path, os_next_firmware):
    """MAME Journey 3: SYSTEM P1/P2 -> Shift+MODE Service Diag -> Shift+F2 Panic -> Shift+F3 Theme -> Shift+F1 Quick-Sample."""
    image, symbols = os_next_firmware
    steps = """
    {'tap', 'MODE'}, {'tap', 'LEFT'}, {'tap', 'F1'}, {'rec', 'sys_p1'},
    {'tap', 'F3'}, {'rec', 'sys_p2'},
    {'chord', 'SHIFT', 'MODE'}, {'rec', 'diag'},
    {'chord', 'SHIFT', 'F2'}, {'rec', 'panic'},
    {'chord', 'SHIFT', 'F3'}, {'rec', 'theme'},
    {'chord', 'SHIFT', 'F1'}, {'rec', 'qsamp'},
    """
    data = run_mame_lua_journey(
        tmp_path, "osnext_sys", image, _osnext_lua(symbols, steps), 80,
        extra_env={"S760_NATIVE_ADC": "1", "S760_NATIVE_WAVE_MONITOR": "1"},
    )
    assert data["sys_p1"]["scr"] == 5 and data["diag"]["scr"] == 5
    assert data["qsamp"]["scr"] == 3 and data["qsamp"]["loaded"] >= 1


def test_osnext_mame_journey_dsp_undo_defrag_delete(tmp_path: Path, os_next_firmware):
    """MAME Journey 4: Quick-Sample -> SAMPLE P1 (SNAP/SLICE/NORM/UNDO) -> P2 (XFADE/TRIM/8BIT) -> P3 (REV/DFRAG) -> SYSTEM Delete Last."""
    image, symbols = os_next_firmware
    steps = """
    {'chord', 'SHIFT', 'F1'}, {'rec', 'recorded'},
    {'tap', 'F1'}, {'tap', 'DOWN'}, {'tap', 'F1'}, {'tap', 'DOWN'}, {'tap', 'F1'}, {'rec', 'p1_dsp'},
    {'tap', 'F3'}, {'tap', 'F1'}, {'tap', 'DOWN'}, {'tap', 'F1'}, {'rec', 'p2_dsp'},
    {'tap', 'F3'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'F1'}, {'rec', 'p3_rev'},
    {'tap', 'RIGHT'}, {'tap', 'RIGHT'}, {'tap', 'F3'},
    {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'},
    {'tap', 'F1'}, {'tap', 'F1'}, {'rec', 'deleted'},
    """
    data = run_mame_lua_journey(
        tmp_path, "osnext_dsp_chain", image, _osnext_lua(symbols, steps), 240,
        extra_env={"S760_NATIVE_ADC": "1", "S760_NATIVE_WAVE_MONITOR": "1"},
    )
    assert data["recorded"]["scr"] == 3 and data["recorded"]["loaded"] >= 1
    assert data["p1_dsp"]["loaded"] >= 2
    assert data["p2_dsp"]["scr"] == 3 and data["p3_rev"]["scr"] == 3
    assert data["deleted"]["scr"] == 5 and data["deleted"]["loaded"] == data["p1_dsp"]["loaded"] - 1


def test_osnext_mame_journey_setlist_mark_jump_writeprotect(tmp_path: Path, os_next_firmware):
    """MAME Journey 5: PERFORM P2 Save/Init/Recall Setlist -> SYSTEM P2 Mark -> Navigate -> Jump To Mark -> Write Protect."""
    image, symbols = os_next_firmware
    steps = """
    {'tap', 'MODE'}, {'tap', 'RIGHT'}, {'tap', 'F1'},
    {'tap', 'F3'},
    {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'},
    {'tap', 'F1'}, {'tap', 'DOWN'}, {'tap', 'F1'}, {'rec', 'setlist_ok'},
    {'tap', 'MODE'}, {'tap', 'LEFT'}, {'tap', 'LEFT'}, {'tap', 'F1'}, {'tap', 'F3'},
    {'tap', 'F1'}, {'rec', 'marked'},
    {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'},
    {'tap', 'F1'}, {'tap', 'F1'}, {'rec', 'wp_toggled'},
    """
    data = run_mame_lua_journey(tmp_path, "osnext_setlist_mark", image, _osnext_lua(symbols, steps), 100)
    assert data["setlist_ok"]["scr"] == 1
    assert data["marked"]["scr"] == 5 and data["wp_toggled"]["scr"] == 5


def test_osnext_mame_journey_multi_image_bluescsi_switch(tmp_path: Path, os_next_firmware):
    """MAME Journey 6: BlueSCSI mount 01_CLAV_D6.IMG -> F2 Back -> DOWN -> mount 02_ACOUSTIC.IMG."""
    image, symbols = os_next_firmware
    steps = """
    {'rec', 'list_imgs'},
    {'tap', 'F1'}, {'rec', 'img1'},
    {'tap', 'F2'}, {'tap', 'DOWN'}, {'tap', 'F1'}, {'rec', 'img2'},
    """
    data = run_mame_lua_journey(tmp_path, "osnext_multi_img", image, _osnext_lua(symbols, steps), 90, bluescsi_img=SAMPLE_CLAV)
    assert data["list_imgs"]["items"] >= 2
    assert data["img1"]["items"] >= 10 and data["img2"]["items"] >= 1


def test_osnext_mame_journey_panel_only_no_crt_all_screens(tmp_path: Path, os_next_firmware):
    """MAME Journey 7: Panel-Only (no OP-760 CRT) boot -> traverse all 6 screens purely on 160x64 graphical LCD."""
    image, symbols = os_next_firmware
    steps = """
    {'rec', 's0'},
    {'tap', 'MODE'}, {'tap', 'RIGHT'}, {'tap', 'F1'}, {'rec', 's1'},
    {'tap', 'RIGHT'}, {'rec', 's2'},
    {'tap', 'RIGHT'}, {'rec', 's3'},
    {'tap', 'RIGHT'}, {'rec', 's4'},
    {'tap', 'RIGHT'}, {'rec', 's5'},
    """
    data = run_mame_lua_journey(
        tmp_path, "osnext_panel_only", image, _osnext_lua(symbols, steps), 75,
        extra_env={"S760_POINTING_DEVICE": "none", "S760_F00A": "80"},
    )
    for idx, k in enumerate(("s0", "s1", "s2", "s3", "s4", "s5")):
        assert data[k]["scr"] == idx and data[k]["lcd"] > 50


def test_osnext_vst3_journey_daw_session_44k(tmp_path: Path, osnext_vst3_host):
    """VST3 Journey 8: 44.1 kHz DAW session running S760NEXT.IMG + MIDI/CC74/CC71 + State Round-Trip."""
    exe, env = osnext_vst3_host
    run_vst3_journey(exe, env, tmp_path, "osnext", OSNEXT_IMG, "session_44k")


def test_osnext_vst3_journey_varblock_48k_reload(tmp_path: Path, osnext_vst3_host):
    """VST3 Journey 9: 48 kHz variable block sizes + State Save/Reload + Resume on S760NEXT.IMG."""
    exe, env = osnext_vst3_host
    run_vst3_journey(exe, env, tmp_path, "osnext", OSNEXT_IMG, "varblock_48k")


def test_osnext_vst3_journey_96k_multich_midi_stress(tmp_path: Path, osnext_vst3_host):
    """VST3 Journey 10: 96 kHz resampling + 8-channel MIDI Vol/Pan/Mod/PitchBend/CC123 + State Round-Trip."""
    exe, env = osnext_vst3_host
    run_vst3_journey(exe, env, tmp_path, "osnext", OSNEXT_IMG, "stress_96k_multich")


def test_osnext_mame_journey_patch_88key_audition_and_wp_guard(tmp_path: Path, os_next_firmware):
    """MAME Journey 8: PATCH P3/3 88-Key Audition [F1] + SYSTEM P2/2 Write Protect ON blocking Format."""
    image, symbols = os_next_firmware
    steps = """
    {'tap', 'MODE'}, {'tap', 'RIGHT'}, {'tap', 'RIGHT'}, {'tap', 'F1'},
    {'tap', 'F3'}, {'tap', 'F3'},
    {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'},
    {'tap', 'F1'}, {'rec', 'audition_sent'},
    {'tap', 'RIGHT'}, {'tap', 'RIGHT'}, {'tap', 'RIGHT'}, {'tap', 'F3'},
    {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'}, {'tap', 'DOWN'},
    {'tap', 'F1'}, {'tap', 'UP'}, {'tap', 'F1'}, {'rec', 'wp_guarded'},
    """
    data = run_mame_lua_journey(tmp_path, "osnext_88key_wp", image, _osnext_lua(symbols, steps), 110)
    assert data["audition_sent"]["scr"] == 2 and data["audition_sent"]["err"] == 0
    assert data["wp_guarded"]["scr"] == 5 and data["wp_guarded"]["err"] == 0


def test_osnext_vst3_journey_corrupt_state_recovery(tmp_path: Path, osnext_vst3_host):
    """VST3 Journey 12: Reject corrupt/truncated state cleanly, then restore valid state & resume PCM."""
    exe, env = osnext_vst3_host
    run_vst3_journey(exe, env, tmp_path, "osnext", OSNEXT_IMG, "corrupt_state_recovery")


def test_osnext_vst3_journey_multi_instance_isolation(tmp_path: Path, osnext_vst3_host):
    """VST3 Journey 11: 2 concurrent independent OS Next VST3 instances with isolated child runtimes."""
    exe, env = osnext_vst3_host
    run_vst3_journey(exe, env, tmp_path, "osnext", OSNEXT_IMG, "multi_instance")
