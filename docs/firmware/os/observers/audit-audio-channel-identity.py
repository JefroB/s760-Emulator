"""Check original CPU channel identities without inferring the IC29 bus phase."""
import csv
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from decompiler.analyze_firmware_routines import analyze


def reduce(rows):
    route=[r for r in rows if r['physical']==0x101c04 and r['fetch']==0x2d and 0xaf69<=r['pc']<0xb044]
    position=[r for r in rows if r['physical']>=0x100200 and r['physical']<=0x1003ff
              and r['fetch']==0x2d and r['pc']==0x9acf]
    tvf=[r for r in rows if r['physical']==0x101040 and r['fetch']==0x1f and r['pc']==0x46e4]
    assert len(route)==len(position)==24
    assert {r['r84'] for r in route}=={r['r84'] for r in position}==set(range(24))
    assert tvf and {r['r84'] for r in tvf}==set(range(24))
    assert all(r['data']==r['r84'] and r['wsr']==0 and r['data3']==0x400 and r['mask']==65535 for r in tvf)
    for r in route+position:
        assert r['wsr']==0 and r['data3']==0x400 and r['mask']==65535
        assert r['r86']==2*r['r84']
    for r in position:
        expected=r['r84']+4+(4 if r['r84']>=12 else 0)
        assert (r['physical']-0x100200)//16==expected
    return dict(routing_events=24,position_events=24,tvf_channel_events=len(tvf),channels=list(range(24)),
        register_relation='R86=2*R84',ic20_slots=[ch+4+(4 if ch>=12 else 0) for ch in range(24)],
        position_post_store_pc='002D:9ACF',position_instruction_start='002D:9ACA',
        input_bus_phase_qualified=False)


def main():
    work=ROOT/'temp/work/original-channel-identity-20261030'
    trace=work/'native/channel-identity.tsv'
    with trace.open() as f:
        rows=[{k:(float(v) if k=='seconds' else int(v,16)) for k,v in r.items()}
              for r in csv.DictReader(f,delimiter='\t')]
    result=reduce(rows)
    # Negative controls must reject wrong index, slot, context and coverage.
    controls=[]
    target=next(i for i,r in enumerate(rows) if r['physical']==0x101c04 and r['fetch']==0x2d and 0xaf69<=r['pc']<0xb044)
    for field in ('r86','wsr','data3','r84'):
        changed=[dict(r) for r in rows];changed[target][field]^=1
        try:reduce(changed)
        except AssertionError:controls.append(field)
        else:raise AssertionError(field)
    changed=[dict(r) for r in rows]
    target=next(i for i,r in enumerate(changed) if r['physical']==0x101040 and r['fetch']==0x1f and r['pc']==0x46e4)
    changed[target]['data']^=1
    try:reduce(changed)
    except AssertionError:controls.append('tvf-channel')
    else:raise AssertionError('tvf-channel')
    manifest=ROOT/'scripts/firmware_manifests/os_audio_interface_research.json'
    firmware=ROOT/'roms/System/S760224.IMG'
    analysis=analyze(firmware.read_bytes(),json.loads(manifest.read_text()))
    region=next(r for r in analysis['regions'] if r['name']=='voice_slot_position_callers')
    instructions={i['pc']:i for i in region['instructions']}
    for pc,raw in {0x9afb:'44848486',0x9b0a:'991884',0x9b31:'4504008460',
                   0x9b36:'990b84',0x9b39:'d104',0x9b3b:'65040060',0x9b3f:'090460'}.items():
        assert instructions[pc]['bytes']==raw
    provenance=json.loads((work/'provenance.json').read_text())
    assert provenance['firmware_unchanged'] and not provenance['guest_state_forcing']
    result.update(scope='Original OS CPU behavior under read-only native observation; not physical inter-chip timing',
        total_trace_rows=len(rows),negative_controls_rejected=controls,
        firmware_inputs=provenance['inputs'],
        hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
                (trace,work/'observer.lua',Path(__file__).resolve(),manifest)},
        waveform_claim='none; scheduled MIDI is used to exercise channel allocation')
    (ROOT/'docs/condensed/validation/s760-audio-channel-identity-2026-10-30.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
