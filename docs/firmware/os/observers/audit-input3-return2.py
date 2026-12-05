"""Independent six-round physical input return, stdlib only."""
import hashlib,json,math,struct,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(fresh,returned):
    assert len(fresh)==len(returned)==1474560
    d=returned[2052*512:2053*512]
    assert d==fresh[2052*512:2053*512] and d[:8]==b'S76DIAG1'
    assert zlib.crc32(d[:508])==struct.unpack_from('<I',d,508)[0]
    changed=[i for i in range(2880) if fresh[i*512:(i+1)*512]!=returned[i*512:(i+1)*512]]
    assert changed==list(range(2053,2113))
    runs=[];records=[]
    for index in range(6):
        summary=None;pcm=[]
        for offset in range(10):
            lba=2053+index*10+offset;s=returned[lba*512:(lba+1)*512]
            assert s[:8]==b'S76LOG1\0' and zlib.crc32(s[:508])==struct.unpack_from('<I',s,508)[0]
            seq,run,test,attempt=struct.unpack_from('<IIHH',s,8)
            phase,automatic,operator,version=s[20:24];size=struct.unpack_from('<H',s,24)[0]
            assert (seq,run,test,attempt)==(index*10+offset+1,index+1,160+offset//2,1)
            assert phase==(1 if offset%2==0 else 2) and operator==0 and version==1
            assert s[26:42]==d[20:36] and not any(s[42+size:508])
            if phase==1:assert size==automatic==0
            elif test==160:
                assert size==106 and automatic==([1,2,2,1,2,2][index])
                summary=list(struct.unpack('<53H',s[42:148]))
                assert summary[:6]==[3,0,256,1,44100,256]
                assert summary[7]==[0,1,1,0,1,1][index] and summary[16:23]==[3,3,3,0,0,0,0]
            else:
                assert size==264 and automatic==0
                assert struct.unpack_from('<4H',s,42)==(1,test-161,256,64)
                pcm.extend(struct.iter_unpack('<hh',s[50:306]))
            records.append(dict(sequence=seq,run=run,test=test,phase=phase,automatic=automatic))
        assert len(pcm)==256
        checksum=0;channels=[]
        for side in (0,1):
            values=[p[side] for p in pcm]
            for v in values:checksum=(((checksum<<1)|(checksum>>15))&65535)^(v&65535)
            mean=sum(values)/256;lo=min(values);hi=max(values);mid=lo+(hi-lo)//2
            crossing=sum((values[i]>mid)!=(values[i-1]>mid) for i in range(1,256))
            clipped=sum(abs(v)>32000 for v in values)
            assert summary[8+side*4:12+side*4]==[lo&65535,hi&65535,crossing,clipped]
            channels.append(dict(min=lo,max=hi,rms_ac=math.sqrt(sum((v-mean)**2 for v in values)/256),markers=values.count(0x5aa5),clipped=clipped))
        assert checksum==summary[6] and all(c['markers']==c['clipped']==0 for c in channels)
        runs.append(dict(run=index+1,attempt=index//3+1,round=['quiet','left','right'][index%3],summary=summary,channels=channels))
    assert all(c['max']-c['min']<=256 for c in runs[0]['channels'])
    assert all(c['min']==c['max']==-6 for c in runs[1]['channels'])
    assert all(c['min']==c['max']==1 for c in runs[2]['channels'])
    assert all(c['max']-c['min']<=256 for c in runs[3]['channels'])
    assert all(c['min']==c['max']==-6 for c in runs[4]['channels'])
    assert runs[5]['channels'][0]['min']==runs[5]['channels'][0]['max']==-6
    assert runs[5]['channels'][1]['min']==runs[5]['channels'][1]['max']==1
    return dict(physical_pass=False,runs=runs,records=records,changed_sectors=changed,nonjournal_unchanged=True,first_attempt_setup_confounded=True)

def main():
    package=ROOT/'compiler/dist/s760-input3-20261028'
    fresh=(package/'build/S760IN3.IMG').read_bytes();returned=(ROOT/'temp/work/input3-return2-20261028/S760IN3-returned.IMG').read_bytes()
    assert sha(fresh)=='e5a05e7f04f3d3b502661b604399614cab56935f3ac7bb4706e1d9322d339212'
    assert sha(returned)=='f143bc5d029db5415f3b08c060405984704ad4852581ea9576018814205e5ef7'
    prior=(ROOT/'temp/work/input3-return-20261028/S760IN3-returned.IMG').read_bytes()
    assert returned[2053*512:2083*512]==prior[2053*512:2083*512]
    result=audit(fresh,returned);faults=[]
    for label,offset in [('descriptor',2052*512+20),('program',0x4800),('crc',2054*512+508),('sequence',2053*512+8),('identity',2054*512+26),('summary',2054*512+44),('pcm',2056*512+50),('last-attempt',2112*512+50)]:
        bad=bytearray(returned);bad[offset]^=1
        if offset>=2053*512 and label!='crc':
            start=offset//512*512;struct.pack_into('<I',bad,start+508,zlib.crc32(bad[start:start+508]))
        try:audit(fresh,bytes(bad))
        except AssertionError:faults.append(label)
        else:raise AssertionError(label)
    checks=json.loads((package/'SHA256SUMS.json').read_text())
    for name,expected in checks.items():assert sha((package/name).read_bytes())==expected
    result.update(fresh_sha256=sha(fresh),returned_sha256=sha(returned),frozen_hashes_verified=len(checks),corruption_controls_rejected=faults,connection_clarification='First attempt stereo cable remained connected; user reran after controlled single-input instructions; exact second setup not separately confirmed',source='Physical S760IN3 rerun; quiet passes but subsequent rounds remain flat')
    (ROOT/'docs/condensed/validation/s760-external-input3-return2-2026-10-28.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('records','runs','changed_sectors')}))
if __name__=='__main__':main()
