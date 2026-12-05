"""Independent stdlib return audit; preserves measurements without DSP pass claims."""
import argparse
import hashlib
import json
import math
import struct
import zlib
from pathlib import Path


def sha(data):return hashlib.sha256(data).hexdigest()


def audit(image,package):
    package=Path(package);raw=Path(image).read_bytes()
    manifest=json.loads((package/'manifest.json').read_text())
    for name,expected in manifest['files'].items():
        if sha((package/name).read_bytes())!=expected:raise ValueError('frozen file changed: '+name)
    if 'cases' not in manifest:
        if 'build/package.json' not in manifest['files']:
            raise ValueError('missing frozen campaign metadata')
        metadata=json.loads((package/'build/package.json').read_text())
        manifest=dict(manifest,cases=metadata['cases'],image_name=metadata['image_name'])
    fresh=(package/manifest.get('image_name','S760MIX1.IMG')).read_bytes()
    if len(raw)!=1474560 or len(fresh)!=len(raw):raise ValueError('geometry')
    changed=[i for i in range(2880) if raw[i*512:(i+1)*512]!=fresh[i*512:(i+1)*512]]
    if any(not 2053<=i<2848 for i in changed):raise ValueError('nonjournal bytes changed')
    records=[];gap=False
    for sector in range(2053,2848):
        b=raw[sector*512:(sector+1)*512]
        if not any(b):gap=True;continue
        seq,run,test,attempt=struct.unpack_from('<IIHH',b,8)
        size=struct.unpack_from('<H',b,24)[0]
        if (gap or b[:8]!=b'S76LOG1\0' or seq!=sector-2052 or not run or attempt!=1 or
            b[20] not in (1,2) or b[21:24]!=bytes((0,0,1)) or size>466 or
            b[26:42]!=fresh[2052*512+20:2052*512+36] or any(b[42+size:508]) or
            zlib.crc32(b[:508])!=struct.unpack_from('<I',b,508)[0]):raise ValueError('journal record')
        records.append((run,test,b[20],b[42:42+size]))
    if not records:raise ValueError('no hardware results')
    runs=[]
    for run in sorted({r[0] for r in records}):
        rows=[r for r in records if r[0]==run]
        if len(rows)<2 or rows[0][1:3]!=(300,1) or rows[1][1:3]!=(300,2):raise ValueError('campaign header')
        version,first,last,count=struct.unpack('<4H',rows[1][3])
        if version!=1 or count!=25 or not 0<=first<last<=25:raise ValueError('case range')
        expected=[(t,p) for t in [300]+list(range(320+5*first,320+5*last)) for p in (1,2)]
        if len(rows)>len(expected) or [r[1:3] for r in rows]!=expected[:len(rows)]:raise ValueError('sequence')
        complete=[r for r in rows if r[2]==2][1:];cases=[]
        for offset in range(0,len(complete)-4,5):
            group=complete[offset:offset+5];case=first+len(cases)
            w=struct.unpack('<13H',group[0][3])
            if w[:2]!=(1,case):raise ValueError('case schema')
            samples=[]
            for chunk,row in enumerate(group[1:]):
                if len(row[3])!=264 or struct.unpack('<4H',row[3][:8])!=(1,case,chunk,w[3]):raise ValueError('PCM shape')
                samples.extend(struct.iter_unpack('<hh',row[3][8:]))
            checksum=0
            for side in (0,1):
                for pair in samples:checksum=(((checksum<<1)|(checksum>>15))&65535)^(pair[side]&65535)
            if checksum!=w[8]:raise ValueError('PCM checksum')
            channels=[]
            for side in (0,1):
                v=[p[side] for p in samples];mean=sum(v)/256
                energy=sum((x-mean)**2 for x in v)
                fractions=[]
                for period in (32,16):
                    re=sum((x-mean)*math.cos(2*math.pi*i/period) for i,x in enumerate(v))
                    im=sum((x-mean)*math.sin(2*math.pi*i/period) for i,x in enumerate(v))
                    fractions.append(2*(re*re+im*im)/(256*energy) if energy else 0)
                channels.append(dict(min=min(v),max=max(v),mean=mean,rms_ac=math.sqrt(energy/256),
                                     clipped=sum(abs(x)>32000 for x in v),tone_fractions=fractions))
            cases.append(dict(index=case,name=manifest['cases'][case]['name'],summary=list(w),
                              channels=channels,pcm_sha256=sha(b''.join(struct.pack('<hh',*p) for p in samples)),
                              transport_and_preservation_ok=w[2:8]==(0,256,1,0,0,0) and w[9:]==(0,0,0,0)))
        runs.append(dict(run=run,requested=[first,last],complete=len(rows)==len(expected),cases=cases,
                         uncompleted=list(range(first+len(cases),last))))
    return dict(image_sha256=sha(raw),fresh_sha256=sha(fresh),changed_sectors=changed,records=len(records),
                verified_files=len(manifest['files']),runs=runs,
                scope='characterization only; inspect analog levels and relative responses; no authored DSP qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path)
    p.add_argument('--package',type=Path,default=Path('compiler/dist/s760-mixer-campaign-20261029'))
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(a.image,a.package)
    with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:result[k] for k in ('records','verified_files','image_sha256')}))
