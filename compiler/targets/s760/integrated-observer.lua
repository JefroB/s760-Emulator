do
-- Inputs below are external controls/serial. All CPU, memory and IRQ taps read only.
local cancel=false;local protected=false;local panel_mode=false
local midi_mode='loopback';local answer_mode='pass'
local systems=false;local systems_fault='none'
local starts,results,states,banks,commands,timer_arms,callbacks,serial,trace={},{},{},{},{},{},{},{},{}
local exported=false;local retried=false;local ready=false
local vram
for name,index in pairs(m.devices[':'].items) do if name:match('/m_vdp_vram$') then vram=emu.item(index) end end
assert(vram)
local function snap(name)
 local b={};for i=0,0x1ffff do b[#b+1]=string.char(vram:read(i)) end
 local f=assert(io.open(name..'.vram','wb'));f:write(table.concat(b));f:close()
 for _,tag in ipairs({'crt','lcd'}) do
  local f=assert(io.open(name..'-'..tag..'.bgra','wb'))
  local pixels=m.screens[':'..tag..'_screen']:pixels();f:write(pixels);f:close()
 end
end
for _,family in ipairs({'core','irq'}) do
 _G['suite_'..family]=p:install_write_tap(s[family..'_phase'],s[family..'_phase']+1,'suite-'..family,function(a,d,mask)
  local test=p:read_u16(s[family..'_case'])+(family=='core' and 130 or 140)
  if d==4 or d==5 then
   local state={test,d,r:read_u16(0x18),cpu.state['PSW'].value & 0x200,r:read_u8(0x14)}
   for _,value in ipairs(selectors()) do state[#state+1]=value end
   states[#states+1]=array(state)
  end
  if d==4 then starts[#starts+1]=array({test,p:read_u16(s.diag_log_stage),p:read_u16(s.diag_log_lba)})
  elseif d==5 then results[#results+1]=array(words(s[family..'_results'],p:read_u16(s[family..'_count']))) end
 end)
end
_G.suite_bank=p:install_write_tap(s.core_bank_visit,s.core_bank_visit+1,'suite-bank',function(a,d,mask)
 if p:read_u16(s.core_phase)==4 and p:read_u16(s.core_case)==4 then
  banks[#banks+1]=array({d,p:read_u16(0x104),cpu.state['PC'].value})
 end
end)
_G.suite_arm=r:install_write_tap(4,5,'suite-hso-time',function(a,d,mask)
 if p:read_u16(s.irq_phase)==4 then timer_arms[#timer_arms+1]=array({p:read_u16(s.irq_case),d,r:read_u16(0x0a),cpu.state['PSW'].value}) end
end)
_G.suite_command=r:install_write_tap(6,7,'suite-hso-command',function(a,d,mask)
 if p:read_u16(s.irq_phase)==4 then commands[#commands+1]=d & mask & 255 end
end)
_G.suite_callback=p:install_write_tap(s.irq_hits,s.irq_hits+1,'suite-callback',function(a,d,mask)
 if d>0 and p:read_u16(s.irq_phase)==4 then
  callbacks[#callbacks+1]=array({p:read_u16(s.irq_case),d,p:read_u16(s.s760_irq_depth),cpu.state['PC'].value,p:read_u16(0x104)})
 end
end)
local function input(port,mask,value)
 local io=m.ioport.ports[port];assert(io)
 if mask then io:field(mask):set_value(value) else for _,f in pairs(io.fields) do f:set_value(value) end end
end
local function buttons(v,panel)
 input(':NATIVE_MOUSE_BUTTONS',0x10,panel and 0 or v&1)
 input(':NATIVE_MOUSE_BUTTONS',0x20,panel and 0 or (v>>1)&1)
 input(':PANEL2',1,panel and v&1 or 0);input(':PANEL3',1,panel and (v>>1)&1 or 0)
end
local x,y,value=0,0,0
local function move(dx,dy,panel)
 if panel then value=(value+(dy>0 and 1 or dy<0 and -1 or 0))&65535;input(':NATIVE_VALUE',nil,value)
 else x=(x+dx)&65535;y=(y+dy)&65535;input(':NATIVE_MOUSE_X',nil,x);input(':NATIVE_MOUSE_Y',nil,y) end
end
local previous='';local age=0;local phase_age=0;local last_phase=0
local panel_fields={{0,1},{0,2},{0,4},{0,8},{0,16},{1,1},{1,2},{1,4},{2,1},{2,2},{2,4},{3,1},{3,2},{3,4}}
local scsi_commands={};local scsi_transfers={};local scsi_current=nil
local temp_write,temp_read,pending_phase,pending_byte
local wave_snapshots={}
if systems then
 local wave
 for name,index in pairs(m.devices[':'].items) do if name:match('/m_native_wave$') then wave=emu.item(index) end end
 assert(wave)
 _G.suite_wave_state=p:install_write_tap(s.systems_stage,s.systems_stage+1,'suite-wave-state',function(a,d,mask)
  if d~=3 and d~=4 then return end
  local v={};for i=0,25 do local address=i==0 and 0 or i==25 and 0xffffff or 1<<(i-1)
   v[#v+1]=wave:read(address*2)|(wave:read(address*2+1)<<8)
  end;wave_snapshots[#wave_snapshots+1]=array(v)
 end)
end
-- Manual PIO uses TEMP rather than the automatic-transfer FIFO. Record the
-- byte at SET_ACK and commit it only after the target drops REQ.
_G.suite_scsi_read=p:install_read_tap(0xe416,0xe417,'suite-scsi-read',function(a,d,mask)
 if systems and (mask&255)~=0 then temp_read=d&255 end
end)
_G.suite_scsi_write=p:install_write_tap(0xe416,0xe417,'suite-scsi-write',function(a,d,mask)
 if systems and (mask&255)~=0 then temp_write=d&255 end
end)
_G.suite_scsi_command=p:install_write_tap(0xe404,0xe405,'suite-scsi-command',function(a,d,mask)
 if not systems or (mask&255)==0 or p:read_u16(s.suite_phase)~=5 then return end
 local v=d&255
 if (v&0xe0)==0x20 then
  scsi_current={packet={assert(temp_write)},bytes={}}
  pending_phase=nil
 elseif v==0x10 then
  scsi_current=nil;pending_phase=nil
 elseif scsi_current and v==0xe4 then
  pending_phase=p:read_u8(0xe40a)&7
  pending_byte=(pending_phase&1)==1 and temp_read or temp_write
 elseif scsi_current and v==0xc4 and pending_phase~=nil then
  if (p:read_u8(0xe40a)&0x80)==0 then
   if pending_phase==2 then
    scsi_current.packet[#scsi_current.packet+1]=assert(pending_byte)
   elseif pending_phase<=1 then
    scsi_current.bytes[#scsi_current.bytes+1]=string.format('%02x',assert(pending_byte))
   elseif pending_phase==3 and #scsi_current.bytes>0 then
    scsi_current.packet=array(scsi_current.packet)
    scsi_commands[#scsi_commands+1]=scsi_current.packet
    scsi_transfers[#scsi_transfers+1]=scsi_current
    scsi_current=nil
   end
  end
  pending_phase=nil
 end
end)
emu.register_frame_done(function()
 if not ready then
  ready=true
  coroutine.wrap(function()
   local rx;for name,index in pairs(m.devices[':midiout'].items) do if name:match('/m_rcv_byte_received$') then rx=emu.item(index) end end
   assert(rx);local last=rx:read(0)
   while true do
    if not emu.wait(0.00004) then return end
    local v=rx:read(0)
    if v~=last then serial[#serial+1]=v
     if midi_mode~='missing' then assert(emu.midi_send(':midiin',string.char(midi_mode=='wrong' and (v~1) or v))) end
     last=v
    end
   end
  end)()
 end
 local phase=p:read_u16(s.suite_phase);local test=p:read_u16(s.suite_test)
 local step=p:read_u16(s.suite_step);local ui=p:read_u16(s.suite_ui);local choice=p:read_u16(s.suite_selection)
 local key=table.concat({phase,test,step,ui,choice},',')
 if key~=previous then trace[#trace+1]='['..frames..','..key..']';previous=key;age=0 end
 if phase~=last_phase then phase_age=0;last_phase=phase end
 age=age+1;phase_age=phase_age+1;buttons(0,false)
 if systems then for _,f in ipairs(panel_fields) do input(':PANEL'..f[1],f[2],0) end end
 if phase==1 then
  if protected then input(':NATIVE_MEDIA',0x20,1) end
  if age==10 then snap('ready') end
  if age>=20 and age<28 then buttons(cancel and 2 or 1,panel_mode or cancel) end
 elseif phase==5 then
  if ui==0 and test==150 and systems then
   if systems_fault=='panel-skip' then buttons(2,false)
   elseif step<=14 and step>=1 and age>=12 and age<20 then
    local f=panel_fields[step];input(':PANEL'..f[1],f[2],1)
    if systems_fault=='panel-wrong' and step==2 then input(':PANEL0',1,1) end
   elseif step==15 and age>=12 and age<20 then move(0,8,true)
   elseif step==16 and age>=12 and age<20 then move(0,-8,true) end
  elseif ui==0 and test==1 then
   if step==1 then move(-7,0,false) elseif step==2 then move(7,0,false)
   elseif step==3 then move(0,-7,false) elseif step==4 then move(0,7,false)
   elseif step==5 and age>=10 and age<20 then buttons(1,false)
   elseif step==6 and age>=10 and age<20 then buttons(2,false) end
  elseif test==3 and (ui==4 or ui==5) then
   -- Readiness must ignore stale/continuous encoder or pointer movement.
   move(0,8,panel_mode)
   if age>=15 then buttons(answer_mode=='no-cable' and 2 or 1,panel_mode);age=0 end
  elseif ui==1 or ui==2 then
   if age==10 then snap('dialog-'..test..'-'..ui) end
   if age<15 then return end
   local target=0
   if ui==2 then target=1
   elseif test==2 then
    if answer_mode=='retry' and not retried then target=2
    elseif answer_mode=='fail' then target=1 elseif answer_mode=='not-tested' then target=3 end
   elseif test==3 and answer_mode=='no-cable' then target=3
   elseif test==158 and systems_fault=='scsi-skip' then target=3 end
   if choice~=target then move(0,8,panel_mode);age=0
   else buttons(1,panel_mode);age=0;if ui==2 and test==2 then retried=true end end
  end
 elseif not exported and (((phase==6 or phase==98) and phase_age==12) or (phase==99 and phase_age==120)
     or ((p:read_u16(s.core_phase)==99 or p:read_u16(s.irq_phase)==99) and phase_age>300)) then
  snap('final');input(':NATIVE_MEDIA',2,1);exported=true;frames=11996
 end
end)
function peripheral_finish()
 if systems then
  local f=assert(io.open('scsi-commands.json','w'));f:write('['..table.concat(scsi_commands,',')..']');f:close()
  local out={};for _,t in ipairs(scsi_transfers) do out[#out+1]='{"packet":'..t.packet..',"data":"'..table.concat(t.bytes)..'"}' end
  f=assert(io.open('systems-bus.json','w'));f:write('{"scsi":['..table.concat(out,',')..'],"wave":['..table.concat(wave_snapshots,',')..']}');f:close()
 end
 local f=assert(io.open('integrated-observation.json','w'))
 f:write('{"starts":['..table.concat(starts,',')..'],"results":['..table.concat(results,',')..'],"states":['..table.concat(states,',')..'],"banks":['..table.concat(banks,',')..'],"commands":'..array(commands)..',"timer_arms":['..table.concat(timer_arms,',')..'],"callbacks":['..table.concat(callbacks,',')..'],"serial":'..array(serial)..',"trace":['..table.concat(trace,',')..'],"exported":'..tostring(exported)..'}');f:close()
end
end
