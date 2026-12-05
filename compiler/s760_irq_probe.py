"""Logged physical IRQ/timer candidate with independent ABI and range oracles."""
import hashlib
import json
import shutil
import struct
from pathlib import Path
from compiler.s760_compile import ROOT, digest
from compiler.s760_startup_probe import build_fixture, run_fixture, assert_initialization
from compiler.s760_diagnostic_disk import prepare, extract


def expectations():
    """Independent ABI constants and bounded timer acceptance; times are raw ticks."""
    nested=[1,1,1,1,0,1,2,3,0]+list(range(0x7600,0x7614))+[0xcafe,0xbeef,0x8010,0x8a28]
    timer=[0]
    for ticks in (8000,16000,24000):
        timer += [ticks,0,0,1,0,1,0,(0,65535),(0,65535),(ticks,ticks+20000),1]
    timer += [0]
    masked=[0,0,0,0,1,0,1,0,1,0,(16000,40000),0]
    return [nested,timer,masked]


def mismatches(test,values):
    expected=expectations()[test-140]
    bad=[i for i,(v,e) in enumerate(zip(values,expected))
         if not ((e[0]<=v<=e[1]) if isinstance(e,tuple) else v==e)]
    if len(values)!=len(expected):bad.append(0xfffe)
    if test==141 and len(values)==35:
        for i in range(3):
            start=1+i*11
            if (values[start+8]-values[start+7])&65535 != values[start+9]:bad.append(start+9)
    return bad


def check_protocol(o,q):
    """Read-only CPU frames plus actual HSO command/time writes, not guest verdicts."""
    events=o['irq_events']
    assert [e[0] for e in events]==[1,2,1,1,1,1], 'IRQ delivery/nesting'
    assert all(e[4]&0x2ff==0 and e[5]==0 for e in events), 'IRQ exclusion'
    assert all(e[14:22]==list(reversed(e[6:14])) for e in events), 'IRQ selector frame'
    witness=expectations()[0][9:]
    assert events[0][22:44]==list(reversed(witness[:22])) and events[0][44:46]==witness[22:], 'IRQ register frame'
    assert q['commands']==[0x18]*4 and len(q['timer_arms'])==4, 'HSO timer commands'
    for arm,ticks,case in zip(q['timer_arms'],(8000,16000,24000,8000),(1,1,1,2)):
        assert arm[0]==case and ticks-16<=((arm[1]-arm[2])&65535)<=ticks, 'HSO target relative to Timer1'
    assert [c[:3] for c in q['callbacks']]==[[0,1,2],[1,1,1],[1,1,1],[1,1,1],[2,1,1]], 'actual callback counts/depth'


