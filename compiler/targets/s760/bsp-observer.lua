-- Only external device inputs are stimulated. No PC/register/RAM writes,
-- result injection, forced interrupts or replacement of peripheral reads.
local stage=0;local serial={};local serial_time={};local sampling=false;local stop=false
local initial_frame=false;local settled_frames=0;local stage_trace={}
local mapping_restores=0;local bad_mapping_restores=0
_G.bsp_mapping_tap=p:install_write_tap(0x10e,0x10f,'bsp-mapping',function(a,d,mask)
 if stage<1 or cpu.state['PC'].value~=s.__s760_bsp_write_restored then return end
 mapping_restores=mapping_restores+1
 local want=p:read_u16(s.s760_irq_depth)>0 and 0x400 or p:read_u16(s.bsp_expected_map)
 if d~=want then bad_mapping_restores=bad_mapping_restores+1 end
end)
local function input(port,mask,value)
 local p=m.ioport.ports[port];assert(p,port)
 if mask then p:field(mask):set_value(value) else for _,f in pairs(p.fields) do f:set_value(value) end end
end
local function save_screen(tag,path)
 local pixels,width,height=m.screens[tag]:pixels()
 local f=assert(io.open(path,'wb'));f:write(pixels);f:close()
 return width,height
end
_G.bsp_stage_tap=p:install_write_tap(s.bsp_stage,s.bsp_stage+1,'bsp-stage',function(a,d,mask)
 if d<1 or d>4 then return end
 stage=d;stage_trace[#stage_trace+1]=d
 if stage==2 then
  input(':PANEL0',1,1);input(':PANEL1',4,1);input(':PANEL2',1,1);input(':PANEL3',2,1)
  input(':NATIVE_MOUSE_X',nil,5);input(':NATIVE_MOUSE_Y',nil,65533)
  input(':NATIVE_MOUSE_BUTTONS',0x10,1);input(':NATIVE_VALUE',nil,1)
  assert(emu.midi_send(':midiin',string.char(0x93,0x40,0x7f)))
 elseif stage==3 then
  input(':PANEL0',1,0);input(':PANEL1',4,0);input(':PANEL2',1,0);input(':PANEL3',2,0)
  input(':NATIVE_MOUSE_BUTTONS',0x10,0)
 end
end)
emu.register_frame_done(function()
 if stage>=1 and not sampling then
  sampling=true
  coroutine.wrap(function()
   local rx;for name,index in pairs(m.devices[':midiout'].items) do if name:match('/m_rcv_byte_received$') then rx=emu.item(index) end end
   assert(rx);local last=rx:read(0)
   while not stop do
    if not emu.wait(0.00004) then return end
    local value=rx:read(0)
    if value~=last then serial[#serial+1]=value;serial_time[#serial_time+1]=m.time:as_double();last=value end
   end
  end)()
 end
 if stage==2 and not initial_frame then
  settled_frames=settled_frames+1
  if settled_frames>=2 then
   save_screen(':lcd_screen','lcd-initial.bgra');save_screen(':crt_screen','crt-initial.bgra');initial_frame=true
  end
 end
end)
function peripheral_finish()
 stop=true
 local lw,lh=save_screen(':lcd_screen','lcd-final.bgra');local cw,ch=save_screen(':crt_screen','crt-final.bgra')
 local f=assert(io.open('peripherals.json','w'))
 f:write('{"mapping_restores":'..mapping_restores..',"bad_mapping_restores":'..bad_mapping_restores..',"lcd_width":'..lw..',"lcd_height":'..lh..',"crt_width":'..cw..',"crt_height":'..ch..',"initial_frame":'..tostring(initial_frame)..',"serial":'..array(serial)..',"serial_time":'..array(serial_time)..',"stage_trace":'..array(stage_trace)..'}');f:close()
end
