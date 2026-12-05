"""Build and observe installed authored examples; external prerequisites are explicit."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('example',choices=['c-packets','c-irq','cxx-headers','cxx-comdat','mixed-banked','bsp-mouse','bsp-gb6','media-9','media-18','wave-sdk','console-sdk'])
    for name in ('work','runtime','cxx-runtime','mame','rom'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source',type=Path,help='copied application template directory')
    p.add_argument('--nvram',type=Path,help='optional persisted 128-byte IC15 EEPROM input for console-sdk')
    p.add_argument('--pointing-device',choices=['mouse','gb6'],default='mouse')
    a=p.parse_args(argv)
    for name in ('mame','rom'):
        value=getattr(a,name).resolve()
        if not value.is_file():p.error('missing explicit '+name+': '+str(value))
        os.environ['S760_MAME_EXE' if name=='mame' else 'S760_IC15_ROM']=str(value)
    if a.rom.stat().st_size!=32768:p.error('IC15 ROM must be 32768 bytes')
    work=a.work.resolve();runtime=a.runtime.resolve();cpp=a.cxx_runtime.resolve()
    if work.exists():p.error('work directory must not exist')
    if a.example=='c-packets':
        from compiler.s760_c_probe import execute
        execute(work,runtime,application='packets',source=a.source)
    elif a.example=='c-irq':
        from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup
        image,symbols=build_fixture(work,runtime,mode='irq')
        observed=run_fixture(image,symbols,work/'native')
        assert_startup(observed,image,work/'native',mode='irq')
    elif a.example=='cxx-headers':
        from compiler.s760_cxx_runtime_probe import execute
        execute(work,runtime,cpp,application='headers',source=a.source)
    elif a.example in ('cxx-comdat','mixed-banked'):
        from compiler.s760_cxx_unwind_probe import execute
        execute(work,runtime,cpp,application='comdat' if a.example=='cxx-comdat' else 'mixed',source=a.source)
    elif a.example.startswith('bsp-'):
        from compiler.s760_bsp_probe import execute,assert_results
        observed=execute(work,runtime,controller=a.example[4:],application=a.source)
        assert_results(observed,work)
    elif a.example=='console-sdk':
        from compiler.s760_console_probe import execute
        execute(work,runtime,source=a.source,nvram=a.nvram,controller=a.pointing_device)
    elif a.example=='wave-sdk':
        from compiler.s760_overlay_probe import execute
        execute(work,runtime,sdk_wave=True,sdk_source=a.source)
    else:
        from compiler.s760_media_probe import execute,assert_results
        observed=execute(work,runtime,sectors=int(a.example[6:]),application=a.source)
        assert_results(observed,work)
    # These builders use explicit board placement/stack/IRQ budgets. Add an
    # aggregate package budget and publish acceptance only after both checks.
    maps=list(work.rglob('build.map.json'))
    if len(maps)!=1:raise ValueError('expected one final linked map')
    mapping=json.loads(maps[0].read_text())
    initialized=sum(s['initialized'] for s in mapping['sections'])
    zero_fill=sum(s['zero_fill'] for s in mapping['sections'])
    if initialized>0xfc000 or zero_fill>8192:raise ValueError('SDK example aggregate memory budget exceeded')
    (work/'sdk-example.json').write_text(json.dumps(dict(example=a.example,result='passed',
        initialized=initialized,zero_fill=zero_fill,initialized_budget=0xfc000,zero_fill_budget=8192,
        scope='installed native example; physical pending',sdk_manifest=str(ROOT/'sdk-manifest.json')),indent=2)+'\n')
    print('Installed native example passed:',a.example)


if __name__=='__main__':main()
