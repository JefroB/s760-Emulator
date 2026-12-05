"""Independent journal and native-bus audit for the private playback control.

No compiler imports. The original command resources remain in private scratch.
Operator answers from native automation are not hardware observations.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import zlib


def sha(data):
    return hashlib.sha256(data).hexdigest()


def journal(fresh, returned, profiles=3, base=170):
    assert len(fresh)==len(returned)==1474560
    descriptor=returned[2052*512:2053*512]
    assert descriptor==fresh[2052*512:2053*512]
    assert descriptor[:8]==b'S76DIAG1'
    assert zlib.crc32(descriptor[:508])==struct.unpack_from('<I',descriptor,508)[0]
    identity=descriptor[20:36];records=[];gap=False
    for lba in range(2053,2848):
        sector=returned[lba*512:(lba+1)*512]
        if not any(sector):gap=True;continue
        assert not gap and sector[:8]==b'S76LOG1\0'
        assert zlib.crc32(sector[:508])==struct.unpack_from('<I',sector,508)[0]
        seq,run,test,attempt=struct.unpack_from('<IIHH',sector,8)
        phase,automatic,operator,version=sector[20:24]
        size=struct.unpack_from('<H',sector,24)[0]
        assert seq==lba-2052 and run and attempt and version==1
        assert phase in (1,2) and automatic<=4 and operator<=4 and size<=466
        assert sector[26:42]==identity and not any(sector[42+size:508])
        data=sector[42:42+size]
        assert size%2==0
        payload=list(struct.unpack('<'+'H'*(size//2),data))
        if phase==1:assert automatic==operator==size==0
        elif test==base+profiles*2:assert automatic in (1,2) and operator==0 and payload in ([1,1,1],[1,0,1])
        else:
            assert base<=test<base+profiles*2 and automatic==0 and operator in (1,2,3,4)
            assert payload==[1,(test-base)//2,(test-base)%2,operator,attempt,0]
        records.append(dict(lba=lba,sequence=seq,run=run,test=test,attempt=attempt,
                            phase=phase,automatic=automatic,operator=operator,payload=payload))
    changed=[i for i in range(2880) if fresh[i*512:(i+1)*512]!=returned[i*512:(i+1)*512]]
    assert changed==[r['lba'] for r in records]
    for begin,end in zip(records[::2],records[1::2]):
        assert begin['phase']==1 and end['phase']==2
        assert all(begin[k]==end[k] for k in ('run','test','attempt'))
    return dict(records=records,changed_sectors=changed,nonjournal_unchanged=True,
                build_id=identity.hex(),fresh_sha256=sha(fresh),returned_sha256=sha(returned))


def bus_contract(bus, reference, profiles=3, base=170, sdk_compare=False):
    count=0
    cases=range(base+2,base+4) if sdk_compare else (range(base,base+4) if profiles==2 else (172,173,174,175))
    for test in cases:
        for event,key in ((10,'initial'),(11,'note')):
            if event==11 and profiles==3 and test<174:continue
            expected=reference[key]
            if profiles==3 and test<174:expected=[r for r in expected if int(r['physical'],16)<0x101c00]
            observed=[r for r in bus if r[0]==test and r[1]==event and 0xd000<=r[3]<=0xdc0b]
            if sdk_compare and event==11:
                # The authored final pan/mask writes follow replay before the
                # application publishes its tone marker; check them separately.
                side=(test-base)%2
                tail=[[1,0xdc00,0 if side else 0x7ff,65535],[1,0xdc06,0x225,65535],
                      [1,0xdc00,0x7ff if side else 0,65535],[1,0xdc06,0x226,65535],
                      [1,0xd012,1,65535],[1,0xd010,0,65535]]
                assert [r[2:6] for r in observed[-6:]]==tail
                observed=observed[:-6]
            assert len(observed)==len(expected),(test,event,len(observed),len(expected))
            last_read=None
            for row,witness in zip(observed,expected):
                _,_,kind,address,value,mask,_=row
                assert kind==(1 if witness['kind']=='W' else 0)
                assert address==int(witness['physical'],16)-0x100000+0xc000 and mask==65535
                if not kind:last_read=value
                else:
                    wanted=int(witness['data'],16)
                    if witness['fetch']=='002D' and witness['pc'] in ('AFBE','AFDF','B000'):
                        assert last_read is not None
                        wanted=((last_read&0xff00)|(wanted&255)) if witness['pc']=='AFDF' else ((last_read&255)|(wanted&0xff00))
                    assert value==wanted,(test,event,address,value,wanted)
                count+=1
    if profiles==2 and not sdk_compare:
        for test in range(base,base+4):
            auxiliary=[r[2:6] for r in bus if r[0]==test and r[1]==14]
            assert auxiliary==([[1,0xc644,0,65535],[1,0xc01a,0x1fff,65535]] if test>=base+2 else [])
    if sdk_compare:
        for test in range(base,base+4):
            auxiliary=[r[2:6] for r in bus if r[0]==test and r[1]==8 and (0xc600<=r[3]<0xc800 or r[3]==0xc01a)]
            assert auxiliary==[[1,0xc644,0,65535],[1,0xc01a,0x1fff,65535],
                               [1,0xc744,0,65535],[1,0xc01a,0x1fff,65535]]
            if test<base+2:
                assert not any(r[0]==test and r[1] in (10,11,14) for r in bus)
                assert not any(r[0]==test and r[2]==1 and r[3] in (0xd014,0xd016,0xd018,0xd800,0xdc04) for r in bus)
    return count


def native_audit(build, native, scenario):
    meta=json.loads((build/'package.json').read_text())
    profiles=meta.get('profile_count',3);base=meta.get('test_base',170)
    fresh=(build/meta['image_name']).read_bytes()
    if scenario=='corrupt':fresh=(native.parent/'corrupt-reference.img').read_bytes()
    result=journal(fresh,(native/'floppy-export.img').read_bytes(),profiles,base)
    complete=[r for r in result['records'] if r['phase']==2]
    if scenario in ('pass','silent','not-tested','retry','gb6'):
        total=profiles*2+1
        assert len(result['records'])==total*2+(2 if scenario=='retry' else 0)
        assert [r['test'] for r in complete[-total:]]==list(range(base,base+total))
        answer=2 if scenario=='silent' else 3 if scenario=='not-tested' else 1
        assert all(r['operator']==answer for r in complete[-total:-1])
        if scenario=='retry':assert complete[0]['operator']==4
        assert (native/'wave-before.bin').read_bytes()==(native/'wave-after.bin').read_bytes()
        observed=json.loads((native/'play-observed.json').read_text())
        bus=json.loads((native/'play-bus.json').read_text())
        if scenario!='retry':
            result['reference_bus_transactions']=bus_contract(bus,json.loads((build/'reference-events.json').read_text()),profiles,base,meta.get('sdk_compare',False))
        pcm=list(struct.iter_unpack('<ff',(native/'play.f32').read_bytes()))
        origins=observed['origins'];origin_sample=origins[0][0]
        assert all(a[0]+a[1]==b[0] for a,b in zip(origins,origins[1:])) and len(pcm)==sum(n for _,n in origins)
        result['speaker_checks']=[]
        for on,off in zip(observed['intervals'][::2],observed['intervals'][1::2]):
            assert on[0]==off[0] and on[1]==1 and off[1]==0
            samples=pcm[math.ceil((on[2]+.1)*44100)-origin_sample:math.floor((off[2]-.1)*44100)-origin_sample]
            assert len(samples)>4410
            side=(on[0]-base)%2;gain=(31866/32768)*(2047/2048)/(32768*24)
            pattern=[round(4096*math.sin(2*math.pi*i/32))*gain for i in range(32)]
            error=min(max(abs(v[side]-pattern[(i+phase)%32]) for i,v in enumerate(samples[:1024])) for phase in range(32))
            assert error<2e-9 and max(abs(v[1-side]) for v in samples)==0
            after=pcm[math.ceil((off[2]+.1)*44100)-origin_sample:math.ceil((off[2]+.2)*44100)-origin_sample]
            assert len(after)>100 and max(abs(v) for pair in after for v in pair)==0
            result['speaker_checks'].append(dict(test=on[0],side=side,samples=len(samples),max_error=error,stop_silent=True))
    elif scenario=='timeout':
        assert len(result['records'])==1
        intervals=json.loads((native/'play-observed.json').read_text())['intervals']
        assert len(intervals)==2 and 19<=intervals[1][2]-intervals[0][2]<=22
        result['tone_cutoff_seconds']=intervals[1][2]-intervals[0][2]
    elif scenario in ('cancel','protected'):assert not complete
    elif scenario=='corrupt':
        preceding=2 if profiles==3 or meta.get('sdk_compare',False) else 0
        assert len(complete)==preceding and len(result['records'])==preceding*2+1
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--native',type=Path);group.add_argument('--returned',type=Path)
    p.add_argument('--scenario');p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.native:
        assert a.scenario
        result=native_audit(a.build,a.native,a.scenario)
        output=a.output or a.native.parent/'independent-audit.json'
    else:
        assert a.output, '--output is required for a physical return'
        meta=json.loads((a.build/'package.json').read_text())
        result=journal((a.build/meta['image_name']).read_bytes(),a.returned.read_bytes(),meta.get('profile_count',3),meta.get('test_base',170))
        result['physical_answers_require_review']=True
        output=a.output
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('records','changed_sectors','speaker_checks')}))
