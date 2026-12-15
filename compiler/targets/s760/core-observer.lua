do
-- Observe only. Input and media export use external ioport controls.
local cancel=false
local pointer=false
local protected=false
local phase=0;local age=0;local exported=false
local starts={};local results={};local banks={};local states={}
local function snap(name)
 for _,tag in ipairs({'crt','lcd'}) do
  local pixels=m.screens[':'..tag..'_screen']:pixels()
  local f=assert(io.open(name..'-'..tag..'.bgra','wb'));f:write(pixels);f:close()
 end
end
_G.core_phase_observer=p:install_write_tap(s.core_phase,s.core_phase+1,'core-phase',function(a,d,mask)
 if d==4 or d==5 then
  local state={p:read_u16(s.core_case),d,r:read_u16(0x18),cpu.state['PSW'].value & 0x200,r:read_u8(0x14)}
  for _,value in ipairs(selectors()) do state[#state+1]=value end
  states[#states+1]=array(state)
 end
 if d==4 then starts[#starts+1]=array({p:read_u16(s.core_case),p:read_u16(s.diag_log_stage),p:read_u16(s.diag_log_lba)})
 elseif d==5 then results[#results+1]=array(words(s.core_results,p:read_u16(s.core_count))) end
end)
_G.core_bank_observer=p:install_write_tap(s.core_bank_visit,s.core_bank_visit+1,'core-bank',function(a,d,mask)
 if p:read_u16(s.core_phase)==4 and p:read_u16(s.core_case)==4 then
  banks[#banks+1]=array({d,p:read_u16(0x104),cpu.state['PC'].value})
 end
end)
emu.register_frame_done(function()
 local ph=p:read_u16(s.core_phase)
 if ph~=phase then phase=ph;age=0 end
 age=age+1
 if phase==1 then
  if age==10 then snap('ready') end
  if protected then m.ioport.ports[':NATIVE_MEDIA']:field(0x20):set_value(1) end
  local pressed=age>=20 and age<28 and 1 or 0
  if pointer and not cancel then m.ioport.ports[':NATIVE_MOUSE_BUTTONS']:field(0x10):set_value(pressed)
  else m.ioport.ports[cancel and ':PANEL3' or ':PANEL2']:field(1):set_value(pressed) end
 elseif ((phase==6 or phase==98) and age==12) or (phase==99 and age==120) then
  -- Error phase is set before its text is drawn. Allow that banked render to finish.
  snap('final');m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true
  -- End the observer budget after a stable rendered terminal frame.
  frames=11996
 end
end)
function peripheral_finish()
 local f=assert(io.open('core-observation.json','w'))
 f:write('{"starts":['..table.concat(starts,',')..'],"results":['..table.concat(results,',')..'],"banks":['..table.concat(banks,',')..'],"states":['..table.concat(states,',')..'],"exported":'..tostring(exported)..'}');f:close()
end
end
