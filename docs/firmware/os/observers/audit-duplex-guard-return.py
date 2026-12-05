"""Independent stdlib audit: separate physical duplex guard and tone fields."""
import hashlib,json,runpy,struct,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
WORK=ROOT/'temp/work/duplex-guard-return-20261029'
PACKAGE=ROOT/'compiler/dist/s760-duplex-guard-20261029'
BUILD='3fc6e3e47d90e415bd13cddf5f4054ad'
RETURN='4e59e0d65d19f94d7743cacf224552ac3069d0536f674ba7aa139ea544211820'
metrics=runpy.run_path(str(Path(__file__).with_name('audit-two-return.py')))['metrics']
def sha(b):return hashlib.sha256(b).hexdigest()

def audit(raw,baseline):
 assert len(raw)==len(baseline)==1474560
 rows=[]
 for sector in range(2053,2848):
  b=raw[sector*512:(sector+1)*512]
  if not any(b):assert not any(raw[sector*512:2848*512]);break
  assert b[:8]==b'S76LOG1\0' and zlib.crc32(b[:508])==struct.unpack_from('<I',b,508)[0]
  seq,run,test,attempt,phase,auto,operator,version,size=struct.unpack_from('<IIHHBBBBH',b,8)
  assert seq==len(rows)+1 and run==attempt==version==1 and b[26:42].hex()==BUILD
  assert phase in (1,2) and size<=466 and (phase!=1 or size==auto==operator==0)
  rows.append(dict(test=test,phase=phase,auto=auto,operator=operator,payload=b[42:42+size]))
 assert len(rows)==10 and [x['test'] for x in rows]==[160,160,161,161,162,162,163,163,164,164]
 assert [x['phase'] for x in rows]==[1,2]*5
 changed=[i for i in range(2880) if raw[i*512:(i+1)*512]!=baseline[i*512:(i+1)*512]]
 assert changed==list(range(2053,2063))
 s=list(struct.unpack('<56H',rows[1]['payload']))
 assert s[:6]==[4,0,256,1,44100,256] and s[7]==0 and s[16:23]==[3,3,3,0,0,0,0]
 assert s[53:56]==[0,16,32] and rows[1]['auto']==1 and rows[1]['operator']==0
 # Match the SDK's declared ownership, not unrelated live port inputs.
 # Physical PORT2 bit5 differs C1->E1; calibration0/clock6 are restored.
 assert all((s[23+i]&mask)==(s[29+i]&mask) for i,mask in enumerate((0xf0,0x41,0x0c)))
 assert s[26]&0xf0==0x10 and s[28]&0x0c==4
 samples=[]
 for chunk,row in enumerate(rows[3::2]):
  assert len(row['payload'])==264 and struct.unpack_from('<4H',row['payload'])==(1,chunk,256,64)
  assert row['auto']==row['operator']==0
  samples.extend(struct.iter_unpack('<hh',row['payload'][8:]))
 checksum=0;channels=[]
 for side,period in enumerate((32,16)):
  values=[x[side] for x in samples];m=metrics(values,period);channels.append(m)
  for v in values:checksum=(((checksum<<1)|(checksum>>15))&65535)^(v&65535)
  assert s[8+side*4:12+side*4]==[m['min']&65535,m['max']&65535,m['raw_crossings'],m['clipped']]
  assert m['hysteretic_crossings']==s[54+side] and m['max']-m['min']>=64 and not m['clipped']
  assert m['tone_fraction']>=.70 and m['other_fraction']<=.10 and 0x5aa5 not in values
 assert checksum==s[6]
 return dict(records=10,changed_sectors=changed,frames=256,capture_error=0,separate_guard_ownership_flag=s[53],scratch_restored=bool(s[3]),board_owned_bits_restored=True,board_before=s[23:26],board_after=s[29:32],ownership_masks=[0xf0,0x41,0x0c],stable_counts=s[54:56],channels=channels,passed=True)

def main():
 raw=(WORK/'S760DUP1.IMG').read_bytes();baseline=(PACKAGE/'build/S760DUP1.IMG').read_bytes();assert sha(raw)==RETURN
 frozen=json.loads((PACKAGE/'SHA256SUMS.json').read_text());assert all(sha((PACKAGE/k).read_bytes())==v for k,v in frozen.items())
 result=audit(raw,baseline);faults=[]
 for name,offset,repair in [('CRC',2054*512+100,False),('build',2054*512+26,True),('sequence',2054*512+8,True),('guard',2054*512+42+53*2,True),('stable count',2054*512+42+54*2,True),('raw sample',2056*512+50,True),('program',0x4800,False),('outside scratch',2848*512,False)]:
  b=bytearray(raw);b[offset]^=1
  if repair:
   start=(offset//512)*512;struct.pack_into('<I',b,start+508,zlib.crc32(b[start:start+508]))
  try:audit(b,baseline)
  except (AssertionError,ValueError,struct.error):faults.append(name)
  else:raise AssertionError('accepted mutation '+name)
 result.update(returned_sha256=RETURN,delivered_sha256=sha(baseline),build_id=BUILD,frozen_files=len(frozen),negative_controls_rejected=faults,provenance='User physical S-760 return on K:, declared32MB GB-6/Gotek setup')
 (WORK/'independent-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
