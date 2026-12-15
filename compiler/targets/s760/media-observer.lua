-- Observe actual devices; external PCM enters only the host ADC endpoint.
local stage=0;local chunks={};local origins={};local times={}
local input_blocks=0
local function feed_pcm()
 local ingress=assert(m.memory.shares[':native_pcm_ingress'])
 for i=0,2047 do ingress:write_u16(2+i*4,1234);ingress:write_u16(4+i*4,(-2345)&0xffff) end
 ingress:write_u16(0,2048);input_blocks=input_blocks+1
 assert(m.ioport.ports[':NATIVE_PCM_DEPTH']:read()>=2048)
end
m.sounds[':lspeaker'].hook=true;m.sounds[':rspeaker'].hook=true
local exported=false
emu.register_frame_done(function()
 -- Capture startup includes original ADC calibration (~278ms). The external
 -- source must keep running while the guest prepares the ADC.
 if stage==4 and m.ioport.ports[':NATIVE_PCM_DEPTH']:read()<2048 then feed_pcm()end
 if stage>=5 and not exported then
  m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1)
  m.ioport.ports[':NATIVE_MEDIA']:field(0x80):set_value(1)
  exported=true
 end
end)
_G.media_stage_tap=p:install_write_tap(s.media_stage,s.media_stage+1,'media-stage',function(a,d,mask)
 if d<1 or d>5 then return end
 stage=d;times[#times+1]={d,m.time:as_double()}
 if d==1 then m.ioport.ports[':NATIVE_MEDIA']:field(1):set_value(1) end
 if d==4 then
  assert(emu.midi_send(':midiin',string.char(0x93)))
  feed_pcm()
 end
end)
emu.register_sound_update(function(sound)
 if stage<3 then return end
 local left,right=sound[':lspeaker'],sound[':rspeaker'];if not left or not right then return end
 assert(left.sample_rate==44100 and right.sample_rate==44100 and left.first_sample==right.first_sample)
 assert(#left[1]==#right[1]);origins[#origins+1]={left.first_sample,#left[1]}
 local words={};for i=1,#left[1] do words[#words+1]=string.pack('<ff',left[1][i],right[1][i]) end
 chunks[#chunks+1]=table.concat(words)
end)
function peripheral_finish()
 local pending;for name,index in pairs(m.devices[':'].items) do if name:match('/m_native_scsi_dma_pending$') then pending=emu.item(index):read(0) end end
 assert(pending~=nil)
 local f=assert(io.open('audio.f32','wb'));f:write(table.concat(chunks));f:close()
 local function rows(values)local out={};for _,v in ipairs(values) do out[#out+1]=array(v) end;return '['..table.concat(out,',')..']' end
 f=assert(io.open('media-observed.json','w'));f:write('{"input_blocks":'..input_blocks..',"scsi_dma_pending":'..tostring(pending)..',"times":'..rows(times)..',"origins":'..rows(origins)..'}');f:close()
 local wave;for name,index in pairs(m.devices[':'].items) do if name:match('/m_native_wave$') then wave=emu.item(index) end end
 assert(wave);f=assert(io.open('wave.bin','wb'));local bytes={};for i=0x3fffe,0x4c3ff do bytes[#bytes+1]=string.char(wave:read(i)) end;f:write(table.concat(bytes));f:close()
 f=assert(io.open('dma-wave.bin','wb'));bytes={};for i=0x1fffc,0x20200 do bytes[#bytes+1]=string.char(wave:read(i)) end;f:write(table.concat(bytes));f:close()
end
