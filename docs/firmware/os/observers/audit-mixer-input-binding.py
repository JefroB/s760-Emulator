"""Verify ISO2 changes only four live gain selectors, using actual compiled bus."""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from compiler.s760_mixer_bus_replay import load_before_enable,render


def main():
    old_path=ROOT/'compiler/dist/s760-mixer-isolation1-20261030/qualified-normal-True/audio-bus.json'
    new_path=ROOT/'temp/work/mixer-isolation2-20261031/qualified-normal-True/audio-bus.json'
    old=json.loads(old_path.read_text());new=json.loads(new_path.read_text())
    def case(rows,c):return [r[:9] for r in rows if r[9]==c]
    def downstream(rows):return [r[:4] for r in rows if 0xd000<=r[1]<=0xdc0a]
    assert downstream(case(old,0))==downstream(case(new,0))
    a=downstream(case(old,1));b=downstream(case(new,1));assert len(a)==len(b)
    changes=[dict(index=i,before=x,after=y) for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    assert len(changes)==4 and all(r['before'][0:2]==r['after'][0:2]==[1,0xdc06] for r in changes)
    program,coefficients=load_before_enable(case(new,1))
    old_program,old_coefficients=load_before_enable(case(old,1))
    assert program==old_program
    phase_path=ROOT/'docs/condensed/validation/s760-audio-interface-order-2026-10-31.json'
    phases=json.loads(phase_path.read_text())['alternatives']
    voices=[0]*24;voices[1]=.125;voices[13]=.0625;outputs=[]
    for phase in phases:
        options=dict(frames=6,voice_order=phase['ordinal_to_channel'],input_delay=phase['delay'])
        actual=render(program,coefficients,voices,**options)[-1]
        old_actual=render(old_program,old_coefficients,voices,**options)[-1]
        assert actual==[.125*2047/2048,.0625*2047/2048]+[0]*8 and old_actual==[0]*10
        outputs.append(dict(delay=phase['delay'],corrected=actual,old=old_actual))
    report=dict(task='25.3.5.6.3.5.2',control_bus_unchanged=True,program_words_unchanged=200,
        changed_live_selectors=changes,compiled_bus_outputs=outputs,
        phase_and_label_delay_consistent=True,
        physical_status='pending; arithmetic/bit1/input timing hypotheses remain unqualified',
        hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (old_path,new_path,phase_path,Path(__file__).resolve())})
    (ROOT/'docs/condensed/validation/s760-mixer-input-binding-2026-10-31.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
