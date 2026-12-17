#!/usr/bin/env python3
"""Capture fresh CRT and LCD screenshots of S-760FX OS via native mames760.exe."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MAME = ROOT / "mame-source" / "mames760.exe"
ROM = ROOT / "roms" / "BOOT" / "Roland_S-760_v1.11.BIN"
IMG = ROOT / "releases" / "os-images" / "S760FX.IMG"
OUT = ROOT / "docs" / "manuals" / "screenshots"

LUA_SCRIPT = r"""
local m = manager.machine
local crt = m.screens[':crt_screen']
local lcd = m.screens[':lcd_screen']
local raw_dir = os.getenv('S760_RAW_DIR')

local function set_in(tag, mask, val)
    local p = m.ioport.ports[tag]
    if not p then return end
    for _, f in pairs(p.fields) do
        if f.mask == mask then f:set_value(val); return end
    end
end

local function dump_screen(scr, path)
    local w, h = scr.width, scr.height
    local pix = scr:pixels()
    local f = assert(io.open(path, 'wb'))
    f:write(string.format('%d %d\n', w, h))
    f:write(pix)
    f:close()
end

local function snap(stem)
    dump_screen(crt, raw_dir .. '/' .. stem .. '-crt.raw')
    dump_screen(lcd, raw_dir .. '/' .. stem .. '-lcd.raw')
    print('[SNAP] ' .. stem)
end

local steps = {}
local function wait(s) table.insert(steps, {s, function() end}) end
local function do_snap(stem) table.insert(steps, {1.5, function() snap(stem) end}) end
local function press(tag, mask)
    table.insert(steps, {0.20, function() set_in(tag, mask, 1) end})
    table.insert(steps, {0.22, function() set_in(tag, mask, 0) end})
end
local function press2(t1, m1, t2, m2)
    table.insert(steps, {0.20, function() set_in(t1, m1, 1); set_in(t2, m2, 1) end})
    table.insert(steps, {0.22, function() set_in(t1, m1, 0); set_in(t2, m2, 0) end})
end

-- Boot to Page 1 (1:FLT, LPF)
wait(13.5)
do_snap('s760fx-page1-flt')

-- Highlight MODE (UP once from CUTOFF), then step RIGHT -> BPF, HPF, BYP
press2(':PANEL1', 0x04, ':KEY_ARROWS', 0x04) -- UP
press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02) -- RIGHT -> BPF
do_snap('s760fx-page1-bpf')
press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02) -- RIGHT -> HPF
do_snap('s760fx-page1-hpf')
press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02) -- RIGHT -> BYP
do_snap('s760fx-page1-byp')

-- Page 2 (2:MOD)
press(':PANEL3', 0x01) -- F2
do_snap('s760fx-page2-mod')
-- WAVE -> SAW+ (RIGHT), then F5 -> Trigger Envelope
press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02) -- RIGHT
press(':PANEL0', 0x01) -- F5 (TRG)
wait(0.15)
table.insert(steps, {0.1, function() snap('s760fx-page2-mod-trg') end})

-- Page 3 (3:FX)
press(':PANEL2', 0x02) -- F3
do_snap('s760fx-page3-fx')
-- Navigate DOWN x5 to HW CLK, RIGHT x2 -> 32.0K, DOWN -> IC20, RIGHT x3 -> 4X
for _ = 1, 5 do press2(':PANEL3', 0x04, ':KEY_ARROWS', 0x08) end
for _ = 1, 2 do press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02) end
press2(':PANEL3', 0x04, ':KEY_ARROWS', 0x08)
for _ = 1, 3 do press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02) end
do_snap('s760fx-page3-fx-lofi')

-- Page 4 (4:SYS)
press(':PANEL1', 0x01) -- F4 (MODE)
do_snap('s760fx-page4-sys')
-- DOWN to USER SLOT, RIGHT x4 -> U05, DOWN to STORAGE, RIGHT -> SCSI1
press2(':PANEL3', 0x04, ':KEY_ARROWS', 0x08)
for _ = 1, 4 do press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02) end
press2(':PANEL3', 0x04, ':KEY_ARROWS', 0x08)
press2(':PANEL0', 0x08, ':KEY_ARROWS', 0x02)
do_snap('s760fx-page4-sys-scsi')

table.insert(steps, {0.2, function() m:exit() end})

local idx = 1
local t0 = 0.0
emu.register_frame_done(function()
    if idx > #steps then return end
    local now = m.time:as_double()
    if (now - t0) >= steps[idx][1] then
        local fn = steps[idx][2]
        idx = idx + 1
        t0 = now
        fn()
    end
end)
"""


def convert_raw_to_png(raw_path: Path, png_path: Path, is_lcd: bool) -> None:
    data = raw_path.read_bytes()
    nl = data.index(b"\n")
    w, h = map(int, data[:nl].decode("ascii").split())
    buf = data[nl + 1:]
    # MAME pixels() is 32-bit BGRA (little-endian ARGB32)
    img = Image.frombytes("RGBA", (w, h), buf, "raw", "BGRA").convert("RGB")
    if is_lcd:
        # Crisp 3x nearest-neighbor upscale for 160x64 LCD -> 480x192
        img = img.resize((w * 3, h * 3), Image.Resampling.NEAREST)
    else:
        # S-760 OP-760 CRT is 640x240 non-square pixels -> scale to 640x480 (4:3)
        if w == 640 and h <= 260:
            img = img.resize((640, 480), Image.Resampling.NEAREST)
    img.save(png_path, "PNG", optimize=True)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="s760fx_snaps_") as td:
        work = Path(td)
        (work / "roms" / "s760").mkdir(parents=True)
        (work / "nvram").mkdir()
        (work / "cfg").mkdir()
        raw_dir = work / "raw"
        raw_dir.mkdir()
        shutil.copyfile(IMG, work / "roms" / "s760" / "s760224.img")
        lua = work / "capture.lua"
        lua.write_text(LUA_SCRIPT, encoding="utf-8")

        env = dict(os.environ)
        env.update({
            "S760_ROM_BOOT": str(ROM),
            "S760_FLOPPY": str(work / "roms" / "s760" / "s760224.img"),
            "S760_RAW_DIR": str(raw_dir),
        })
        cmd = [
            str(MAME), "s760",
            "-rompath", str(work / "roms"),
            "-nvram_directory", str(work / "nvram"),
            "-cfg_directory", str(work / "cfg"),
            "-video", "none",
            "-sound", "none",
            "-nothrottle",
            "-autoboot_script", str(lua),
        ]
        res = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=180)
        print(res.stdout)
        if res.returncode != 0:
            print(res.stderr)
            return res.returncode

        OUT.mkdir(parents=True, exist_ok=True)
        converted = 0
        for raw in sorted(raw_dir.glob("s760fx-*.raw")):
            is_lcd = raw.stem.endswith("-lcd")
            convert_raw_to_png(raw, OUT / (raw.stem + ".png"), is_lcd)
            converted += 1
        print(f"Converted {converted} fresh S-760FX screenshots to {OUT}")
        return 0 if converted == 20 else 1


if __name__ == "__main__":
    raise SystemExit(main())
