-- Read-only final pattern, CPU-RAM execution and speaker witnesses.
local visual={};local fetches={};local playback={};local play_chunks={}
local vram
for name,index in pairs(m.devices[':'].items)do if name:match('/m_vdp_vram$')then vram=emu.item(index)end end
assert(vram)
_G.final_execution=p:install_write_tap(s.final_exec_stage,s.final_exec_stage+1,'final-execution',function(a,d,mask)
 if d==1 then m.debugger:command('trace final-execution.log,maincpu,noloop')
 elseif d==2 then m.debugger:command('trace off')end
end)
_G.final_visual=p:install_write_tap(s.final_visual_stage,s.final_visual_stage+1,'final-visual',function(a,d,mask)
 if d<1 or d>4 then return end
 local b={};for i=0,0x1ffff do b[#b+1]=string.char(vram:read(i))end
 local f=assert(io.open('pattern-'..d..'.vram','wb'));f:write(table.concat(b));f:close();visual[#visual+1]=d
end)
_G.final_fetch=p:install_read_tap(s.final_exec+2,s.final_exec+65,'final-copy-back',function(a,d,mask)
 local pc=cpu.state['PC'].value
 if pc>=s.final_exec+2 and pc<s.final_exec+66 then fetches[#fetches+1]=array({pc,p:read_u16(0x100)})end
end)
m.sounds[':lspeaker'].hook=true;m.sounds[':rspeaker'].hook=true
emu.register_sound_update(function(sound)
 local stage=p:read_u16(s.final_play_stage);if stage<1 or stage>2 then return end
 local l,r=sound[':lspeaker'],sound[':rspeaker'];if not l or not r then return end
 playback[#playback+1]=array({stage,l.first_sample,#l[1],m.time:as_double()})
 local b={};for i=1,#l[1]do b[#b+1]=string.pack('<ff',l[1][i],r[1][i])end;play_chunks[#play_chunks+1]=table.concat(b)
end)
local error_age=0
emu.register_frame_done(function()
 if p:read_u16(s.suite_phase)==8 and p:read_u16(s.audio_phase)==99 then
  error_age=error_age+1;if error_age==120 then m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);frames=11996 end
 end
end)
function final_finish()
 local dimensions={}
 for _,tag in ipairs({'crt','lcd'})do local pixels,width,height=m.screens[':'..tag..'_screen']:pixels();dimensions[#dimensions+1]=array({width,height})end
 local meta=assert(io.open('final-dimensions.json','w'));meta:write('['..table.concat(dimensions,',')..']');meta:close()
 local f=assert(io.open('final-extra.json','w'));f:write('{"visual":'..array(visual)..',"fetches":['..table.concat(fetches,',')..'],"playback":['..table.concat(playback,',')..']}');f:close()
 f=assert(io.open('playback.f32','wb'));f:write(table.concat(play_chunks));f:close()
end
