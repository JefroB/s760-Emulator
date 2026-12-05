-- Native MAME observer extension for S-760 OS Next Phase 1 cold-boot verification.
local os_stage = 0
local os_stage_trace = {}
local os_settled = 0
local os_captured = false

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
    if d >= 1 and d <= 4 then
        os_stage = d
        os_stage_trace[#os_stage_trace + 1] = d
    end
end)

emu.register_frame_done(function()
    if os_captured or os_stage < 4 then return end
    os_settled = os_settled + 1
    if os_settled >= 2 then
        os_captured = true
        -- Trigger clean finish in observe.lua on the next check
        frames = 9999
    end
end)

function peripheral_finish()
    local cw, ch, cnb = save_screen_stats(':crt_screen', 'crt-boot.bgra')
    local lw, lh, lnb = save_screen_stats(':lcd_screen', 'lcd-boot.bgra')
    local st_ready = s.os_storage_ready and p:read_u16(s.os_storage_ready) or 0
    local st_fs    = s.os_storage_fs and p:read_u16(s.os_storage_fs) or 0
    local st_items = s.os_storage_items and p:read_u16(s.os_storage_items) or 0
    local f = assert(io.open('os-boot.json', 'w'))
    f:write(string.format(
        '{"stage":%d,"err":%d,"has_crt":%d,"ctrl":%d,"screen":%d,"flushes":%d,"frames":%d,"storage_ready":%d,"storage_fs":%d,"storage_items":%d,"crt_w":%d,"crt_h":%d,"crt_nonblack":%d,"lcd_w":%d,"lcd_h":%d,"lcd_nonblack":%d,"trace":[%s]}\n',
        os_stage,
        p:read_u16(s.os_last_error),
        p:read_u16(s.os_has_crt),
        p:read_u16(s.os_controller_mode),
        p:read_u16(s.os_active_screen),
        p:read_u16(s.os_flushes_count),
        p:read_u16(s.os_frame_count),
        st_ready, st_fs, st_items,
        cw, ch, cnb, lw, lh, lnb,
        table.concat(os_stage_trace, ',')
    ))
    f:close()
end
