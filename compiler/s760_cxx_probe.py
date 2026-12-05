"""C++ language/object probes with an independent fixed-width result oracle."""
import argparse,json
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup

CORE_EXPECTED=[720,26,17,16,32,99,24,17,49,11,23,33,0x1235,1,42,1,
               17,23,18,13,20,0x1234^0x4321,(51*3)^0xa55a,6,2,4,1,55]

def execute(work,runtime,*,application='core',optimization='O2',source=None,verify=True):
    work=Path(work).resolve()
    source=Path(source) if source else ROOT/'compiler/examples/cxx_native'/application
    image,symbols=build_fixture(work,runtime,optimization=optimization,application=source)
    meta_path=work/'fixture.json';meta=json.loads(meta_path.read_text())
    meta.update(cxx_application=application,cxx_probe_sha256=digest(ROOT/'compiler/s760_cxx_probe.py'))
    meta_path.write_text(json.dumps(meta,indent=2)+'\n')
    native=work/'native'
    o=run_fixture(image,symbols,native,arrays=dict(app_results=48,app_count=1))
    if verify:assert_cxx(o,image,native,application=application)
    return o

def assert_cxx(o,image,native,*,application='core'):
    assert_startup(o,image,native)
    expected={'core':CORE_EXPECTED,'dispatch':[16,31,35,60,1,22,10,6,4]}[application]
    assert o['app_count']==[len(expected)],'C++ result count mismatch'
    assert o['app_results']==expected+[0]*(48-len(expected)),'C++ results mismatch'

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',required=True,type=Path);p.add_argument('--runtime',required=True,type=Path)
    p.add_argument('-O',choices=['0','1','2','s'],default='2')
    p.add_argument('--application',choices=['core','dispatch'],default='core')
    a=p.parse_args(argv);o=execute(a.work,a.runtime,application=a.application,optimization='O'+a.O)
    print(json.dumps(dict(result='passed',records=o['app_count'][0],observation=str(a.work/'native/diagnostic.json'))))
if __name__=='__main__':main()
