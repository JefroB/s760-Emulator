"""Native journal and dialog-state bring-up; not a hardware qualification claim."""
from pathlib import Path
import shutil
from compiler.s760_compile import ROOT
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup
from compiler.s760_diagnostic_disk import prepare,extract


def execute(work,runtime,variant='normal'):
    if variant not in ('normal','read-only','corrupt','full'):raise ValueError('unknown diagnostic variant')
    work=Path(work);source=work/'source';source.mkdir(parents=True)
    for name in ('journal.c','journal.h','dialog.c','dialog.h','acceptance.c'):
        shutil.copyfile(ROOT/'compiler/diagnostic'/name,source/name)
    for name in ('basic.c','media.c','io.asm','wave.asm'):
        shutil.copyfile(ROOT/'compiler/bsp'/name,source/name)
    image,symbols=build_fixture(work/'fixture',runtime,application=source,cxx_banked=True)
    disk=prepare(image,work/'fixture/build.map.json',work/'diagnostic.img',bytes(range(16)))
    if variant in ('corrupt','full'):
        import struct,zlib
        raw=bytearray(disk.read_bytes())
        for i in range(795 if variant=='full' else 1):
            b=bytearray(512);b[:8]=b'S76LOG1\0'
            struct.pack_into('<IIHHBBBBH',b,8,i+1,1,i+1,1,1,0,0,1,0)
            b[26:42]=bytes(range(16));struct.pack_into('<I',b,508,zlib.crc32(b[:508]))
            if variant=='corrupt':b[100]=1
            raw[(2053+i)*512:(2054+i)*512]=b
        disk.write_bytes(raw)
    observer=work/'acceptance.lua';lua=(ROOT/'compiler/diagnostic/acceptance.lua').read_text()
    if variant=='read-only':lua=lua.replace('field(1):set_value(1)','field(1):set_value(1);m.ioport.ports[\':NATIVE_MEDIA\']:field(0x20):set_value(1)')
    observer.write_text(lua)
    observed=run_fixture(disk,symbols,work/'native',arrays={'diag_results':48,'diag_count':1,'diag_stage':1},observer_extension=observer,max_frames=12000)
    assert_startup(observed,disk,work/'native')
    expected=[0,0,0,0,1,0,1,0,3,0,0,0,0,1,22,0,22,0,0,0]
    if variant=='read-only':expected[15:19]=[12,22,22,22]
    if variant=='corrupt':expected[12:19]=[20,0,22,22,22,22,22]
    if variant=='full':expected[13:19]=[2,22,21,21,22,21]
    assert observed['diag_count']==[len(expected)],observed
    assert observed['diag_results'][:len(expected)]==expected,observed['diag_results']
    exported=work/'native/floppy-export.img'
    if variant!='normal':
        assert exported.read_bytes()==disk.read_bytes(),'negative control changed disk'
        return {'variant':variant,'unchanged':True,'results':expected}
    result=extract(exported)
    assert result['valid'] and [v['status'] for v in result['attempts']]==['fail','unfinished'],result
    before=disk.read_bytes();after=exported.read_bytes()
    assert before[:2053*512]==after[:2053*512] and before[2056*512:]==after[2056*512:]
    return result
