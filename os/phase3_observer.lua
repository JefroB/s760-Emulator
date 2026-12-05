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

emu.register_frame_done(function()
    if finished or os_stage < 4 then return end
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
        '{"stage":%d,"err":%d,"midi_rx":%d,"voices":%d,"cutoff":%d,"dbg":[%d,%d,%d,%d,%d,%d],"crt_w":%d,"crt_h":%d,"crt_nonblack":%d}\n',
        os_stage,
        p:read_u16(s.os_last_error),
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
