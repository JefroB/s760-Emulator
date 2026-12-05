"""Independent stdlib parser for complete two-case ISO1 returns."""
import argparse
import hashlib
import json
import runpy
import struct
import zlib
from pathlib import Path

metrics=runpy.run_path(str(Path(__file__).with_name('audit-two-return.py')))['metrics']


def audit(raw,baseline,identity,expected):
    assert len(raw)==len(baseline)==1474560
    rows=[]
    for sector in range(2053,2848):
        b=raw[sector*512:(sector+1)*512]
        if not any(b):
            assert not any(raw[sector*512:2848*512]);break
        assert b[:8]==b'S76LOG1\0' and zlib.crc32(b[:508])==struct.unpack_from('<I',b,508)[0]
        seq,run,test,attempt,phase,auto,operator,version,size=struct.unpack_from('<IIHHBBBBH',b,8)
        assert seq==len(rows)+1 and b[26:42].hex()==identity and version==attempt==1
        assert size<=466 and phase in (1,2) and (phase!=1 or size==auto==operator==0)
        assert not any(b[42+size:508])
        rows.append(dict(run=run,test=test,phase=phase,auto=auto,operator=operator,payload=b[42:42+size]))
    assert len(rows)==28
    changed=[i for i in range(2880) if raw[512*i:512*(i+1)]!=baseline[512*i:512*(i+1)]]
    assert changed==list(range(2053,2081))
    cases=[]
    for case in range(2):
        stream=rows[case*14:(case+1)*14]
        assert all(r['run']==case+1 for r in stream)
        assert [r['phase'] for r in stream]==[1,2]*7
        assert [r['test'] for r in stream]==[v for t in (160,161,162,163,164,280,281) for v in (t,t)]
        done=stream[1::2];s=struct.unpack('<56H',done[0]['payload'])
        assert s[:6]==(4,0,256,1,44100,256) and s[16:23]==(3,3,3,0,0,0,0)
        assert s[53]==0 and done[0]['operator']==0
        assert all((s[23+i]&mask)==(s[29+i]&mask) for i,mask in enumerate((0xf0,0x41,0x0c)))
        samples=[]
        for chunk,r in enumerate(done[1:5]):
            assert r['auto']==r['operator']==0 and len(r['payload'])==264
            assert struct.unpack_from('<4H',r['payload'])==(1,chunk,256,64)
            samples.extend(struct.iter_unpack('<hh',r['payload'][8:]))
        checksum=0;channels=[]
        for side,period in enumerate((32,16)):
            values=[v[side] for v in samples];m=metrics(values,period)
            for value in values:checksum=(((checksum<<1)|(checksum>>15))&65535)^(value&65535)
            assert 0x5aa5 not in values
            assert s[8+side*4:12+side*4]==(m['min']&65535,m['max']&65535,m['raw_crossings'],m['clipped'])
            assert m['hysteretic_crossings']==s[54+side]
            m['tone_pass']=m['max']-m['min']>=64 and not m['clipped'] and m['tone_fraction']>=.70 and m['other_fraction']<=.10
            channels.append(m)
        assert checksum==s[6]
        passed=all(c['tone_pass'] for c in channels)
        assert done[0]['auto']==(1 if passed else 2) and bool(s[7])!=passed
        mismatches=[]
        for group,r in enumerate(done[5:]):
            assert r['auto']==r['operator']==0
            words=struct.unpack('<204H',r['payload'])
            assert words[:4]==(1,case,group,200)
            mismatches.append(sum(a!=b for a,b in zip(words[4:],expected[case])))
        cases.append(dict(case=case,audio_passed=passed,channels=channels,
            readback_mismatches=mismatches,capture_error=0,guards=0,restored=True))
    return dict(records=28,changed_sectors=changed,cases=cases,
        return_sha256=hashlib.sha256(raw).hexdigest(),build_id=identity)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path);p.add_argument('--package',type=Path,required=True)
    a=p.parse_args();m=json.loads((a.package/'build/package.json').read_text())
    raw=a.image.read_bytes();base=(a.package/'build'/m['image_name']).read_bytes()
    assert hashlib.sha256(base).hexdigest()==m['image_sha256']
    report=audit(raw,base,m['build_id'],json.loads((a.package/'build/expected-readback.json').read_text()))
    a.image.with_suffix('.independent.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
