"""Finite organized-collection hardware campaign; no stock-device fallback."""
import hashlib
import json
import shutil
from pathlib import Path
from compiler.s760_compile import ROOT, digest
from compiler.s760_startup_probe import build_fixture
from compiler.s760_diagnostic_disk import prepare


def build(work, runtime, *, populated=False, stock=False):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    source=work/'source';source.mkdir();inputs={}
    for base,names in [(ROOT/'compiler/bsp',['basic.c','media.c','io.asm','wave.asm','console.c','console_io.asm']),
                       (ROOT/'compiler/diagnostic',['journal.c','journal.h']),
                       (ROOT/'compiler/diagnostic/collections',['populated.c' if populated else 'application.c'])]:
        for name in names:
            p=base/name;shutil.copyfile(p,source/("application.c" if name=="populated.c" else name));inputs[str(p.relative_to(ROOT))]=digest(p)
    if stock:
        if not populated:raise ValueError('stock campaign requires populated=True')
        (source/'collections_profile.h').write_text('#define S760_STOCK_COLLECTIONS 1\n')
        inputs['collections_profile']='official-api0-CD1-CD6-v1'
        app=source/'application.c'
        app.write_text(app.read_text().replace('COL2','COL4').replace('HD10 AND CD20 TO CD60','CD1 HDD CD2 TO CD6 ISO'))
    inputs['runtime']=digest(Path(runtime)/'runtime.json')
    identity=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).digest()[:16]
    (source/'build_id.h').write_text('static const unsigned char diagnostic_build_id[16]={'+','.join(map(str,identity))+'};\n')
    image,symbols=build_fixture(work/'fixture',runtime,application=source,optimization='O2',cxx_banked=True,
        cxx_layout={'load_start':0x7000,'load_limit':0x8000,'data_regions':[(0x3000,0x4000),(0x8000,0xb000)]})
    output=prepare(image,work/'fixture/build.map.json',work/('S760COL4.IMG' if stock else 'S760COL2.IMG' if populated else 'S760COL1.IMG'),identity)
    meta=dict(build_id=identity.hex(),image_sha256=digest(output),inputs=inputs,symbols=symbols,
              stock=stock,populated=populated,physical_status='pending',test=260,scope='C1-C6 automated; C7 browser and C8 power-cycle separate')
    (work/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    return output,meta


def decode(image):
    from compiler.s760_diagnostic_disk import extract
    report=extract(image)
    if not report['valid']:raise ValueError('invalid collection journal')
    cases=[]
    for record in report['records']:
        if record['test']!=260:raise ValueError('unexpected test')
        if record['phase']!=2:continue
        payload=bytes.fromhex(record['payload_hex'])
        populated=payload[:8] in (b'S76COL2\0',b'S76COL3\0',b'S76COL4\0')
        if (populated and len(payload)!=64) or (not populated and (len(payload)!=24 or payload[:8]!=b'S76COL1\0')):raise ValueError('invalid collection payload')
        values=[int.from_bytes(payload[i:i+2],'little') for i in range(8,24,2)]
        error,stage,reads,recoveries,write_error,restore_error,restored,lifecycle=values
        counts=[int.from_bytes(payload[i:i+2],"little") for i in range(24,36,2)] if populated else []
        passed=(values==[0,8,sum(counts),6,0,0,1,1] and all(0<n<100 for n in counts)) if populated else values==[0,8,12,6,0,0,1,1]
        if record['automatic']!=(1 if passed else 2):raise ValueError('collection verdict disagrees with evidence')
        snapshot = {}
        if payload[:8]==b'S76COL4\0':
            names=('entry_position','transport_stage','psns','ssts','ints','transferred_bytes','status','message')
            snapshot=dict(zip(names,(int.from_bytes(payload[i:i+2],'little') for i in range(48,64,2))))
        cases.append(dict(snapshot=snapshot,populated=populated,counts=counts,run=record['run'],passed=passed,error=error,stage=stage,reads=reads,
                          recoveries=recoveries,write_error=write_error,restore_error=restore_error,
                          restored=restored,lifecycle=lifecycle))
    return dict(valid=True,cases=cases,complete=bool(cases) and all(c['passed'] for c in cases) and all(a['status']=='pass' for a in report['attempts']))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock',action='store_true')
    parser.add_argument('--populated',action='store_true')
    parser.add_argument('--decode',type=Path)
    parser.add_argument('--work',type=Path)
    parser.add_argument('--runtime',type=Path)
    args=parser.parse_args()
    if args.decode:print(json.dumps(decode(args.decode),indent=2))
    elif args.work and args.runtime:print(build(args.work,args.runtime,populated=args.populated,stock=args.stock)[0])
    else:parser.error('use --decode IMAGE or --work NEW_DIRECTORY --runtime DIRECTORY')
