"""Build a new, isolated GB-6/LCD/MIDI diagnostic bring-up package."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture
from compiler.s760_diagnostic_disk import prepare


def build(work,runtime,*,profile='bringup',crt_mutation=None,overlay_mutation=None,sdk_wave=False,sdk_source=None):
    if sdk_wave and profile!='overlay':raise ValueError('SDK wave requires overlay profile')
    if overlay_mutation not in (None,'corrupt','result','log','corrupt-log','close','wave-write-timeout','skip-dummy','skip-init','selector-churn','skip-ras'):raise ValueError('unknown overlay mutation')
    if overlay_mutation and profile!='overlay':raise ValueError('overlay mutation requires overlay profile')
    if profile not in ('bringup','crt','crt-bench','overlay'):raise ValueError('unknown diagnostic profile')
    if crt_mutation not in (None,'unpaced','busy','color','restore','timing'):raise ValueError('unknown CRT negative control')
    if crt_mutation in ('restore','timing') and profile!='crt-bench':raise ValueError('benchmark mutation requires benchmark profile')
    if crt_mutation and profile not in ('crt','crt-bench'):raise ValueError('CRT mutation requires CRT profile')
    work=Path(work).resolve()
    # Exact fresh directory protects all existing images, including firmware.
    work.mkdir(parents=True,exist_ok=False)
    source=work/'source';source.mkdir()
    inputs={}
    names=['application.c','journal.c','journal.h','dialog.c','dialog.h','display.c','display.h']
    if profile in ('crt','crt-bench'):names=['crt_application.c' if profile=='crt' else 'crt_bench_application.c','crt.c','crt.h','crt_timing.h','crt_boot_mode.asm','crt_fast_io.asm']+names[1:]
    if profile=='overlay':names=['overlay_application.c','overlay_wave.c','overlay_wave.asm','overlay_word.asm','overlay_init.asm','crt.c','crt.h','crt_timing.h','crt_boot_mode.asm','crt_fast_io.asm','journal.c','journal.h','display.c','display.h']
    for name in names:
        if sdk_wave and name in ('overlay_wave.c','overlay_wave.asm','overlay_word.asm','overlay_init.asm'):continue
        path=ROOT/'compiler/diagnostic'/name
        inputs[str(path.relative_to(ROOT))]=digest(path)
        shutil.copyfile(path,source/name)
    if sdk_wave:
        path=source/'overlay_application.c';path.write_text('#define OVERLAY_SDK\n'+path.read_text())
        for name in ('client.c','cpp_client.cpp'):
            path=(Path(sdk_source) if sdk_source else ROOT/'compiler/examples/wave_sdk')/name
            inputs['sdk_client/'+name]=digest(path);shutil.copyfile(path,source/name)
    if profile=='overlay':
        if overlay_mutation and overlay_mutation not in ('wave-write-timeout','skip-dummy','selector-churn','skip-ras'):
            path=source/'overlay_application.c';path.write_text('#define '+{'corrupt':'OVERLAY_CORRUPT','result':'OVERLAY_BAD_RESULT','log':'OVERLAY_LOG_FAIL','close':'OVERLAY_CLOSE_FAIL','skip-init':'OVERLAY_SKIP_INIT','corrupt-log':'OVERLAY_CORRUPT\n#define OVERLAY_LOG_FAIL'}[overlay_mutation]+'\n'+path.read_text());inputs['overlay_negative_control']=overlay_mutation
        if not sdk_wave and overlay_mutation=='skip-dummy':
            path=source/'overlay_word.asm';path.write_text(path.read_text().replace('.equ OVERLAY_SKIP_DUMMY,0','.equ OVERLAY_SKIP_DUMMY,1'));inputs['overlay_negative_control']=overlay_mutation
        if not sdk_wave and overlay_mutation=='wave-write-timeout':
            path=source/'overlay_word.asm';path.write_text(path.read_text().replace('.equ OVERLAY_WAVE_WRITE_TIMEOUT,0','.equ OVERLAY_WAVE_WRITE_TIMEOUT,1'));inputs['overlay_negative_control']=overlay_mutation
        if not sdk_wave and overlay_mutation=='selector-churn':
            path=source/'overlay_word.asm';path.write_text(path.read_text().replace('.equ OVERLAY_SELECTOR_CHURN,0','.equ OVERLAY_SELECTOR_CHURN,1'));inputs['overlay_negative_control']=overlay_mutation
        if not sdk_wave and overlay_mutation=='skip-ras':
            path=source/'overlay_init.asm';path.write_text(path.read_text().replace('.equ OVERLAY_SKIP_RAS,0','.equ OVERLAY_SKIP_RAS,1'));inputs['overlay_negative_control']=overlay_mutation
        from types import SimpleNamespace as N
        from compiler.s760_compile import compile_source
        from compiler.mcs96_assembler import Assembler,RelocKind
        from compiler.mcs96_linker import Linker
        path=ROOT/'compiler/diagnostic/overlay_payload.c';inputs[str(path.relative_to(ROOT))]=digest(path)
        compiled=compile_source(path,work/'payload-compile',optimization='O2')
        # Strip only the standalone ABI identity data; executable code is unchanged.
        asm=compiled.assembly.read_text().split('.section .s760.abi.')[0]
        module=Assembler().assemble_text(asm,source_name='compiled-overlay.asm')
        assert all(r.kind in (RelocKind.REL8,RelocKind.REL16) for r in module.relocations),'overlay is not position independent'
        for n in list(module.sections):
            if not module.sections[n].location_counter:del module.sections[n]
        linked=Linker().link([module],N(sections=[N(name=n,runtime_addr=0x2080,bank=0,kind='code') for n in module.sections]))
        assert len(linked.placed)==1
        blob=linked.placed[0].bytes;assert 0<len(blob)<=64 and len(blob)%2==0
        (work/'overlay-payload.bin').write_bytes(blob)
        (source/'overlay_bytes.h').write_text('static const unsigned char overlay_bytes[]={'+','.join(map(str,blob))+'};\n')
    if crt_mutation:
        if crt_mutation in ('unpaced','busy','color'):
            path=source/'crt.c';path.write_text('#define '+{'unpaced':'CRT_UNPACED','busy':'CRT_FORCE_BUSY','color':'CRT_BAD_COLOR'}[crt_mutation]+'\n'+path.read_text())
        inputs['CRT_negative_control']=crt_mutation
        if crt_mutation=='busy':
            path=source/'crt_fast_io.asm';path.write_text(path.read_text().replace('.equ CRT_BUSY,0','.equ CRT_BUSY,1'))
        if crt_mutation=='unpaced':
            path=source/'crt.c';path.write_text(path.read_text().replace('static unsigned batch_enabled=1','static unsigned batch_enabled=0'))
        if crt_mutation=='restore':
            path=source/'crt_fast_io.asm';path.write_text(path.read_text().replace('.equ CRT_BAD_RESTORE,0','.equ CRT_BAD_RESTORE,1'))
        if crt_mutation=='timing':
            path=source/'crt_bench_application.c';path.write_text(path.read_text().replace('times[which]=diag_crt_clock_stop();','times[which]=diag_crt_clock_stop()/2;'))
    for name in ['basic.c','media.c','io.asm','wave.asm']:
        path=ROOT/'compiler/bsp'/name
        inputs[str(path.relative_to(ROOT))]=digest(path)
        shutil.copyfile(path,source/name)
    if sdk_wave and overlay_mutation:
        inputs['sdk_negative_control']=overlay_mutation
        if overlay_mutation=='skip-init':
            p=source/'media.c';p.write_text(p.read_text().replace('e=__s760_wave_init();','e=0;'))
        if overlay_mutation in ('skip-dummy','selector-churn','skip-ras','wave-write-timeout'):
            p=source/'wave.asm';s=p.read_text()
            if overlay_mutation=='skip-dummy':s=s.replace('sdk_word_begin_read:\n LD 0xc00a[0],0x4c','sdk_word_begin_read:\n NOP')
            elif overlay_mutation=='selector-churn':s=s.replace('sdk_word_begin_wait:', 'sdk_word_begin_wait:\n ST 0x56,0x10e[0]') # replaced below with same mapped selector
            elif overlay_mutation=='skip-ras':s=s.replace(' STB 0x42,0xf000[0]',' NOP')
            elif overlay_mutation=='wave-write-timeout':s=s.replace(' ST 0x56,__s760_wave_stage[0]\n CMP #0,0x40', ' ST 0x56,__s760_wave_stage[0]\n CMP #0,0x40\n JE sdk_not_timeout\n LD #7,0x20\n LJMP sdk_word_return\nsdk_not_timeout:\n CMP #0,0x40',1)
            if overlay_mutation=='selector-churn':s=s.replace('sdk_word_begin_wait:\n ST 0x56,0x10e[0]', 'sdk_word_begin_wait:\n LD #0x400,0x56\n ST 0x56,0x10e[0]')
            p.write_text(s)
    inputs['runtime.json']=digest(Path(runtime)/'runtime.json')
    identity=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).digest()[:16]
    (source/'build_id.h').write_text('static const unsigned char diagnostic_build_id[16]={'+','.join(map(str,identity))+'};\n')
    image,symbols=build_fixture(work/'fixture',runtime,application=source,cxx_banked=True,cxx_layout={'load_start':0x7000,'load_limit':0x8000,'data_regions':[(0x3400,0x4000),(0x6200,0x7000),(0x8000,0xc000)]})
    output=prepare(image,work/'fixture/build.map.json',work/'S760DIAG.IMG',identity)
    manifest=dict(schema_version=1,stage='bring-up; physical qualification pending',
                  image_sha256=digest(output),build_id=identity.hex(),inputs=inputs,
                  implemented=['journal','GB-6 guided input','LCD observation','MIDI loopback'],
                  pending=['CRT','panel matrix','RAM and banking','IRQ','language matrix','SCSI','wave RAM and DMA','audio playback and sampling','physical persistence'],
                  symbols=symbols)
    manifest.update(profile=profile,crt_mutation=crt_mutation,sdk_wave=sdk_wave)
    if profile in ('crt','crt-bench'):
        manifest['implemented']=['journal','paced CRT text/graphics/readback','CRT/LCD confirmation dialogs']
        manifest['pending']=['physical qualification of this exact image','remaining full subsystem matrix']
    if profile=='crt-bench':
        manifest['implemented']=['bounded CRT batching','scalar/batch control','raw Timer1 upload/readback timings','full-buffer and partial-update throughput','journalled measurements','CRT/LCD decimal results']
    if profile=='overlay':
        manifest['implemented']=['small compiled wave-RAM overlay','copy-back equality before execution','four input signatures','scratch restoration and adjacent guards','journal and CRT/LCD results']
        manifest['pending']=['physical overlay qualification','capacity/aliasing','16MiB split','direct wave execution','concurrent playback']
        manifest['overlay_mutation']=overlay_mutation
    (work/'package.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    return output,manifest


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',required=True,type=Path);p.add_argument('--runtime',required=True,type=Path)
    args=p.parse_args();image,_=build(args.work,args.runtime);print(image)


if __name__=='__main__':main()