def build(work, runtime, *, mutation=None):
    work = Path(work).resolve(); work.mkdir(parents=True, exist_ok=False)
    src = work/'source'; src.mkdir(); inputs = {}
    paths = list((ROOT/'compiler/bsp').glob('*.c')) + list((ROOT/'compiler/bsp').glob('*.asm'))
    paths += list((ROOT/'compiler/diagnostic/irq').glob('*'))
    paths += [ROOT/'compiler/diagnostic'/n for n in ('journal.c', 'journal.h')]
    for p in paths:
        inputs[p.name] = digest(p); shutil.copyfile(p, src/p.name)
    if mutation:
        edits={'callback':('exercise.c','++irq_hits;','irq_hits+=2;'),
               'no-service':('exercise.c','irq_service_result=s760_timer_service(timer)','irq_service_result=0'),
               'wrong-source':('io.asm','LDB #0x18,6','LDB #0x10,6'),
               'no-timer':('io.asm','ST 0x40,4','NOP')}
        if mutation=='restore': pass
        elif mutation in edits:
            n,old,new=edits[mutation];p=src/n;t=p.read_text();assert old in t
            p.write_text(t.replace(old,new));inputs[n]=digest(p)
        else:raise ValueError('invalid IRQ mutation')
        inputs['mutation']=mutation
    expected=expectations()
    def edge(e,k):return e[k] if isinstance(e,tuple) else e
    header='static const unsigned expected_count[3]={'+','.join(str(len(v)) for v in expected)+'};\n'
    for k,name in enumerate(('low','high')):
        for i,values in enumerate(expected):
            header+='static const unsigned '+name+'_'+str(i)+'[]={'+','.join(str(edge(v,k)) for v in values)+'};\n'
        header+='static const unsigned *const expected_'+name+'[3]={'+','.join(name+'_'+str(i) for i in range(3))+'};\n'
    (src/'expected.h').write_text(header)
    inputs['expected.h'] = digest(src/'expected.h')
    inputs['c_runtime'] = digest(Path(runtime)/'runtime.json')
    producers = {p.name:digest(p) for p in sorted((ROOT/'compiler').glob('*.py'))}
    identity = hashlib.sha256(json.dumps(dict(inputs=inputs, producers=producers), sort_keys=True).encode()).digest()[:16]
    (src/'build_id.h').write_text('static const unsigned char diagnostic_build_id[16]={' + ','.join(map(str,identity)) + '};\n')
    image, symbols = build_fixture(work/'fixture', runtime, application=src,
        cxx_banked=True,cxx_irq_callback='irq_callback',bad_restore=mutation=='restore',
        cxx_layout=dict(load_start=0x7000,load_limit=0x8000,
            data_regions=[(0x3000,0x4000),(0x6200,0x7000)],
            sections={'.text.irq_session':dict(runtime_addr=0xcf00,bank_context='run')}))
    output = prepare(image, work/'fixture/build.map.json', work/'S760IRQ.IMG', identity)
    metadata = dict(inputs=inputs,producers=producers,build_id=identity.hex(),image_sha256=digest(output),symbols=symbols,
                    mutation=mutation,expected=expectations(),physical_status='pending')
    (work/'package.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return output, metadata


def decode(image, *, build_id=None, allow_other_tests=False):
    report = extract(image)
    if not report['valid']: raise ValueError('invalid irq journal: '+str(report))
    raw = Path(image).read_bytes()
    if build_id and raw[2052*512+20:2052*512+36].hex()!=build_id: raise ValueError('irq build ID mismatch')
    cases=[]
    for r in report['records']:
        if r['phase']!=2: continue
        if not 140 <= r['test'] <= 142:
            if allow_other_tests: continue
            raise ValueError('unexpected irq test')
        b=bytes.fromhex(r['payload_hex'])
        if len(b)<40 or len(b)%2: raise ValueError('invalid irq payload size')
        w=list(struct.unpack('<'+'H'*(len(b)//2),b))
        if w[0]!=1 or w[3]!=0 or w[1]>80 or len(w)!=20+w[1]: raise ValueError('invalid irq payload schema')
        mismatch=mismatches(r['test'],w[20:])
        if w[4:12]!=w[12:20]: mismatch.append(0xfffd)
        passed=not mismatch
        if r['operator']!=0 or r['automatic']!=(1 if passed else 2) or (w[2]==65535)!=passed:
            raise ValueError('guest verdict disagrees with independent irq oracle')
        cases.append(dict(test=r['test'],run=r['run'],passed=passed,bad_index=w[2],mismatches=mismatch,
                          before=w[4:12],after=w[12:20],observed=w[20:]))
    runs=[]
    for run in sorted({r['run'] for r in report['records']}):
        rows=[c for c in cases if c['run']==run]
        finished=([c['test'] for c in rows]==list(range(140,143)) and all(c['passed'] for c in rows)
                  and all(a['status']=='pass' for a in report['attempts'] if a['run']==run))
        runs.append(dict(run=run,complete=finished))
    return dict(journal=report,cases=cases,runs=runs,complete=bool(runs) and all(r['complete'] for r in runs))


def execute(work, existing, *, nvram=None, controller='mouse', cancel=False, protected=False):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    image=Path(existing)/'S760IRQ.IMG';meta=json.loads((Path(existing)/'package.json').read_text())
    observer=work/'irq-observer.lua'
    observer.write_text((ROOT/'compiler/targets/s760/irq-observer.lua').read_text()
        .replace('local cancel=false',f'local cancel={str(cancel).lower()}')
        .replace('local pointer=false',f'local pointer={str(controller=="gb6").lower()}')
        .replace('local protected=false',f'local protected={str(protected).lower()}'))
    arrays={'irq_phase':1,'irq_case':1,'irq_count':1,'irq_bad':1,'irq_error':1,'irq_results':80,
            'irq_hits':1,'irq_callback_depth':1,'irq_active':1,'diag_log_stage':1,'diag_log_lba':1}
    o=run_fixture(image,meta['symbols'],work/'native',arrays=arrays,observer_extension=observer,
        environment={'S760_POINTING_DEVICE':controller},nvram_source=nvram,max_frames=12000)
    assert_initialization(o,image,work/'native')
    q=json.loads((work/'native/irq-observation.json').read_text())
    assert o['irq_error']==[12 if protected else 0] and o['irq_phase']==[99 if protected else 98 if cancel else 6],(o,q)
    before=image.read_bytes();after=(work/'native/floppy-export.img').read_bytes()
    changed=[i for i in range(2880) if before[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    report=decode(work/'native/floppy-export.img',build_id=meta['build_id'])
    if cancel or protected:
        assert changed==[] and not report['journal']['records'] and q['starts']==[]
    else:
        assert report['cases'],'no irq results'
        n=len(report['cases']);assert changed==list(range(2053,2053+2*n)),changed
        assert q['starts']==[[i,8,2053+2*i] for i in range(n)],q
        assert len(report['journal']['records'])==n*2
        assert q['results']==[c['observed'] for c in report['cases']],q
        assert len(q['states'])==2*n
        for i in range(n):
            a,b=q['states'][2*i:2*i+2]
            assert a[:2]==[i,4] and b[:2]==[i,5] and a[2:]==b[2:],('caller state changed',a,b)
        if not meta['mutation']:
            assert report['complete'] and o['irq_bad']==[65535],report
            check_protocol(o,q)
        else:
            assert not report['complete'] and not report['cases'][-1]['passed'],report
    result=dict(image_sha256=digest(image),build_id=meta['build_id'],rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'],
                controller=controller,cancel=cancel,protected=protected,observation=q,irq_events=o['irq_events'],decoded=report,changed_sectors=changed)
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build');b.add_argument('--work',type=Path,required=True);b.add_argument('--runtime',type=Path,required=True);
    d=sub.add_parser('extract');d.add_argument('image',type=Path);d.add_argument('--build-id')
    a=p.parse_args()
    if a.command=='build':
        image,meta=build(a.work,a.runtime);print(json.dumps(dict(image=str(image),sha256=meta['image_sha256'])))
    else:print(json.dumps(decode(a.image,build_id=a.build_id),indent=2))

if __name__=='__main__':main()
