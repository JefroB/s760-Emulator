"""Reduce unchanged-OS Sampling/MIDI traces without compiler imports."""
import csv,hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def summarize(name,adc):
    work=ROOT/'temp/work'/name;native=work/'native'
    provenance=json.loads((work/'provenance.json').read_text())
    assert provenance['firmware_unchanged'] and not provenance['guest_state_forcing']
    for path,expected in provenance['inputs'].items():assert sha(ROOT/path)==expected,path
    rows=list(csv.DictReader((native/'downstream.tsv').open(),delimiter='\t'))
    events=json.loads((native/'duplex-events.json').read_text());stages=[]
    for i,event in enumerate(events):
        end=events[i+1]['seconds'] if i+1<len(events) else 1e9
        selected=[r for r in rows if event['seconds']<=float(r['seconds'])<end]
        controls=[];slot=None;low=0
        for r in selected:
            a=int(r['physical'],16)-0x100000;v=int(r['data'],16)
            if 0x200<=a<0x400:slot=(a-0x200)//16
            elif a==0x10:low=v
            elif a==0x12:controls.append(dict(slot=slot,mode=v>>12,position=((v<<16)|low)&0x7ffffff,fetch=r['fetch'],pc=r['pc']))
        enables=[dict(seconds=float(r['seconds']),address=r['physical'],value=int(r['data'],16),pc=r['pc']) for r in selected if r['physical'] in ('100000','100002') and r['fetch']=='0074']
        stages.append(dict(stage=event['stage'],bus_rows=len(selected),controls=controls,record_enables=enables))
    by_name={s['stage']:s for s in stages}
    assert any(c['slot']==4 and c['mode']==4 for c in by_name['ordinary-playback']['controls'])
    assert by_name['sampling-note']['bus_rows']==0
    recording=[r for r in rows if r['fetch']=='0074' and r['physical']=='100000' and r['pc'] in ('6603','661A')]
    assert [int(r['data'],16) for r in recording]==[16,0]
    start,stop=[float(r['seconds']) for r in recording]
    if adc:
        assert by_name['recording-note']['bus_rows']==0 and stop-start>2.8
    else:
        assert .03<stop-start<.04
        assert {c['slot'] for c in by_name['recording-note']['controls'] if c['mode']==4}=={4,5}
    armed={c['slot'] for c in by_name['ready']['controls'] if c['mode']==8}
    assert armed=={4,20}
    return dict(adc_model=adc,firmware_unchanged=True,guest_state_forcing=False,
                capture_seconds=stop-start,record_slots=sorted(armed),stages=stages,
                artifacts={p.name:sha(p) for p in (native/'downstream.tsv',native/'duplex-events.json',work/'observer.lua')})
def main():
    runs=[summarize('original-duplex2-20261028',False),summarize('original-duplex-adc-20261028',True)]
    result=dict(runs=runs,wrapper_sha256=sha(Path(__file__).with_name('trace-original-duplex.py')),
                qualification='Original Sampling workflow suppresses/defer normal note playback; hardware duplex capability remains unknown.',
                physical_aud6_headphone_observation='User heard no tone; short unpaced capture is not a sustained listening test.')
    (ROOT/'docs/condensed/validation/s760-original-sampling-midi-2026-10-28.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(record_seconds=[r['capture_seconds'] for r in runs],slots=[4,20],sampling_note_transactions=[0,0],simultaneous_hardware_support='unknown')))
if __name__=='__main__':main()
