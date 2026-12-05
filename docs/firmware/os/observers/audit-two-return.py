"""Independent stdlib audit of the identified physical S760TWO1 return."""
import hashlib,json,math,struct,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
WORK=ROOT/'temp/work/two-return-20261028'
PACKAGE=ROOT/'compiler/dist/s760-two-20261028'
BUILD='a37f0fb8abf0ea3ed73034b59bb81a07'
RETURN='5ab4c2b81f33600aae77a8eb3eacb2a75bcc62f61b21d8468078d1d71dde27a0'

def sha(b):return hashlib.sha256(b).hexdigest()
def metrics(v,period):
 mean=sum(v)/len(v);x=[a-mean for a in v];energy=sum(a*a for a in x)
 def power(p):
  a=sum(y*math.cos(2*math.pi*i/p) for i,y in enumerate(x));b=sum(y*math.sin(2*math.pi*i/p) for i,y in enumerate(x))
  return 2*(a*a+b*b)/(len(x)*energy) if energy else 0
 lo=min(v);hi=max(v);mid=(lo+hi)//2;band=(hi-lo)//8;state=None;cross=0
 for y in v:
  n=1 if y>mid+band else 0 if y<mid-band else state
  if state is not None and n!=state:cross+=1
  state=n
 naive=sum((v[i]>mid)!=(v[i-1]>mid) for i in range(1,len(v)))
 return dict(min=lo,max=hi,raw_crossings=naive,hysteretic_crossings=cross,tone_fraction=power(period),other_fraction=power(16 if period==32 else 32),clipped=sum(abs(y)>32000 for y in v))

def audit(raw,baseline):
 assert len(raw)==len(baseline)==1474560
 rows=[]
 for sector in range(2053,2848):
  b=raw[sector*512:(sector+1)*512]
  if not any(b):
   assert not any(raw[sector*512:2848*512]);break
  assert b[:8]==b'S76LOG1\0' and zlib.crc32(b[:508])==struct.unpack_from('<I',b,508)[0]
  seq,run,test,attempt,phase,automatic,operator,version,size=struct.unpack_from('<IIHHBBBBH',b,8)
  assert seq==len(rows)+1 and b[26:42].hex()==BUILD and version==1 and size<=466
  assert phase in (1,2) and (phase!=1 or size==automatic==operator==0)
  rows.append(dict(sector=sector,run=run,test=test,attempt=attempt,phase=phase,automatic=automatic,operator=operator,payload=b[42:42+size]))
 changed=[i for i in range(2880) if raw[i*512:(i+1)*512]!=baseline[i*512:(i+1)*512]]
 assert changed==list(range(2053,2053+len(rows)))
 assert len(rows)==44
 for i in range(0,len(rows),2):
  a,b=rows[i:i+2];assert a['phase']==1 and b['phase']==2 and all(a[k]==b[k] for k in ('run','test','attempt'))
 captures=[];dmas=[]
 for run in range(1,5):
  done=[x for x in rows if x['run']==run and x['phase']==2]
  if run%2:
   assert [x['test'] for x in done]==list(range(160,165))
   s=list(struct.unpack('<53H',done[0]['payload']));assert s[:6]==[3,0,256,1,44100,256] and s[16:23]==[3,3,3,0,0,0,0]
   assert done[0]['automatic']==(1 if not s[7] else 2) and not done[0]['operator']
   samples=[]
   for chunk,row in enumerate(done[1:]):
    assert struct.unpack_from('<4H',row['payload'])==(1,chunk,256,64) and len(row['payload'])==264
    samples.extend(struct.iter_unpack('<hh',row['payload'][8:]))
   checksum=0;channels=[]
   for side,period in enumerate((32,16)):
    v=[x[side] for x in samples];m=metrics(v,period);channels.append(m)
    for value in v:checksum=(((checksum<<1)|(checksum>>15))&65535)^(value&65535)
    assert s[8+side*4:12+side*4]==[m['min']&65535,m['max']&65535,m['raw_crossings'],m['clipped']]
   assert checksum==s[6]
   signal=all(x['max']-x['min']>=64 and not x['clipped'] and x['tone_fraction']>=.70 and x['other_fraction']<=.10 for x in channels)
   assert signal==(run==1)
   captures.append(dict(run=run,outputs='1/2' if run==1 else '3/4',signal_pass=signal,guest_pass=not s[7],channels=channels,restored=True,guard_result_separately_observable=False))
  else:
   assert [x['test'] for x in done]==[222]*5+[221]
   for stage,row in enumerate(done[:5],1):
    assert row['attempt']==stage and struct.unpack('<6H',row['payload'])==(1,stage,0,0,0,217) and row['automatic']==row['operator']==0
   w=list(struct.unpack('<132H',done[-1]['payload']));expected=[(0x51a7^(i*0x1021))&65535 for i in range(64)]
   assert w[:4]==[1,0,1,65535] and w[4:68]==w[68:]==expected and done[-1]['automatic']==1 and done[-1]['operator']==0
   dmas.append(dict(run=run,passed=True,bytes=128,write_verified_by_pio=True,read_verified=True,restored=True,post_dma_journal_works=True))
 return dict(records=len(rows),changed_sectors=changed,captures=captures,dma=dmas)

def main():
 raw=(WORK/'S760TWO1.IMG').read_bytes();baseline=(PACKAGE/'build/S760TWO1.IMG').read_bytes();assert sha(raw)==RETURN
 frozen=json.loads((PACKAGE/'SHA256SUMS.json').read_text())
 assert all(sha((PACKAGE/k).read_bytes())==v for k,v in frozen.items())
 report=audit(raw,baseline);faults=[]
 for name,offset,repair in [('CRC',2054*512+100,False),('build',2054*512+26,True),('sequence',2054*512+8,True),('DMA data',2074*512+50,True),('raw audio',2056*512+50,True),('program',0x4800,False),('unrelated scratch',2848*512,False)]:
  b=bytearray(raw);b[offset]^=1
  if repair:
   start=(offset//512)*512;struct.pack_into('<I',b,start+508,zlib.crc32(b[start:start+508]))
  try:audit(b,baseline)
  except (AssertionError,ValueError,struct.error):faults.append(name)
  else:raise AssertionError('accepted mutation '+name)
 report.update(returned_sha256=RETURN,delivered_sha256=sha(baseline),frozen_files=len(frozen),negative_controls_rejected=faults,provenance='User: first boot outputs1/2, second outputs3/4; hardware S-760')
 (WORK/'independent-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
