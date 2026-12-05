"""Observe original OS channel/register/IC20 selector relationships.

Reuses the stock fixture/UI loader; only ordinary scheduled MIDI changes guest
state. All register and peripheral taps are read-only. No chip timing inference.
"""
import importlib.util
import json
import math
from pathlib import Path

base=Path(__file__).with_name('trace-audio-controls.py')
spec=importlib.util.spec_from_file_location('channel_identity_base',base)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.OBSERVER += r'''
do
 local m=manager.machine;local c=m.devices[':maincpu'];local p=c.spaces['program'];local r=c.spaces['register']
 local f=assert(io.open('channel-identity.tsv','w'))
 f:write('seconds\tfetch\tpc\tphysical\tdata\tmask\tr84\tr86\twsr\tdata3\n')
 _G.channel_identity=p:install_write_tap(0xc000,0xffff,'channel-identity',function(a,d,mask)
  local physical=(p:read_u16(0x108+2*(a>>14))<<10)+(a&0x3fff)
  if physical~=0x101040 and physical~=0x101c04 and not (physical>=0x100200 and physical<=0x1005ff) then return end
  local pc=c.state['PC'].value
  f:write(string.format('%.9f\t%04X\t%04X\t%06X\t%04X\t%04X\t%02X\t%04X\t%02X\t%04X\n',
   m.time:as_double(),p:read_u16(0x100+2*(pc>>14)),pc,physical,d,mask,
   r:read_u8(0x84),r:read_u16(0x86),r:read_u8(0x14),p:read_u16(0x10e)))
 end)
 emu.register_frame_done(function()f:flush()end)
end
'''


def qualify(rt,state):
    rt.request('pause');rt.request('audio_capture',enabled=True)
    start=math.ceil(rt.request('status')[0]['seconds']*44100)+2048
    events=[{'sample':start,'bytes':[0xc0,0]},{'sample':start+256,'bytes':[0xb0,10,64]}]
    for i in range(24):events.append({'sample':start+2048+i*4410,'bytes':[0x90,48+i,80]})
    end=start+2048+24*4410+22050
    for i in range(24):events.append({'sample':end+i*64,'bytes':[0x80,48+i,0]})
    rt.schedule_midi(events)
    blocks=[]
    for _ in range(5*44100//1024+1):blocks.append(rt.render_audio(1024)[1])
    (state/'channel-chord.f32').write_bytes(b''.join(blocks))
    (state/'channel-events.json').write_text(json.dumps(events,indent=2)+'\n')


module.STOCK_QUALIFY=qualify
if __name__=='__main__':module.main()
