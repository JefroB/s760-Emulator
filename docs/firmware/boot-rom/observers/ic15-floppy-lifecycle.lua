local m=manager.machine;local cpu=m.devices[':maincpu'];local p=cpu.spaces['program'];local r=cpu.spaces['register']
local fifo,controls,pulses,vectors={},{},{},{};local frames=0;local handoff=false;local loaded
local ram;for name,index in pairs(m.devices[':'].items) do if name:match('/m_banked_ram$') then ram=emu.item(index) end end;assert(ram)
local function list(a)local o={};for _,v in ipairs(a) do if type(v)=='table' then o[#o+1]=list(v) else o[#o+1]=tostring(v) end end;return '['..table.concat(o,',')..']' end
_G.fifo=p:install_write_tap(0xe002,0xe003,'fifo-audit',function(a,d,mask) if not handoff and #fifo<20000 then fifo[#fifo+1]={cpu.state['PC'].value,d&255} end end)
_G.ctrl=p:install_write_tap(0x114,0x11d,'ic4-audit',function(a,d,mask) if not handoff and #controls<10000 then controls[#controls+1]={cpu.state['PC'].value,a,d,mask,p:read_u16(0x118),r:read_u8(0x08),r:read_u8(0x13)} end end)
_G.port=p:install_write_tap(0xf000,0xf001,'port-audit',function(a,d,mask) if not handoff then pulses[#pulses+1]={cpu.state['PC'].value,d&255} end end)
_G.vec=p:install_read_tap(0x2000,0x203f,'vector-audit',function(a,d,mask) if not handoff and #vectors<10000 then vectors[#vectors+1]={cpu.state['PC'].value,a,d,mask} end end)
_G.hand=p:install_write_tap(0x106,0x107,'handoff-audit',function(a,d,mask)
 if handoff or cpu.state['PC'].value~=0x4755 then return end;handoff=true
 local f=assert(io.open('loaded.bin','wb'));for base=0,0xfbfff,4096 do local b={};for i=base,base+4095 do b[#b+1]=string.char(ram:read(i)) end;f:write(table.concat(b)) end;f:close()
end)
emu.register_frame_done(function()
 frames=frames+1;if not handoff and frames<2400 then return end
 local f=assert(io.open('audit.json','w'));f:write('{"handoff":'..tostring(handoff)..',"frames":'..frames..',"fifo":'..list(fifo)..',"controls":'..list(controls)..',"f000":'..list(pulses)..',"vectors":'..list(vectors)..'}');f:close();m:exit()
end)
