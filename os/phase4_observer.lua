-- Native MAME observer for Phase 4: Append real Roland sample -> Quick-Jump -> Sample Edit Waveform UI.
local os_stage = 0
local phase = 0
local hold = 0
local target_frame = 0
local finished = false

local function set_input(port, mask, val)
    local pt = m.ioport.ports[port]
    if pt then pt:field(mask):set_value(val) end
end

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

-- Sequence of panel button presses, each triggered once os_frame_count advances past the prior redraw.
local steps = {
    { ':PANEL2', 1 }, -- 1. F1: Append Roland sample #0 into Wave RAM
    { ':PANEL1', 1 }, -- 2. MODE: Open Quick-Jump overlay
    { ':PANEL3', 4 }, -- 3. DOWN: PERFORM (1)
    { ':PANEL3', 4 }, -- 4. DOWN: PATCH (2)
    { ':PANEL3', 4 }, -- 5. DOWN: SAMPLE (3)
    { ':PANEL2', 1 }, -- 6. F1: Confirm -> switch to OS_SCR_SAMPLE
}

-- The OS polls the panel from its main loop, and a deferred LCD flush can
-- block that loop for several frames. Hold each key until the OS acknowledges
-- it (os_frame_count advances on every processed input event), then hold the
-- release long enough to be polled, so the next press has a rising edge.
local released = 0
emu.register_frame_done(function()
    if finished or os_stage < 4 then return end
    local fc = p:read_u16(s.os_frame_count)

    if hold > 0 then
        hold = hold - 1
        if fc >= target_frame or hold == 0 then
            set_input(steps[phase][1], steps[phase][2], 0)
            hold = 0
            released = 30
        end
        return
    end
    if released > 0 then
        released = released - 1
        return
    end

    if phase < #steps then
        phase = phase + 1
        target_frame = fc + 1
        set_input(steps[phase][1], steps[phase][2], 1)
        hold = 1500 -- ceiling: REC and disk writes block the main loop for seconds
    else
        finished = true
        frames = 9999
    end
end)

function peripheral_finish()
    local cw, ch, cnb = save_screen_stats(':crt_screen', 'crt-phase4-sample.bgra')
    local f = assert(io.open('os-phase4.json', 'w'))
    f:write(string.format(
        '{"stage":%d,"err":%d,"screen":%d,"loaded":%d,"peak":%d,"slices":%d,"crt_w":%d,"crt_h":%d,"crt_nonblack":%d}\n',
        os_stage,
        p:read_u16(s.os_last_error),
        p:read_u16(s.os_active_screen),
        p:read_u16(s.os_ed_loaded),
        p:read_u16(s.os_ed_peak),
        p:read_u16(s.os_ed_slices),
        cw, ch, cnb
    ))
    f:close()
end
