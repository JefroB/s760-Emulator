-- Native MAME observer for Phase 5: Quick-Jump -> Sample Edit -> REC (ADC capture) -> SAVE (Roland OS 2.24 HDD writeback).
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

-- Panel sequence:
-- 1:      F1 in Browser -> Mount BlueSCSI HD10/REC_DISK.img (Roland OS 2.24 HDD)
-- 2..4:   Quick-Jump BROWSER (0) -> SYSTEM (5) (UP wraps)
-- 5..11:  SYSTEM P2: Write Protect defaults ON; set it OFF (manual 05, parity 06)
-- 12..15: Quick-Jump SYSTEM (5) -> SAMPLE (3)
-- 16..18: Focus tool 3 (REC) on OS_SCR_SAMPLE
-- 19:     Confirm F1 -> os_storage_record_sample("REC_TAKE", 0)
-- 20:     Focus tool 4 (SAVE) on OS_SCR_SAMPLE
-- 21:     Confirm F1 -> os_storage_save_roland_sample(0, sample_count)
local steps = {
    { ':PANEL2', 1 }, -- 1. F1: Mount REC_DISK.img from BlueSCSI HD10/
    { ':PANEL1', 1 }, -- 2. MODE: Open Quick-Jump
    { ':PANEL1', 4 }, -- 3. UP: SYSTEM (5)
    { ':PANEL2', 1 }, -- 4. F1: Switch to OS_SCR_SYSTEM
    { ':PANEL2', 2 }, -- 5. F3: Sub-page P2 (utilities)
    { ':PANEL3', 4 }, -- 6. DOWN: focus 1
    { ':PANEL3', 4 }, -- 7. DOWN: focus 2
    { ':PANEL3', 4 }, -- 8. DOWN: focus 3
    { ':PANEL3', 4 }, -- 9. DOWN: focus 4
    { ':PANEL3', 4 }, -- 10. DOWN: focus 5 (Write Protect)
    { ':PANEL2', 1 }, -- 11. F1: Write Protect OFF
    { ':PANEL1', 1 }, -- 12. MODE: Open Quick-Jump
    { ':PANEL1', 4 }, -- 13. UP: MIXER (4)
    { ':PANEL1', 4 }, -- 14. UP: SAMPLE (3)
    { ':PANEL2', 1 }, -- 15. F1: Switch to OS_SCR_SAMPLE
    { ':PANEL3', 4 }, -- 16. DOWN: focus 1 (SLICE)
    { ':PANEL3', 4 }, -- 17. DOWN: focus 2 (NORM)
    { ':PANEL3', 4 }, -- 18. DOWN: focus 3 (REC)
    { ':PANEL2', 1 }, -- 19. F1: Record via ADC into Wave RAM
    { ':PANEL3', 4 }, -- 20. DOWN: focus 4 (SAVE)
    { ':PANEL2', 1 }, -- 21. F1: Save recorded sample to Roland OS 2.24 HDD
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
    local cw, ch, cnb = save_screen_stats(':crt_screen', 'crt-phase5-sample.bgra')
    local f = assert(io.open('os-phase5.json', 'w'))
    f:write(string.format(
        '{"stage":%d,"err":%d,"screen":%d,"loaded":%d,"rec":%d,"save":%d,"io_err":%d,"items":%d,"crt_w":%d,"crt_h":%d,"crt_nonblack":%d}\n',
        os_stage,
        p:read_u16(s.os_last_error),
        p:read_u16(s.os_active_screen),
        p:read_u16(s.os_ed_loaded),
        p:read_u16(s.os_rec_count),
        p:read_u16(s.os_save_count),
        p:read_u16(s.os_io_err),
        p:read_u16(s.os_storage_items),
        cw, ch, cnb
    ))
    f:close()
end
