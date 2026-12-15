-- External input only through panel and the host PCM ingress. No guest writes.
local scenario='normal'
local gb6=false
local stage=0;local age=0;local last=0;local exported=false;local origins={};local chunks={};local events={};local states={}
local wave
for name,index in pairs(m.devices[':'].items)do if name:match('/m_native_wave$')then wave=emu.item(index)end end
assert(wave)
local function snapshot(name)
 local b={};for i=0x1fffc,0x20583 do b[#b+1]=string.char(wave:read(i))end
 local f=assert(io.open(name..'.bin','wb'));f:write(table.concat(b));f:close()
end
local function input(port,mask,value)m.ioport.ports[port]:field(mask):set_value(value)end
local function pcm()
 local ingress=assert(m.memory.shares[':native_pcm_ingress']);local sine={0,799,1567,2276,2896,3406,3784,4017,4096,4017,3784,3406,2896,2276,1567,799,0,-799,-1567,-2276,-2896,-3406,-3784,-4017,-4096,-4017,-3784,-3406,-2896,-2276,-1567,-799}
 for i=0,2047 do
  local l=sine[(i%32)+1]+100;local r=sine[((i*2)%32)+1]-50
  if scenario=='swap'then l,r=r,l elseif scenario=='silence'then l,r=0,0 elseif scenario=='wrong-frequency'then l,r=sine[((i*4)%32)+1],sine[((i*4)%32)+1]end
  ingress:write_u16(2+i*4,l&65535);ingress:write_u16(4+i*4,r&65535)
 end
 ingress:write_u16(0,2048)
end
_G.audio_stage=p:install_write_tap(s.audio_stage,s.audio_stage+1,'audio-stage',function(a,d,mask)
 if not handoff or p:read_u16(s.audio_phase)~=3 then return end
 stage=d;events[#events+1]='['..d..','..m.time:as_double()..']'
 if d==1 or d==6 then states[#states+1]=array({d,r:read_u8(0x0f),p:read_u16(0x108),p:read_u16(0x10a),p:read_u16(0x10c),p:read_u16(0x10e),r:read_u8(0x10),p:read_u8(0xf000)})end
 if d==1 then pcm();snapshot('wave-before')elseif d==3 then snapshot('wave-armed')elseif d==4 then snapshot('wave-captured')elseif d==6 then snapshot('wave-restored')end
end)
local enables={};local controls={};local select=0
-- Independent protocol trace. No guest data or CPU state is modified.
local bus={}
local function transaction(kind,a,d,mask)
 if stage~=3 then return end
 if a~=0x10e and p:read_u16(0x10e)~=0x400 then return end
 bus[#bus+1]=array({kind,a,d,mask,cpu.state['PC'].value,m.time:as_double(),cpu.state['PSW'].value&0x200,r:read_u8(0x13),r:read_u8(0x14)})
end
_G.audio_bus_write=p:install_write_tap(0xc000,0xc7ff,'audio-bus-write',function(a,d,mask)transaction(1,a,d,mask)end)
_G.audio_bus_read=p:install_read_tap(0xc000,0xc7ff,'audio-bus-read',function(a,d,mask)transaction(0,a,d,mask)end)
_G.audio_bus_bank=p:install_write_tap(0x10e,0x10f,'audio-bus-bank',function(a,d,mask)transaction(1,a,d,mask)end)
_G.audio_bus_stop=p:install_write_tap(0xd000,0xd041,'audio-bus-stop',function(a,d,mask)transaction(1,a,d,mask)end)
_G.audio_bus_output=p:install_write_tap(0xd800,0xdc0b,'audio-output-write',function(a,d,mask)transaction(1,a,d,mask)end)
_G.audio_bus_mixer_read=p:install_read_tap(0xdc02,0xdc03,'audio-mixer-read',function(a,d,mask)transaction(0,a,d,mask)end)
_G.audio_bus_pa=p:install_write_tap(0xf000,0xf001,'audio-bus-pa',function(a,d,mask)transaction(1,a,d,mask)end)
_G.audio_bus_ports=r:install_write_tap(0x0e,0x11,'audio-bus-ports',function(a,d,mask)transaction(1,a,d,mask)end)
_G.audio_enable=p:install_write_tap(0xc000,0xc003,'audio-enable',function(a,d,mask)
 if stage==3 and p:read_u16(0x10e)==0x400 then enables[#enables+1]=array({a,d,mask,m.time:as_double()})end
end)
_G.audio_control_select=p:install_write_tap(0xc200,0xc3ff,'audio-select',function(a,d,mask)if stage==3 then select=(a-0xc200)//16 end end)
_G.audio_control=p:install_write_tap(0xc010,0xc013,'audio-control',function(a,d,mask)if stage==3 then controls[#controls+1]=array({select,a,d,mask})end end)
m.sounds[':lspeaker'].hook=true;m.sounds[':rspeaker'].hook=true
emu.register_sound_update(function(sound)
 if stage<3 or stage>4 then return end
 local l,r=sound[':lspeaker'],sound[':rspeaker'];if not l or not r then return end
 assert(l.sample_rate==44100 and r.sample_rate==44100 and l.first_sample==r.first_sample)
 origins[#origins+1]={l.first_sample,#l[1]};local data={}
 for i=1,#l[1] do data[#data+1]=string.pack('<ff',l[1][i],r[1][i])end
 chunks[#chunks+1]=table.concat(data)
end)
emu.register_frame_done(function()
 local phase=p:read_u16(s.audio_phase);if phase~=last then last=phase;age=0 end;age=age+1
 input(':PANEL2',1,0);input(':PANEL3',1,0)
 input(':NATIVE_MOUSE_BUTTONS',0x10,0);input(':NATIVE_MOUSE_BUTTONS',0x20,0)
 if phase==1 then
  if scenario=='protected'then input(':NATIVE_MEDIA',0x20,1)end
  if age>=15 and age<24 then
   if gb6 then input(':NATIVE_MOUSE_BUTTONS',scenario=='cancel' and 0x20 or 0x10,1)
   else input(scenario=='cancel' and ':PANEL3' or ':PANEL2',1,1)end
  end
 elseif stage>=1 and stage<=3 and m.ioport.ports[':NATIVE_PCM_DEPTH']:read()<2048 then pcm()end
 -- Failure publishes phase99 before rendering its message; allow the complete
 -- public-console draw before taking the screenshot or ending execution.
 if (phase==6 or phase==98 or phase==99)and age==(phase==99 and 120 or 20) and not exported then
  local pixels=m.screens[':crt_screen']:pixels();local f=assert(io.open('final.bgra','wb'));f:write(pixels);f:close()
  pixels=m.screens[':lcd_screen']:pixels();f=assert(io.open('final-lcd.bgra','wb'));f:write(pixels);f:close()
  input(':NATIVE_MEDIA',2,1);exported=true;frames=11996
 end
end)
function peripheral_finish()
 local bf=assert(io.open('audio-bus.json','w'));bf:write('['..table.concat(bus,',')..']');bf:close()
 local f=assert(io.open('audio.f32','wb'));f:write(table.concat(chunks));f:close()
 local rows={};for _,v in ipairs(origins)do rows[#rows+1]=array(v)end
 f=assert(io.open('audio-observed.json','w'));f:write('{"exported":'..tostring(exported)..',"origins":['..table.concat(rows,',')..'],"stages":['..table.concat(events,',')..'],"states":['..table.concat(states,',')..'],"enables":['..table.concat(enables,',')..'],"controls":['..table.concat(controls,',')..']}');f:close()
end
