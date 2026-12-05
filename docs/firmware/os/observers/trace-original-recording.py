"""Observe original OS2.24 Sampling through ordinary controls; never patch guest state.

Raw transactions/screens stay in a fresh --work directory. The native ADC is an
explicit model dependency, not evidence of real ADC behavior. Firmware images
are hashed before/after. No media save or external-device access is performed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
import s760_runtime
from s760_runtime import NativeRuntime, RuntimeConfig
from PIL import Image

OBSERVER = r'''
do
 local m=manager.machine;local c=m.devices[':maincpu'];local p=c.spaces['program']
 local f=assert(io.open('recording-bus.tsv','w'))
 f:write('time\tstage\tkind\tfetch\tpc\tlogical\tphysical\tdata\tmask\tsp\treturn\tr4a\tr4c\tr4e\tselectors\n')
 local stage='boot';local counts={};local rows=0;local dropped=0;local taps={}
 local function obs(kind,a,d,mask)
  local phys=a
  if a>=0x200 then phys=(p:read_u16(0x108+2*(a>>14))<<10)+(a&0x3fff) end
  local selected=(phys>=0x100000 and phys<=0x1007ff and phys~=0x100008 and phys~=0x10000a)
   or (phys>=0x101000 and phys<=0x101041) or (phys>=0x101c00 and phys<=0x101c0b)
   or (phys>=0x103000 and phys<=0x103003) or (a>=0x0e and a<=0x11)
   or (a>=0x110 and a<=0x11f)
  if not selected then return end
  if kind=='R' and not ((phys>=0x100010 and phys<=0x100013)
   or (phys>=0x100200 and phys<0x100400) or phys==0x10001c) then return end
  local pc=c.state['PC'].value;local fetch=p:read_u16(0x100+2*(pc>>14))
  local key=string.format('%s:%s:%04X:%04X:%06X:%04X',stage,kind,fetch,pc,phys,mask)
  counts[key]=(counts[key] or 0)+1
  if kind=='R' and counts[key]>16 then return end
  if rows>=200000 then dropped=dropped+1;return end
  local banks={};for i=0,7 do banks[#banks+1]=string.format('%04X',p:read_u16(0x100+2*i)) end
  local sp=c.state['SP'].value
  f:write(string.format('%.9f\t%s\t%s\t%04X\t%04X\t%04X\t%06X\t%04X\t%04X\t%04X\t%04X\t%04X\t%04X\t%04X\t%s\n',
   m.time:as_double(),stage,kind,fetch,pc,a,phys,d,mask,sp,p:read_u16(sp),p:read_u16(0x4a),p:read_u16(0x4c),p:read_u16(0x4e),table.concat(banks,',')))
  rows=rows+1
 end
 taps[1]=p:install_write_tap(0xc000,0xffff,'record-w',function(a,d,mask)obs('W',a,d,mask)end)
 taps[2]=p:install_read_tap(0xc010,0xc3ff,'record-r',function(a,d,mask)obs('R',a,d,mask)end)
 taps[3]=p:install_write_tap(0x0e,0x11,'record-port',function(a,d,mask)obs('W',a,d,mask)end)
 taps[4]=p:install_write_tap(0x110,0x11f,'record-dma',function(a,d,mask)obs('W',a,d,mask)end)
 _G.recording_taps=taps
 local frame=0
 emu.register_frame_done(function()
  local g=io.open('recording-stage.txt','r');if g then stage=g:read('*a');g:close() end
  f:flush()
  frame=frame+1
  if frame%30==0 then
   local g=assert(io.open('recording-counts.json','w'))
   g:write(require('json').stringify({rows=rows,dropped=dropped,counts=counts}));g:close()
  end
 end)
end
'''

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--no-adc', action='store_true')
    args = ap.parse_args()
    work = args.work.resolve(); work.mkdir(parents=True, exist_ok=False)
    cfg = RuntimeConfig(ROOT/'mame-source/mames760.exe',
        ROOT/'roms/BOOT/Roland_S-760_v1.11.BIN', ROOT/'roms/System/S760224.IMG',
        work, sound=False, throttle=False, experimental_adc=not args.no_adc,
        wave_dump=work/'wave.bin')
    inputs = [cfg.executable,cfg.boot_rom,cfg.system_disk,
              ROOT/'scripts/s760_runtime.lua',ROOT/'scripts/s760_runtime.py',
              ROOT/'mame-source/src/mame/roland/s760.cpp',Path(__file__)]
    def hashes(): return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    before = hashes()
    assert before[str(cfg.system_disk.relative_to(ROOT))]=='3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
    observer = work/'runtime-observer.lua'
    observer.write_text(OBSERVER+'\n'+(ROOT/'scripts/s760_runtime.lua').read_text(),encoding='utf-8')
    real_popen = s760_runtime.subprocess.Popen
    commands = []
    def observed_popen(command, **kwargs):
        command = list(command)
        command[command.index('-autoboot_script')+1] = str(observer)
        commands.append(command)
        return real_popen(command, **kwargs)
    events = []
    with patch.object(s760_runtime.subprocess,'Popen',observed_popen), NativeRuntime(cfg) as rt:
        def stage(name):
            (work/'recording-stage.txt').write_text(name)
            events.append(dict(stage=name,seconds=rt.request('status')[0]['seconds']))
        def wait(seconds):
            target=rt.request('status')[0]['seconds']+seconds;end=time.monotonic()+120
            while rt.request('status')[0]['seconds']<target:
                if time.monotonic()>end: raise TimeoutError('machine time')
                time.sleep(.02)
        def shot(name):
            Image.frombytes('RGBA',(640,480),rt.request('frames')[1][0][6:]).save(work/(name+'.png'))
        def click(x,y):
            rt.request('pointer',x=x,y=y);wait(.2)
            rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=True);wait(.1)
            rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=False);wait(.3)
        wait(20);shot('boot');stage('sampling-menu')
        click(100,5);wait(2);click(80,22);wait(2);shot('sampling')
        stage('ready');click(76,98);wait(2);shot('name')
        click(62,66);wait(2);shot('armed')
        rt.request('pause');rt.request('audio_capture',enabled=True)
        fed=0
        def render(n):
            nonlocal fed
            while n:
                if not args.no_adc:
                    depth=rt.request('input_status')[0]['queued']
                    while depth<10000:
                        values=[]
                        for i in range(fed,fed+2048): values.extend([((i%257)-128)*64,((i%509)-254)*32])
                        depth=rt.request('input_audio',rate=44100,channels=2,samples=values)[0]['queued'];fed+=2048
                chunk=min(n,1024);rt.render_audio(chunk);n-=chunk
        stage('start');rt.request('pointer',x=14,y=98);render(8820)
        rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=True);render(4410)
        rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=False);render(8820)
        stage('recording');render(44100);shot('recording')
        stage('stop');rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Right',down=True);render(4410)
        rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Right',down=False);render(132300);shot('stopped')
        status=rt.request('input_status')[0] if not args.no_adc else None
        print(json.dumps(dict(events=events,input_status=status)),flush=True)
    assert before==hashes(), 'Source identities changed during observation'
    result=dict(inputs=before,commands=commands,events=events,input_status=status,
                adc_model=not args.no_adc,firmware_unchanged=True,
                counts=json.loads((work/'recording-counts.json').read_text()))
    (work/'trace-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Trace saved',work,flush=True)

if __name__=='__main__':main()
