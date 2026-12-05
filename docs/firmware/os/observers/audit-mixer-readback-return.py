"""Independent stdlib readback-journal and untouched-media audit.

Does not call the compiler decoder or equate a valid journal with IC30 parity.
Raw program words stay private; the report publishes hashes/counts only.
"""
import argparse,hashlib,json,struct,zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
PACKAGE=ROOT/'compiler/dist/s760-mixer-readback-20261029'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def audit(raw,baseline,profile,original):
    assert len(raw)==len(baseline)==0x168000
    assert sha(baseline)=='b2344bb99863e3f20d5ffacfd462857ed7a7bfb2a1600bed2315f56f3dc1312c'
    assert sha(original)=='3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
    # Journal append region2053..2847; headers, firmware, reference data,
    # unused tail sectors and every other byte must remain identical.
    assert raw[:2053*512]==baseline[:2053*512] and raw[2848*512:]==baseline[2848*512:]
    records=[];gap=False
    for sector in range(2053,2848):
        block=raw[sector*512:(sector+1)*512]
        if not any(block):gap=True;continue
        assert not gap and block[:8]==b'S76LOG1\0'
        assert zlib.crc32(block[:508])==struct.unpack_from('<I',block,508)[0]
        seq,run,test,attempt,phase,automatic,operator,version,size=struct.unpack_from('<IIHHBBBBH',block,8)
        assert seq==len(records)+1 and run and attempt==version==1
        assert phase in (1,2) and automatic==operator==0 and size<=466
        assert block[26:42].hex()=='0604b6a1bb6c960fe35ebee7ad39e33c'
        assert not any(block[42+size:508])
        records.append((run,test,phase,block[42:42+size]))
    ids=sorted({r[0] for r in records});assert ids
    high=0;expected={}
    for row in profile['initial']:
        address=int(row['physical'],16);value=int(row['data'],16)
        if address==0x101c02:high=value
        elif address==0x101c06 and value<200:expected[value]=high
    assert set(expected)==set(range(200))
    states=[dict(expected)]
    for channel in (1,13):
        state=dict(states[-1]);offset=0x4800+0x2be*1024+((0xb45c+channel*4)&0x3fff)
        a,b,c,d=original[offset:offset+4]
        state[a]&=0xff00;state[b]&=255
        state[c]=(state[c]&0xff00)|1;state[d]=(state[d]&255)|0x100
        states.append(state)
    reports=[]
    for run in ids:
        rows=[r for r in records if r[0]==run]
        assert [(r[1],r[2]) for r in rows]==[(test,phase) for test in range(249,271) for phase in (1,2)]
        assert all(not r[3] for r in rows if r[2]==1)
        complete=[r for r in rows if r[2]==2]
        assert struct.unpack('<4H',complete[0][3])==(1,5,200,0xdc02)
        values=[]
        for index,row in enumerate(complete[1:21]):
            assert len(row[3])==108
            words=struct.unpack('<54H',row[3]);assert words[:4]==(1,index//4,index%4*50,50)
            values.extend(words[4:])
        summary=struct.unpack('<4H',complete[-1][3]);snapshots=[values[i:i+200] for i in range(0,1000,200)]
        repeated=sum(a!=b for a,b in zip(snapshots[3],snapshots[4]))
        assert summary==(1,1000,0,repeated)
        matches=[sum(snapshot[i]==state[i] for i in range(200)) for snapshot,state in zip(snapshots[1:4],states)]
        reports.append(dict(run=run,read_words=1000,map_mismatches=0,repeat_differences=repeated,
            initial_and_routed_highword_matches_out_of_200=matches,
            snapshot_sha256=[sha(struct.pack('<200H',*s)) for s in snapshots],
            snapshot_distinct_counts=[len(set(s)) for s in snapshots],
            interpretation='valid observations; match counts do not establish the IC30 ISA/arithmetic'))
    return dict(image_sha256=sha(raw),records=len(records),runs=reports,
                changed_sectors=[i for i in range(2880) if raw[i*512:(i+1)*512]!=baseline[i*512:(i+1)*512]])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('image',type=Path);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--kind',choices=['native','physical','unspecified'],default='unspecified')
    args=ap.parse_args()
    files=json.loads((PACKAGE/'frozen-files.json').read_text())
    assert all(sha((PACKAGE/name).read_bytes())==value for name,value in files.items())
    result=audit(args.image.read_bytes(),(PACKAGE/'S760MEQ1.IMG').read_bytes(),
        json.loads((PACKAGE/'build/board-events.json').read_text()),(ROOT/'roms/System/S760224.IMG').read_bytes())
    result.update(source_kind=args.kind,frozen_files_verified=len(files),auditor_sha256=sha(Path(__file__).read_bytes()))
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='changed_sectors'},indent=2))
