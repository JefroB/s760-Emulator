"""Defined-behavior backend programs executed by the real native target CPU."""
import argparse,json,shutil,random
from pathlib import Path
from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object
from compiler.s760_compile import compile_source,DEFAULT_TOOLS
from compiler.s760_os_build import build_os
from compiler.s760_assembly_probe import ROOT,PROJECT,OBSERVER,observe,assert_execution

SOURCES=ROOT/'compiler/examples/backend'
def parameters(seed):
 if seed is None:return 7,0xfffffff1,0x12345678,0x8123456789abcdef
 rng=random.Random(seed);return rng.randrange(1,16),rng.getrandbits(32),rng.getrandbits(32),rng.getrandbits(64)

def expected_values(seed=None):
 n,a,b,w=parameters(seed);signed=lambda x:x if x<0x80000000 else x-0x100000000
 checksum=0
 for i in range(30):checksum^=(0x80+257*i)^(((0x1234+n)<<(i%4))&0xffff)
 return [(a+b)&0xffffffff,(w-0x123456789abcdef0)&0xffffffffffffffff,
  int(signed(a)<signed(b)),(0x1234<<n)&0xffff,a>>n,w>>(n+16),
  0x8000,{1:12,3:55,6:9,10:100}.get(n-1,n),0x89abcdef,5+n+0xa7,
  0x1234+n+2,0x1234+n+1,2*0x1234+2*n+1,((n+0x80)-0x100)&0xffff,
  (n+0xf8)&0xff,0x17fa,0xbeef,0xcafe,0x3467,0,checksum,n+(0x55 if n&1 else 0xaa),0x1234,a>>16,a>>31,w,w>>32,w>>63,0xffffffff if a&0x80000000 else 0,(w<<33)&0xffffffffffffffff,(w<<63)&0xffffffffffffffff,0,0,0x1234+n,1,0x8000+n,((0x8931<<n)|(0x8931>>(16-n)))&0xffff,((n+200)*3)&0xff,(n*(n+0x321))&0xffff,0xa55a]

EXPECTED_BUS=[1,0x380,0x11,0xff,1,0x382,0x3456,0xffff,
 0,0x380,0x11,0xff,1,0x380,0x2200,0xff00,0,0x382,0x3456,0xffff]

def audit_bytes(image,manifest,output):
 import pypcode,re
 ctx=pypcode.Context('MCS96:LE:16:default');raw=image.read_bytes();listing=[]
 for section in manifest['sections']:
  if section['module']!='module' or section['kind']!='code' or not section['initialized']:continue
  start=section['file_offset'];data=raw[start:start+section['initialized']]
  instructions=ctx.disassemble(data,base_address=section['logical']).instructions
  assert sum(i.length for i in instructions)==len(data),'independent decode does not cover final section'
  for ins in instructions:
   assert ins.mnem not in ['DJNZW','XCH','XCHB','BMOVI','DPTS','EPTS'],'forbidden KB instruction'
   for match in re.finditer(r'\bRW([0-9a-fA-F]{2})\b',ins.body):
    reg=int(match.group(1),16);assert reg in [0x18,0x6c,0x6e] or reg in range(0x20,0x28,2) or reg in range(0x40,0x60,2),(ins.mnem,ins.body)
   listing.append(dict(section=section['name'],pc=ins.addr.offset,bytes=raw[start+ins.addr.offset-section['logical']:start+ins.addr.offset-section['logical']+ins.length].hex(),mnemonic=ins.mnem,operands=ins.body))
 output.write_text(json.dumps(listing,indent=2)+'\n',encoding='utf-8');assert listing
 return len(listing)

