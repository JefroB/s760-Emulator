-- Native MAME observer extension for S-760 OS Next Phase 3 MIDI + Synth + UI verification.
local os_stage = 0
local midi_sent = false
local wait_frames = 0
local finished = false

local function save_screen_stats(tag, path)
    local pixels, w, h = m.screens[tag]:pixels()
    local f = assert(io.open(path, 'wb'))
    f:write(pixels)
    f:close()
    local nonblack = 0
    for i = 1, #pixels, 4 do
        if pixels:byte(i) ~= 0 or pixels:byte(i+1) ~= 0 or pixels:byte(i+2) ~= 0 then
            nonblack = nonblack + 1
        end
    end
    return w, h, nonblack
end

_G.os_stage_tap = p:install_write_tap(s.os_boot_stage, s.os_boot_stage + 1, 'os-stage', function(a, d, mask)
    if not handoff then return end
    if d >= 1 and d <= 4 then os_stage = d end
end)

local function set_input(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end

-- A note only sounds when its slot holds a loaded sample (no fallback to
-- unowned Wave RAM), so load a sample from HD0 with F1 in the browser first.
local load_wait = 0
local loaded_ok = false
emu.register_frame_done(function()
    if finished or os_stage < 4 then return end
    if not loaded_ok then
        load_wait = load_wait + 1
        if load_wait == 2 then
            set_input(':PANEL2', 1, 1)      -- F1 (:PANEL2, 0x01): append selected sample
        elseif load_wait == 6 then
            set_input(':PANEL2', 1, 0)
        elseif load_wait > 6 and (p:read_u16(s.os_ed_loaded) >= 1 or load_wait >= 600) then
            loaded_ok = true
        end
        return
    end
    wait_frames = wait_frames + 1
    if wait_frames == 2 then
        assert(emu.midi_send(':midiin', string.char(0x90, 0x3c, 0x64)))
    elseif wait_frames == 6 then
        assert(emu.midi_send(':midiin', string.char(0x90, 0x40, 0x60)))
    elseif wait_frames == 10 then
        assert(emu.midi_send(':midiin', string.char(0xb0, 0x4a, 0x32)))
    elseif wait_frames >= 45 then
        finished = true
        frames = 9999
    end
end)

function peripheral_finish()
    local cw, ch, cnb = save_screen_stats(':crt_screen', 'crt-phase3.bgra')
    local f = assert(io.open('os-phase3.json', 'w'))
    f:write(string.format(
        '{"stage":%d,"err":%d,"loaded":%d,"midi_rx":%d,"voices":%d,"cutoff":%d,"dbg":[%d,%d,%d,%d,%d,%d],"crt_w":%d,"crt_h":%d,"crt_nonblack":%d}\n',
        os_stage,
        p:read_u16(s.os_last_error),
        p:read_u16(s.os_ed_loaded),
        p:read_u16(s.os_midi_rx_count),
        p:read_u16(s.os_active_voices),
        p:read_u16(s.os_part0_cutoff),
        p:read_u16(s.os_midi_dbg), p:read_u16(s.os_midi_dbg+2),
        p:read_u16(s.os_midi_dbg+4), p:read_u16(s.os_midi_dbg+6),
        p:read_u16(s.os_midi_dbg+8), p:read_u16(s.os_midi_dbg+10),
        cw, ch, cnb
    ))
    f:close()
end
