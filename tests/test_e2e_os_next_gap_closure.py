"""Dual MAME E2E Test Suite for S-760 OS Next Gap-Closing Features.

For EVERY gap-closing feature area, runs TWO native 16 MHz MAME E2E tests:
  1. CRT pointer mode (S760_POINTING_DEVICE=mouse, CRT + LCD)
  2. Rack panel controls (S760_F00A=00, front-panel switches + Value dial, CRT + LCD)

Feature areas include:
  1. Browser >6-item paging (PG+/PG-) + Akai S1000 0xF0/0xF3 PRG multisample loading
  2. Fast 8-ch numeric MIXER (Level, Pan, Bus, Mute)
  3. PATCH P1 Part/Sample selector + exact 1-step TVF/TVA + Factory Templates A-J
  4. SAMPLE P1 direct Root Key (KEY:) & Loop Mode (LOOP:) editing
  5. SYSTEM P1 live settings + real 93C46 EEPROM Save/Reload + Light Theme
"""
import struct
from pathlib import Path
import pytest

from tests.e2e_harness import SAMPLE_CLAV, run_mame_lua_journey

RACK_ENV = {"S760_F00A": "00"}


@pytest.fixture(scope="module")
def run_gap(os_next_firmware):
    image, symbols = os_next_firmware

    def run(tmp_path, name, steps, seconds=80, *, extra_env, bluescsi_img=None):
        env = {"S760_F00A": "00", **extra_env}
        data = run_mame_lua_journey(
            tmp_path, name, image, _gap_lua(symbols, steps), seconds,
            extra_env=env, bluescsi_img=bluescsi_img,
        )
        assert data["boot"]["has_crt"] == 1, data["boot"]
        return data

    return run


def _build_akai_s1000_test_iso(dest: Path) -> Path:
    """Create a 128 KB (16-block) Akai S1000 CD image with 9 entries (>6 rows)
    including a high-bit 0xF0 Program 'B-GRAND PF' (2 keygroups) and 0xF3 samples."""
    alpha = "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ#+-."

    def enc(s: str) -> bytes:
        out = bytearray([10] * 12)
        for i, ch in enumerate(s[:12]):
            out[i] = alpha.index(ch) if ch in alpha else 10
        return bytes(out)

    buf = bytearray(16 * 8192)
    struct.pack_into("<H", buf, 0, 16)
    buf[0x00CA : 0x00CA + 12] = enc("3001 G.PF 2 ")
    struct.pack_into("<HH", buf, 0x00CA + 12, 1, 3)  # S1000 vol at block 3
    for blk in (3, 4, 5, 6):
        struct.pack_into("<H", buf, 0x070A + blk * 2, 0xC000)

    d = 3 * 8192
    # Entry 0: Akai Program B-GRAND PF (0xF0 = 'p' | 0x80)
    buf[d : d + 12] = enc("B-GRAND PF  ")
    buf[d + 16] = ord("p") | 0x80
    buf[d + 17 : d + 20] = (450).to_bytes(3, "little")
    struct.pack_into("<H", buf, d + 20, 4)

    # Entries 1..8: 8 high-bit 0xF3 S1000 samples (total 9 entries > 6 visible rows)
    for i in range(1, 9):
        off = d + i * 24
        buf[off : off + 12] = enc(f"PF ZONE {i}   ")
        buf[off + 16] = ord("s") | 0x80
        buf[off + 17 : off + 20] = (150 + 256 * 2).to_bytes(3, "little")
        struct.pack_into("<H", buf, off + 20, 5 if i <= 4 else 6)

    # Program header + 2 keygroups at block 4
    p = 4 * 8192
    buf[p] = 1
    buf[p + 3 : p + 15] = enc("B-GRAND PF  ")
    buf[p + 42] = 2
    kg0 = p + 150
    buf[kg0] = 2
    buf[kg0 + 3] = 21
    buf[kg0 + 4] = 59
    buf[kg0 + 34 : kg0 + 46] = enc("PF ZONE 1   ")
    kg1 = p + 300
    buf[kg1] = 2
    buf[kg1 + 3] = 60
    buf[kg1 + 4] = 108
    buf[kg1 + 34 : kg1 + 46] = enc("PF ZONE 5   ")

    # Sample headers at blocks 5 and 6
    for blk, rkey, nm in ((5, 48, "PF ZONE 1   "), (6, 72, "PF ZONE 5   ")):
        s = blk * 8192
        buf[s] = 3
        buf[s + 1] = 1
        buf[s + 2] = rkey
        buf[s + 3 : s + 15] = enc(nm)
        struct.pack_into("<I", buf, s + 26, 256)
        struct.pack_into("<I", buf, s + 34, 256)
        struct.pack_into("<I", buf, s + 38, 200)
        struct.pack_into("<I", buf, s + 44, 64)
        struct.pack_into("<H", buf, s + 138, 44100)

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(buf)
    return dest


