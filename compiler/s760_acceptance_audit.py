from pathlib import Path
from datetime import datetime,timezone
import copy,hashlib,importlib.metadata,json,shutil,subprocess,sys
sys.path.insert(0,str(Path.cwd()))
from compiler.s760_qualify_toolchain import load_contract,file_identity,junit_results,qualify
from compiler.s760_cxx_unwind_probe import assert_results,EXPECTED
from compiler.s760_cxx_runtime_probe import assert_results as assert_runtime
from compiler.s760_cxx_probe import assert_cxx
from compiler.s760_bsp_probe import assert_results as assert_bsp
from compiler.s760_media_probe import assert_results as assert_media
def audit(work):
    root=Path.cwd();w=Path(work).resolve();e=root/'compiler/targets/s760/evidence';prefix='native-qualification-'+w.name
    def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
    def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
    def identity(p):return file_identity(root,Path(p).relative_to(root).as_posix())
    def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    target,gates,_,_=load_contract();names=[n for n,g in gates.items() if g['contract_status']=='configured'];assert len(names)==25
    frozen=read(w/'frozen-inputs.json')
    for entry in frozen:assert file_identity(root,entry['path'])==entry,entry['path']
    assert read(w/'exit.json')['exit_code']==0
    destination=e/f'{prefix}-repository.xml';shutil.copyfile(w/'repository.xml',destination)
    counts,cases=junit_results(destination);assert counts['passed'] and not any(counts[k] for k in ('failed','skipped','xfailed')),counts
    for n in names:assert not set(gates[n]['required_test_cases'])-cases,n
    native=[];unwind=[];cxx=[];compilations=[];metadata=[]
    def unique(p):return not any(part.endswith('current') for part in p.relative_to(w).parts)
    for p in sorted((w/'full').rglob('diagnostic.json')):
     if not unique(p):continue
     run=p.parent;o=read(p)
     item=dict(case=p.relative_to(w).as_posix(),observed=o,diagnostic=identity(p),artifacts={n:identity(run/n) for n in ['observe.lua','symbols.lua','loaded.bin','observed.json','replay.json','console.log','control.json','expected-rejection.txt'] if (run/n).is_file()})
     fixture=run.parent
     if (fixture/'fixture.json').is_file():
      meta=read(fixture/'fixture.json');item['fixture']=meta
      item['generated_artifacts']={n:identity(fixture/n) for n in ['fixture.json','disassembly.json','generated.img','generated.bin','build.map.json','derived-cxx-banking.json','negative-transfer.asm'] if (fixture/n).is_file()}
      if 'cxx_unwind_application' in meta:
       if meta['cxx_unwind_verify']:assert_results(o,fixture/'generated.img',run,meta['cxx_unwind_application'])
       unwind.append(item)
       linked=read(fixture/'build.map.json');metadata.append(dict(case=p.relative_to(w).as_posix(),sjlj=linked.get('sjlj'),identity=identity(fixture/'build.map.json')))
       if meta['cxx_unwind_application'] in ('mixed','badalloc','irq','irq_state'):
        handler=next(s for s in linked['sections'] if s['section']=='.text.eh_try')
        thrower=next(s for s in linked['sections'] if s['section']=='.text._ZN7Thrower4callEv')
        assert handler['logical']==thrower['logical']==0x8000
        assert handler['context']=='eh_a' and thrower['context']=='eh_b' and handler['physical']!=thrower['physical']
        assert any(f['section'].startswith('.text.eh_asm_bridge') for f in linked['unwind'])
      elif 'cxx_runtime_application' in meta:
       if meta['cxx_runtime_verify']:assert_runtime(o,fixture/'generated.img',run,meta['cxx_runtime_application'])
       cxx.append(item)
      elif 'cxx_application' in meta and not (run/'expected-rejection.txt').is_file():assert_cxx(o,fixture/'generated.img',run,application=meta['cxx_application'])
     native.append(item)
    assert len(unwind)>=60,len(unwind)
    assert len(cxx)>=45,len(cxx)
    for app in EXPECTED:
     assert {r['fixture']['optimization'] for r in unwind if r['fixture']['cxx_unwind_application']==app and r['fixture']['cxx_unwind_verify']}=={'O0','O1','O2','Os'},app
    mixed=[r for r in unwind if r['fixture'].get('unit_optimizations')]
    assert {(r['fixture']['unit_optimizations']['first.cpp'],r['fixture']['unit_optimizations']['second.cpp']) for r in mixed}=={('O0','O2'),('O2','O0')}
    for p in sorted((w/'full').rglob('compilation.json')):
     if not unique(p):continue
     r=read(p);assert r['host_include_paths'] is False
     if r['language']=='c++':
      assert '-fexceptions' in r['commands'][0] and '-fcxx-exceptions' in r['commands'][0]
      assert '-fno-rtti' not in r['commands'][0] and r['exception_model']=='sjlj'
     compilations.append(dict(case=p.relative_to(w).as_posix(),identity=identity(p),source=r['source'],source_sha256=r['source_sha256'],language=r['language'],optimization=r['optimization'],tools=r['tools']))
    libraries=[]
    for p in (w/'full').rglob('runtime.json'):
     if unique(p) and 'c_runtime_sha256' in read(p):
      r=read(p);assert not r['unresolved'];libraries.append(dict(identity=identity(p),record=r))
    assert libraries
    manifest_hashes={r['identity']['sha256'] for r in libraries}
    assert all(r['fixture']['cxx_runtime_manifest_sha256'] in manifest_hashes for r in unwind+cxx)
    assert all(len(r['record']['objects'])==9 for r in libraries)
    build_path=root/'temp/work/compiler-unwind-20261024/port-build7/port-build.json';build=read(build_path);now=datetime.now(timezone.utc).isoformat()
    bsp=[]
    for path in sorted((w/'full').rglob('probe.json')):
     if not unique(path):continue
     meta=read(path)
     if 'controller' not in meta or 'mutation' not in meta:continue
     run=path.parent/'fixture/native';o=read(run/'diagnostic.json')
     if not meta['mutation']:assert_bsp(o,path.parent)
     else:
      try:assert_bsp(o,path.parent)
      except AssertionError as ex:
       assert 'BSP' in str(ex)
      else:raise AssertionError('wrong-output control was accepted')
     bsp.append(dict(case=path.relative_to(w).as_posix(),probe=meta,peripherals=read(run/'peripherals.json'),artifacts={p.name:identity(p) for p in run.iterdir() if p.suffix=='.bgra' or p.name=='peripherals.json'}))
    assert len(bsp)>=14,len(bsp)
    assert len([r for r in bsp if r['probe']['mutation']])==5
    media=[]
    for path in sorted((w/'full').rglob('media-probe.json')):
     if not unique(path):continue
     meta=read(path);run=path.parent/'fixture/native';o=read(run/'diagnostic.json')
     if not meta['mutation']:assert_media(o,path.parent)
     else:
      try:assert_media(o,path.parent)
      except AssertionError as ex:assert 'MEDIA' in str(ex)
      else:raise AssertionError('wrong media/audio control accepted')
     media.append(dict(case=path.relative_to(w).as_posix(),probe=meta,device_observations=read(run/'media-observed.json'),artifacts={name:identity(run/name) for name in ['audio.f32','wave.bin','dma-wave.bin','media-observed.json','floppy-export.img','scsi-export.img','scsi-export.img.status']}))
    assert len(media)>=14,len(media)
    assert len([m for m in media if m['probe']['mutation']])==6
    assert {m['probe']['optimization'] for m in media if not m['probe']['mutation']}=={'O0','O1','O2','Os'}
    errors=[]
    for path in sorted((w/'full').rglob('diagnostic.json')):
     if not unique(path) or not path.relative_to(w).parts[1].startswith('test_media_errors_timeout'):continue
     o=read(path);run=path.parent
     assert (run/'floppy-export.img').read_bytes()==(run.parent/'generated.img').read_bytes()
     assert (run/'scsi-export.img').read_bytes()==bytes(32*512)
     errors.append(dict(observed=o,artifacts={name:identity(run/name) for name in ['floppy-export.img','scsi-export.img','scsi-export.img.status']}))
    assert len(errors)==2,len(errors)
    driver_runs=[]
    from compiler.s760_trace import decode
    for trace_path in (w/'full').rglob('trace.json'):
     if not unique(trace_path):continue
     case=trace_path.parent
     if not (case/'output/current.json').is_file():continue
     trace=read(trace_path);decoded=decode(case/'output',trace)
     assert decoded==read(case/'decoded.json')
     driver_runs.append(dict(case=trace_path.relative_to(w).as_posix(),trace=trace,decoded=decoded,
                             trace_identity=identity(trace_path),decoded_identity=identity(case/'decoded.json'),
                             current_identity=identity(case/'output/current.json')))
    assert len(driver_runs)==3,len(driver_runs)
    sdk=[]
    for p in (w/'full').rglob('sdk-example.json'):
     if not unique(p):continue
     r=read(p);assert r['result']=='passed';sdk.append(dict(summary=r,identity=identity(p)))
    assert {r['summary']['example'] for r in sdk}=={'c-packets','c-irq','cxx-headers','cxx-comdat','mixed-banked','bsp-mouse','bsp-gb6','media-9','media-18'}
    assembly=[p for p in (w/'full').rglob('acceptance.json') if unique(p) and p.parent.name=='assembly-native']
    assert len(assembly)==1 and read(assembly[0])['result']=='passed'
    limits=['Complete fresh repository acceptance and all configured host/native gates; physical hardware remains pending.',
     'Native executable and CPU/driver sources match the previously identified build; no source rebuild required.',
     'Legacy compatibility builder BUG-255 remains open; generation publication and fresh example work directories are tested.',
     'Qualification uses actual guest execution and independent result/device oracles. Physical S-760 timing, ASIC and analog behavior remain unqualified.']
    obs=dict(schema_version=1,timestamp=now,scope='Task24 complete repository/native/installed SDK qualification',counts=counts,command=read(w/'command.json'),runner=identity(root/'compiler/s760_acceptance.py'),frozen_inputs=frozen,compiler_build=identity(build_path),installed_sdk=sdk,installed_assembly=dict(identity=identity(assembly[0]),record=read(assembly[0])),driver_runs=driver_runs,media_runs=media,media_error_runs=errors,bsp_runs=bsp,native_observations=native,cxx_unwind_runs=unwind,cxx_runtime_runs=cxx,final_metadata=metadata,source_compilations=compilations,cxx_runtime_libraries=libraries,limitations=limits)
    dump(e/f'{prefix}-observations.json',obs)
    template=read(e/'cxx-runtime-20261023-qualification.json')[0];records=[]
    for name in names:
     g=gates[name];r=copy.deepcopy(template)
     r.update(gate_id=name,target_id=target['target_id'],abi_id=target['abi']['id'],timestamp=now,requirement_ids=g['requirement_ids'],task_ids=g['task_ids'],layer=g['layer'],counts=counts,command=read(w/'command.json'),features=g['required_features'],expected='All project commands, output transaction failure controls, repeat identities, native source/fault/IRQ/exception decoding and configured predecessor gates pass together.',observed=f"{counts['passed']} repository cases passed without failures/skips/xfails, including the installed SDK and all configured host/native gates. Physical qualification remains pending.",limitations=limits)
     r['identities']['git_head']=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();r['identities']['files']=[file_identity(root,p) for p in g['identity_paths']]
     r['identities']['tools'].update(python=sys.version,python_executable_sha256=digest(sys.executable),pytest=importlib.metadata.version('pytest'),hypothesis=importlib.metadata.version('hypothesis'),pypcode=importlib.metadata.version('pypcode'),llvm_revision=build['revision'],mcs96_clang_sha256=build['binaries']['clang']['sha256'],mcs96_llc_sha256=build['binaries']['llc']['sha256'])
     r['evidence']=[dict(identity(destination),kind='junit'),dict(identity(e/f'{prefix}-observations.json'),kind='baseline' if g['layer']=='host' else 'native-observation')];records.append(r)
    dump(e/f'{prefix}-qualification.json',records);report=qualify(records);dump(e/f'{prefix}-gates.json',report)
    assert all(report['gates'][n]['status']=='passed' for n in names),{n:report['gates'][n] for n in names if report['gates'][n]['status']!='passed'}
    assert report['gates']['driver']['status']=='passed' and report['gates']['bsp-media-audio']['status']=='passed' and report['capabilities']['bsp']['native']['status']=='passed' and report['gates']['cxx-full']['status']=='passed' and report['gates']['bsp-basic']['status']=='passed' and report['gates']['physical-qualification']['status']!='passed'
    print(json.dumps(dict(counts=counts,gates=len(names),frozen=len(frozen),unwind_native=len(unwind),native=len(native),compilations=len(compilations)),indent=2))

if __name__=='__main__':
    audit(Path(sys.argv[1]))
