"""Independent failed-return audit; report tone failure without waiving integrity."""
import argparse,hashlib,json,runpy,struct,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
WORK=ROOT/'temp/work/authored-aut1-return-20261030'
PACKAGE=ROOT/'compiler/dist/s760-authored-audio-20261030'
BUILD='c81474c94594fd89a6c2581262489f8d'
metrics=runpy.run_path(str(Path(__file__).with_name('audit-two-return.py')))['metrics']
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(raw,baseline,build_id=BUILD):
 assert len(raw)==len(baseline)==1474560
 rows=[]
 for sector in range(2053,2848):
  b=raw[sector*512:(sector+1)*512]
  if not any(b):assert not any(raw[sector*512:2848*512]);break
  assert b[:8]==b'S76LOG1\0' and zlib.crc32(b[:508])==struct.unpack_from('<I',b,508)[0]
  seq,run,test,attempt,phase,auto,operator,version,size=struct.unpack_from('<IIHHBBBBH',b,8)
  assert seq==len(rows)+1 and run==attempt==version==1 and b[26:42].hex()==build_id
  assert phase in (1,2) and size<=466 and (phase!=1 or size==auto==operator==0)
  rows.append(dict(test=test,phase=phase,auto=auto,operator=operator,payload=b[42:42+size]))
 assert len(rows)==10 and [r['test'] for r in rows]==[160,160,161,161,162,162,163,163,164,164]
 assert [r['phase'] for r in rows]==[1,2]*5
 changed=[i for i in range(2880) if raw[i*512:(i+1)*512]!=baseline[i*512:(i+1)*512]]
 assert changed==list(range(2053,2063))
 s=list(struct.unpack('<56H',rows[1]['payload']))
 assert s[:6]==[4,0,256,1,44100,256] and s[16:23]==[3,3,3,0,0,0,0]
 assert s[53]==0 and rows[1]['operator']==0
 assert all((s[23+i]&m)==(s[29+i]&m) for i,m in enumerate((0xf0,0x41,0x0c)))
 samples=[]
 for chunk,r in enumerate(rows[3::2]):
  assert len(r['payload'])==264 and struct.unpack_from('<4H',r['payload'])==(1,chunk,256,64)
  assert r['auto']==r['operator']==0
  samples.extend(struct.iter_unpack('<hh',r['payload'][8:]))
 checksum=0;channels=[]
 for side,period in enumerate((32,16)):
  values=[p[side] for p in samples];m=metrics(values,period)
  for v in values:checksum=(((checksum<<1)|(checksum>>15))&65535)^(v&65535)
  assert s[8+side*4:12+side*4]==[m['min']&65535,m['max']&65535,m['raw_crossings'],m['clipped']]
  assert m['hysteretic_crossings']==s[54+side] and 0x5aa5 not in values
  m['tone_pass']=m['max']-m['min']>=64 and not m['clipped'] and m['tone_fraction']>=.70 and m['other_fraction']<=.10
  channels.append(m)
 assert checksum==s[6]
 passed=all(c['tone_pass'] for c in channels)
 assert rows[1]['auto']==(1 if passed else 2) and bool(s[7])!=passed
 return dict(records=10,changed_sectors=changed,frames=256,capture_error=0,guards=0,restored=True,channels=channels,passed=passed)
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--image',type=Path,default=WORK/'S760AUT1.IMG')
 parser.add_argument('--package',type=Path,default=PACKAGE)
 args=parser.parse_args()
 package=args.package
 meta=json.loads((package/'build/package.json').read_text());build_id=meta['build_id']
 raw=args.image.read_bytes();base=(package/'build'/meta['image_name']).read_bytes()
 assert sha(base)==meta['image_sha256']
 frozen=json.loads((package/'SHA256SUMS.json').read_text())
 assert all(sha((package/p).read_bytes())==h for p,h in frozen.items())
 result=audit(raw,base,build_id);faults=[]
 for name,offset,repair in [('crc',2054*512+100,False),('identity',2054*512+26,True),('guard',2054*512+42+53*2,True),('raw',2056*512+50,True),('outside',2848*512,False)]:
  b=bytearray(raw);b[offset]^=1
  if repair:
   start=offset//512*512;struct.pack_into('<I',b,start+508,zlib.crc32(b[start:start+508]))
  try:audit(b,base,build_id)
  except (AssertionError,ValueError,struct.error):faults.append(name)
  else:raise AssertionError(name)
 result.update(return_sha256=sha(raw),baseline_sha256=sha(base),build_id=build_id,frozen_files=len(frozen),rejected=faults)
 (args.image.parent/'independent-audit.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