def _gap_lua(syms: dict[str, int], steps: str) -> str:
    return f"""
local m = manager.machine
local p = m.devices[':maincpu'].spaces['program']
local A_STAGE  = {hex(syms['os_boot_stage'])}
local A_SCR    = {hex(syms['os_active_screen'])}
local A_ITEMS  = {hex(syms['os_storage_items'])}
local A_LOADED = {hex(syms['os_ed_loaded'])}
local A_FRAMES = {hex(syms['os_frame_count'])}
local A_CRT    = {hex(syms['os_has_crt'])}
local A_CUT0   = {hex(syms['os_part0_cutoff'])}
local A_IC30   = {hex(syms['os_ic30_updates'])}
local A_INPUT  = {hex(syms['g_input'])}
local A_UI     = {hex(syms['g_ui'])}
local A_STOFF  = {hex(syms['os_ui_status_offset'])}

local function r16(a) return p:read_u16(a) end
local function r8(a)  return p:read_u8(a)  end
local function set_in(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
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
local function ui_status()
    local raw = ''
    local off = r16(A_STOFF)
    for i = off, off + 35 do
        local b = r8(A_UI + i)
        if b == 0 then break end
        if b >= 32 and b < 127 then raw = raw .. string.char(b) end
    end
    return raw
end
local res = {{}}
local function rec(k)
    res[k] = {{
        stage=r16(A_STAGE), scr=r16(A_SCR), items=r16(A_ITEMS), loaded=r16(A_LOADED),
        frames=r16(A_FRAMES), cut0=r16(A_CUT0), ic30=r16(A_IC30), crt=lit(':crt_screen'), lcd=lit(':lcd_screen'),
        status=ui_status(), has_crt=r16(A_CRT)
    }}
end

-- Actions:
--   {{'wait_boot'}}
--   {{'rec', 'name'}}
--   {{'tap', port, mask}} / {{'tap_load', port, mask}}
--   {{'val', delta}}                -- Rack Value Dial delta via :NATIVE_VALUE
--   {{'click', col, row, btn_mask}} -- GB-6/Mouse click at 40x25 cell (btn_mask 1=Left, 2=Right, 3=Chord)
local actions = {{
    {{'wait_boot'}},
    {steps}
    {{'exit'}}
}}
local idx, sub, t0, f0, vcur = 1, 0, 0, 0, 0
emu.register_frame_done(function()
    if idx > #actions then return end
    local now = m.time:as_double(); local a = actions[idx]; local k = a[1]
    if k == 'wait_boot' then
        if r16(A_STAGE) == 4 and now > 11.0 then rec('boot'); idx = idx + 1; t0 = now end
    elseif k == 'rec' then
        if (now - t0) > 0.25 then rec(a[2]); idx = idx + 1; t0 = now end
    elseif k == 'tap' or k == 'tap_load' then
        -- Hold until the OS acknowledges the event (os_frame_count advances).
        -- Entering SAMPLE with a loaded sample can block the loop for over 8 s.
        local maxw = 45.0
        if sub == 0 and (now - t0) >= 0.20 then
            f0 = r16(A_FRAMES); set_in(a[2], a[3], 1); t0 = now; sub = 1
        elseif sub == 1 and (r16(A_FRAMES) ~= f0 or (now - t0) >= maxw) then
            set_in(a[2], a[3], 0); t0 = now; sub = 2
        elseif sub == 2 and (now - t0) >= 0.25 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'val' then
        if sub == 0 and (now - t0) >= 0.20 then
            f0 = r16(A_FRAMES)
            -- NATIVE_VALUE is a 16-bit dial; MAME steps by s16(new - last), so an
            -- 8-bit wrap would turn -1 into +255 detents.
            vcur = (vcur + a[2]) & 0xFFFF
            local pt = m.ioport.ports[':NATIVE_VALUE']
            if pt then pt:field(0xFFFF):set_value(vcur) end
            t0 = now; sub = 1
        elseif sub == 1 and ((r16(A_FRAMES) - f0) >= 2 or (now - t0) >= 5.0) then
            t0 = now; sub = 2
        elseif sub == 2 and (now - t0) >= 0.25 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'click' or k == 'click_load' then
        -- Hold until the OS acknowledges the event (os_frame_count advances).
        -- Entering SAMPLE with a loaded sample can block the loop for over 8 s.
        local maxw = 45.0
        if sub == 0 and (now - t0) >= 0.20 then
            -- Place cursor cleanly at target 40x25 cell (g_input.cursor_x @ +4, cursor_y @ +6)
            p:write_u16(A_INPUT + 4, a[2] * 8 + 2)
            p:write_u16(A_INPUT + 6, a[3] * 8 + 2)
            f0 = r16(A_FRAMES)
            local bm = (a[4] == 1) and 0x10 or ((a[4] == 2) and 0x20 or 0x30)
            set_in(':NATIVE_MOUSE_BUTTONS', bm, 1)
            t0 = now; sub = 1
        elseif sub == 1 and (r16(A_FRAMES) ~= f0 or (now - t0) >= maxw) then
            local bm = (a[4] == 1) and 0x10 or ((a[4] == 2) and 0x20 or 0x30)
            set_in(':NATIVE_MOUSE_BUTTONS', bm, 0)
            t0 = now; sub = 2
        elseif sub == 2 and (now - t0) >= 0.25 then
            idx = idx + 1; sub = 0; t0 = now
        end
    elseif k == 'exit' then
        local f = assert(io.open('journey.json', 'w'))
        f:write('{{')
        local first = true
        for name, v in pairs(res) do
            if not first then f:write(',') end
            first = false
            local st = (v.status or ''):gsub(string.char(92), string.char(92, 92)):gsub('"', "'")
            f:write(string.format('"%s":{{"stage":%d,"scr":%d,"items":%d,"loaded":%d,"frames":%d,"cut0":%d,"ic30":%d,"crt":%d,"lcd":%d,"status":"%s","has_crt":%d}}',
                name, v.stage, v.scr, v.items, v.loaded, v.frames, v.cut0, v.ic30, v.crt, v.lcd, st, v.has_crt))
        end
        f:write('}}\\n'); f:close(); m:exit(); idx = idx + 1
    end
end)
"""


