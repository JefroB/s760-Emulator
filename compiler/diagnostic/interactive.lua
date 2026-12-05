-- Native acceptance uses physical input ports and serial ingress only.
local panel_mode=false;local midi_mode='loopback';local answer_mode='pass';local retried=false
local count=0;local state=0;local age=0;local laststep=0;local lasttest=0
local ready=false;local exported=false;local frames_after=0;local serial={};local trace={};local previous=''
local function input(port,mask,value)
 local port=m.ioport.ports[port];assert(port)
 if mask then port:field(mask):set_value(value) else for _,f in pairs(port.fields) do f:set_value(value) end end
end
local function buttons(v)
 local use_panel=panel_mode and state>0
 input(':NATIVE_MOUSE_BUTTONS',0x10,use_panel and 0 or v&1)
 input(':NATIVE_MOUSE_BUTTONS',0x20,use_panel and 0 or (v>>1)&1)
 input(':PANEL2',1,use_panel and v&1 or 0);input(':PANEL3',1,use_panel and (v>>1)&1 or 0)
end
local cursor_x_values,cursor_y_values={},{}
_G.diag_cursor_tap=p:install_write_tap(0xe80c,0xe80f,'diagnostic-cursor',function(a,d,mask)
 if p:read_u16(s.diag_test)==1 then
  if a==0xe80c then cursor_x_values[d&255]=true end
  if a==0xe80e then cursor_y_values[d&255]=true end
 end
end)
local xpos,ypos,valuepos=0,0,0
local function move(x,y)
 if panel_mode and state>0 then
  if y~=0 then valuepos=(valuepos+(y>0 and 1 or -1))&65535 end
  input(':NATIVE_VALUE',nil,valuepos);return
 end
 xpos=(xpos+x)&65535;ypos=(ypos+y)&65535
 input(':NATIVE_MOUSE_X',nil,xpos);input(':NATIVE_MOUSE_Y',nil,ypos)
end
emu.register_frame_done(function()
 count=count+1
 if not ready then
  m.ioport.ports[':NATIVE_MEDIA']:field(1):set_value(1);ready=true
  coroutine.wrap(function()
   local rx;for name,index in pairs(m.devices[':midiout'].items) do if name:match('/m_rcv_byte_received$') then rx=emu.item(index) end end
   assert(rx);local last=rx:read(0)
   while true do
    if not emu.wait(0.00004) then return end
    local value=rx:read(0)
    if value~=last then
     serial[#serial+1]=value
     if midi_mode~='missing' then assert(emu.midi_send(':midiin',string.char(midi_mode=='wrong' and (value~1) or value))) end
     last=value
    end
   end
  end)()
 end
 local test=p:read_u16(s.diag_test);local step=p:read_u16(s.diag_gb6_step)
 local event=table.concat({test,step,p:read_u16(s.diag_ui_phase),p:read_u16(s.diag_ui_selection)},',')
 if event~=previous then trace[#trace+1]='['..count..','..event..']';previous=event end
 if test==1 and state==0 then
  if step~=laststep then age=0;laststep=step end
  age=age+1;buttons(0);move(0,0)
  if step==1 then move(-7,0) elseif step==2 then move(7,0)
  elseif step==3 then move(0,-7) elseif step==4 then move(0,7)
  elseif step==5 and age>10 and age<20 then buttons(1)
  elseif step==6 and age>10 and age<20 then buttons(2)
  elseif step==6 and age>50 then state=1;age=0 end
  return
 end
 if state==0 then return end
 if test~=lasttest then state=1;age=0;lasttest=test end
 age=age+1
 local phase=p:read_u16(s.diag_ui_phase);local selected=p:read_u16(s.diag_ui_selection)
 buttons(0);move(0,0)
 if phase==3 then
  if not exported then m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true end
  return
 end
 if age<15 then return end
 local target=0
 if test==2 then
  if answer_mode=='retry' and not retried then target=2
  elseif answer_mode=='not-tested' then target=3
  elseif answer_mode=='fail' then target=1 end
 end
 if state==1 then
  if phase==0 and selected~=target then move(0,8);age=0
  elseif phase==0 then state=2;age=0 end
 elseif state==2 then buttons(1);if phase==1 then state=3;age=0 end
 elseif state==3 then
  if selected==0 then move(0,8);age=0 else state=4;age=0 end
 elseif state==4 then buttons(1);if phase==2 then state=5;age=0;if test==2 then retried=true end end
 elseif state==5 and phase==0 then state=1;age=0
 end
end)
function peripheral_finish()
 local nx,ny=0,0
 for _ in pairs(cursor_x_values) do nx=nx+1 end
 for _ in pairs(cursor_y_values) do ny=ny+1 end
 local cf=assert(io.open('cursor.json','w'));cf:write('{"x_positions":'..nx..',"y_positions":'..ny..'}');cf:close()
 local pixels=m.screens[':lcd_screen']:pixels()
 local f=assert(io.open('lcd-final.bgra','wb'));f:write(pixels);f:close()
 f=assert(io.open('interactive.json','w'));f:write('{"exported":'..tostring(exported)..',"serial":'..array(serial)..',"trace":['..table.concat(trace,',')..']}');f:close()
end

-- Read-only FIFO byte stream; host checks the descriptor-read packet.
local first_fdc_command={}
_G.first_fdc_command_tap=p:install_write_tap(0xe002,0xe003,'first-fdc-command',function(a,d,mask)
 if #first_fdc_command<65536 then
  first_fdc_command[#first_fdc_command+1]=d&255
 end
end)
local prior_peripheral_finish=peripheral_finish
function peripheral_finish()
 prior_peripheral_finish()
 local f=assert(io.open('first-fdc-command.json','w'));f:write(array(first_fdc_command));f:close()
end
