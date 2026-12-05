"""Task17 real-loader C++ runtime probes and independent result oracles."""
import argparse,json
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup

EXPECTED={
    'lifetime':[1,2,3,4,104,5,105,202,201,103,102,101],
    'rtti':[1,1,1,1,1,1,48,1,1,1,1,1,1,1],
    'allocation':[7,7,4,4,0,23,1,1,41,7,1,1,0],
    'headers':[16,32767,65535,24,53,6,12,17,1,1,0,1,0,1,12,12,1,13,13,0],
    'exhaustion':[32,1,1,1,1,1,1,1],
    'cleanup':[1,12,2,2,1,2,3,2,1,2,2,0,32],
    'exceptions':[1,1,1,1,7,7,7,0,1],
    'replacement':[1,1,1,3,2,1,1,5,8],
}

def assert_results(o,image,native,application):
    assert_startup(o,image,native)
    expected=EXPECTED[application]
    assert o['app_count']==[len(expected)],'C++ runtime count mismatch'
    assert o['app_results']==expected+[0]*(48-len(expected)),'C++ runtime results mismatch'

def execute(work,runtime,cxx_runtime,*,application,optimization='O2',source=None,verify=True):
    work=Path(work)
    source=Path(source) if source else ROOT/'compiler/examples/cxx_runtime'/application
    image,symbols=build_fixture(work,runtime,application=source,cxx_runtime=cxx_runtime,
                               cxx_lifecycle=True,cxx_banked=True,optimization=optimization)
    path=work/'fixture.json';meta=json.loads(path.read_text())
    meta.update(cxx_runtime_application=application,cxx_runtime_verify=verify,
                cxx_runtime_manifest_sha256=digest(Path(cxx_runtime)/'runtime.json'),
                cxx_runtime_probe_sha256=digest(ROOT/'compiler/s760_cxx_runtime_probe.py'))
    path.write_text(json.dumps(meta,indent=2)+'\n')
    native=work/'native'
    o=run_fixture(image,symbols,native,arrays={'app_results':48,'app_count':1})
    if verify:assert_results(o,image,native,application)
    return o

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',required=True,type=Path)
    p.add_argument('--runtime',required=True,type=Path)
    p.add_argument('--cxx-runtime',required=True,type=Path)
    p.add_argument('--application',choices=list(EXPECTED),default='lifetime')
    p.add_argument('-O',choices=['0','1','2','s'],default='2')
    a=p.parse_args(argv)
    o=execute(a.work,a.runtime,a.cxx_runtime,application=a.application,optimization='O'+a.O)
    print(json.dumps(dict(result='passed',records=o['app_count'][0],observation=str(a.work/'native/diagnostic.json'))))

if __name__=='__main__':main()