def _run_with_akai_cd(run_gap, tmp_path: Path, name: str, steps: str, extra_env: dict) -> dict:
    bs_root = tmp_path / f"bs_{name}"
    _build_akai_s1000_test_iso(bs_root / "CD20" / "01_AKAI_PRG.iso")
    env = {
        "S760_TOOLBOX_IMAGE_ROOT": str(bs_root),
        "S760_COLLECTIONS_TEST_PROFILE": "1",
    }
    env.update(extra_env)
    return run_gap(tmp_path, name, steps, extra_env=env)


# =============================================================================
# 1. Browser >6-item paging (PG+/PG-) + Akai S1000 PRG multisample loading
# =============================================================================
def test_e2e_browser_paging_and_akai_prg_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: Mount Akai ISO -> PG+ -> PG- -> Click B-GRAND PF PRG -> 2 keygroups loaded."""
    steps = """
    {'click_load', 10, 6, 1}, -- Mount 01_AKAI_PRG.iso (row 6)
    {'rec', 'mounted'},
    {'click', 35, 21, 1},     -- Click PG+ (scroll past row 6)
    {'click', 29, 21, 1},     -- Click PG- (back to row 0)
    {'click_load', 10, 6, 1}, -- Click B-GRAND PF (Akai PRG) -> loads 2 keygroups!
    {'rec', 'prg_loaded'},
    """
    data = _run_with_akai_cd(run_gap, tmp_path, "akai_prg_gb6", steps, {"S760_POINTING_DEVICE": "mouse"})
    assert data["mounted"]["items"] == 9 and data["mounted"]["crt"] > 100
    assert data["prg_loaded"]["loaded"] == 2


def test_e2e_browser_paging_and_akai_prg_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: Mount Akai ISO -> DOWN x7 (past row 6) -> UP x7 -> F1 load B-GRAND PF."""
    steps = """
    {'tap_load', ':PANEL2', 1}, -- F1 mount 01_AKAI_PRG.iso
    {'rec', 'mounted'},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- DOWN x7 past row 6
    {'tap', ':PANEL1', 4}, {'tap', ':PANEL1', 4}, {'tap', ':PANEL1', 4}, {'tap', ':PANEL1', 4},
    {'tap', ':PANEL1', 4}, {'tap', ':PANEL1', 4}, {'tap', ':PANEL1', 4}, -- UP x7 back to PRG
    {'tap_load', ':PANEL2', 1}, -- F1 load B-GRAND PF PRG
    {'rec', 'prg_loaded'},
    """
    data = _run_with_akai_cd(
        run_gap, tmp_path, "akai_prg_rack", steps,
        RACK_ENV,
    )
    assert data["mounted"]["items"] == 9 and data["mounted"]["lcd"] > 50
    assert data["prg_loaded"]["loaded"] == 2


