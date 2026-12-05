"""Pinned physical AUD6 evidence, independent of compiler and native ADC."""
import hashlib,json,math,struct,zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
EXPECTED=[3,0,256,1,44100,256,42977,1,65516,3,14,0,65495,65518,20,0,3,3,3,0,0,0,0,8,193,217,24,192,213,8,193,217,226,1,163,1,163,1,392,1,1,0,509,1,446,1,446,1,675,1,1,0,8]
PCM_SHA='d9240c81b4e286a0c07c4ea33c099f962191125f1ed021f40364951f71553bda'
def sha(data):return hashlib.sha256(data).hexdigest()

def audit(fresh,returned):
    assert len(fresh)==len(returned)==1474560
    descriptor=returned[2052*512:2053*512]
    assert descriptor==fresh[2052*512:2053*512]
    assert descriptor[:8]==b'S76DIAG1'
    assert zlib.crc32(descriptor[:508])==struct.unpack_from('<I',descriptor,508)[0]
    identity=descriptor[20:36];records=[];pcm=[];summary=None
    changed=[i for i in range(2880) if fresh[i*512:(i+1)*512]!=returned[i*512:(i+1)*512]]
    assert changed==list(range(2053,2063))
    for sequence,lba in enumerate(changed,1):
        s=returned[lba*512:(lba+1)*512]
        assert s[:8]==b'S76LOG1\0' and zlib.crc32(s[:508])==struct.unpack_from('<I',s,508)[0]
        seq,run,test,attempt=struct.unpack_from('<IIHH',s,8)
        phase,automatic,operator,version=s[20:24];size=struct.unpack_from('<H',s,24)[0]
        assert (seq,run,test,attempt)==(sequence,1,160+(sequence-1)//2,1)
        assert phase==(1 if sequence%2 else 2) and operator==0 and version==1
        assert s[26:42]==identity and not any(s[42+size:508])
        if phase==1:assert automatic==size==0
        elif test==160:
            assert automatic==2 and size==106
            summary=list(struct.unpack('<53H',s[42:148]));assert summary==EXPECTED
        else:
            assert automatic==0 and size==264
            assert struct.unpack_from('<4H',s,42)==(1,test-161,256,64)
            pcm.extend(struct.iter_unpack('<hh',s[50:306]))
        records.append(dict(sequence=seq,test=test,phase=phase,automatic=automatic))
    assert len(pcm)==256 and sha(b''.join(struct.pack('<hh',*p) for p in pcm))==PCM_SHA
    checksum=0
    for side in (0,1):
        for p in pcm:checksum=(((checksum<<1)|(checksum>>15))&65535)^(p[side]&65535)
    assert checksum==summary[6]
    channels=[]
    for side,period in enumerate((32,16)):
        values=[p[side] for p in pcm];mean=sum(values)/256;x=[v-mean for v in values]
        energy=sum(v*v for v in x)
        power=2*(sum(v*math.cos(2*math.pi*i/period) for i,v in enumerate(x))**2+sum(v*math.sin(2*math.pi*i/period) for i,v in enumerate(x))**2)/(256*energy)
        channels.append(dict(min=min(values),max=max(values),mean=mean,expected_tone_fraction=power))
        assert max(values)-min(values)==23 and power<0.003
    return dict(physical_pass=False,error=summary[1],reported_frames=summary[2],raw_frames=256,marker_words_remaining=sum(v==0x5aa5 for p in pcm for v in p),scratch_restored=True,summary=summary,channels=channels,records=records,changed_sectors=changed,nonjournal_unchanged=True,build_id=identity.hex())

def main():
    package=ROOT/'compiler/dist/s760-audio6-20261028'
    fresh=(package/'build/S760AUD6.IMG').read_bytes()
    returned=(ROOT/'temp/work/audio6-return-20261028/S760AUD6-returned.IMG').read_bytes()
    assert sha(fresh)=='7a21d4dfb4f0ea8778296bdadf73d41837cdbd5771f6a4431e48e2f03246def7'
    assert sha(returned)=='b00c449c77384d8a1b87b961418e0c72d57537e2c4033b06ac87b1152db0e224'
    result=audit(fresh,returned);negative=[]
    for label,offset in [('descriptor',2052*512+20),('crc',2054*512+508),('program',0x4800),('sequence',2053*512+8),('identity',2054*512+26),('summary',2054*512+44),('pcm',2056*512+50),('cursor',2054*512+106)]:
        bad=bytearray(returned);bad[offset]^=1
        if offset>=2053*512 and label!='crc':
            start=offset//512*512;struct.pack_into('<I',bad,start+508,zlib.crc32(bad[start:start+508]))
        try:audit(fresh,bytes(bad))
        except AssertionError:negative.append(label)
        else:raise AssertionError('accepted corrupt '+label)
    checks=json.loads((package/'SHA256SUMS.json').read_text())
    for name,expected in checks.items():assert sha((package/name).read_bytes())==expected,name
    result.update(fresh_sha256=sha(fresh),returned_sha256=sha(returned),frozen_hashes_verified=len(checks),corruption_controls_rejected=negative)
    (ROOT/'docs/condensed/validation/s760-audio6-physical-return-2026-10-28.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('summary','records','changed_sectors')}))

if __name__=='__main__':main()
