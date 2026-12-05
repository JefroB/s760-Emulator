"""Loopback-only completion probe with independently logged guard/tone results."""
import json
from pathlib import Path
from compiler.s760_compile import ROOT
from compiler import s760_audio_diagnostic as audio
from compiler.s760_failures_probe import application


def build(work,runtime,profile,mutation=None):
    image,meta=audio.build(work,runtime,mutation=mutation,board_profile=profile,
        application_transform=lambda s:application(s,include_dma=False))
    target=image.with_name('S760DUP1.IMG');image.rename(target)
    meta.update(image_name=target.name,groups=['duplex guard/ownership and raw PCM'],summary_schema=4,
                duplex_settle_us=3000000,pending=['separate physical guard acceptance'],physical_status='pending')
    (Path(work)/'package.json').write_text(json.dumps(meta,indent=2)+'\n');return target,meta


def execute(work,existing,scenario='normal',gb6=True):
    from compiler import s760_startup_probe as startup
    from tests.toolchain.test_console_sdk import eeprom
    work=Path(work);work.parent.mkdir(parents=True,exist_ok=True)
    old=startup.ROM;options={}
    try:
        if gb6:
            startup.ROM=ROOT/'temp/work/diag25-gb6-rom-check/IC15-GB6.BIN'
            options['nvram']=eeprom(work.with_suffix('.eeprom'),3)
        result=audio.execute(work,existing,scenario,controller='gb6' if gb6 else 'mouse',**options)
    finally:startup.ROM=old
    records=result['decoded']['journal']['records']
    if scenario not in ('cancel','protected'):
        assert [r['test'] for r in records if r['phase']==2]==list(range(160,165))
        summary=result['decoded']['runs'][0]['summary'];assert len(summary)==56 and summary[0]==4
        if scenario=='normal':assert summary[53:56]==[0,16,32] or summary[53:56] in ([0,15,31],[0,16,31],[0,15,32])
    return result
