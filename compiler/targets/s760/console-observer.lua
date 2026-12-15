do
-- Hardware inputs only; all memory/device access is read-only observation.
local vram
for name,index in pairs(m.devices[':'].items) do if name:match('/m_vdp_vram$') then vram=emu.item(index) end end
assert(vram)
local function snapshot(name)
 local b={};for i=0,0x1ffff do b[#b+1]=string.char(vram:read(i)) end
 local f=assert(io.open(name..'.vram','wb'));f:write(table.concat(b));f:close()
 for _,tag in ipairs({'crt','lcd'}) do local pixels,w,h=m.screens[':'..tag..'_screen']:pixels();f=assert(io.open(name..'-'..tag..'.bgra','wb'));f:write(pixels);f:close() end
end
local mapped=false;local saved_map=0;local restore_errors=0;local restores=0
local awake=false;local phase=0;local age=0;local oldstep=-1;local step_age=0
local ready=false;local high=false;local address_high=false;local address=0;local ahi=0
local violations=0;local words=0;local maps=0;local batch_blocks=0;local checked_writes=0;local mode_writes=0
local cleared_text={};local cleared_graphics={};local text_clear_count=0;local graphics_clear_count=0;local startup_text_errors=0
local default_maps=0;local checked_maps=0;local default_words=0
_G.console_phase_tap=p:install_write_tap(s.console_phase,s.console_phase+1,'console-phase',function(a,d,mask)
 if d==10 and not awake then awake=true;snapshot('inherited') end
end)
_G.console_vdp_read=p:install_read_tap(0xe808,0xe809,'console-ready',function(a,d,mask)if awake then ready=(d&2)~=0 end end)
_G.console_maps=p:install_write_tap(0x10e,0x10f,'console-map',function(a,d,mask)
 if not awake then return end
 if cpu.state['PC'].value==s.__s760_console_mapped then mapped=true;saved_map=p:read_u16(r:read_u16(0x18))
 elseif cpu.state['PC'].value==s.__s760_console_restored then
  restores=restores+1;if not mapped or d~=saved_map then restore_errors=restore_errors+1 end;mapped=false
 end
 maps=maps+1;local ph=p:read_u16(s.console_phase)
 if ph==10 then default_maps=default_maps+1 elseif ph==11 then checked_maps=checked_maps+1 end
end)
_G.console_vdp_write=p:install_write_tap(0xe800,0xe81f,'console-vdp',function(a,d,mask)
 if not awake then return end
 local ph=p:read_u16(s.console_phase)
 if a==0xe808 then
  if not ready or d~=8 then violations=violations+1 end
  ready=false;if ph==10 then batch_blocks=batch_blocks+1 end
 elseif a==0xe806 then address_high=true;ahi=d&255
 elseif a==0xe804 then if not address_high then violations=violations+1 end;address=ahi*256+(d&255);address_high=false
 elseif a==0xe802 then high=true
 elseif a==0xe800 then
  if not ready or not high or address<0x800 or address>=0x4a80 then violations=violations+1 end
  if ph==10 then default_words=default_words+1 elseif ph==11 then checked_writes=checked_writes+1 end
  if ph==10 then
   if address>=0xc00 and address<0x4a80 and (d&255)==0 and not cleared_graphics[address] then cleared_graphics[address]=true;graphics_clear_count=graphics_clear_count+1 end
   if address>=0x800 and address<0xc00 then
    if (d&255)==32 and not cleared_text[address] then cleared_text[address]=true;text_clear_count=text_clear_count+1
    elseif (d&255)~=32 and (text_clear_count~=1024 or graphics_clear_count~=16000) then startup_text_errors=startup_text_errors+1 end
   end
  end
  words=words+1;address=address+1;ready=false;high=false
 elseif a==0xe80a then mode_writes=mode_writes+1;violations=violations+1 end
end)
local function set(port,mask,v)
 if mask then m.ioport.ports[port]:field(mask):set_value(v) else for _,f in pairs(m.ioport.ports[port].fields) do f:set_value(v) end end
end
local x,y,value=0,0,0;local exported=false;local trace={};local oldui=-1;local uiage=0
local answer_mode='pass';local cancel_sent=false;local retry_seen=false
_G.console_ui_tap=p:install_write_tap(s.console_ui,s.console_ui+1,'console-ui',function(a,d,mask)
 if d==3 and p:read_u16(s.console_phase)==1 and answer_mode=='retry-cancel' then retry_seen=true end
end)
emu.register_frame_done(function()
 if not awake then return end
 local ph=p:read_u16(s.console_phase);local step=p:read_u16(s.console_step)
 if ph~=phase then phase=ph;age=0;trace[#trace+1]=ph;set(':PANEL2',1,0);set(':NATIVE_MOUSE_BUTTONS',0x10,0);set(':NATIVE_MOUSE_BUTTONS',0x20,0) end
 age=age+1
 if phase==1 or phase==3 then
  local ui=p:read_u16(s.console_ui);local selected=p:read_u16(s.console_selection)
  if ui~=oldui then
   if phase==1 and oldui==2 and ui==3 and answer_mode=='retry-cancel' then retry_seen=true end
   oldui=ui;uiage=0
  end;uiage=uiage+1
  set(':PANEL2',1,0);set(':PANEL3',1,0)
  if ui==0 then
   if uiage==6 then snapshot('phase'..phase) elseif uiage>=12 and uiage<16 then set(':PANEL2',1,1) end
  elseif ui==1 or ui==2 then
   local target=ui==1 and 0 or 1
   if ui==1 then
    if phase==3 and answer_mode=='fail' then target=1
    elseif phase==3 and answer_mode=='not-tested' then target=3
    elseif phase==1 and answer_mode=='retry-cancel' and not retry_seen then target=2 end
   end
   if phase==1 and ui==2 and answer_mode=='retry-cancel' and not cancel_sent and uiage==8 then
    set(':PANEL3',1,1);cancel_sent=true
   elseif uiage%24==12 and selected~=target then value=(value+1)&65535;set(':NATIVE_VALUE',nil,value)
   elseif uiage%24>=12 and uiage%24<16 and selected==target then set(':PANEL2',1,1) end
  end
 elseif phase==2 then
  if step~=oldstep then oldstep=step;step_age=0;set(':NATIVE_MOUSE_BUTTONS',0x10,0);set(':NATIVE_MOUSE_BUTTONS',0x20,0) end
  step_age=step_age+1
  if step<4 and step_age%3==0 then
   if step<2 then x=(x+(step==0 and -4 or 4))&65535;set(':NATIVE_MOUSE_X',nil,x)
   else y=(y+(step==2 and -4 or 4))&65535;set(':NATIVE_MOUSE_Y',nil,y) end
  elseif step>=4 then
   local mask=step==4 and 0x10 or 0x20
   if step_age==6 then set(':NATIVE_MOUSE_BUTTONS',mask,1) elseif step_age==10 then set(':NATIVE_MOUSE_BUTTONS',mask,0) end
  end
 elseif phase==4 then
  if age==6 then value=(value+1)&65535;set(':NATIVE_VALUE',nil,value) elseif age==12 then set(':PANEL2',1,1) end
 elseif phase==6 and age==6 then
  snapshot('phase6');m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true
 end
end)
function peripheral_finish()
 local f=assert(io.open('console-protocol.json','w'))
 f:write('{"violations":'..violations..',"words":'..words..',"maps":'..maps..',"batch_blocks":'..batch_blocks..',"checked_writes":'..checked_writes..',"default_maps":'..default_maps..',"checked_maps":'..checked_maps..',"default_words":'..default_words..',"mode_writes":'..mode_writes..',"startup_text_errors":'..startup_text_errors..',"restores":'..restores..',"restore_errors":'..restore_errors..',"exported":'..tostring(exported)..',"cancel_sent":'..tostring(cancel_sent)..',"retry_seen":'..tostring(retry_seen)..',"trace":'..array(trace)..'}');f:close()
end

end
