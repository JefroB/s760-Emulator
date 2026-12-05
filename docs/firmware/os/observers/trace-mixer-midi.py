"""Observe original OS MIDI-to-mixer paths using ordinary incoming messages.

No guest writes, forced selectors, or speculative IC30 emulation. Uses the
existing stock-ROM/OS boot and ordinary sample-load workflow.
"""
import importlib.util
import json
import math
import os
from pathlib import Path
from PIL import Image

base = Path(__file__).with_name('trace-audio-controls.py')
spec = importlib.util.spec_from_file_location('mixer_midi_base', base)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

module.OBSERVER += r'''
do
 local m=manager.machine;local c=m.devices[':maincpu'];local p=c.spaces['program'];local regs=c.spaces['register']
 local f=assert(io.open('mixer-parameters.tsv','w'))
 f:write('seconds\tfetch\tpc\tdata_page\tlogical\tdata\tmask\tcc\tvalue\tchannel\tmode\n')
 local tap=p:install_write_tap(0x4000,0xbfff,'mixer-parameter-observer',function(a,d,mask)
  local page=p:read_u16(0x108+2*(a>>14))
  if not ((page==0x299 and a>=0x8fb4 and a<=0x8fc7) or
          ((page==0x356 or page==0x363) and a>=0x7260 and a<0x7280) or
          ((page==0x2fa or page==0x363) and a>=0x4000 and a<0x8000)) then return end
  local pc=c.state['PC'].value
  f:write(string.format('%.9f\t%04X\t%04X\t%04X\t%04X\t%04X\t%04X\t%02X\t%02X\t%02X\t%02X\n',
   m.time:as_double(),p:read_u16(0x100+2*(pc>>14)),pc,page,a,d,mask,
   regs:read_u8(0x76),regs:read_u8(0x73),regs:read_u8(0x78),regs:read_u8(0x9d)))
 end)
 _G.mixer_parameter_observer=tap
 local rf=assert(io.open('mixer-config-reads.tsv','w'))
 rf:write('seconds\tpc\tlogical\tdata\tmask\n')
 _G.mixer_config_observer=p:install_read_tap(0x8f94,0x8ff3,'mixer-config-observer',function(a,d,mask)
  if p:read_u16(0x10c)~=0x299 then return end
  rf:write(string.format('%.9f\t%04X\t%04X\t%04X\t%04X\n',m.time:as_double(),c.state['PC'].value,a,d,mask))
 end)
 emu.register_frame_done(function()f:flush();rf:flush()end)
end
'''


def qualify(rt, state):
    rt.request('pause')
    rt.request('audio_capture', enabled=True)
    if os.environ.get('S760_MIXER_SETUP'):
        def render(n):
            while n:
                k=min(n,8192);rt.render_audio(k);n-=k
        def click(x,y):
            rt.request('pointer',x=x,y=y);render(8820)
            rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=True);render(4410)
            rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name='Mouse Left',down=False);render(13230)
        click(147,5)
        Image.frombytes('RGBA',(640,480),rt.request('frames')[1][0][6:]).save(state/'system-menu.png')
        if os.environ['S760_MIXER_SETUP']=='menu':return
        click(100,38)
        Image.frombytes('RGBA',(640,480),rt.request('frames')[1][0][6:]).save(state/'system-midi.png')
        if os.environ['S760_MIXER_SETUP']=='midi':return
        click(142,30)
        rt.request('dial',id='ALPHA',delta=1);render(22050)
        Image.frombytes('RGBA',(640,480),rt.request('frames')[1][0][6:]).save(state/'control-enabled.png')
        if os.environ['S760_MIXER_SETUP']=='fanout':
            click(40,78)
            # Selecting this numeric field with a left click already moves24
            # to23; seven further encoder decrements select16.
            rt.request('dial',id='ALPHA',delta=-7);render(22050)
            Image.frombytes('RGBA',(640,480),rt.request('frames')[1][0][6:]).save(state/'shared-cc.png')
        click(10,5);click(15,22);render(44100)
    results = []
    # Both default part channel1 and initial control channel16. The observer
    # records actual accepted paths rather than assuming that initial image
    # defaults survive EEPROM loading.
    for channel in (0, 15):
        for cc in (7, 10, 16, 24, 70, 78):
            values=range(128) if os.environ.get('S760_MIXER_SETUP')=='enabled' and channel==0 and cc==16 else (0,64,127)
            for value in values:
                start = math.ceil(rt.request('status')[0]['seconds'] * 44100) + 512
                rt.schedule_midi([{'sample': start, 'bytes': [0xb0 | channel, cc, value]}])
                rt.render_audio(8192)
                rt.render_audio(8192)
                results.append(dict(channel=channel, cc=cc, value=value,
                                    start=start/44100,
                                    end=rt.request('status')[0]['seconds']))
    (state/'mixer-midi-cases.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    print(f'Completed{len(results)} ordinary MIDI cases; trace reduction still required',flush=True)


module.STOCK_QUALIFY = qualify
if __name__ == '__main__':
    module.main()
