"""Observe the packaged assembly example using explicitly supplied MAME and IC15."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from compiler.s760_artifacts import current


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(output, work, mame, rom):
    generation, manifest = current(output)
    image = generation/'image.img'
    work, mame, rom = (Path(p).resolve() for p in (work, mame, rom))
    if not mame.is_file() or not rom.is_file():
        raise ValueError('explicit native executable and IC15 ROM are required')
    if rom.stat().st_size != 32768:
        raise ValueError('IC15 ROM must be exactly 32768 bytes')
    mapping = json.loads((generation/'build.map.json').read_text())
    symbols = {s['name']:s['logical'] for s in mapping['symbols']}
    names = ['entry_seen','loop_seen','display_written','bss_seed_written','bss_clear_written']
    named = {name:symbols[name] for name in names}
    work.mkdir(parents=True, exist_ok=False)
    disk = work/'roms/s760/s760224.img'
    disk.parent.mkdir(parents=True)
    shutil.copyfile(image, disk)
    observer = ROOT/'compiler/targets/s760/assembly-observer.lua'
    shutil.copyfile(observer, work/'observe.lua')
    (work/'symbols.lua').write_text('return {'+','.join(f'{name}={value}' for name,value in named.items())+'}\n')
    immutable = {str(p):digest(p) for p in (mame,rom,image,observer)}
    env = {k:v for k,v in os.environ.items() if not k.startswith('S760_')}
    env.update(S760_ROM_BOOT=str(rom), S760_FLOPPY=str(disk))
    command = [str(mame),'s760','-rompath',str(work/'roms'),'-nvram_directory',str(work/'nvram'),
               '-cfg_directory',str(work/'cfg'),'-video','none','-sound','none','-skip_gameinfo',
               '-nothrottle','-autoboot_delay','0','-autoboot_script',str(work/'observe.lua'),'-str','60']
    (work/'replay.json').write_text(json.dumps(dict(command=command,cwd=str(work),
        environment={k:v for k,v in env.items() if k.startswith('S760_')},inputs=immutable,
        generation=generation.name),indent=2)+'\n')
    result = subprocess.run(command,cwd=work,env=env,capture_output=True,text=True,timeout=90)
    (work/'console.log').write_text(result.stdout+result.stderr)
    if result.returncode or '[LUA ERROR]' in result.stdout+result.stderr:
        raise ValueError('native process failed; see console.log')
    if any(digest(p)!=value for p,value in immutable.items()):
        raise ValueError('native input changed')
    observed = json.loads((work/'observed.json').read_text())
    validate(observed, image, work)
    (work/'acceptance.json').write_text(json.dumps(dict(result='passed',inputs=immutable,
        generation=generation.name,observed=observed,scope='native assembly example; physical pending'),indent=2)+'\n')
    return observed


def validate(o, image, work):
    context = [0,16,32,0,0,16,32,1024]
    assert o['handoff'] and o['handoff_context']==[1920,1936,1952,1968,1920,1008,1944,1024]
    assert (work/'loaded.bin').read_bytes()==image.read_bytes()[0x4800:0x100800]
    assert o['entry'] and o['entry_context']==context
    assert o['seed_writes']==o['clear_writes']==16
    assert o['result'][:2]==[0x7607,0x5017] and o['result'][3:]==[0xa55a,0,0xbeef,0xbeef,0]
    assert o['result'][2]==o['last_loop'] and o['sp']==0x1800
    assert o['loop_events']>=16 and o['first_loop']==1 and o['last_loop']==o['loop_events']%65536
    assert o['loop_context']==o['final_context']==context
    assert o['vdp_writes']>65536 and o['display_loop_events']==o['loop_events']
    assert (o['width'],o['height'])==(640,240)
    raw=(work/'crt.bgra').read_bytes()
    assert len(raw)==640*240*4
    for y in range(240):
        for x in range(640):
            assert raw[4*(y*640+x):4*(y*640+x)+3]==(b'\xff'*3 if x<64 and y<32 else b'\0'*3)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('output','work','mame','rom'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    run(a.output,a.work,a.mame,a.rom)
    print('Native assembly example passed')
