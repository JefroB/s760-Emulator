import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--work',required=True,type=Path);ap.add_argument('--seconds',type=int,default=45);args=ap.parse_args()
root=Path.cwd();w=args.work.resolve();w.mkdir(parents=True,exist_ok=False);(w/'roms/s760').mkdir(parents=True)
rom=root/'temp/work/diag25-gb6-rom-check/IC15-GB6.BIN';osimage=root/'S760224.IMG';exe=root/'mame-source/mames760.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(osimage)=='3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
shutil.copyfile(osimage,w/'roms/s760/s760224.img')
lua=r'''local m=manager.machine;local c=m.devices[':maincpu'];local p=c.spaces['program']
local f=assert(io.open('transactions.tsv','w'));local gate=assert(io.open('gate.tsv','w'));local count={};local sample={};local lo=0;local hi=0;local total=0
local gate_latch=0;local memory_context={}
local trace_active=false;local trace_events=0;local trace_started=false
local function record(kind,a,d,mask)
 if p:read_u16(0x10e)~=0x400 then return end
 total=total+1
 local pc=c.state['PC'].value;local fetch=p:read_u16(0x100+((pc>>14)*2))
 local key=string.format('%s:%04X:%04X:%04X:%04X',kind,fetch,pc,a,mask)
 count[key]=(count[key] or 0)+1
 if a==0xc008 or a==0xc00a then local k=string.format('%s:%04X:%04X:%04X:%02X',kind,fetch,pc,a,gate_latch);memory_context[k]=(memory_context[k] or 0)+1 end
 if kind=='W' and a==0xc00e then lo=d end
 if kind=='W' and a==0xc00c then hi=d end
 -- Record bounded samples per origin, but count every bus access to the end.
 if (sample[key] or 0)<32 then
  sample[key]=(sample[key] or 0)+1
  local sp=c.state['SP'].value;local selectors={};for i=0,7 do selectors[#selectors+1]=string.format('%04X',p:read_u16(0x100+2*i)) end
  f:write(string.format('%.9f\t%s\t%04X\t%04X\t%04X\t%04X\t%04X\t%04X%04X\t%04X\t%04X\t%04X\t%s\n',m.time:as_double(),kind,fetch,pc,a,d,mask,hi,lo,sp,p:read_u16(sp),c.state['PSW'].value,table.concat(selectors,',')))
 end
 if kind=='R' and a==0xc00a and not trace_started then trace_started=true;trace_active=true;m.debugger:command('trace wave-callers.log,maincpu,noloop') end
 if trace_active then trace_events=trace_events+1;if trace_events>=400 then m.debugger:command('trace off');trace_active=false end end
end
_G.readwave=p:install_read_tap(0xc000,0xc01f,'wave-read',function(a,d,mask)record('R',a,d,mask)end)
_G.writewave=p:install_write_tap(0xc000,0xc01f,'wave-write',function(a,d,mask)record('W',a,d,mask)end)
local function gate_record(kind,a,d,mask)
 if p:read_u16(0x10e)~=0x400 or (mask&255)==0 then return end
 if kind=='W' then gate_latch=d&255 end
 local pc=c.state['PC'].value;local fetch=p:read_u16(0x100+((pc>>14)*2));local sp=c.state['SP'].value
 gate:write(string.format('%.9f\t%s\t%04X\t%04X\t%04X\t%04X\t%04X\t%04X\t%04X\n',m.time:as_double(),kind,fetch,pc,a,d,mask,sp,p:read_u16(sp)))
end
_G.readgate=p:install_read_tap(0xf000,0xf001,'gate-read',function(a,d,mask)gate_record('R',a,d,mask)end)
_G.writegate=p:install_write_tap(0xf000,0xf001,'gate-write',function(a,d,mask)gate_record('W',a,d,mask)end)
local frames=0
emu.register_frame_done(function()
 frames=frames+1
 if frames%60==0 then
  f:flush();gate:flush();local g=assert(io.open('counts.json','w'));local rows={};for k,v in pairs(count) do rows[#rows+1]=string.format('"%s":%d',k,v) end
  g:write(string.format('{"time":%.9f,"total":%d,"counts":{%s}}',m.time:as_double(),total,table.concat(rows,',')));g:close()
  local z=assert(io.open('memory-context.json','w'));local v={};for k,n in pairs(memory_context)do v[#v+1]=string.format('"%s":%d',k,n)end;z:write('{'..table.concat(v,',')..'}');z:close()
  local h=assert(io.open('final-context.json','w'));h:write(string.format('{"pc":%d,"sp":%d,"psw":%d,"trace_started":%s}',c.state['PC'].value,c.state['SP'].value,c.state['PSW'].value,tostring(trace_started)));h:close()
 end
 if frames%600==0 then for name,screen in pairs(m.screens) do local pixels,width,height=screen:pixels();local g=assert(io.open(name:gsub(':','')..'-'..frames..'.bgra','wb'));g:write(pixels);g:close();local z=assert(io.open(name:gsub(':','')..'-size.txt','w'));z:write(width..' '..height);z:close()end end
end)
'''
(w/'observe.lua').write_text(lua,encoding='utf-8')
env={k:v for k,v in os.environ.items() if not k.startswith('S760_')};env.update(S760_ROM_BOOT=str(rom),S760_FLOPPY=str(w/'roms/s760/s760224.img'))
command=[str(exe),'s760','-rompath',str(w/'roms'),'-nvram_directory',str(w/'nvram'),'-cfg_directory',str(w/'cfg'),'-video','none','-sound','none','-skip_gameinfo','-nothrottle','-debug','-debugger','none','-autoboot_delay','0','-autoboot_script',str(w/'observe.lua'),'-str',str(args.seconds)]
(w/'replay.json').write_text(json.dumps(dict(command=command,environment={k:v for k,v in env.items() if k.startswith('S760_')},inputs={str(p):sha(p) for p in [rom,osimage,exe]}),indent=2),encoding='utf-8')
r=subprocess.run(command,cwd=w,env=env,capture_output=True,text=True,timeout=120);(w/'console.log').write_text(r.stdout+r.stderr,encoding='utf-8');print('exit',r.returncode);assert r.returncode==0
print((w/'counts.json').read_text()[:3000])
