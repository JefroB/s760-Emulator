"""Public SDK console: boot configuration, real input, planes and journal."""
import hashlib,json,shutil
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_initialization
from compiler.s760_diagnostic_disk import prepare,extract


def build(work,runtime,source=None,mutation=None):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    src=work/'source';src.mkdir();inputs={}
    paths=list((ROOT/'compiler/bsp').glob('*.c'))+list((ROOT/'compiler/bsp').glob('*.asm'))
    paths += [(Path(source) if source else ROOT/'compiler/examples/console_sdk')/n for n in ('application.c','cpp_client.cpp')]
    paths += [ROOT/'compiler/diagnostic'/n for n in ('journal.c','journal.h','dialog.c','dialog.h')]
    for p in paths:
        inputs[p.name]=digest(p);shutil.copyfile(p,src/p.name)
    if mutation:
        if mutation not in ('busy','font','text','boot','restore','early'):raise ValueError('unknown mutation')
        if mutation in ('busy','restore'):
            p=src/'console_io.asm';p.write_text(p.read_text().replace('.equ SDK_CONSOLE_'+('BUSY' if mutation=='busy' else 'BAD_RESTORE')+',0','.equ SDK_CONSOLE_'+('BUSY' if mutation=='busy' else 'BAD_RESTORE')+',1'))
        elif mutation=='boot':
            p=src/'io.asm';p.write_text(p.read_text().replace('sdk_boot_mouse:\n CLR 0x20','sdk_boot_mouse:\n LD #1,0x20'))
        else:
            p=src/'console.c';s=p.read_text()
            if mutation=='early':s=s.replace(' int e;\n for(unsigned i=0;i<128;', ' int e;packet[0]=0xf041;upload(0x800,packet,1);\n for(unsigned i=0;i<128;',1)
            elif mutation=='text':s=s.replace('0xf000|(i<n?', '0xe000|(i<n?')
            else:s=s.replace('upload(0x800+row*40,packet,40)','upload(row*40,packet,40)').replace('if(policy==S760_CONSOLE_BATCH)', 'if(0)')
            p.write_text(s)
        inputs['mutation']=mutation
    inputs['runtime.json']=digest(Path(runtime)/'runtime.json')
    identity=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).digest()[:16]
    (src/'build_id.h').write_text('static const unsigned char diagnostic_build_id[16]={'+','.join(map(str,identity))+'};\n')
    image,symbols=build_fixture(work/'fixture',runtime,application=src,cxx_banked=True,
        cxx_layout={'load_start':0x7000,'load_limit':0x8000,'data_regions':[(0x3000,0x4000),(0x6200,0x7000)]})
    output=prepare(image,work/'fixture/build.map.json',work/'S760UI1.IMG',identity)
    m=dict(inputs=inputs,build_id=identity.hex(),image_sha256=digest(output),symbols=symbols,scope='SDK console physical qualification pending')
    (work/'package.json').write_text(json.dumps(m,indent=2)+'\n');return output,m


def execute(work,runtime,*,nvram=None,controller='mouse',source=None,existing=None,mutation=None,straps='00',answer_mode='pass'):
    if answer_mode not in ('pass','fail','not-tested','retry-cancel'):raise ValueError('invalid observation mode')
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    if existing:
        image=Path(existing)/'S760UI1.IMG';m=json.loads((Path(existing)/'package.json').read_text())
    else:image,m=build(work/'build',runtime,source,mutation)
    observer=work/'console-observer.lua'
    observer.write_text((ROOT/'compiler/targets/s760/console-observer.lua').read_text().replace("local answer_mode='pass'", "local answer_mode="+repr(answer_mode)))
    o=run_fixture(image,m['symbols'],work/'native',arrays={'console_phase':1,'console_step':1,'console_error':1,'console_mode':1,'console_crt':1,'console_checks':8,'console_ui':1,'console_selection':1,'__s760_console_mapped':1,'__s760_console_restored':1},
        observer_extension=observer,environment={'S760_POINTING_DEVICE':controller,'S760_NATIVE_VALUE_ENCODER':'1','S760_F00A':straps},nvram_source=nvram,max_frames=12000)
    assert_initialization(o,image,work/'native')
    q=json.loads((work/'native/console-protocol.json').read_text())
    assert o['console_phase']==[6] and o['console_error']==[0],(o['console_phase'],o['console_error'],q)
    assert o['console_checks']==[1]*8,o['console_checks']
    if nvram:
        boot=Path(nvram).read_bytes()
        if boot[0]==2 and boot[8] in (0,1,3):
            expected=2 if straps!='00' else {0:2,1:0,3:1}[boot[8]]
            assert o['console_mode']==[expected],('console boot selection differs',o['console_mode'],expected)
    assert q['violations']==0 and q['restore_errors']==0 and q['startup_text_errors']==0,q
    if o['console_crt']==[1]:
        font=(work/'native/inherited.vram').read_bytes()[:4096]
        for phase in (1,3,6):
            raw=(work/f'native/phase{phase}.vram').read_bytes()
            assert raw[:4096]==font,'console font changed'
            assert raw[0x1800:0x9500]==bytes([0,0,0,255])*8000,'console graphics plane differs'
            def line(row):
                a=(0x800+(3+row*2)*40+7)*2;return raw[a:a+52]
            if phase==3:
                for row,text in ((0,'S760 SDK CHECKED DISPLAY'),(1,'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),(2,'0123456789'),(3,'OK')):
                    expected=b''.join(bytes([c,0xf0]) for c in text.ljust(26).encode())
                    assert line(row)==expected,('console row differs',row)
        assert q['batch_blocks']>0 and q['checked_writes']>0,q
    pixels=(work/'native/phase3-lcd.bgra').read_bytes()
    assert len(pixels)==160*64*4
    # Independent raster oracle for the shortened OK line, including erased tail.
    letters=((14,17,17,17,17,17,14),(17,18,20,24,20,18,17))
    for y in range(8):
        for x in range(160):
            lit=x<12 and x%6<5 and y<7 and (letters[x//6][y] & (16>>(x%6)))
            want=bytes([255,255,255]) if lit else bytes(3)
            assert pixels[((24+y)*160+x)*4:((24+y)*160+x)*4+3]==want,('console LCD pixel mismatch',x,y)
    report=extract(work/'native/floppy-export.img');assert report['valid'],report
    record=[r for r in report['records'] if r['phase']==2];assert len(record)==1 and record[0]['test']==120
    manual={'fail':2,'not-tested':3}.get(answer_mode,1)
    assert record[0]['automatic']==1 and record[0]['operator']==manual,record
    payload=bytes.fromhex(record[0]['payload_hex']);assert len(payload)==24 and payload[0:2]==bytes([1,manual]) and payload[8]==1 and payload[11:19]==bytes([1]*8),payload
    assert int.from_bytes(payload[20:24],'little')==(1 if answer_mode=='retry-cancel' else 0),payload
    if answer_mode=='retry-cancel':assert q['cancel_sent'] and q['retry_seen'],q
    if o['console_crt']==[1]:assert payload[2:8]==bytes([1]*6),payload
    before=image.read_bytes();after=(work/'native/floppy-export.img').read_bytes()
    changed=[i for i in range(2880) if before[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    assert changed==[2053,2054],changed
    result=dict(image_sha256=digest(image),build_id=m['build_id'],controller=o['console_mode'][0],crt=o['console_crt'][0],protocol=q,extraction=report,changed_sectors=changed,rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'])
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return image,m,result
