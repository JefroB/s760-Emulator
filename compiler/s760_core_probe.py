"""Logged, bounded physical CPU/language/RAM/bank candidate; independent PC oracle."""
import hashlib
import json
import shutil
import struct
from pathlib import Path
from compiler.s760_compile import ROOT, digest
from compiler.s760_startup_probe import build_fixture, run_fixture, assert_initialization
from compiler.s760_diagnostic_disk import prepare, extract

# Keep the fixed diagnostic code beyond the automatically packed code banks.
# These two 16 KiB pages end below the loader's 0xFC000 RAM boundary.
CORE_BANK_SELECTORS = (("a", 0x3C0), ("b", 0x3D0))


def expectations():
    """Host integer arithmetic, independent of target compiler/runtime evaluation."""
    mixed = [2, 4, 2, 0x1234 ^ 0x4321, ((0x4567 ^ 0x4321) + 0x1111) & 65535,
             0xcafe, 0xbeef, 1]
    arithmetic = []
    for a, b in zip([65535, 0x8001, 0x1234, 0], [7, 255, 31, 1]):
        arithmetic += [x & 65535 for x in (a+b, a*b, a//b, a%b, a>>3, a<<5)]
    def wide(value):
        arithmetic.extend([value & 65535, (value >> 16) & 65535])
    for a, b in zip([0xfedcba98, 0x80000001, 0x12345678, 0], [0x12345, 255, 31, 1]):
        for v in (a*b, a//b, a%b, (a>>13) ^ (a<<7)):
            wide(v)
    arithmetic += [(-12345 // 37 + 1) & 65535, (-12345 - (-12345 // 37 + 1)*37) & 65535]
    q = -(123456789 // 12345)
    wide(q); wide(-123456789 - q*12345)
    ram = [0, 0] + [((i*0x317) ^ 0xa65b) & 65535 for i in range(64)] + [0, 0x1357, 0x2468]
    cpp = [1, 0x760, 0x763, 1, 0x760, 4, 4, 0x7654, 5]
    def bank(which, n, v):
        if n:
            return (bank(1-which, n-1, (v + (0x10001 if which == 0 else 0x20003)) & 0xffffffff)
                    + (3 if which == 0 else 7)) & 65535
        return ((v ^ (v >> 16)) + (11 if which == 0 else 19)) & 65535
    return [mixed, arithmetic, ram, cpp, [bank(0, 3, 0x12345678), bank(1, 2, 0xabcdef01), bank(0, 0, 0x76543210), 4, 4]]


def build(work, runtime, cxx_runtime, *, mutation=None):
    work = Path(work).resolve(); work.mkdir(parents=True, exist_ok=False)
    src = work/'source'; src.mkdir(); inputs = {}
    paths = list((ROOT/'compiler/bsp').glob('*.c')) + list((ROOT/'compiler/bsp').glob('*.asm'))
    paths += list((ROOT/'compiler/diagnostic/core').glob('*'))
    paths += [ROOT/'compiler/diagnostic'/n for n in ('journal.c', 'journal.h')]
    for p in paths:
        inputs[p.name] = digest(p); shutil.copyfile(p, src/p.name)
    if mutation:
        edits = {'arithmetic': ('arithmetic.c', 'core_record(a+b)', 'core_record(a+b+1)'),
                 'guard': ('application.c', 'core_record(errors);', 'scratch[65]=0;core_record(errors);'),
                 'cpp': ('cpp.cpp', 'throw 0x7654U', 'throw 0x7655U'),
                 'bank': ('banks.c', '+11;', '+12;'),
                 'false-pass': ('arithmetic.c', 'core_record(a+b)', 'core_record(a+b+1)')}
        if mutation not in edits: raise ValueError('invalid core mutation')
        n, old, new = edits[mutation]; p = src/n
        value = p.read_text(); assert old in value; p.write_text(value.replace(old, new))
        inputs[n] = digest(p); inputs['mutation'] = mutation
    expected = expectations()
    if mutation == 'false-pass':
        expected[1] = [((v+1)&65535) if i in (0,6,12,18) else v for i,v in enumerate(expected[1])]
    (src/'expected.h').write_text('static const unsigned expected_count[5]={' + ','.join(str(len(v)) for v in expected) + '};\n'
        + ''.join('static const unsigned expected_'+str(i)+'[]={'+','.join(map(str,v))+'};\n' for i,v in enumerate(expected))
        + 'static const unsigned *const expected[5]={expected_0,expected_1,expected_2,expected_3,expected_4};\n')
    inputs['expected.h'] = digest(src/'expected.h')
    inputs['c_runtime'] = digest(Path(runtime)/'runtime.json'); inputs['cxx_runtime'] = digest(Path(cxx_runtime)/'runtime.json')
    producers = {p.name:digest(p) for p in sorted((ROOT/'compiler').glob('*.py'))}
    identity = hashlib.sha256(json.dumps(dict(inputs=inputs, producers=producers), sort_keys=True).encode()).digest()[:16]
    (src/'build_id.h').write_text('static const unsigned char diagnostic_build_id[16]={' + ','.join(map(str,identity)) + '};\n')
    contexts = {f'core_{letter}':dict(fetch=[0,16,bank,0],data=[0,16,32,1024]) for letter,bank in CORE_BANK_SELECTORS}
    placement = {f'.text.core_bank_{letter}':dict(runtime_addr=0x8000,bank_context=f'core_{letter}') for letter in ('a','b')}
    image, symbols = build_fixture(work/'fixture', runtime, application=src, cxx_runtime=cxx_runtime,
        cxx_lifecycle=True,cxx_banked=True,cxx_layout=dict(load_start=0x7000,load_limit=0x8000,
            data_regions=[(0x3000,0x4000),(0x6200,0x7000),(0x8000,0xa000)],contexts=contexts,sections=placement))
    output = prepare(image, work/'fixture/build.map.json', work/'S760CORE.IMG', identity)
    metadata = dict(inputs=inputs,producers=producers,build_id=identity.hex(),image_sha256=digest(output),symbols=symbols,
                    mutation=mutation,expected=expectations(),physical_status='pending')
    (work/'package.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return output, metadata


def decode(image, *, build_id=None, allow_other_tests=False):
    report = extract(image)
    if not report['valid']: raise ValueError('invalid core journal: '+str(report))
    raw = Path(image).read_bytes()
    if build_id and raw[2052*512+20:2052*512+36].hex()!=build_id: raise ValueError('core build ID mismatch')
    cases=[]
    for r in report['records']:
        if r['phase']!=2: continue
        if not 130 <= r['test'] <= 134:
            if allow_other_tests: continue
            raise ValueError('unexpected core test')
        b=bytes.fromhex(r['payload_hex'])
        if len(b)<40 or len(b)%2: raise ValueError('invalid core payload size')
        w=list(struct.unpack('<'+'H'*(len(b)//2),b))
        if w[0]!=1 or w[3]!=0 or w[1]>80 or len(w)!=20+w[1]: raise ValueError('invalid core payload schema')
        expected=expectations()[r['test']-130]
        mismatch=[i for i,(a,e) in enumerate(zip(w[20:],expected)) if a!=e]
        if len(w[20:])!=len(expected): mismatch.append(0xfffe)
        if w[4:12]!=w[12:20]: mismatch.append(0xfffd)
        passed=not mismatch
        if r['operator']!=0 or r['automatic']!=(1 if passed else 2) or (w[2]==65535)!=passed:
            raise ValueError('guest verdict disagrees with independent core oracle')
        cases.append(dict(test=r['test'],run=r['run'],passed=passed,bad_index=w[2],mismatches=mismatch,
                          before=w[4:12],after=w[12:20],observed=w[20:]))
    runs=[]
    for run in sorted({r['run'] for r in report['records']}):
        rows=[c for c in cases if c['run']==run]
        finished=([c['test'] for c in rows]==list(range(130,135)) and all(c['passed'] for c in rows)
                  and all(a['status']=='pass' for a in report['attempts'] if a['run']==run))
        runs.append(dict(run=run,complete=finished))
    return dict(journal=report,cases=cases,runs=runs,complete=bool(runs) and all(r['complete'] for r in runs))


def execute(work, existing, *, nvram=None, controller='mouse', cancel=False, protected=False):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    image=Path(existing)/'S760CORE.IMG';meta=json.loads((Path(existing)/'package.json').read_text())
    observer=work/'core-observer.lua'
    observer.write_text((ROOT/'compiler/targets/s760/core-observer.lua').read_text()
        .replace('local cancel=false',f'local cancel={str(cancel).lower()}')
        .replace('local pointer=false',f'local pointer={str(controller=="gb6").lower()}')
        .replace('local protected=false',f'local protected={str(protected).lower()}'))
    arrays={'core_phase':1,'core_case':1,'core_count':1,'core_bad':1,'core_error':1,'core_results':80,
            'core_bank_visit':1,'core_bank_counts':2,'diag_log_stage':1,'diag_log_lba':1}
    o=run_fixture(image,meta['symbols'],work/'native',arrays=arrays,observer_extension=observer,
        environment={'S760_POINTING_DEVICE':controller},nvram_source=nvram,max_frames=12000)
    assert_initialization(o,image,work/'native')
    q=json.loads((work/'native/core-observation.json').read_text())
    assert o['core_error']==[12 if protected else 0] and o['core_phase']==[99 if protected else 98 if cancel else 6],(o,q)
    before=image.read_bytes();after=(work/'native/floppy-export.img').read_bytes()
    changed=[i for i in range(2880) if before[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    report=decode(work/'native/floppy-export.img',build_id=meta['build_id'])
    if cancel or protected:
        assert changed==[] and not report['journal']['records'] and q['starts']==[]
    else:
        assert report['cases'],'no core results'
        n=len(report['cases']);assert changed==list(range(2053,2053+2*n)),changed
        assert q['starts']==[[i,8,2053+2*i] for i in range(n)],q
        assert len(report['journal']['records'])==n*2
        assert q['results']==[c['observed'] for c in report['cases']],q
        assert len(q['states'])==2*n
        for i in range(n):
            a,b=q['states'][2*i:2*i+2]
            assert a[:2]==[i,4] and b[:2]==[i,5] and a[2:]==b[2:],('caller state changed',a,b)
        if not meta['mutation']:
            assert report['complete'] and o['core_bad']==[65535],report
            # Actual selector contexts and instruction PCs at writes inside both banks.
            assert [e[0] for e in q['banks']]==[1,2,1,2,2,1,2,1],q
            assert all(e[1]==CORE_BANK_SELECTORS[e[0]-1][1] and 0x8000<=e[2]<0x8400 for e in q['banks']),q
        else:
            assert not report['complete'] and not report['cases'][-1]['passed'],report
    result=dict(image_sha256=digest(image),build_id=meta['build_id'],rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'],
                controller=controller,cancel=cancel,protected=protected,observation=q,decoded=report,changed_sectors=changed)
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build');b.add_argument('--work',type=Path,required=True);b.add_argument('--runtime',type=Path,required=True);b.add_argument('--cxx-runtime',type=Path,required=True)
    d=sub.add_parser('extract');d.add_argument('image',type=Path);d.add_argument('--build-id')
    a=p.parse_args()
    if a.command=='build':
        image,meta=build(a.work,a.runtime,a.cxx_runtime);print(json.dumps(dict(image=str(image),sha256=meta['image_sha256'])))
    else:print(json.dumps(decode(a.image,build_id=a.build_id),indent=2))

if __name__=='__main__':main()