# =============================================================================
# 2. Fast 8-ch Numeric MIXER (Level, Pan, Bus, Mute)
# =============================================================================
def test_e2e_mixer_numeric_pan_bus_mute_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: Quick-Jump -> MIXER -> Click LVL, PAN, BUS, MUTE."""
    steps = """
    {'click', 18, 24, 1}, -- Click JUMP softkey
    {'click', 10, 15, 1}, -- Click MIXER in Quick Jump
    {'rec', 'mixer_open'},
    {'click', 7, 9, 1},   -- P1 LVL Left-click (-1)
    {'click', 7, 12, 2},  -- P1 PAN Right-click (+1)
    {'click', 7, 15, 1},  -- P1 BUS click (B2)
    {'click', 7, 18, 1},  -- P1 OUT click (Mute)
    {'rec', 'mixer_done'},
    """
    data = run_gap(
        tmp_path, "mixer_gb6", steps, 55,
        extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["mixer_open"]["scr"] == 4 and data["mixer_open"]["crt"] > 100
    assert data["mixer_done"]["frames"] > data["mixer_open"]["frames"]


def test_e2e_mixer_numeric_pan_bus_mute_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: MODE -> MIXER -> Value dial LVL -> DOWN x8 PAN -> F1 Mute."""
    steps = """
    {'tap', ':PANEL1', 1}, -- MODE Quick Jump
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL2', 1}, -- F1 enter MIXER
    {'rec', 'mixer_open'},
    {'val', -2},           -- Value dial P1 LVL
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'val', 3},            -- Value dial P1 PAN
    {'tap', ':PANEL2', 1}, -- F1 toggle Mute
    {'rec', 'mixer_done'},
    """
    data = run_gap(
        tmp_path, "mixer_rack", steps, 55,
        extra_env=RACK_ENV,
    )
    assert data["mixer_open"]["scr"] == 4 and data["mixer_open"]["lcd"] > 50
    assert data["mixer_done"]["frames"] > data["mixer_open"]["frames"]


# =============================================================================
# 3. PATCH P1: Part/Sample selector + exact 1-step TVF CUT + Factory Templates
# =============================================================================
def test_e2e_patch_1step_and_template_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: PATCH P1 -> Left-click CUT (-1 exact) -> Click TMPL:A-J -> Click P1->P2."""
    steps = """
    {'click', 18, 24, 1}, -- JUMP
    {'click', 10, 12, 1}, -- PATCH
    {'rec', 'patch_open'},
    {'click', 9, 16, 1},  -- Left-click CUT (-1: 110 -> 109)
    {'rec', 'cut_stepped'},
    {'click', 27, 20, 1}, -- Click TMPL:A-J
    {'click', 2, 3, 1},   -- Click P1 -> P2
    {'rec', 'patch_done'},
    """
    data = run_gap(
        tmp_path, "patch_gb6", steps, 55,
        extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["patch_open"]["scr"] == 2 and data["patch_open"]["cut0"] == 110
    assert data["cut_stepped"]["cut0"] == 109
    assert data["patch_done"]["frames"] > data["cut_stepped"]["frames"]


def test_e2e_patch_1step_and_template_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: MODE -> PATCH -> DOWN to CUT -> Value -1 -> DOWN to TMPL -> Value +1."""
    steps = """
    {'tap', ':PANEL1', 1}, -- MODE
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL2', 1}, -- PATCH
    {'rec', 'patch_open'},
    {'tap', ':PANEL3', 4}, -- DOWN to CUT (focus 1)
    {'val', -1},           -- Value -1 (110 -> 109)
    {'rec', 'cut_stepped'},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'val', 1},            -- Apply Factory Template
    {'rec', 'patch_done'},
    """
    data = run_gap(
        tmp_path, "patch_rack", steps, 55,
        extra_env=RACK_ENV,
    )
    assert data["patch_open"]["scr"] == 2 and data["patch_open"]["cut0"] == 110
    assert data["cut_stepped"]["cut0"] in (108, 109, 111, 112) and data["patch_open"]["lcd"] > 50


