"""Build identified ABI-v1 runtime objects using only the target sysroot.

Runtime installation/automatic SDK linking is a later SDK task. This builder publishes a
private object directory and records every source, header, dependency and tool.
"""
import argparse,json
from pathlib import Path
from compiler.s760_compile import ROOT,compile_source,digest,DEFAULT_TOOLS,validate_sysroot
from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object,read_object
from compiler.mcs96_archives import exports,unresolved

RT=ROOT/'compiler/rt'

def runtime_inputs():
    return {str(p.relative_to(ROOT)):digest(p) for p in RT.rglob('*') if p.is_file() and p.suffix!='.md' and 'cxx' not in p.relative_to(RT).parts}

def read_runtime(work):
    work=Path(work);manifest=json.loads((work/'runtime.json').read_text(encoding='utf-8'))
    if manifest.get('abi_id')!='s760-abi-v1' or manifest.get('sysroot')!=validate_sysroot():
        raise ValueError('runtime target/sysroot ABI identity mismatch')
    if manifest['inputs']!=runtime_inputs():raise ValueError('stale runtime source identity')
    objects={p.stem:p for p in work.glob('*.s76o')}
    if set(objects)!=set(manifest['objects']):raise ValueError('runtime object inventory mismatch')
    modules={}
    for name,path in objects.items():
        if digest(path)!=manifest['objects'][name]['sha256']:raise ValueError('runtime object identity mismatch: '+name)
        modules[name]=read_object(path)
        if exports(modules[name])!=manifest['objects'][name]['exports']:raise ValueError('runtime export inventory mismatch')
    if unresolved(list(modules.values())):raise ValueError('incomplete runtime dependency closure')
    return modules,manifest

def build_runtime(work,tools=DEFAULT_TOOLS,optimization='O2'):
    sysroot=validate_sysroot();inputs=runtime_inputs()
    vendor=json.loads((RT/'softfloat/upstream.json').read_text(encoding='utf-8'))
    if vendor['revision']!='87f0227cb60147a26a1eeb4fb06e3b505e9c7261':raise ValueError('unexpected runtime upstream revision')
    for name,record in vendor['files'].items():
        if digest(RT/'softfloat'/name)!=record['adapted_sha256']:raise ValueError('runtime vendor source identity mismatch: '+name)
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    sources=[RT/'integer.c',RT/'memory.c',RT/'float_environment.c',RT/'heap.c',RT/'stack.c',RT/'lifecycle.c',RT/'cxx_lifetime.c',RT/'cxx_failures.c',RT/'far.c']+sorted(RT.glob('atomic*.c'))+sorted((RT/'softfloat').glob('*.c'))
    modules={};records=[]
    for source in sources:
        built=compile_source(source,work/source.stem,tools,optimization=optimization)
        modules[source.stem]=built.module;write_object(work/(source.stem+'.s76o'),built.module)
        records.append(dict(source=str(source),source_sha256=digest(source),compilation=str(built.record)))
    for source in [RT/'abi-v1.asm',RT/'mul16.asm',RT/'control.asm',RT/'failure.asm',RT/'setjmp.asm',RT/'lifecycle.asm']:
        name=source.stem+('-asm' if source.stem=='lifecycle' else '')
        module=Assembler().assemble(source);modules[name]=module
        write_object(work/(name+'.s76o'),module)
        records.append(dict(source=str(source),source_sha256=digest(source)))
    if runtime_inputs()!=inputs or validate_sysroot()!=sysroot:raise ValueError('runtime inputs changed during build')
    provided={symbol:name for name,module in modules.items() for symbol in exports(module)}
    catalog=json.loads((ROOT/'compiler/targets/s760/runtime/helper-catalog.json').read_text(encoding='utf-8'))
    available=[dict(**entry,implementation=provided.get(entry['symbol']),status='provided' if entry['symbol'] in provided else 'no default name' if entry['symbol'] is None else 'not supplied by this freestanding library') for entry in catalog['libcalls']]
    manifest=dict(abi_id='s760-abi-v1',optimization=optimization,sources=records,
        inputs=inputs,helper_catalog_sha256=digest(ROOT/'compiler/targets/s760/runtime/helper-catalog.json'),
        licenses=[dict(component='S-760 authored runtime',spdx='BSD-3-Clause',path='compiler/rt/LICENSE.TXT',sha256=digest(RT/'LICENSE.TXT')),
                  dict(component='LLVM compiler-rt',spdx='Apache-2.0 WITH LLVM-exception',path='compiler/rt/softfloat/LICENSE.TXT',sha256=digest(RT/'softfloat/LICENSE.TXT'))],
        all_runtime_symbols=provided,libcall_availability=available,
        sysroot=sysroot,objects={name:dict(sha256=digest(work/(name+'.s76o')),exports=exports(module)) for name,module in modules.items()},
        unresolved=sorted(unresolved(list(modules.values()))),scope='built objects; native qualification separate')
    (work/'runtime.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    return modules,manifest

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True)
    p.add_argument('--tools',type=Path,default=DEFAULT_TOOLS);a=p.parse_args(argv)
    _,manifest=build_runtime(a.work,a.tools)
    print(json.dumps(dict(manifest=str(a.work/'runtime.json'),objects=len(manifest['objects']),unresolved=manifest['unresolved']),indent=2))

if __name__=='__main__':main()
