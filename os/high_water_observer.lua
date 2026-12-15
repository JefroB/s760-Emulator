-- Injected by run_fixture after the production OS symbols are loaded.
-- Fill only free stack and bank-frame storage after boot; observe all later writes.
local hw_floor, hw_top, hw_pattern = 0x1000, 0x2000, 0xa5
local hw_bank_base = s.__s760_bank_frames or 0
local hw_bank_end = s.__s760_bank_end or 0
local hw_armed = false
local hw_armed_sp, hw_min_sp, hw_min_write, hw_bank_peak
local hw_fill_end, hw_bank_fill_start
local hw_guard_hit = false
local hw_irq_peak = 0

_G.hw_stack_tap = p:install_write_tap(hw_floor, hw_top - 1, 'os-stack-high-water', function(a, d, mask)
    if not hw_armed then return end
    if not hw_min_write or a < hw_min_write then hw_min_write = a end
    if a < 0x1108 then hw_guard_hit = true end
end)

if s.__s760_bank_cursor then
    _G.hw_bank_tap = p:install_write_tap(s.__s760_bank_cursor, s.__s760_bank_cursor + 1,
        'os-bank-high-water', function(a, d, mask)
            if not hw_armed then return end
            local cursor = d & 0xffff
            if cursor == 0 then cursor = hw_bank_base end
            if cursor > hw_bank_peak then hw_bank_peak = cursor end
        end)
end

local function hw_arm(sp)
    if sp <= hw_floor or sp > hw_top then return end
    hw_armed_sp, hw_min_sp, hw_fill_end = sp, sp, sp
    for a = hw_floor, hw_fill_end - 1 do p:write_u8(a, hw_pattern) end
    if s.__s760_bank_cursor then
        local cursor = p:read_u16(s.__s760_bank_cursor)
        if cursor == 0 then cursor = hw_bank_base end
        if cursor < hw_bank_base or cursor > hw_bank_end then return end
        hw_bank_fill_start = cursor
        for a = cursor, hw_bank_end - 1 do p:write_u8(a, hw_pattern) end
        hw_bank_peak = cursor
    else
        hw_bank_fill_start, hw_bank_peak = 0, 0
    end
    hw_armed = true
end

if s.s760_irq_depth then
    _G.hw_irq_tap = p:install_write_tap(s.s760_irq_depth, s.s760_irq_depth + 1,
        'os-irq-depth-high-water', function(a, d, mask)
            -- MAME also reports adjacent byte writes through this word tap.
            -- Only 1/2 are valid depth transitions in this IRQ contract.
            if d < 1 or d > 2 then return end
            if not s.os_boot_stage and not hw_armed then
                hw_arm(r:read_u16(0x18))
            end
            if hw_armed and d > hw_irq_peak then hw_irq_peak = d end
        end)
end

emu.register_frame_done(function()
    if s.os_boot_stage and p:read_u16(s.os_boot_stage) < 4 then return end
    local sp = r:read_u16(0x18)
    if not hw_armed then
        if s.os_boot_stage then hw_arm(sp) end
    else
        if sp < hw_min_sp then hw_min_sp = sp end
        if s.__s760_bank_cursor then
            local cursor = p:read_u16(s.__s760_bank_cursor)
            if cursor == 0 then cursor = hw_bank_base end
            if cursor > hw_bank_peak then hw_bank_peak = cursor end
        end
    end
end)

function peripheral_finish()
    local changed, touched = nil, 0
    if hw_armed then
        for a = hw_floor, hw_fill_end - 1 do
            if p:read_u8(a) ~= hw_pattern then changed = a; break end
        end
        for frame = 0, (hw_bank_end - hw_bank_base) // 24 - 1 do
            local start = hw_bank_base + frame * 24
            if start < hw_bank_fill_start then
                touched = frame + 1
            else
                for a = start, start + 23 do
                    if p:read_u8(a) ~= hw_pattern then touched = frame + 1; break end
                end
            end
        end
    end
    local f = assert(io.open('os-high-water.json', 'w'))
    local function nullable(value) return value and tostring(value) or 'null' end
    f:write(string.format(
        '{"armed":%s,"boot_stage":%d,"stack_floor":%d,"stack_top":%d,' ..
        '"armed_sp":%s,"min_sp":%s,"min_stack_write":%s,' ..
        '"first_changed_stack_byte":%s,"stack_guard_hit":%s,' ..
        '"bank_base":%d,"bank_end":%d,"bank_cursor_peak":%s,"bank_frames_touched":%d,' ..
        '"irq_depth_peak":%d}\n',
        tostring(hw_armed), s.os_boot_stage and p:read_u16(s.os_boot_stage) or 0, hw_floor, hw_top,
        nullable(hw_armed_sp), nullable(hw_min_sp), nullable(hw_min_write), nullable(changed),
        tostring(hw_guard_hit), hw_bank_base, hw_bank_end, nullable(hw_bank_peak), touched,
        hw_irq_peak))
    f:close()
end
