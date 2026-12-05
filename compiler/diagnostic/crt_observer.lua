-- Read-only snapshots and bus validation; external panel inputs only.
local vram,registers
for name,index in pairs(m.devices[':'].items) do if name:match('/m_vdp_vram$') then vram=emu.item(index) elseif name:match('/m_vdp_regs$') then registers=emu.item(index) end end
assert(vram,'VDP save-item unavailable')
local function snapshot(name)
 local bytes={};for i=0,0x1ffff do bytes[#bytes+1]=string.char(vram:read(i)) end
 local f=assert(io.open(name..'.vram','wb'));f:write(table.concat(bytes));f:close()
 local pixels=m.screens[':crt_screen']:pixels();f=assert(io.open(name..'.bgra','wb'));f:write(pixels);f:close()
end
local awake=false;local ready=false;local address_high=false;local high_data=false;local mode=0
local violations=0;local status_reads=0;local word_writes=0;local word_reads=0;local mode_values={};local inherited_mode=0;local bg_high=false
_G.crt_active_tap=p:install_write_tap(s.crt_test_active,s.crt_test_active+1,'crt-active',function(a,d,mask) if d==1 and not awake then awake=true;inherited_mode=registers:read(10);snapshot('inherited') end end)
_G.crt_vdp_read=p:install_read_tap(0xe800,0xe809,'crt-vdp-read',function(a,d,mask)
 if not awake then return end
 if a==0xe808 then status_reads=status_reads+1;ready=(d&2)~=0
 elseif a==0xe800 and mode==0x0a then if not ready then violations=violations+1 end;word_reads=word_reads+1;ready=false end
end)
_G.crt_vdp_write=p:install_write_tap(0xe800,0xe81f,'crt-vdp-write',function(a,d,mask)
 if not awake then return end
 if a==0xe808 then if not ready then violations=violations+1 end;mode=d&255;ready=false
 elseif a==0xe806 then address_high=true
 elseif a==0xe804 then if not address_high then violations=violations+1 end;address_high=false
 elseif a==0xe802 then high_data=true
 elseif a==0xe800 then if not ready or not high_data then violations=violations+1 end;word_writes=word_writes+1;ready=false;high_data=false end
 if a==0xe80a then mode_values[#mode_values+1]=d&255
 elseif a==0xe816 then bg_high=true
 elseif a==0xe814 then if not bg_high then violations=violations+1 end;bg_high=false end
end)
local allow_hires=true
local exported=false;local current=0;local step=0;local age=0;local value=0;local last_phase=99
local trace={};local last_event='';local frames=0
local function f1(v)m.ioport.ports[':PANEL2']:field(1):set_value(v)end
local function f2(v)m.ioport.ports[':PANEL3']:field(1):set_value(v)end
local function turn()value=(value+1)&65535;for _,f in pairs(m.ioport.ports[':NATIVE_VALUE'].fields) do f:set_value(value) end end
emu.register_frame_done(function()
 if not awake then return end
 frames=frames+1;age=age+1;local phase=p:read_u16(s.crt_ui_phase);local case=p:read_u16(s.crt_case);local selected=p:read_u16(s.crt_ui_selection)
 local event=table.concat({case,phase,selected,step,value},',');if event~=last_event and #trace<256 then trace[#trace+1]='['..frames..','..event..']';last_event=event end
 if phase~=last_phase then age=0;last_phase=phase end
 if phase==5 then
  f1(0)
  if age>5 and not exported then snapshot('complete');m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true end
  return
 end
 if phase==9 then error('CRT diagnostic stopped') end
 if case~=current then current=case;step=0;age=0;f1(0) end
 if phase==6 and step==0 and age>=6 then if allow_hires then f1(1);step=10 else f2(1);step=13 end;return end
 if step==13 then f2(0);return end
 if step==10 and phase==7 then f1(0);step=11;age=0;return end
 if step==10 and phase==2 then f1(0);step=2;age=0;return end
 if step==11 and phase==7 and age>=6 then snapshot('hires');f2(1);step=12;return end
 if step==12 then f2(0);if phase==2 then step=2;age=0 end;return end
 if phase==1 and step==0 and age>=6 then snapshot('pattern'..case);f1(1);step=1
 elseif step==1 and phase==2 then f1(0);step=2;age=0
 elseif step==2 and phase==2 and age>=5 then if selected~=0 then turn();age=0 else f1(1);step=3 end
 elseif step==3 and phase==3 then f1(0);step=4;age=0
 elseif step==4 and phase==3 and age>=5 then
  if selected~=1 then turn();age=0 else snapshot('dialog'..case);f1(1);step=5 end
 elseif step==5 then f1(0) end
end)
function peripheral_finish()
 local f=assert(io.open('crt-protocol.json','w'));f:write('{"violations":'..violations..',"status_reads":'..status_reads..',"word_writes":'..word_writes..',"word_reads":'..word_reads..',"inherited_mode":'..inherited_mode..',"mode_writes":['..table.concat(mode_values,',')..']}');f:close()
 f=assert(io.open('crt-ui-debug.json','w'));f:write('{"phase":'..p:read_u16(s.crt_ui_phase)..',"case":'..current..',"step":'..step..',"selection":'..p:read_u16(s.crt_ui_selection)..',"age":'..age..',"error":'..p:read_u16(s.crt_error)..'}');f:close()
 f=assert(io.open('crt-ui-trace.json','w'));f:write('['..table.concat(trace,',')..']');f:close()
 assert(exported,'CRT test did not export')
end
