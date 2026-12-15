-- Read-only protocol observer. All transfers and strobes are guest actions.
local active=false;local transfers={};local current=nil;local results=0;local last_count=nil
local function event(kind,value)
 if not current then return end
 current[#current+1]={kind=kind,value=value,irq_enabled=(cpu.state['PSW'].value&0x200)~=0,mask0=r:read_u8(8),mask1=r:read_u8(0x13)}
end
_G.probe_active=p:install_write_tap(s.read_probe_active,s.read_probe_active+1,'read-probe-active',function(a,d,mask) if d==1 then active=true end end)
_G.probe_arm=p:install_write_tap(0x11c,0x11d,'read-probe-arm',function(a,d,mask)
 local mode=(d>>8)&255
 if active and mask&0xff00~=0 and (mode==0xd7 or mode==0xd6) then
  current={{kind='arm',count=p:read_u16(0x118),mode=mode}};transfers[#transfers+1]=current;results=0;last_count=nil
 elseif active and current and mask&0xff00~=0 and mode==0 then event('abort',0);current=nil end
end)
_G.probe_count=p:install_read_tap(0x118,0x119,'read-probe-count',function(a,d,mask)
 if active and current and mask==0xffff and d~=last_count then last_count=d;event('count',d) end
end)
_G.probe_latch_read=p:install_read_tap(0xf000,0xf001,'read-probe-latch-read',function(a,d,mask) if active and current then event('latch-read',d&255) end end)
_G.probe_latch_write=p:install_write_tap(0xf000,0xf001,'read-probe-latch-write',function(a,d,mask) if active and current then event('latch-write',d&255) end end)
_G.probe_ack=p:install_read_tap(0x11c,0x11d,'read-probe-ack',function(a,d,mask) if active and current and mask&0xff00~=0 then event('ack',(d>>8)&255) end end)
_G.probe_result=p:install_read_tap(0xe002,0xe003,'read-probe-result',function(a,d,mask)
 if active and current then event('result',d&255);results=results+1;if results==7 or (results==1 and d&255==0x80) then current=nil end end
end)
local exported=false;local ui_age=0;local ui_step=0
emu.register_frame_done(function()
 if not active or p:read_u16(s.read_probe_done)~=1 or exported then return end
 ui_age=ui_age+1
 if ui_step==0 then m.ioport.ports[':PANEL2']:field(1):set_value(1);ui_step=1
 elseif ui_step==1 and p:read_u16(s.read_probe_view)==1 then
  m.ioport.ports[':PANEL2']:field(1):set_value(0);ui_step=2;ui_age=0
 elseif ui_step==2 and ui_age>=2 then
  if ui_age==2 then
   local pixels=m.screens[':lcd_screen']:pixels();local f=assert(io.open('read-probe-detail.bgra','wb'));f:write(pixels);f:close()
  end
  if ui_age>=4 then m.ioport.ports[':PANEL3']:field(1):set_value(1);ui_step=3 end
 elseif ui_step==3 and p:read_u16(s.read_probe_view)==0 then
  m.ioport.ports[':PANEL3']:field(1):set_value(0);ui_step=4;ui_age=0
 elseif ui_step==4 and ui_age>=3 then m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true end
end)
function peripheral_finish()
 local f=assert(io.open('completion-trace.json','w'))
 f:write('[')
 for i,t in ipairs(transfers) do
  if i>1 then f:write(',') end;f:write('[')
  for j,e in ipairs(t) do
   if j>1 then f:write(',') end
   f:write('{"kind":"'..e.kind..'"')
   for _,k in ipairs({'value','count','mode','mask0','mask1'}) do if e[k]~=nil then f:write(',"'..k..'":'..e[k]) end end
   if e.irq_enabled~=nil then f:write(',"irq_enabled":'..tostring(e.irq_enabled)) end
   f:write('}')
  end
  f:write(']')
 end
 f:write(']');f:close()
 local pixels=m.screens[':lcd_screen']:pixels();f=assert(io.open('read-probe-lcd.bgra','wb'));f:write(pixels);f:close()
 assert(exported,'read-only probe did not finish/export')
end
