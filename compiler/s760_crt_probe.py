"""Exact CRT pattern bytes, preserved inherited font and external-input logging."""
import json
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_diagnostic_build import build
from compiler.s760_diagnostic_disk import extract
from compiler.s760_startup_probe import run_fixture,assert_initialization

def graphics(pattern):
    raw=bytearray()
    # Independent pixel raster; the guest generates paired words by cell.
    for y in range(200):
        for cell in range(40):
            channels=[0,0,0]
            for bit in range(8):
                x=cell*8+bit;c=0
                if pattern==2 and 40<=y<160:c=[7,3,6,2,5,1,4,0][x//40]
                if pattern==3 and 32<=y<168:
                    c=7 if (x in (8,160,311) or y in (32,100,167) or (8<x<311 and ((x//16+y//16)&1))) else 0
                if pattern==4 and 40<=y<160 and 8<=x<312:
                    lit=(x%2==0) if x<160 else bool(y%2)
                    if y>=120:lit=(x+y)%2==1
                    c=7 if lit else 0
                for ch in range(3):
                    if c&(1<<ch):channels[ch]|=0x80>>bit
            raw.extend(channels+[255])
    return bytes(raw)

def hires_graphics():
    raw=bytearray()
    for y in range(200):
        for cell in range(80):
            mask=0
            for bit in range(8):
                x=cell*8+bit
                lit=x in (0,639) or y in (0,32,168,199)
                if not lit and 24<=y<32:lit=x%80==0
                if not lit and 32<y<168:
                    lit=((x%2==0) if x<320 else ((x//2)%2==0)) if y<100 else (((x+y)%2==1) if x<320 else ((x//2+y//2)%2==1))
                if lit:mask|=0x80>>bit
            raw.extend([mask,mask,mask,255])
    return bytes(raw)

def execute(work,runtime,mutation=None,existing=None,try_hires=True):
    work=Path(work);work.mkdir(parents=True,exist_ok=False)
    if existing:
        base=Path(existing);image=base/'S760DIAG.IMG';m=json.loads((base/'package.json').read_text())
    else:image,m=build(work/'build',runtime,profile='crt',crt_mutation=mutation)
    arrays={k:1 for k in ['crt_test_active','crt_case','crt_ui_phase','crt_ui_selection','crt_error','crt_stage','crt_bad_address','crt_expected','crt_actual']}
    observer=ROOT/'compiler/diagnostic/crt_observer.lua'
    if not try_hires:
        observer=work/'skip-hires.lua';observer.write_text((ROOT/'compiler/diagnostic/crt_observer.lua').read_text().replace('local allow_hires=true','local allow_hires=false'))
    o=run_fixture(image,m['symbols'],work/'native',arrays=arrays,observer_extension=observer,environment={'S760_POINTING_DEVICE':'gb6','S760_NATIVE_VALUE_ENCODER':'1'},max_frames=12000)
    assert_initialization(o,image,work/'native');assert o['crt_ui_phase']==[5],o
    native=work/'native';q=json.loads((native/'crt-protocol.json').read_text())
    if mutation=='unpaced':assert q['violations']>0,'unpaced writes escaped independent oracle'
    else:assert q['violations']==0,q
    inherited=(native/'inherited.vram').read_bytes()[:4096];assert any(inherited)
    pattern_results=[]
    for i in range(1,5):
        raw=(native/f'pattern{i}.vram').read_bytes();assert raw[:4096]==inherited,'inherited font changed'
        match=raw[0x1800:0x9500]==graphics(i)
        assert match==(mutation!='busy' and not(mutation=='color' and i==2)),(i,mutation)
        if mutation not in ('busy',) and not(mutation=='color' and i==2):
            matrix=raw[0x1000:0x1800];assert matrix[0]==ord('-') and matrix[1]==0xf0
            dialog=(native/f'dialog{i}.vram').read_bytes()[0x1000:0x1800]
            text=bytes(dialog[::2]);assert b'CONFIRM YOUR ANSWER' in text and b'CONFIRM' in text
        pattern_results.append(dict(case=i,expected_graphics_match=match))
    report=extract(native/'floppy-export.img');assert report['valid'],report
    expected=(['fail']*5 if mutation=='busy' else ['pass','fail','pass','pass','pass'] if mutation=='color' else ['pass']*5)
    if not try_hires:expected[-1]='not-tested'
    assert [a['status'] for a in report['attempts']]==expected,report
    assert [a['test'] for a in report['attempts']]==[90,91,92,93,94]
    if mutation!='busy' and try_hires:
        high=(native/'hires.vram').read_bytes();assert high[0x1800:0x11200]==hires_graphics()
        assert high[:4096]==inherited
        payload=bytes.fromhex([r for r in report['records'] if r['test']==94 and r['phase']==2][0]['payload_hex'])
        words=[int.from_bytes(payload[i:i+2],'little') for i in range(0,8,2)]
        assert words[0:2]==[1,0] and words[2] in (0xf8,0xfc) and words[3]==((words[2]&0x3c)|0x42),words
        assert q['mode_writes']==[words[3],words[2]] and q['inherited_mode']==words[2],q
    if not try_hires:assert q['mode_writes']==[],q
    before=image.read_bytes();after=(native/'floppy-export.img').read_bytes();assert before[:2053*512]==after[:2053*512] and before[2063*512:]==after[2063*512:]
    result=dict(image_sha256=digest(image),mutation=mutation,try_hires=try_hires,protocol=q,patterns=pattern_results,extraction=report,rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'])
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return image,m,result
