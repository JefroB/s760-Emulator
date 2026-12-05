"""Independently audit the two-run physical AUD3 return, without compiler imports."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib

ROOT=Path(__file__).resolve().parents[4]
BUILD=bytes.fromhex('69fac120a5bba12c5139f55421c30216')
FRESH='5dcf473fc45e5c313d7cc53521981ef06ff5a1966e79036bee55ee2b47f9b627'
RETURN='8d2bca70b9708e7a3f746b255430e0c7158d70a1dc7442b7d626793a2b28b8b8'

def sha(b):return hashlib.sha256(b).hexdigest()

def audit(a,b):
    assert len(a)==len(b)==1474560
    d=b[2052*512:2053*512]
    assert d[:8]==b'S76DIAG1' and d[20:36]==BUILD
    assert struct.unpack_from('<6H',d,8)==(1,18,2053,2848,2848,2880)
    assert zlib.crc32(d[:508])==struct.unpack_from('<I',d,508)[0]
    changed=[n for n in range(2880) if a[n*512:(n+1)*512]!=b[n*512:(n+1)*512]]
    assert changed==list(range(2053,2073)),changed
    runs={};records=[]
    for n in range(2053,2848):
        s=b[n*512:(n+1)*512]
        if n>=2073:
            assert s==a[n*512:(n+1)*512];continue
        assert s[:8]==b'S76LOG1\0'
        assert zlib.crc32(s[:508])==struct.unpack_from('<I',s,508)[0]
        seq,run,test,attempt=struct.unpack_from('<IIHH',s,8)
        phase,automatic,operator,version=s[20:24]
        length=struct.unpack_from('<H',s,24)[0]
        assert seq==n-2052 and run==(seq-1)//10+1 and attempt==version==1
        assert phase==(1 if seq%2 else 2) and test==160+((seq-1)%10)//2
        assert operator==0 and s[26:42]==BUILD
        value=s[42:42+length]
        records.append(dict(lba=n,sequence=seq,run=run,test=test,phase=phase,
                            automatic=automatic,bytes=length,crc32=f'{zlib.crc32(s[:508]):08X}'))
        entry=runs.setdefault(run,dict(summary=None,samples=[]))
        if phase==1:assert automatic==0 and length==0
        elif test==160:
            assert automatic==2 and length==64
            entry['summary']=list(struct.unpack('<32H',value))
        else:
            assert automatic==0 and length==264
            assert struct.unpack_from('<4H',value)==(1,test-161,86,64)
            entry['samples']+=list(struct.iter_unpack('<hh',value[8:]))
    output=[]
    for run,entry in runs.items():
        s=entry['summary'];pcm=entry['samples']
        assert s[:23]==[2,7,86,1,44100,256,0,1,65520,65520,0,0,65520,65520,0,0,3,3,3,0,0,0,0]
        assert len(pcm)==256 and set(pcm)=={(-16,-16)}
        before,during,after=s[23:26],s[26:29],s[29:32]
        assert before==([8,225,217] if run==1 else [8,193,217])
        assert during==([24,192,213] if run==1 else [24,224,213])
        assert after==([8,193,217] if run==1 else [8,225,217])
        # P2.5 changes in the input snapshot; it is not an owned output bit.
        assert before[0]==after[0] and (before[1]&0x41)==(after[1]&0x41) and before[2]==after[2]
        assert during[0]&0xf0==0x10 and during[1]&0x41==0x40 and during[2]&0xc==4
        output.append(dict(run=run,passed=False,error=7,reported_frames=86,
            raw_frames=256,raw_unique_signed_stereo=[[-16,-16]],marker_words_remaining=0,
            distinct_test_tones=False,guest_scratch_restored=bool(s[3]),
            board_before=before,board_during=during,board_after=after,
            owned_control_bits_restored=True,summary=s))
    assert len(output)==2
    return dict(runs=output,records=records,changed_sectors=changed,
        changed_bytes=sum(x!=y for x,y in zip(a,b)),nonjournal_unchanged=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--returned',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    package=ROOT/'compiler/dist/s760-audio3-20261027'
    a=(package/'S760AUD3.IMG').read_bytes();b=args.returned.read_bytes()
    assert sha(a)==FRESH and sha(b)==RETURN
    result=audit(a,b)
    faults=[]
    for name,offset,recrc in [('crc',2054*512+508,False),('build',2054*512+26,True),
        ('sequence',2054*512+8,True),('program',0x4800,False),
        ('summary',2054*512+42+2,True),('raw-pcm',2056*512+50,True),
        ('board-cleanup',2054*512+42+29*2,True)]:
        broken=bytearray(b);broken[offset]^=1
        if recrc:
            start=offset//512*512
            struct.pack_into('<I',broken,start+508,zlib.crc32(broken[start:start+508]))
        try:audit(a,broken)
        except AssertionError:faults.append(name)
        else:raise AssertionError('undetected '+name)
    verified=0
    for line in (package/'SHA256SUMS').read_text().splitlines():
        expected,name=line.split('  ',1)
        assert sha((package/name).read_bytes())==expected,name
        verified+=1
    result.update(date='2026-10-27',task='25.4.3',physical_pass=False,
        fresh_sha256=FRESH,returned_sha256=RETURN,build_id=BUILD.hex(),
        independent_auditor_sha256=sha(Path(__file__).read_bytes()),
        mutation_controls_rejected=faults,frozen_package_files_verified=verified,
        limits=['Constant -16 replaces the marker but does not establish valid analog capture.',
                'Position report86 is not evidence of86 correctly recorded frames.',
                'Snapshots establish selected control levels, not physical calibration timing.',
                'Patchbay routing and actual analog output remain unobserved; no cable fault inferred.'])
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('records','runs')},indent=2))

if __name__=='__main__':main()
