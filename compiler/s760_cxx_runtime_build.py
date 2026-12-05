"""Build target-only C++ ABI objects with a closed helper dependency inventory."""
import argparse,json
from pathlib import Path
from compiler.s760_compile import ROOT,compile_source,digest,validate_sysroot
from compiler.s760_runtime_build import read_runtime,runtime_inputs
from compiler.mcs96_objects import write_object,read_object
from compiler.mcs96_archives import exports,unresolved
RT=ROOT/'compiler/rt/cxx'
def cxx_inputs():return {**runtime_inputs(),**{str(p.relative_to(ROOT)):digest(p) for p in RT.rglob('*') if p.is_file() and p.suffix!='.md'}}

def build_cxx_runtime(work,c_runtime,optimization='O2'):
    c_modules,c_manifest=read_runtime(c_runtime);before=cxx_inputs();sysroot=validate_sysroot()
    vendor=json.loads((RT/'upstream.json').read_text())
    for name,r in vendor['files'].items():
        if digest(RT/name)!=r['adapted_sha256']:raise ValueError('C++ vendor source identity mismatch: '+name)
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False);modules={};sources=[]
    for source in sorted([*RT.glob('*.cpp'),*RT.glob('*.c')]):
        b=compile_source(source,work/source.stem,optimization=optimization);modules[source.stem]=b.module
        write_object(work/(source.stem+'.s76o'),b.module);sources.append(dict(source=str(source),sha256=digest(source),compilation=str(b.record)))
    from compiler.mcs96_assembler import Assembler
    for source in sorted(RT.glob('*.asm')):
        m=Assembler().assemble(source);modules[source.stem]=m;write_object(work/(source.stem+'.s76o'),m)
        sources.append(dict(source=str(source),sha256=digest(source)))
    provided={n:k for k,m in modules.items() for n in exports(m)}
    missing=sorted(unresolved([*c_modules.values(),*modules.values()]))
    if missing:raise ValueError('unresolved C++ runtime dependencies: '+','.join(missing))
    if before!=cxx_inputs() or sysroot!=validate_sysroot():raise ValueError('runtime inputs changed during build')
    manifest=dict(abi_id='s760-abi-v1',optimization=optimization,inputs=before,sysroot=sysroot,c_runtime_sha256=digest(Path(c_runtime)/'runtime.json'),sources=sources,all_runtime_symbols=provided,objects={n:dict(sha256=digest(work/(n+'.s76o')),exports=exports(m)) for n,m in modules.items()},unresolved=missing,scope='C++ ABI library with SJLJ transport; task17 library/lifetime acceptance is distinct from task18 full mixed/banked unwind qualification',vendor=vendor)
    (work/'runtime.json').write_text(json.dumps(manifest,indent=2)+'\n');return modules,manifest

def read_cxx_runtime(work):
    work=Path(work);r=json.loads((work/'runtime.json').read_text())
    if r['abi_id']!='s760-abi-v1' or r['sysroot']!=validate_sysroot() or r['inputs']!=cxx_inputs():raise ValueError('stale C++ runtime identity')
    files={p.stem:p for p in work.glob('*.s76o')}
    if set(files)!=set(r['objects']):raise ValueError('C++ runtime object inventory mismatch')
    modules={}
    for n,p in files.items():
        if digest(p)!=r['objects'][n]['sha256']:raise ValueError('C++ runtime object identity mismatch')
        modules[n]=read_object(p)
        if exports(modules[n])!=r['objects'][n]['exports']:raise ValueError('C++ runtime export mismatch')
    return modules,r

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',required=True,type=Path);p.add_argument('--c-runtime',required=True,type=Path);a=p.parse_args(argv)
    _,r=build_cxx_runtime(a.work,a.c_runtime);print(json.dumps(dict(objects=len(r['objects']),unresolved=r['unresolved']),indent=2))
if __name__=='__main__':main()
