"""Independent original-OS MIDI execution reducer; no compiler/DSP-model import."""
import csv
import hashlib
import json
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
WORK=ROOT/'temp/work/ic30-mixer-20261029'
OS_SHA='3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def byte(row):
    mask=int(row['mask'],16);data=int(row['data'],16)
    assert mask in (0xff,0xff00)
    return (data>>8 if mask==0xff00 else data&255)


def audit(state,enabled,corrupt=False,fanout=False,corrupt_coefficient=False):
    raw=(ROOT/'roms/System/S760224.IMG').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==OS_SHA
    def rd(page,a,n):
        offset=0x4800+page*1024+(a&0x3fff)
        return raw[offset:offset+n]
    def triple(base,freq,gain):
        return struct.unpack('<3H',rd(0x2af,base+150*(freq+12)+6*(gain+12),6))
    cases=json.loads((state/'mixer-midi-cases.json').read_text())
    params=rows(state/'mixer-parameters.tsv');reads=rows(state/'mixer-config-reads.tsv')
    bus=rows(state/'downstream.tsv');counts=dict(eq_writes=0,eq_coefficient_commits=0,
                                               cc7_part_writes=0,cc7_control_writes=0,
                                               wrong_channel_eq_cases=0)
    expected_params=[0]*32
    mapping={16:[0,16],70:[24],78:[8]} if fanout else {16:[16],24:[0],70:[24],78:[8]}
    exercised=[]
    for case in cases:
        def within(r):return case['start']<=float(r['seconds'])<case['end']
        pr=[r for r in params if within(r)]
        cr=[r for r in reads if within(r) and r['pc']=='2A38']
        assert len(cr)==1 and byte(cr[0])==(0 if enabled else 255)
        assigned=[r for r in pr if r['fetch']=='000F' and r['pc']=='29D0']
        is_eq=enabled and case['channel']==0 and case['cc'] in mapping
        if is_eq:
            assert len(assigned)==len(mapping[case['cc']])
            expected=(24*case['value']//123)-12
            if corrupt:expected+=1;corrupt=False
            for row,offset in zip(assigned,mapping[case['cc']]):
                assert byte(row)==(expected&255)
                assert int(row['logical'],16)+(1 if row['mask']=='FF00' else 0)==0x4000+offset
                assert row['data_page']=='0363' and int(row['cc'],16)==case['cc']
                assert int(row['value'],16)==case['value'] and row['channel']=='00'
                expected_params[offset]=expected
            counts['eq_writes']+=len(assigned)
            if case['cc']==16:exercised.append(case['value'])
        else:assert not assigned
        if case['channel']==15 and case['cc'] in mapping:counts['wrong_channel_eq_cases']+=1
        part=[r for r in pr if r['pc']=='2CAE']
        control=[r for r in pr if r['pc']=='2964']
        if case['channel']==0 and case['cc']==7:
            assert len(part)==1 and byte(part[0])==(0x80|case['value'])
            counts['cc7_part_writes']+=1
            if enabled:
                assert len(control)==1 and byte(control[0])==case['value']
                assert control[0]['logical']=='8FB4' and control[0]['mask']=='FF00'
                counts['cc7_control_writes']+=1
            else:assert not control
        else:assert not part and not control
        # The actual original CPU must choose all48 table words/tags correctly.
        expected=[]
        for base,tagbase,freqoff,gainoff in ((0x8ea6,0x85dc,24,16),(0x8000,0x85be,8,0)):
            for i in range(8):
                tags=rd(0x2a6,tagbase+3*i,3)
                values=triple(base,expected_params[freqoff+i],expected_params[gainoff+i])
                expected.extend(zip((0x200+t for t in tags),values))
        actual=[];low=None
        for row in bus:
            if not within(row) or row['fetch']!='002D':continue
            if row['pc'] in ('B3C5','B464'):
                assert row['physical']=='101C00' and row['mask']=='FFFF'
                low=int(row['data'],16)
            elif row['pc'] in ('B3E2','B481'):
                assert row['physical']=='101C06' and row['mask']=='FFFF' and low is not None
                actual.append((int(row['data'],16),low));low=None
        # Fixed CC7/10 paths set the refresh flag even with no assigned part.
        copies=2 if is_eq else 1 if case['cc'] in (7,10) else 0
        if actual and corrupt_coefficient:
            actual[0]=(actual[0][0],actual[0][1]^1);corrupt_coefficient=False
        assert actual==expected*copies,(case,len(actual),copies)
        counts['eq_coefficient_commits']+=len(actual)
    if enabled and not fanout:assert exercised==list(range(128))
    assert not corrupt
    provenance=json.loads((state.parent/'provenance.json').read_text())
    assert provenance['firmware_unchanged'] and not provenance['guest_state_forcing']
    return dict(cases=len(cases),control_channel='1' if enabled else 'Off',**counts,
                all_128_values_qualified=enabled and not fanout,shared_cc_fanout_qualified=fanout,
                source_trace_sha256={name:sha(state/name) for name in
                    ('mixer-parameters.tsv','mixer-config-reads.tsv','downstream.tsv','mixer-midi-cases.json')},
                observer_lua_sha256=sha(state.parent/'observer.lua'),inputs=provenance['inputs'])


if __name__=='__main__':
    off=audit(WORK/'midi-native5/native',False)
    on=audit(WORK/'midi-enabled/native',True)
    fanout=audit(WORK/'midi-fanout2/native',True,fanout=True)
    try:audit(WORK/'midi-enabled/native',True,corrupt=True)
    except AssertionError:pass
    else:raise AssertionError('wrong CC conversion accepted')
    try:audit(WORK/'midi-enabled/native',True,corrupt_coefficient=True)
    except AssertionError:pass
    else:raise AssertionError('wrong coefficient accepted')
    result=dict(date='2026-10-29',scope='original OS CPU execution only; no IC30 silicon arithmetic claim',
                off=off,on=on,fanout=fanout,wrong_conversion_rejected=True,wrong_coefficient_rejected=True,
                auditor_sha256=sha(Path(__file__)))
    out=ROOT/'docs/condensed/validation/s760-mixer-midi-execution-2026-10-29.json'
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:{x:v for x,v in r.items() if x not in ('inputs','source_trace_sha256')}
                      for k,r in [('off',off),('on',on),('fanout',fanout)]},indent=2))