def build_fixture(work,optimization='O0',tools=DEFAULT_TOOLS,*,seed=None,wrong_result=False,omit_mmio_store=False):
 work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
 project=work/'project';shutil.copytree(PROJECT,project)
 shutil.copyfile(ROOT/'compiler/rt/abi-v1.asm',project/'src/runtime-abi.asm')
 source=work/'generated.c';text=(SOURCES/'integer.c').read_text(encoding='utf-8')
 text=text.replace('"../../include/s760/mmio.h"','"'+(ROOT/'compiler/include/s760/mmio.h').as_posix()+'"')
 n,a,b,w=parameters(seed)
 text=text.replace('backend_input=7','backend_input='+str(n)).replace('backend_left=0xfffffff1UL,backend_right=0x12345678UL',f'backend_left={a}UL,backend_right={b}UL').replace('backend_wide=0x8123456789abcdefULL',f'backend_wide={w}ULL')
 if wrong_result:text=text.replace('return a+b;','return a+b+1;')
 if omit_mmio_store:text=text.replace('s760_mmio_write8(0x381,0x22);','; /* deliberate negative control */')
 source.write_text(text,encoding='utf-8')
 compiled=compile_source(source,work/'compile',tools,optimization=optimization)
 write_object(project/'src/backend.s76o',compiled.module)
 shutil.copyfile(SOURCES/'bridge.asm',project/'src/backend-bridge.asm')
 shutil.copyfile(ROOT/'compiler/rt/shift32.asm',project/'src/shift32.asm')
 shutil.copyfile(ROOT/'compiler/rt/atomic16.asm',project/'src/atomic16.asm')
 shutil.copyfile(ROOT/'compiler/rt/mul16.asm',project/'src/mul16.asm')
 base=project/'src/main.asm';base.write_text(base.read_text(encoding='utf-8').replace('main:\n','main:\n    LCALL backend_bridge\n'),encoding='utf-8')
 original=Assembler().assemble(base,[ROOT/'include'])
 layout=json.loads((project/'project.json').read_text(encoding='utf-8'))
 code=0x5000;data=0x3000+original.sections['.data'].location_counter
 modules=[compiled.module,Assembler().assemble(project/'src/backend-bridge.asm'),Assembler().assemble(project/'src/shift32.asm'),Assembler().assemble(project/'src/atomic16.asm'),Assembler().assemble(project/'src/mul16.asm')]
 for module in modules:
  for name,section in module.sections.items():
   if not section.location_counter:continue
   if name=='.bss.backend_results':address=0x240
   elif name=='.bss.backend_mmio':address=0x380
   elif section.kind=='code':
    code=(code+section.alignment-1)&-section.alignment;address=code;code+=section.location_counter
    if code>0xc000:raise ValueError('backend fixture exceeds its code budget')
   else:
    data=(data+section.alignment-1)&-section.alignment;address=data;data+=section.location_counter
    if data>0x4000:raise ValueError('backend fixture exceeds fixed near-data budget')
   declaration=dict(name=name,runtime_addr=address,bank_context='run',kind='code' if section.kind=='code' else 'data')
   layout['sections'].append(declaration)
 (project/'project.json').write_text(json.dumps(layout,indent=2)+'\n',encoding='utf-8')
 built=build_os(project,'os_disk',work/'generated.img')
 manifest=json.loads(built.build_manifest_path.read_text(encoding='utf-8'))
 symbols={s['name']:s['logical'] for s in manifest['symbols'] if s['logical'] is not None}
 decoded=audit_bytes(built.output,manifest,work/'disassembly.json')
 (work/'fixture.json').write_text(json.dumps(dict(optimization=optimization,seed=seed,decoded_instructions=decoded,compilation=str(compiled.record),symbols=symbols,expected=expected_values(seed)),indent=2)+'\n',encoding='utf-8')
 return built.output,symbols,expected_values(seed)

def run_fixture(image,symbols,work):
 work=Path(work).resolve()
 lua=OBSERVER.read_text(encoding='utf-8')
 taps="""local backend_bus={}
local function bus_event(kind,a,d,mask)
 local pc=cpu.state['PC'].value
 if pc>=0x5000 and pc<0xc000 and p:read_u16(0x102)==16 then
  backend_bus[#backend_bus+1]=kind;backend_bus[#backend_bus+1]=a
  backend_bus[#backend_bus+1]=d & mask;backend_bus[#backend_bus+1]=mask
 end
end
_G.backend_write=p:install_write_tap(0x380,0x383,'backend-write',function(a,d,mask) bus_event(1,a,d,mask) end)
_G.backend_read=p:install_read_tap(0x380,0x383,'backend-read',function(a,d,mask) bus_event(0,a,d,mask) end)
"""
 lua=lua.replace('emu.register_frame_done(function()',taps+'emu.register_frame_done(function()',1)

 lua=lua.replace("f:write('\"result\":'", "f:write('\"backend_bus\":'..array(backend_bus)..',');local backend={};for a=0x240,0x37e,2 do backend[#backend+1]=p:read_u16(a) end;f:write('\"backend\":'..array(backend)..',');f:write('\"result\":'",1)
 observer=work.with_name(work.name+'-observer.lua');observer.write_text(lua,encoding='utf-8')
 return observe(image,symbols,work,observer=observer)

def assert_backend(observation,image,work,expected=None):
 if expected is None:expected=expected_values()
 assert_execution(observation,image,work)
 words=observation['backend'];values=[sum(words[4*i+j]<<(16*j) for j in range(4)) for i in range(40)]
 assert values==expected,f'backend results differ: {values}; expected {expected}'
 assert observation['backend_bus']==EXPECTED_BUS,'volatile access width/count/order mismatch'

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('-O',choices=['0','1','2','s'],default='0');p.add_argument('--seed',type=int);a=p.parse_args(argv)
 image,symbols,expected=build_fixture(a.work,'O'+a.O,seed=a.seed);native=a.work/'native';o=run_fixture(image,symbols,native);assert_backend(o,image,native,expected)
 print(json.dumps(dict(result='passed',optimization='O'+a.O,observation=str(native/'diagnostic.json')),indent=2))
if __name__=='__main__':main()
