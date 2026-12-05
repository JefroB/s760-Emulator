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
-- 1:    F1 in Browser -> Mount BlueSCSI HD10/REC_DISK.img (Roland OS 2.24 HDD)
-- 2..6: Quick-Jump from BROWSER (0) -> SAMPLE (3)
-- 7..9: Focus tool 3 (REC) on OS_SCR_SAMPLE
-- 10:   Confirm F1 -> os_storage_record_sample("REC_TAKE", 256)
-- 11:   Focus tool 4 (SAVE) on OS_SCR_SAMPLE
-- 12:   Confirm F1 -> os_storage_save_roland_sample(0, sample_count)
local steps = {
    { ':PANEL2', 1 }, -- 1. F1: Mount REC_DISK.img from BlueSCSI HD10/
    { ':PANEL0', 1 }, -- 2. MODE: Open Quick-Jump
    { ':PANEL0', 4 }, -- 3. DOWN: PERFORM (1)
    { ':PANEL0', 4 }, -- 4. DOWN: PATCH (2)
    { ':PANEL0', 4 }, -- 5. DOWN: SAMPLE (3)
    { ':PANEL2', 1 }, -- 6. F1: Switch to OS_SCR_SAMPLE
    { ':PANEL0', 4 }, -- 7. DOWN: focus 1 (SLICE)
    { ':PANEL0', 4 }, -- 8. DOWN: focus 2 (NORM)
    { ':PANEL0', 4 }, -- 9. DOWN: focus 3 (REC)
    { ':PANEL2', 1 }, -- 10. F1: Record 256 frames via ADC into Wave RAM
    { ':PANEL0', 4 }, -- 11. DOWN: focus 4 (SAVE)
    { ':PANEL2', 1 }, -- 12. F1: Save recorded sample to Roland OS 2.24 HDD
}

emu.register_frame_done(function()
    if finished or os_stage < 4 then return end
    local fc = p:read_u16(s.os_frame_count)

    if hold > 0 then
        hold = hold - 1
        if hold == 0 then
            set_input(steps[phase][1], steps[phase][2], 0)
        end
        return
    end

    if phase < #steps then
        if phase == 0 or fc >= target_frame then
            phase = phase + 1
            target_frame = fc + 1
            set_input(steps[phase][1], steps[phase][2], 1)
            hold = 4
        end
    elseif fc >= target_frame then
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
