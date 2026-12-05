"""Authored mixed C/C++/assembly basic BSP acceptance through the IC15 loader."""
from pathlib import Path
import json,shutil
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup

def execute(work,runtime,*,optimization='O2',controller='mouse',mutation=None,remap=False,application=None):
    work=Path(work).resolve();source=work/'source';source.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(Path(application) if application is not None else ROOT/'compiler/examples/bsp_basic',source)
    for name in ('audio_global.c', 'basic.c', 'console.c', 'console_io.asm', 'io.asm', 'media.c', 'wave.asm'):
        shutil.copyfile(ROOT/'compiler/bsp'/name, source/name)
    app=source/'application.cpp';text=app.read_text()
    if controller=='gb6':text=text.replace('S760_MOUSE','S760_GB6')
    if mutation=='mapping':
        remap=True;p=source/'io.asm';s=p.read_text();s=s.replace('POP 0x42\n ST 0x42,0x10e[0]','POP 0x42\n LD #0x400,0x42\n ST 0x42,0x10e[0]');p.write_text(s)
    elif mutation:
        old,new={'lcd':('bytes[0]=0xf0','bytes[0]=0x0f'), 'crt':('65535,255,65535,255','0,255,65535,255'),
            'midi':('bsp_midi,0x64,1000','bsp_midi,0x65,1000'),
            'input':('record(pointer.x);','record(pointer.x+1);')}[mutation]
        assert old in text;text=text.replace(old,new)
    if remap:
        text=text.replace('bsp_expected_map=0x400','bsp_expected_map=0x20')
        text=text.replace('bsp_stage=1;','bsp_stage=1;*(volatile uint16_t *)0x10e=0x20;')
        text=text.replace('bsp_stage=4;','record(*(volatile uint16_t *)0x10e==0x20);*(volatile uint16_t *)0x10e=0x400;bsp_stage=4;')
    app.write_text(text)
    fixture=work/'fixture';image,symbols=build_fixture(fixture,runtime,application=source,optimization=optimization,cxx_irq_callback='bsp_irq',cxx_banked=True,
        cxx_layout={'code_limit':0x7000,'sections':{'.text.c_bridges':{'runtime_addr':0xcf00,'bank_context':'run'}}})
    result=run_fixture(image,symbols,fixture/'native',arrays={'bsp_results':128,'bsp_count':1,'bsp_stage':1,'bsp_expected_map':1,'__s760_bsp_write_restored':1},
        observer_extension=ROOT/'compiler/targets/s760/bsp-observer.lua',environment={'S760_IC4_MIDI_EXPERIMENT':'1','S760_POINTING_DEVICE':controller,'S760_NATIVE_VALUE_ENCODER':'1'})
    (work/'probe.json').write_text(json.dumps(dict(optimization=optimization,controller=controller,mutation=mutation,remap=remap,
        sources={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'compiler/bsp').glob('*') if p.is_file()},observer=digest(ROOT/'compiler/targets/s760/bsp-observer.lua')),indent=2)+'\n')
    return result

def assert_results(o,work):
    work=Path(work);native=work/'fixture/native';assert_startup(o,work/'fixture/generated.img',native)
    # Independent API results; unsigned target representation of signed -3.
    expected=[1,8,0,126,0,3,0,0,0,0,0,3,8,1,5,0,0,1,0,3,6,0,0]+[0]*8
    expected += [1,1,6,7,0,7,2,0,5,3,0,0,0,0,0,1,4,1,2,1,0,5,65533,1,0,0x93,0,0x40,0,0x7f,6]
    expected += [0,0,0,0,0,0,0,0,0,0,4,0,1,8,0,0,0,0,0,0,0,0,2]
    if json.loads((work/'probe.json').read_text())['remap']:expected.append(1)
    actual=o['bsp_results'][:o['bsp_count'][0]]
    assert actual==expected, ('BSP result mismatch',len(actual),len(expected),[(i,a,b) for i,(a,b) in enumerate(zip(actual,expected)) if a!=b],actual)
    p=json.loads((native/'peripherals.json').read_text())
    assert p['mapping_restores']>1000 and p['bad_mapping_restores']==0, 'BSP MMIO transaction mapping restore failed'
    assert p['serial']==[0x90,0x3c,0x64], 'BSP MIDI wire bytes differ'
    assert all(b-a>=0.00028 for a,b in zip(p['serial_time'],p['serial_time'][1:])), 'BSP serial frame timing'
    assert p['stage_trace']==[1,2,3,4] and p['initial_frame']
    assert (p['lcd_width'],p['lcd_height'],p['crt_width'],p['crt_height'])==(160,64,640,240)
    for name,w,h,pattern in [('lcd-initial',160,64,lambda x,y:x<32 and y<8),('lcd-final',160,64,lambda x,y:8<=x<12 and y==1),('crt-initial',640,240,lambda x,y:x<64 and y<32),('crt-final',640,240,lambda x,y:x<64 and y<32)]:
        raw=(native/(name+'.bgra')).read_bytes();assert len(raw)==w*h*4
        # Native LCD uses palette index1 white and0 black, just like this CRT pattern.
        for y in range(h):
            for x in range(w):
                want=b'\xff\xff\xff' if pattern(x,y) else b'\0\0\0'
                assert raw[(y*w+x)*4:(y*w+x)*4+3]==want, f'BSP {name} pixel mismatch {x},{y}'
