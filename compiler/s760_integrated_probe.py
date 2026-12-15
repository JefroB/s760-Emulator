"""Combined core/IRQ/controller/display/MIDI candidate; full hardware gate stays open."""
import hashlib
import json
import shutil
from pathlib import Path
from compiler.s760_compile import ROOT, digest
from compiler.s760_startup_probe import build_fixture, run_fixture, assert_initialization
from compiler.s760_diagnostic_disk import prepare, extract
from compiler import s760_core_probe as core, s760_irq_probe as irq

TESTS = [130,131,132,133,134,140,141,142,1,2,3]
PENDING = ['full panel/encoder matrix', 'floppy scratch coverage', 'SCSI media',
           'wave capacity/aliasing/DMA', 'audio playback', 'sampling',
           'cross-subsystem concurrency', 'all supported hardware configurations']


def build(work, runtime, cxx_runtime, *, mutation=None, systems=False, source_transform=None, layout_overrides=None):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    src=work/'source';src.mkdir();inputs={}
    def copy(p,rel):
        dest=src/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest);inputs[rel]=digest(p)
    for p in sorted((ROOT/'compiler/bsp').glob('*')):
        if p.suffix in ('.c','.asm'):copy(p,p.name)
    for n in ('journal.c','journal.h','dialog.c','dialog.h'):
        copy(ROOT/'compiler/diagnostic'/n,n)
    copy(ROOT/'compiler/diagnostic/integrated/application.c','application.c')
    if systems:
        copy(ROOT/'compiler/diagnostic/integrated/systems.c','systems.c')
        p=src/'application.c';p.write_text('#define S760_SYSTEMS 1\n'+p.read_text())
        inputs['application.c']=digest(p)
    for family in ('core','irq'):
        for p in sorted((ROOT/'compiler/diagnostic'/family).glob('*')):
            copy(p,family+'/'+p.name)
        p=src/family/'application.c'
        p.write_text('#define S760_INTEGRATED 1\n'+p.read_text())
        inputs[family+'/application.c']=digest(p)
        copy(ROOT/'compiler/diagnostic/journal.h',family+'/journal.h')
    if mutation:
        changes={'arithmetic':('core/arithmetic.c','core_record(a+b)','core_record(a+b+1)'),
                 'callback':('irq/exercise.c','++irq_hits;','irq_hits+=2;')}
        if mutation not in changes:raise ValueError('invalid integrated mutation')
        name,old,new=changes[mutation];p=src/name;t=p.read_text();assert old in t
        p.write_text(t.replace(old,new));inputs[name]=digest(p)
    values=core.expectations()
    header='static const unsigned expected_count[5]={'+','.join(str(len(v)) for v in values)+'};\n'
    header+=''.join('static const unsigned expected_'+str(i)+'[]={'+','.join(map(str,v))+'};\n' for i,v in enumerate(values))
    header+='static const unsigned *const expected[5]={expected_0,expected_1,expected_2,expected_3,expected_4};\n'
    (src/'core/expected.h').write_text(header)
    values=irq.expectations()
    header='static const unsigned expected_count[3]={'+','.join(str(len(v)) for v in values)+'};\n'
    for k,name in enumerate(('low','high')):
        for i,v in enumerate(values):
            header+='static const unsigned '+name+'_'+str(i)+'[]={'+','.join(str(x[k] if isinstance(x,tuple) else x) for x in v)+'};\n'
        header+='static const unsigned *const expected_'+name+'[3]={'+','.join(name+'_'+str(i) for i in range(3))+'};\n'
    (src/'irq/expected.h').write_text(header)
    for family in ('core','irq'):inputs[family+'/expected.h']=digest(src/family/'expected.h')
    if source_transform is not None:
        source_transform(src)
        inputs={p.relative_to(src).as_posix():digest(p) for p in sorted(src.rglob('*')) if p.is_file()}
    inputs['c_runtime']=digest(Path(runtime)/'runtime.json');inputs['cxx_runtime']=digest(Path(cxx_runtime)/'runtime.json')
    producers={p.name:digest(p) for p in sorted((ROOT/'compiler').glob('*.py'))}
    identity=hashlib.sha256(json.dumps(dict(inputs=inputs,producers=producers),sort_keys=True).encode()).digest()[:16]
    header='static const unsigned char diagnostic_build_id[16]={'+','.join(map(str,identity))+'};\n'
    for directory in (src,src/'core',src/'irq'):(directory/'build_id.h').write_text(header)
    contexts={f'core_{n}':dict(fetch=[0,16,bank,0],data=[0,16,32,1024]) for n,bank in core.CORE_BANK_SELECTORS}
    placement={f'.text.core_bank_{n}':dict(runtime_addr=0x8000,bank_context=f'core_{n}') for n in ('a','b')}
    # C++ unwinding owns CF00; the IRQ session must occupy a distinct resident range.
    placement['.text.irq_session']=dict(runtime_addr=0xc800,bank_context='run')
    layout=dict(load_start=0x8000,load_limit=0xa000 if systems else 0xc000,bank_code_capacity=0x1380,
        data_regions=[(0x3400,0x4000),(0x6200,0x8000)]+([(0xa000,0xc000)] if systems else []),contexts=contexts,sections=placement)
    if layout_overrides:
        for key,value in layout_overrides.items():
            if key=='sections':layout['sections'].update(value)
            else:layout[key]=value
    image,symbols=build_fixture(work/'fixture',runtime,application=src,cxx_runtime=cxx_runtime,
        cxx_lifecycle=True,cxx_banked=True,cxx_irq_callback='irq_callback',
        cxx_layout=layout)
    output=prepare(image,work/'fixture/build.map.json',work/'S760INT1.IMG',identity)
    meta=dict(inputs=inputs,producers=producers,build_id=identity.hex(),image_sha256=digest(output),symbols=symbols,
              mutation=mutation,systems=systems,tests=TESTS+([150,151,152,153,154,155,156,157,158,159] if systems else []),pending=PENDING,physical_status='pending',full_matrix_complete=False)
    (work/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    return output,meta


def decode(image, *, build_id=None, systems=False):
    report=extract(image)
    if not report['valid']:raise ValueError('invalid integrated journal')
    raw=Path(image).read_bytes()
    if build_id and raw[2052*512+20:2052*512+36].hex()!=build_id:raise ValueError('integrated build mismatch')
    from compiler.s760_systems_probe import TESTS as EXTRA,decode_records
    required=TESTS+(EXTRA if systems else [])
    if any(r['test'] not in required for r in report['records']):raise ValueError('unexpected integrated test')
    extra=decode_records(report['records']) if systems else []
    c=core.decode(image,build_id=build_id,allow_other_tests=True)
    q=irq.decode(image,build_id=build_id,allow_other_tests=True)
    manual=[]
    for r in report['records']:
        if r['phase']!=2 or r['test'] not in (1,2,3):continue
        payload=bytes.fromhex(r['payload_hex']);auto=r['automatic']
        if r['test']==1:
            if len(payload)!=6 or any(b not in (0,1) for b in payload):raise ValueError('invalid pointer evidence')
            if auto!=(1 if payload==bytes([1]*6) else 3):raise ValueError('pointer verdict mismatch')
        elif r['test']==2:
            if payload or auto!=0:raise ValueError('invalid display observation')
        elif r['operator']==1:
            if len(payload)!=10:raise ValueError('invalid MIDI evidence')
            passed=payload==bytes([0,5,0,0,0x90,0x3c,0x40,0x80,0x3c,0])
            if auto!=(1 if passed else 2):raise ValueError('MIDI verdict mismatch')
        elif payload or auto!=3:raise ValueError('MIDI not tested mismatch')
        manual.append(r)
    runs=[]
    for run in sorted({r['run'] for r in report['records']}):
        attempts=[a for a in report['attempts'] if a['run']==run]
        # Retries remain visible; no later Pass erases any automatic failure.
        ids=list(dict.fromkeys(a['test'] for a in attempts))
        last={a['test']:a for a in attempts}
        complete=ids==required and all(a['status'] in ('pass','retry') for a in attempts)
        complete=complete and all(a['status']=='pass' for a in last.values())
        complete=complete and all(sum(a['test']==test for a in attempts)==1 for test in TESTS[:8])
        complete=complete and all(r['automatic']!=2 for r in report['records'] if r['run']==run)
        runs.append(dict(run=run,complete=complete))
    return dict(journal=report,core=c['cases'],irq=q['cases'],interactive=manual,systems=extra,runs=runs,
                complete=bool(runs) and all(r['complete'] for r in runs),full_matrix_complete=False,pending=PENDING)


def execute(work, existing, *, nvram=None, controller='gb6', panel=False,
            cancel=False, protected=False, midi='loopback', answer='pass',systems_fault=None):
    if midi not in ('loopback','wrong','missing') or answer not in ('pass','fail','retry','not-tested','no-cable'):
        raise ValueError('invalid integrated scenario')
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    existing=Path(existing);image=existing/'S760INT1.IMG';meta=json.loads((existing/'package.json').read_text())
    if digest(image)!=meta['image_sha256']:raise ValueError('qualified input changed')
    lua=(ROOT/'compiler/targets/s760/integrated-observer.lua').read_text()
    systems=meta.get('systems',False)
    if systems_fault not in (None,'panel-skip','panel-wrong','scsi-skip','scsi-absent','scsi-small'):raise ValueError('invalid systems control')
    if systems:
        lua=lua.replace('local systems=false','local systems=true')
        lua=lua.replace("local systems_fault='none'",f"local systems_fault='{systems_fault or 'none'}'")
    for key,value in dict(cancel=cancel,protected=protected,panel_mode=panel).items():
        lua=lua.replace('local '+key+'=false','local '+key+'='+str(value).lower())
    lua=lua.replace("local midi_mode='loopback'",f"local midi_mode='{midi}'").replace("local answer_mode='pass'",f"local answer_mode='{answer}'")
    protocol=(ROOT/'compiler/targets/s760/floppy-completion-observer.lua').read_text()
    prefix=protocol.split('local exported=false')[0].replace('s.read_probe_active','s.suite_phase')
    prefix=prefix.replace('mode==0xd6','mode==0xd6 or mode==0xfa')
    finish=protocol[protocol.index('function peripheral_finish()'):]
    finish=finish.replace(" assert(exported,'read-only probe did not finish/export')",'')
    finish=finish.replace('function peripheral_finish()','function peripheral_finish()\n suite_finish()',1)
    observer=work/'observer.lua';observer.write_text(prefix+lua+'\nlocal suite_finish=peripheral_finish\n'+finish)
    arrays={n:1 for n in ('suite_phase','suite_test','suite_error','suite_step','suite_ui','suite_selection',
                          'suite_failures','suite_skips','diag_log_stage','diag_log_lba','irq_hits',
                          'irq_callback_depth','irq_active','core_bank_visit')}
    for family in ('core','irq'):
        arrays.update({family+'_'+n:1 for n in ('phase','case','count','bad','error')})
        arrays[family+'_results']=80
    scsi_media=None
    if systems:
        from compiler.s760_systems_probe import pattern
        arrays.update(systems_stage=1,systems_progress=1)
        scsi_media={}
        for name,size in [('HD0.img',128*512),('HD50_512.img',128*512),('CD1.iso',4*2048)]:
            if systems_fault=='scsi-absent' and name=='HD50_512.img':continue
            if systems_fault=='scsi-small' and name=='HD50_512.img':size=32*512
            p=work/name;p.write_bytes(pattern(41,size));scsi_media[name]=p
    o=run_fixture(image,meta['symbols'],work/'native',arrays=arrays,observer_extension=observer,
                  environment={'S760_POINTING_DEVICE':controller,'S760_IC4_MIDI_EXPERIMENT':'1',
                               'S760_NATIVE_VALUE_ENCODER':'1'},scsi_media=scsi_media,nvram_source=nvram,max_frames=12000)
    assert_initialization(o,image,work/'native')
    q=json.loads((work/'native/integrated-observation.json').read_text());assert q['exported'],o
    screen=work/'native/ready.vram'
    def screen_line(path,row,text):
        raw=Path(path).read_bytes();start=(0x800+(3+row*2)*40+7)*2
        expected=b''.join(bytes([b,0xf0]) for b in text.ljust(26).encode())
        assert raw[start:start+52]==expected,('CRT text/attributes differ',str(path),row)
    screen_line(screen,0,'S760 COMBINED TESTS')
    assert len((work/'native/ready-lcd.bgra').read_bytes())==160*64*4
    after=work/'native/floppy-export.img';report=decode(after,build_id=meta['build_id'],systems=systems)
    b=image.read_bytes();a=after.read_bytes()
    changed=[i for i in range(2880) if a[i*512:(i+1)*512]!=b[i*512:(i+1)*512]]
    if cancel or protected:
        assert changed==[] and not report['journal']['records'] and q['starts']==[],(o,q,report)
        if cancel:assert o['suite_phase']==[98]
        else:assert o['core_error']==[12] and o['core_phase']==[99]
    else:
        assert o['suite_phase']==[6] and o['suite_error']==[0] and o['core_error']==[0] and o['irq_error']==[0],o
        records=report['journal']['records'];assert changed==list(range(2053,2053+len(records))),changed
        cases=report['core']+report['irq'];assert cases
        assert q['starts']==[[c['test'],8,2053+2*i] for i,c in enumerate(cases)],q
        assert q['results']==[c['observed'] for c in cases],q
        assert len(q['states'])==2*len(cases)
        for i,c in enumerate(cases):
            before,end=q['states'][2*i:2*i+2]
            assert before[:2]==[c['test'],4] and end[:2]==[c['test'],5] and before[2:]==end[2:],(before,end)
        if meta['mutation']:
            assert not report['complete'] and not cases[-1]['passed'] and not report['interactive'],report
            assert o['suite_failures']==[1]
        else:
            assert len(cases)==8 and all(c['passed'] for c in cases),report
            assert [e[0] for e in q['banks']]==[1,2,1,2,2,1,2,1]
            assert all(e[1]==core.CORE_BANK_SELECTORS[e[0]-1][1] and 0x8000<=e[2]<0x8400 for e in q['banks'])
            irq.check_protocol(o,q)
            screen_line(work/'native/dialog-2-1.vram',1,'BOTH SCREENS CLEAR')
            screen_line(work/'native/dialog-2-2.vram',2,'CONFIRM YOUR ANSWER')
            for path in (work/'native/ready.vram',work/'native/dialog-2-2.vram',work/'native/final.vram'):
                assert path.read_bytes()[:4096]==screen.read_bytes()[:4096], 'font changed between cases'
            expected_pass=midi=='loopback' and answer in ('pass','retry') and not systems_fault
            assert report['complete']==expected_pass,(o,report)
            if answer=='no-cable':assert q['serial']==[] and report['interactive'][-1]['automatic']==3
            elif midi=='loopback':assert q['serial']==[0x90,0x3c,0x40,0x80,0x3c,0]
            else:assert q['serial']==[0x90] and report['interactive'][-1]['automatic']==2
            if answer=='retry':assert [r['operator'] for r in report['interactive'] if r['test']==2]==[4,1]
    from compiler.s760_floppy_completion import check_transfer
    transfers=json.loads((work/'native/completion-trace.json').read_text())
    reads=writes=refused=0
    for transfer in transfers:
        mode=transfer[0]['mode']
        if protected:assert mode==0xd7, 'protected media armed a write DMA'
        check_transfer(transfer,mode=mode)
        if mode==0xfa:writes+=1
        else:reads+=1
    extra_writes=96 if systems and not cancel and not protected else 0
    assert writes==len(report['journal']['records'])+extra_writes, 'journal/scratch write count differs'
    # BSP SENSE DRIVE STATUS rejects protection before arming write DMA.
    # The core error/no-start/unchanged-image checks above prove that refusal.
    if protected:
        assert reads==4 and writes==0
        refused=1
    if cancel:assert not transfers
    if systems and not cancel and not protected:
        from compiler.s760_systems_probe import check_bus
        check_bus(work/'native/systems-bus.json',scsi_media,report,skip_write=systems_fault in ('scsi-skip','scsi-absent','scsi-small'))
    result=dict(image_sha256=digest(image),returned_sha256=digest(after),build_id=meta['build_id'],
                rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'],observer_sha256=o['observer_sha256'],
                controller=controller,panel=panel,cancel=cancel,protected=protected,midi=midi,answer=answer,systems_fault=systems_fault,
                observation=q,decoded=report,changed_sectors=changed,floppy_protocol=dict(reads=reads,writes=writes,refused=refused))
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build');b.add_argument('--work',type=Path,required=True);b.add_argument('--runtime',type=Path,required=True);b.add_argument('--cxx-runtime',type=Path,required=True)
    b.add_argument('--systems',action='store_true')
    d=sub.add_parser('extract');d.add_argument('image',type=Path);d.add_argument('--build-id')
    d.add_argument('--systems',action='store_true')
    a=p.parse_args()
    if a.command=='build':
        image,meta=build(a.work,a.runtime,a.cxx_runtime,systems=a.systems);print(json.dumps(dict(image=str(image),sha256=meta['image_sha256'])))
    else:print(json.dumps(decode(a.image,build_id=a.build_id,systems=a.systems),indent=2))

if __name__=='__main__':main()