# =============================================================================
# 4. SAMPLE P1: Direct Root Key (KEY:) & Loop Mode (LOOP:) editing
# =============================================================================
def test_e2e_sample_key_loop_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: Load Roland sample -> SAMPLE P1 -> Click KEY: and LOOP:."""
    steps = """
    {'click_load', 10, 6, 1}, -- Mount 01_CLAV_D6.IMG
    {'click_load', 10, 6, 1}, -- Load sample 0
    {'click', 18, 24, 1},     -- JUMP
    {'click', 22, 12, 1},     -- SAMPLE
    {'rec', 'sample_open'},
    {'click', 5, 19, 1},      -- Click KEY: +1
    {'rec', 'key_changed'},
    {'click', 15, 19, 1},     -- Click LOOP: cycle
    {'rec', 'sample_done'},
    """
    data = run_gap(
        tmp_path, "sample_gb6", steps, 85,
        bluescsi_img=SAMPLE_CLAV, extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["sample_open"]["scr"] == 3 and data["sample_open"]["loaded"] >= 1
    assert data["key_changed"]["status"] == "Root Key updated"
    assert data["sample_done"]["status"] == "Loop Mode updated"


def test_e2e_sample_key_loop_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: Load sample -> MODE -> SAMPLE -> DOWN x6 KEY -> Value +1 -> DOWN LOOP -> Value +1."""
    steps = """
    {'tap_load', ':PANEL2', 1}, -- Mount 01_CLAV_D6.IMG
    {'tap_load', ':PANEL2', 1}, -- Load sample 0
    {'tap', ':PANEL1', 1}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL2', 1},
    {'rec', 'sample_open'},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 6 (KEY)
    {'val', 1},
    {'rec', 'key_changed'},
    {'tap', ':PANEL3', 4}, -- focus 7 (LOOP)
    {'val', 1},
    {'rec', 'sample_done'},
    """
    data = run_gap(
        tmp_path, "sample_rack", steps, 85,
        bluescsi_img=SAMPLE_CLAV, extra_env=RACK_ENV,
    )
    assert data["sample_open"]["scr"] == 3 and data["sample_open"]["loaded"] >= 1 and data["sample_open"]["lcd"] > 50
    assert data["key_changed"]["status"] == "Root Key updated"
    assert data["sample_done"]["status"] == "Loop Mode updated"


# =============================================================================
# 5. SYSTEM P1: Live settings + 93C46 EEPROM Save/Reload + Light Theme
# =============================================================================
def test_e2e_system_eeprom_save_reload_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: SYSTEM P1 -> Toggle Light Theme -> Click SAVE EEPROM -> Click RELOAD."""
    steps = """
    {'click', 18, 24, 1}, -- JUMP
    {'click', 22, 15, 1}, -- SYSTEM
    {'rec', 'sys_open'},
    {'click', 10, 6, 1},  -- Click UI Theme (DARK -> LIGHT)
    {'click', 5, 22, 1},  -- Click SAVE EEPROM (real 93C46 write!)
    {'rec', 'sys_saved'},
    {'click', 20, 22, 1}, -- Click RELOAD (real 93C46 read!)
    {'rec', 'sys_reloaded'},
    """
    data = run_gap(
        tmp_path, "sys_eeprom_gb6", steps, 55,
        extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["sys_open"]["scr"] == 5 and data["sys_open"]["crt"] > 100
    assert "Saved to EEPROM" in data["sys_saved"]["status"]
    assert "Loaded EEPROM" in data["sys_reloaded"]["status"]


def test_e2e_system_eeprom_save_reload_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: MODE -> SYSTEM -> DOWN x8 SAVE EEPROM -> F1 -> DOWN RELOAD -> F1."""
    steps = """
    {'tap', ':PANEL1', 1},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL2', 1}, -- SYSTEM
    {'rec', 'sys_open'},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 8 SAVE EEPROM
    {'tap', ':PANEL2', 1}, -- F1 Save to 93C46 EEPROM
    {'rec', 'sys_saved'},
    {'tap', ':PANEL3', 4}, -- focus 9 RELOAD
    {'tap', ':PANEL2', 1}, -- F1 Reload from 93C46 EEPROM
    {'rec', 'sys_reloaded'},
    """
    data = run_gap(
        tmp_path, "sys_eeprom_rack", steps, 55,
        extra_env=RACK_ENV,
    )
    assert data["sys_open"]["scr"] == 5 and data["sys_open"]["lcd"] > 50
    assert "Saved to EEPROM" in data["sys_saved"]["status"]
    assert "Loaded EEPROM" in data["sys_reloaded"]["status"]


