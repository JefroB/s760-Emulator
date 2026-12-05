"""Task18 real-loader typed and mixed/banked exception acceptance."""
import json
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup
MIXED=[33,34,35,44,1,43,1,93]+[1]*13+[33,34,35,91,44,0,94,43,0]+[1]*13+[2,1]
EXPECTED={
 'typed':[2,1,11,1,12,1,23,0,107,207,7,307,307,41,41,17,31],
 'ownership':[71,71,72,1,71,171,73],
 'nested':[1,19,1,19,0,119,1],
 'bare':[1,19,1,19,119,0],
 'comdat':[71,81,1,42,71,81,0,3],
 'priority':[29,17,37],'virtual':[52,54,1,61,62],
 'mixed':MIXED,'badalloc':MIXED,'irq':MIXED+[1,1],'irq_state':MIXED+[1,1,1],
}
def layout(application):
 result=dict(data_regions=[(0x3000,0x4000),(0x6200,0x8000)],code_limit=0x5e00)
 if application in ('mixed','badalloc','irq','irq_state'):
  result.update(contexts=dict(eh_a=dict(fetch=[0,16,0x200,0],data=[0,16,32,1024]),eh_b=dict(fetch=[0,16,0x210,0],data=[0,16,32,1024])),sections={'.text.eh_try':dict(runtime_addr=0x8000,bank_context='eh_a'),'.text._ZN7Thrower4callEv':dict(runtime_addr=0x8000,bank_context='eh_b'),'.text.eh_snapshot':dict(runtime_addr=0x5e00,bank_context='run')})
 if application=='irq_state':result['sections']['.text.eh_enable_irqs']=dict(runtime_addr=0x5f00,bank_context='run')
 return result

def assert_results(o,image,native,application):
 assert_startup(o,image,native)
 expected=EXPECTED[application]
 assert o['app_count']==[len(expected)],'C++ unwind count mismatch'
 assert o['app_results']==expected+[0]*(48-len(expected)),'C++ unwind results mismatch'
 if application in ('irq','irq_state'):
  assert {e[0] for e in o['irq_events']}=={1,2},'actual nested IRQ entry missing'
 if application=='irq_state':
  assert o['eh_state'][12:14]==[0x8010,0x228],'nonzero incoming IRQ state missing'
  assert o['eh_state'][26:28]==[0x8010,0x228],'incoming IRQ state not restored'
  assert o['eh_throw_irq_state']==[0x8010,0x228]*2,'exceptional IRQ state not restored'

def execute(work,runtime,cxx_runtime,*,application,optimization='O2',source=None,verify=True,bad_restore=None,unit_optimizations=None):
 work=Path(work);source=Path(source) if source else ROOT/'compiler/examples/cxx_unwind'/application
 image,symbols=build_fixture(work,runtime,application=source,cxx_runtime=cxx_runtime,cxx_lifecycle=True,cxx_banked=True,cxx_layout=layout(application),unit_optimizations=unit_optimizations,bad_eh_restore=bad_restore,cxx_irq_callback='eh_irq_callback' if application in ('irq','irq_state') else None,optimization=optimization)
 path=work/'fixture.json';meta=json.loads(path.read_text());meta.update(cxx_unwind_application=application,cxx_unwind_verify=verify,cxx_runtime_manifest_sha256=digest(Path(cxx_runtime)/'runtime.json'),cxx_unwind_probe_sha256=digest(ROOT/'compiler/s760_cxx_unwind_probe.py'));path.write_text(json.dumps(meta,indent=2)+'\n')
 native=work/'native';arrays={'app_results':48,'app_count':1}
 if application=='irq_state':arrays.update(eh_state=28,eh_throw_irq_state=4)
 o=run_fixture(image,symbols,native,arrays=arrays)
 if verify:assert_results(o,image,native,application)
 return o
