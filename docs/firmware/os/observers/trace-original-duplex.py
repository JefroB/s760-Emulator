"""Original OS playback versus Sampling: ordinary UI/MIDI, read-only bus taps.

Uses trace-audio-controls' unchanged firmware/fixture identity checks. No ADC
model or forced guest state is required to observe the control transactions.
"""
import importlib.util,json,math,sys
from unittest.mock import patch
from pathlib import Path
from PIL import Image

base=Path(__file__).with_name('trace-audio-controls.py')
spec=importlib.util.spec_from_file_location('duplex_trace_base',base)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
ADC=False
module.OBSERVER=module.OBSERVER.replace("if not ((physical>=0x101000", "if not (((physical>=0x100000 and physical<=0x1007ff and physical~=0x100008 and physical~=0x10000a)) or (physical>=0x101000")

def qualify(rt,state):
    rt.request('pause');rt.request('audio_capture',enabled=True)
    events=[]
    def mark(name):
        events.append(dict(stage=name,seconds=rt.request('status')[0]['seconds']))
    def render(n):
        blocks=[]
        while n:
            if ADC:
                depth=rt.request('input_status')[0]['queued']
                while depth<10000:
                    samples=[]
                    for i in range(2048):samples.extend((round(4096*math.sin(i*2*math.pi/32)),round(4096*math.sin(i*2*math.pi/16))))
                    depth=rt.request('input_audio',rate=44100,channels=2,samples=samples)[0]['queued']
            count=min(n,1024);blocks.append(rt.render_audio(count)[1]);n-=count
        return b''.join(blocks)
    def shot(name):
        Image.frombytes('RGBA',(640,480),rt.request('frames')[1][0][6:]).save(state/(name+'.png'))
    def click(x,y):
        rt.request('pointer',x=x,y=y);render(8820)
        rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=True);render(4410)
        rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=False);render(13230)
    def note(name):
        mark(name);start=math.ceil(rt.request('status')[0]['seconds']*44100)+2048
        rt.schedule_midi([{'sample':start,'bytes':[0xc0,0]},
                          {'sample':start+256,'bytes':[0xb0,10,64]},
                          {'sample':start+2048,'bytes':[0x90,60,127]},
                          {'sample':start+44100,'bytes':[0x80,60,0]}])
        (state/(name+'.f32')).write_bytes(render(88200));shot(name)
    shot('loaded');note('ordinary-playback')
    mark('sampling-menu');click(100,5);render(44100);click(80,22);render(88200);shot('sampling')
    note('sampling-note')
    mark('ready');click(76,98);render(88200);shot('name')
    click(62,66);render(88200);shot('armed')
    mark('start-recording');click(14,98);render(22050);shot('recording')
    note('recording-note')
    mark('stop');rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Right',down=True);render(4410)
    rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Right',down=False);render(88200);shot('stopped')
    (state/'duplex-events.json').write_text(json.dumps(events,indent=2)+'\n')
    print(json.dumps(events),flush=True)

module.STOCK_QUALIFY=qualify
if __name__=='__main__':
    if '--adc' in sys.argv:
        sys.argv.remove('--adc');ADC=True
        import verify_native_runtime
        original_runtime=verify_native_runtime.NativeRuntime
        def runtime(cfg):
            cfg.experimental_adc=True
            return original_runtime(cfg)
        with patch.object(verify_native_runtime,'NativeRuntime',runtime):module.main()
    else:module.main()