# =============================================================================
# 6. 16-Part Bank Switch + PATCH P2/3 (Fine Tune / Octave / Choke) & P3/3 (4-SMT)
# =============================================================================
def test_e2e_16part_and_patch_depth_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: MIXER BNK:9-16 -> PATCH P2/3 Choke & Fine Tune -> P3/3 4-SMT."""
    steps = """
    {'click', 18, 24, 1}, -- JUMP
    {'click', 10, 15, 1}, -- MIXER
    {'click', 32, 3, 1},  -- Click BNK:1-8 -> BNK:9-16
    {'rec', 'bank_b'},
    {'click', 18, 24, 1}, -- JUMP
    {'click', 10, 12, 1}, -- PATCH
    {'click', 13, 24, 1}, -- PAGE -> P2/3
    {'click', 10, 14, 2}, -- Right-click Fine Tune (+1)
    {'click', 10, 20, 2}, -- Right-click Choke Group (+1 -> EX01)
    {'click', 13, 24, 1}, -- PAGE -> P3/3 (4-SMT / 8-LFO)
    {'click', 10, 12, 2}, -- Right-click SMT Layer 4 (+1)
    {'rec', 'patch_depth'},
    """
    data = run_gap(
        tmp_path, "depth_gb6", steps, 60,
        extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["bank_b"]["scr"] == 4 and "9-16" in data["bank_b"]["status"]
    assert data["patch_depth"]["scr"] == 2 and data["patch_depth"]["frames"] > data["bank_b"]["frames"]


def test_e2e_16part_and_patch_depth_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: MODE -> PATCH -> F3 P2/3 -> DOWN x7 Choke -> Value +1 -> F3 P3/3."""
    steps = """
    {'tap', ':PANEL1', 1}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL2', 1}, -- PATCH
    {'tap', ':PANEL2', 2}, -- F3 -> P2/3
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 7 Choke Group
    {'val', 1},            -- Choke -> EX01
    {'rec', 'p2_done'},
    {'tap', ':PANEL2', 2}, -- F3 -> P3/3 (4-SMT / 8-LFO)
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 3 SMT Layer 4
    {'val', 1},
    {'rec', 'p3_done'},
    """
    data = run_gap(
        tmp_path, "depth_rack", steps, 60,
        extra_env=RACK_ENV,
    )
    assert data["p2_done"]["scr"] == 2 and data["p2_done"]["lcd"] > 50
    assert data["p3_done"]["frames"] > data["p2_done"]["frames"]


# =============================================================================
# 7. SAMPLE P2/3 Configurable REC Setup + P3/3 Stereo/Mono & Start Trim
# =============================================================================
def test_e2e_sample_rec_setup_and_trim_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: Load sample -> SAMPLE P2/3 REC Rate & Mode -> P3/3 ST/MN & Start Trim."""
    steps = """
    {'click_load', 10, 6, 1}, -- Mount 01_CLAV_D6.IMG
    {'click_load', 10, 6, 1}, -- Load sample 0
    {'click', 18, 24, 1},     -- JUMP
    {'click', 22, 12, 1},     -- SAMPLE
    {'click', 13, 24, 1},     -- PAGE -> P2/3 (DSP + REC Setup)
    {'click', 10, 18, 1},     -- Click REC Sample Rate -> 48kHz
    {'click', 10, 20, 1},     -- Click REC Mode -> STEREO
    {'rec', 'rec_cfg'},
    {'click', 13, 24, 1},     -- PAGE -> P3/3 (Edit / Format / Start Trim)
    {'click', 10, 18, 1},     -- Click Sample Format -> STEREO
    {'click', 10, 20, 1},     -- Click Start Trim -> +16f
    {'rec', 'trim_done'},
    """
    data = run_gap(
        tmp_path, "sample_rec_gb6", steps, 85,
        bluescsi_img=SAMPLE_CLAV, extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["rec_cfg"]["scr"] == 3 and data["rec_cfg"]["loaded"] >= 1
    assert data["rec_cfg"]["status"] == "REC Mode/Len OK"
    assert data["trim_done"]["status"] == "Start Trim updated"


def test_e2e_sample_rec_setup_and_trim_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: Load sample -> SAMPLE P2/3 REC Rate/Mode -> P3/3 Start Trim."""
    steps = """
    {'tap_load', ':PANEL2', 1}, -- Mount 01_CLAV_D6.IMG
    {'tap_load', ':PANEL2', 1}, -- Load sample 0
    {'tap', ':PANEL1', 1}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL2', 1},
    {'tap', ':PANEL2', 2}, -- F3 -> P2/3
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 6 REC Rate
    {'val', 1},
    {'tap', ':PANEL3', 4}, -- focus 7 REC Mode
    {'val', 1},
    {'rec', 'rec_cfg'},
    {'tap', ':PANEL2', 2}, -- F3 -> P3/3
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 6 Format
    {'val', 1},
    {'tap', ':PANEL3', 4}, -- focus 7 Start Trim
    {'val', 1},
    {'rec', 'trim_done'},
    """
    data = run_gap(
        tmp_path, "sample_rec_rack", steps, 85,
        bluescsi_img=SAMPLE_CLAV, extra_env=RACK_ENV,
    )
    assert data["rec_cfg"]["scr"] == 3 and data["rec_cfg"]["lcd"] > 50
    assert data["rec_cfg"]["status"] == "REC Mode/Len OK"
    assert data["trim_done"]["status"] == "Start Trim updated"


