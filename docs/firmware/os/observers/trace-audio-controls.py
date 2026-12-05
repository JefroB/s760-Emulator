"""Read-only stock-OS and exact AUD3 downstream audio trace.

The stock run loads the existing ROBO_TVF fixture through ordinary UI controls,
then uses program/CC/note MIDI messages. The AUD3 run changes only the observer.
No guest memory, firmware or CPU state is patched. Output requires fresh paths.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
STOCK_QUALIFY = None

OBSERVER = r'''
do
 local m=manager.machine;local c=m.devices[':maincpu'];local p=c.spaces['program']
 local f=assert(io.open('downstream.tsv','w'));local count=0
 f:write('seconds\tfetch\tpc\tphysical\tdata\tmask\n')
 local tap=p:install_write_tap(0xc000,0xffff,'downstream-observer',function(a,d,mask)
  local physical=(p:read_u16(0x108+2*(a>>14))<<10)+(a&0x3fff)
  if not ((physical>=0x101000 and physical<=0x101041) or
          (physical>=0x101800 and physical<=0x101c0b)) then return end
  local pc=c.state['PC'].value
  f:write(string.format('%.9f\t%04X\t%04X\t%06X\t%04X\t%04X\n',m.time:as_double(),
   p:read_u16(0x100+2*(pc>>14)),pc,physical,d,mask));count=count+1
 end)
 _G.downstream_observer=tap
 emu.register_frame_done(function()f:flush()end)
end
'''

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mode',choices=['stock','aud3'],required=True)
    ap.add_argument('--work',type=Path,required=True)
    a=ap.parse_args();work=a.work.resolve();work.mkdir(parents=True,exist_ok=False)
    inputs=[ROOT/'roms/System/S760224.IMG',ROOT/'roms/BOOT/Roland_S-760_v1.11.BIN',
            ROOT/'roms/FDD/ROBO_TVF.IMG',ROOT/'mame-source/mames760.exe',
            ROOT/'compiler/dist/s760-audio3-20261027/S760AUD3.IMG',Path(__file__)]
    before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    if a.mode=='stock':
        import numpy as np
        import s760_runtime
        import verify_native_runtime
        import verify_native_combined_audio
        popen=s760_runtime.subprocess.Popen
        def observed_popen(command,**kwargs):
            command=list(command);idx=command.index('-autoboot_script')+1
            observer=work/'observer.lua'
            observer.write_text(OBSERVER+'\n'+Path(command[idx]).read_text(),encoding='utf-8')
            command[idx]=str(observer)
            return popen(command,**kwargs)
        def qualify(rt,state,**unused):
            if STOCK_QUALIFY is not None:return STOCK_QUALIFY(rt,state)
            rt.request('pause');rt.request('audio_capture',enabled=True)
            cases=[(0,0,127,'off-left'),(0,127,127,'off-right'),
                   (0,64,32,'off-soft'),(0,64,127,'off-loud'),
                   (14,64,127,'lp64'),(17,64,127,'lp64-res64'),
                   (5,64,127,'bp-sweep'),(9,64,127,'hp-sweep')]
            results=[]
            for program,pan,velocity,label in cases:
                start=math.ceil(rt.request('status')[0]['seconds']*44100)+2048
                rt.schedule_midi([{'sample':start,'bytes':[0xc0,program]},
                    {'sample':start+256,'bytes':[0xb0,10,pan]},
                    {'sample':start+2048,'bytes':[0x90,60,velocity]},
                    {'sample':start+44100,'bytes':[0x80,60,0]}])
                blocks=[]
                for _ in range(3*44100//1024+1):
                    blocks.append(rt.render_audio(1024)[1])
                pcm=b''.join(blocks);(state/(label+'.f32')).write_bytes(pcm)
                samples=np.frombuffer(pcm,dtype='<f4').reshape(-1,2)
                assert np.isfinite(samples).all() and np.max(np.abs(samples))>0,label
                results.append(dict(label=label,program=program,pan=pan,velocity=velocity,
                    note_on=(start+2048)/44100,note_off=(start+44100)/44100,
                    end=rt.request('status')[0]['seconds'],
                    peak=np.max(np.abs(samples),axis=0).tolist()))
            from PIL import Image
            Image.frombytes('RGBA',(640,480),rt.request('frames')[1][0][6:]).save(state/'completed.png')
            (state/'cases.json').write_text(json.dumps(results,indent=2)+'\n')
            print(json.dumps(results),flush=True)
        with patch.object(s760_runtime.subprocess,'Popen',observed_popen), \
             patch.object(verify_native_combined_audio,'qualify',qualify), \
             patch.object(sys,'argv',['trace','--state-dir',str(work/'native'),'--combined-audio','--combined-normal']):
            verify_native_runtime.main()
    else:
        from compiler import s760_audio_diagnostic as audio
        original=audio.run_fixture
        def observed_fixture(*args,**kwargs):
            ext=kwargs['observer_extension']
            ext.write_text(OBSERVER+'\n'+ext.read_text(),encoding='utf-8')
            return original(*args,**kwargs)
        with patch.object(audio,'run_fixture',observed_fixture):
            result=audio.execute(work/'run',ROOT/'temp/work/audio3-20261027/tests/audio0/image')
        assert result['decoded']['passed']
        print('AUD3 unchanged image/native acceptance passed',flush=True)
    after={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    assert before==after
    (work/'provenance.json').write_text(json.dumps(dict(mode=a.mode,inputs=before,
        firmware_unchanged=True,guest_state_forcing=False),indent=2)+'\n')

if __name__=='__main__':main()
