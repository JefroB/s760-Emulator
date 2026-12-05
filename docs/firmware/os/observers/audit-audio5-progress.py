"""Check saved AUD5 progress against native bus reads, without compiler imports."""
import argparse
import json
import struct
import zlib
from pathlib import Path


def audit(native):
    image=(native/'floppy-export.img').read_bytes()
    record=image[2054*512:2055*512]
    assert record[:8]==b'S76LOG1\0' and zlib.crc32(record[:508])==struct.unpack_from('<I',record,508)[0]
    assert struct.unpack_from('<H',record,16)[0]==160 and record[20]==2
    assert struct.unpack_from('<H',record,24)[0]==106
    summary=struct.unpack_from('<53H',record,42)
    assert summary[0]==3
    got=list(struct.unpack_from('<10I',record,42+64))
    positions={4:[],20:[]};slot=None;low=None
    for kind,a,d,mask,*_ in json.loads((native/'audio-bus.json').read_text()):
        if kind or mask!=65535: continue
        if a in (0xc240,0xc340):slot=(a-0xc200)//16;low=None
        elif a==0xc010 and slot is not None:low=d
        elif a==0xc012 and slot is not None:
            assert low is not None
            positions[slot].append((((d<<16)|low)&0x7ffffff)>>3)
            slot=low=None
    expected=[]
    for s in (4,20):
        values=positions[s];assert values
        expected += [values[0],values[-1],min(values),max(values),sum(b<a for a,b in zip(values,values[1:]))]
    assert got==expected,(got,expected)
    assert summary[52]==len(positions[4])==len(positions[20])
    return dict(polls=summary[52],positions=positions,statistics=got,independent_bus_match=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('native',type=Path);a=p.parse_args()
    result=audit(a.native)
    (a.native.parent/'progress-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='positions'}))