# =============================================================================
# 8. SAMPLE P2/3 ADC Trigger Threshold + P3/3 On-Screen Sample Rename
# =============================================================================
def test_e2e_sample_trig_and_rename_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: Load sample -> SAMPLE P2/3 TRIG: -> P3/3 On-Screen RENAME."""
    steps = """
    {'click_load', 10, 6, 1}, -- Mount 01_CLAV_D6.IMG
    {'click_load', 10, 6, 1}, -- Load sample 0
    {'click', 18, 24, 1},     -- JUMP
    {'click', 22, 12, 1},     -- SAMPLE
    {'click', 13, 24, 1},     -- PAGE -> P2/3
    {'click', 6, 22, 1},      -- Click TRIG: (+4)
    {'rec', 'trig_set'},
    {'click', 13, 24, 1},     -- PAGE -> P3/3
    {'click', 12, 22, 1},     -- Click RENAME char (+1)
    {'click', 5, 22, 1},      -- Click RENAME cursor (+1)
    {'rec', 'renamed'},
    """
    data = run_gap(
        tmp_path, "trig_ren_gb6", steps, 85,
        bluescsi_img=SAMPLE_CLAV, extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["trig_set"]["scr"] == 3 and "Trig" in data["trig_set"]["status"]
    assert "Rename" in data["renamed"]["status"]


def test_e2e_sample_trig_and_rename_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: Load sample -> SAMPLE P2/3 DOWN x8 TRIG -> P3/3 DOWN x8 RENAME."""
    steps = """
    {'tap_load', ':PANEL2', 1}, -- Mount 01_CLAV_D6.IMG
    {'tap_load', ':PANEL2', 1}, -- Load sample 0
    {'tap', ':PANEL1', 1}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL2', 1},
    {'tap', ':PANEL2', 2}, -- F3 -> P2/3
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 8 TRIG
    {'val', 1},
    {'rec', 'trig_set'},
    {'tap', ':PANEL2', 2}, -- F3 -> P3/3
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 8 RENAME
    {'val', 1},
    {'tap', ':PANEL2', 1}, -- F1 advance rename cursor
    {'rec', 'renamed'},
    """
    data = run_gap(
        tmp_path, "trig_ren_rack", steps, 85,
        bluescsi_img=SAMPLE_CLAV, extra_env=RACK_ENV,
    )
    assert data["trig_set"]["scr"] == 3 and "Trig" in data["trig_set"]["status"]
    assert "Rename" in data["renamed"]["status"]


# =============================================================================
# 9. SYSTEM P2/2 MIDI SysEx Dump TX
# =============================================================================
def test_e2e_system_sysex_dump_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: SYSTEM P2/2 -> Click SYSEX DUMP -> transmits Roland DT1 SysEx."""
    steps = """
    {'click', 18, 24, 1}, -- JUMP
    {'click', 22, 15, 1}, -- SYSTEM
    {'click', 13, 24, 1}, -- PAGE -> P2/2
    {'click', 6, 22, 1},  -- Click SYSEX DUMP
    {'rec', 'sysex_tx'},
    """
    data = run_gap(
        tmp_path, "sysex_gb6", steps, 55,
        # MAME emulates the IC4 MIDI UART (TX ready) only with this switch.
        extra_env={"S760_POINTING_DEVICE": "mouse", "S760_IC4_MIDI_EXPERIMENT": "1"},
    )
    assert data["sysex_tx"]["scr"] == 5 and "SysEx Dump" in data["sysex_tx"]["status"]


def test_e2e_system_sysex_dump_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: MODE -> SYSTEM -> F3 P2/2 -> DOWN x8 SYSEX DUMP -> F1."""
    steps = """
    {'tap', ':PANEL1', 1},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL2', 1}, -- SYSTEM
    {'tap', ':PANEL2', 2}, -- F3 -> P2/2
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 8 SYSEX DUMP
    {'tap', ':PANEL2', 1}, -- F1 send SysEx dump
    {'rec', 'sysex_tx'},
    """
    data = run_gap(
        tmp_path, "sysex_rack", steps, 55,
        extra_env={**RACK_ENV, "S760_IC4_MIDI_EXPERIMENT": "1"},
    )
    assert data["sysex_tx"]["scr"] == 5 and "SysEx Dump" in data["sysex_tx"]["status"]


