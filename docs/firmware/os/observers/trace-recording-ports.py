"""Extend the unmodified-OS recording observer with CPU register-space port taps."""
import importlib.util
from pathlib import Path

base = Path(__file__).with_name('trace-original-recording.py')
spec = importlib.util.spec_from_file_location('recording_base', base)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.OBSERVER = module.OBSERVER.replace("local stage='boot'", "local ports=c.spaces['register']\n local pf=assert(io.open('ports.tsv','w'))\n pf:write('time\\tstage\\tfetch\\tpc\\taddress\\tdata\\tmask\\tport1\\tport2\\n')\n local stage='boot'")
module.OBSERVER = module.OBSERVER.replace(' _G.recording_taps=taps', '''
 local function portrow(a,d,mask)
  local pc=c.state['PC'].value;local fetch=p:read_u16(0x100+2*(pc>>14))
  pf:write(string.format('%.9f\\t%s\\t%04X\\t%04X\\t%04X\\t%04X\\t%04X\\t%02X\\t%02X\\n',
   m.time:as_double(),stage,fetch,pc,a,d,mask,ports:read_u8(15),ports:read_u8(16)))
 end
 taps[5]=ports:install_write_tap(0x0e,0x11,'cpu-port-write',portrow)
 taps[6]=p:install_write_tap(0xf000,0xf001,'port-state-at-f000',function(a,d,mask)
  if p:read_u16(0x10e)==0x400 then portrow(a,d,mask) end
 end)
 _G.recording_taps=taps''')
module.OBSERVER = module.OBSERVER.replace('  f:flush()', '  f:flush();pf:flush()')
if __name__ == '__main__':
    module.main()
