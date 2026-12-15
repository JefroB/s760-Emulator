-- Read-only acceptance observer. All state changes are made by ROM/guest code.
local m=manager.machine
local cpu=m.devices[':maincpu'];local p=cpu.spaces['program']
local r=cpu.spaces['register'];local ram
for name,index in pairs(m.devices[':'].items) do
 if name:match('/m_banked_ram$') then ram=emu.item(index) end
end
assert(ram)
local symbols=dofile('symbols.lua')
local frames,ready=0,0
local entry=false;local handoff=false;local seed,clear,loops,writes,display=0,0,0,0,0
local first,last=0,0;local entry_context={};local loop_context={};local handoff_context={}
local function selectors()
 local a={};for i=0,7 do a[#a+1]=p:read_u16(0x100+2*i) end;return a
end
local function array(a) return '['..table.concat(a,',')..']' end
local function dump_ram()
 local f=assert(io.open('loaded.bin','wb'))
 for start=0,0xfbfff,4096 do
  local b={};for i=start,start+4095 do b[#b+1]=string.char(ram:read(i)) end
  f:write(table.concat(b))
 end
 f:close()
end
_G.loader_tap=p:install_write_tap(0x106,0x107,'authored-loader',function(a,d,mask)
 if handoff or cpu.state['PC'].value~=0x4755 then return end
 handoff=true;handoff_context=selectors();dump_ram()
end)
_G.result_tap=p:install_write_tap(0x200,0x20f,'authored-result',function(a,d,mask)
 local pc=cpu.state['PC'].value
 if pc==symbols.bss_seed_written then seed=seed+1 end
 if pc==symbols.bss_clear_written then clear=clear+1 end
 if a==0x200 and pc==symbols.entry_seen and d==0x7607 then
  entry=true;entry_context=selectors()
 end
 if entry and a==0x204 and pc==symbols.loop_seen then
  local value=d
  if loops==0 then first=value;loop_context=selectors() end
  loops=loops+1;last=value
 end
end)
_G.display_tap=p:install_write_tap(0xe800,0xe8ff,'authored-vdp',function(a,d,mask)
 if not entry then return end
 writes=writes+1
 if a==0xe800 and cpu.state['PC'].value==symbols.display_written then display=display+1 end
end)
emu.register_frame_done(function()
 frames=frames+1
 if entry and loops>=16 and p:read_u16(0x206)==0xa55a and (display==0 or display==loops) then ready=ready+1 end
 if ready<3 and frames<1200 then return end
 local pixels,width,height=m.screens[':crt_screen']:pixels()
 local f=assert(io.open('crt.bgra','wb'));f:write(pixels);f:close()
 local result={};for a=0x200,0x20e,2 do result[#result+1]=p:read_u16(a) end
 f=assert(io.open('observed.json','w'))
 f:write(string.format('{"frames":%d,"handoff":%s,"entry":%s,"seed_writes":%d,"clear_writes":%d,"loop_events":%d,"first_loop":%d,"last_loop":%d,"vdp_writes":%d,"display_loop_events":%d,"pc":%d,"sp":%d,"width":%d,"height":%d,',frames,tostring(handoff),tostring(entry),seed,clear,loops,first,last,writes,display,cpu.state['PC'].value,r:read_u16(0x18),width,height))
 f:write('"result":'..array(result)..',"handoff_context":'..array(handoff_context)..',"entry_context":'..array(entry_context)..',"loop_context":'..array(loop_context)..',"final_context":'..array(selectors())..'}')
 f:close();m:exit()
end)