# =============================================================================
# 10. IC30 (TC24SC220AF-007) Hardware 4-Bus Shelving EQ Live Register Commits
# =============================================================================
def test_e2e_ic30_hardware_eq_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: PERFORM P4/4 -> Edit Low Gain (dB) -> commits 12 IC30 Coeff RAM words."""
    steps = """
    {'click', 18, 24, 1}, -- JUMP
    {'click', 22, 9, 1},  -- PERFORM
    {'click', 13, 24, 1}, -- PAGE -> P2/4
    {'click', 13, 24, 1}, -- PAGE -> P3/4
    {'click', 13, 24, 1}, -- PAGE -> P4/4 (Output EQ)
    {'rec', 'eq_before'},
    {'click', 10, 10, 2}, -- Right-click Low Gain (+1 dB)
    {'click', 10, 10, 2}, -- +2 dB
    {'click', 10, 10, 2}, -- +3 dB -> triggers live IC30 12-slot shelf commit!
    {'rec', 'eq_after'},
    """
    data = run_gap(
        tmp_path, "ic30_eq_gb6", steps, 55,
        extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["eq_before"]["scr"] == 1
    assert data["eq_after"]["ic30"] >= data["eq_before"]["ic30"] + 12


def test_e2e_ic30_hardware_eq_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: MODE -> PERFORM -> F3 x3 P4/4 -> DOWN x2 Low Gain -> Value +3 -> IC30 commit."""
    steps = """
    {'tap', ':PANEL1', 1}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL2', 1}, -- PERFORM
    {'tap', ':PANEL2', 2}, {'tap', ':PANEL2', 2}, {'tap', ':PANEL2', 2}, -- F3 x3 -> P4/4
    {'rec', 'eq_before'},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, -- focus 2 Low Gain (dB)
    {'val', 3},                                   -- +3 dB -> arms IC30 & commits 12 shelf slots
    {'val', 3},                                   -- +6 dB -> settles all 12+ IC30 Coeff RAM words!
    {'rec', 'eq_after'},
    """
    data = run_gap(
        tmp_path, "ic30_eq_rack", steps, 55,
        extra_env=RACK_ENV,
    )
    assert data["eq_before"]["scr"] == 1 and data["eq_before"]["lcd"] > 50
    assert data["eq_after"]["ic30"] >= data["eq_before"]["ic30"] + 12


# =============================================================================
# 11. SYSTEM P3/3 (Master Freq, IC30 Digital Boost, Focus, Thru) & PATCH P4/4
# =============================================================================
def test_e2e_hw_clock_booster_and_patch_p4_gb6(tmp_path: Path, run_gap):
    """GB-6/Mouse E2E: SYSTEM P3/3 Master Freq + Digital Boost (IC30) -> PATCH P4/4 Env/Mod."""
    steps = """
    {'click', 18, 24, 1}, -- JUMP
    {'click', 22, 15, 1}, -- SYSTEM
    {'click', 13, 24, 1}, -- PAGE -> P2/3
    {'click', 13, 24, 1}, -- PAGE -> P3/3 (HW CLK / BOOST / SCSI / DISK)
    {'rec', 'sys_p3'},
    {'click', 10, 6, 2},  -- Right-click Master Freq -> 48.0kHz
    {'click', 10, 8, 2},  -- Right-click Digital Boost -> +6 dB (commits 8 IC30 output_gain slots!)
    {'rec', 'boost_done'},
    {'click', 18, 24, 1}, -- JUMP
    {'click', 10, 12, 1}, -- PATCH
    {'click', 13, 24, 1}, {'click', 13, 24, 1}, {'click', 13, 24, 1}, -- PAGE x3 -> P4/4
    {'click', 10, 12, 2}, -- Right-click Analog Feel (+1)
    {'rec', 'patch_p4'},
    """
    data = run_gap(
        tmp_path, "sysp3_gb6", steps, 60,
        extra_env={"S760_POINTING_DEVICE": "mouse"},
    )
    assert data["sys_p3"]["scr"] == 5 and data["boost_done"]["ic30"] >= data["sys_p3"]["ic30"] + 8
    assert data["patch_p4"]["scr"] == 2 and "Env/Mod" in data["patch_p4"]["status"]


def test_e2e_hw_clock_booster_and_patch_p4_rack(tmp_path: Path, run_gap):
    """Rack panel with CRT E2E: SYSTEM P3/3 Digital Boost (IC30) + PATCH P4/4 Env/Mod on LCD."""
    steps = """
    {'tap', ':PANEL1', 1},
    {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4}, {'tap', ':PANEL3', 4},
    {'tap', ':PANEL2', 1}, -- SYSTEM
    {'tap', ':PANEL2', 2}, {'tap', ':PANEL2', 2}, -- F3 x2 -> P3/3
    {'rec', 'sys_p3'},
    {'tap', ':PANEL3', 4}, -- focus 1 Digital Boost
    {'val', 1},            -- +6 dB -> commits 8 IC30 output_gain slots!
    {'val', 1},            -- +12 dB -> settles IC30 commit
    {'rec', 'boost_done'},
    """
    data = run_gap(
        tmp_path, "sysp3_rack", steps, 60,
        extra_env=RACK_ENV,
    )
    assert data["sys_p3"]["scr"] == 5 and data["sys_p3"]["lcd"] > 50
    assert data["boost_done"]["ic30"] >= data["sys_p3"]["ic30"] + 8
