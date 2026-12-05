"""Independent physical guard witness: full region, CRCs and exact changed words."""
import hashlib,json,struct,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(fresh,returned,corrected=False):
    assert len(fresh)==len(returned)==1474560
    descriptor=returned[2052*512:2053*512]
    assert descriptor==fresh[2052*512:2053*512] and descriptor[:8]==b'S76DIAG1'
    assert zlib.crc32(descriptor[:508])==struct.unpack_from('<I',descriptor,508)[0]
    changed=[i for i in range(2880) if fresh[i*512:(i+1)*512]!=returned[i*512:(i+1)*512]]
    assert changed==list(range(2053,2077))
    completed={};records=[]
    ids=list(range(160,165))+list(range(170,177))
    for offset,lba in enumerate(changed):
        s=returned[lba*512:(lba+1)*512]
        assert s[:8]==b'S76LOG1\0' and zlib.crc32(s[:508])==struct.unpack_from('<I',s,508)[0]
        seq,run,test,attempt=struct.unpack_from('<IIHH',s,8)
        phase,automatic,operator,version=s[20:24];size=struct.unpack_from('<H',s,24)[0]
        assert (seq,run,test,attempt)==(offset+1,1,ids[offset//2],1)
        assert phase==1+offset%2 and operator==0 and version==1
        assert s[26:42]==descriptor[20:36] and not any(s[42+size:508])
        if phase==1:assert automatic==size==0
        else:
            assert automatic==((1 if corrected else 2) if test==160 else 0)
            completed[test]=s[42:42+size]
        records.append(dict(sequence=seq,test=test,phase=phase,automatic=automatic))
    summary=list(struct.unpack('<53H',completed[160]))
    assert summary[:6]==[3,0,256,1,44100,256] and summary[7]==(0 if corrected else 1)
    assert summary[16:23]==[3,3,3,0,0,0,0] and summary[52]==8
    before=[];after=[]
    for chunk in range(7):
        data=completed[170+chunk];count=min(112,704-chunk*112)
        assert struct.unpack_from('<4H',data)==(1,chunk,chunk*112,count) and len(data)==8+4*count
        for expected,actual in struct.iter_unpack('<HH',data[8:]):before.append(expected);after.append(actual)
    for i,value in enumerate(before):
        assert value==(0x5aa5 if 162<=i<418 or 434<=i<690 else (0x4d00^(i*73))&65535)
    guards=[dict(index=i,physical_word=0x10000+i,expected=before[i],actual=after[i]) for i in range(704) if not(162<=i<418 or 434<=i<690) and before[i]!=after[i]]
    assert guards==([] if corrected else [dict(index=418,physical_word=65954,expected=14898,actual=20),dict(index=690,physical_word=66226,expected=35266,actual=65530)])
    pcm=[]
    for chunk in range(4):
        data=completed[161+chunk]
        assert len(data)==264 and struct.unpack_from('<4H',data)==(1,chunk,256,64)
        pcm.extend(struct.iter_unpack('<HH',data[8:]))
    checksum=0
    for side,start in enumerate((162,434)):
        assert [p[side] for p in pcm]==after[start:start+256]
        for p in pcm:checksum=(((checksum<<1)|(checksum>>15))&65535)^p[side]
    assert checksum==summary[6]
    markers=sum(v==0x5aa5 for p in pcm for v in p)
    assert markers==0
    assert summary[23:26]==summary[29:32]
    return dict(physical_pass=corrected,error=0,frames=256,scratch_restored=True,guard_changes=guards,marker_words_remaining=markers,summary=summary,records=records,changed_sectors=changed,nonjournal_unchanged=True,conclusion='Original-OS endpoint candidate records256 words with no guard changes and restores the owned region.' if corrected else 'One guard word immediately after each requested capture buffer changed; endpoint selection requires correction and hardware requalification.')
def main():
    package=ROOT/'compiler/dist/s760-capture-bounds1-20261028'
    fresh=(package/'build/S760BND1.IMG').read_bytes();returned=(ROOT/'temp/work/capture-bounds1-return-20261028/S760BND1-returned.IMG').read_bytes()
    assert sha(fresh)=='9a97acc67b517affe827735705f58bce25dcc68599387ddb7a4c49ad1cea22e9'
    assert sha(returned)=='793456a88827e11538010070b1a21abc0e8b2d1daffb2d482451bb118c67296c'
    result=audit(fresh,returned);faults=[]
    for name,offset in [('descriptor',2052*512+20),('program',0x4800),('crc',2054*512+508),('identity',2054*512+26),('summary',2054*512+44),('raw',2056*512+50),('guard',2064*512+50),('chunk',2064*512+46)]:
        bad=bytearray(returned);bad[offset]^=1
        if offset>=2053*512 and name!='crc':
            first=offset//512*512;struct.pack_into('<I',bad,first+508,zlib.crc32(bad[first:first+508]))
        try:audit(fresh,bytes(bad))
        except AssertionError:faults.append(name)
        else:raise AssertionError(name)
    checks=json.loads((package/'SHA256SUMS.json').read_text())
    for name,expected in checks.items():assert sha((package/name).read_bytes())==expected,name
    result.update(fresh_sha256=sha(fresh),returned_sha256=sha(returned),frozen_hashes_verified=len(checks),corruption_controls_rejected=faults)
    (ROOT/'docs/condensed/validation/s760-capture-bounds1-return-2026-10-28.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('summary','records','changed_sectors')}))
if __name__=='__main__':main()
