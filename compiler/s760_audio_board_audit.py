"""Ordered captured-firmware contract, independent of the profile emitter."""
import json
from pathlib import Path


def audit(native, events, os_image, capture_only=False, initialize=True):
    rows=json.loads((Path(native)/'audio-bus.json').read_text())
    enabled=next(i for i,r in enumerate(rows) if r[:3]==[1,0xc002,0x10 if capture_only else 0x30])
    downstream=[r for r in rows[:enabled] if 0xd000<=r[1]<=0xdc0a]
    raw=Path(os_image).read_bytes()
    tags=raw[0xb745c:0xb74bc]
    expected=list(events['initial']) if initialize else []
    for channel in (() if capture_only else (1,13)):
        for source in events['note']:
            row=dict(source);address=int(row['physical'],16)-0x100000+0xc000
            value=int(row['data'],16)
            if row['kind']=='W':
                if address==0xd040:value=channel
                if address in (0xdc04,0xdc06) and value in (37,39,38,40):
                    value=tags[channel*4+(37,39,38,40).index(value)]
                if address==0xdc06 and value in (549,550):
                    value=512|tags[channel*4+(0 if value==549 else 2)]
            row['data']=value;expected.append(row)
    tail=[(0xdc00,2047),(0xdc06,558),(0xdc00,0),(0xdc06,559),
          (0xdc00,0),(0xdc06,684),(0xdc00,2047),(0xdc06,685),
          (0xd012,8194),(0xd010,0)]
    if capture_only:tail=[(0xdc00,2047),(0xdc06,549),(0xdc00,0),(0xdc06,550),(0xdc00,0),(0xdc06,675),(0xdc00,2047),(0xdc06,676)]
    assert [(r[1],r[2]) for r in downstream[-len(tail):]]==tail,'board stereo mask/pan'
    downstream=downstream[:-len(tail)]
    assert len(downstream)==len(expected),'complete board setup missing'
    previous=None
    for got,wanted in zip(downstream,expected):
        assert got[0]==(wanted['kind']=='W')
        assert got[1]==int(wanted['physical'],16)-0x100000+0xc000 and got[3]==65535
        if not got[0]:previous=got[2];continue
        value=wanted['data'] if isinstance(wanted['data'],int) else int(wanted['data'],16)
        if wanted['fetch']=='002D' and wanted['pc'] in ('AFBE','AFDF','B000'):
            assert previous is not None
            value=((previous&0xff00)|(value&255)) if wanted['pc']=='AFDF' else ((previous&255)|(value&0xff00))
        assert got[2]==value,('board transaction',got,value)
    assert [r[1:3] for r in rows[enabled:] if r[0]==1 and r[1] in (0xd012,0xd010)]==[[0xd012,0],[0xd010,0]]
    return dict(transactions=len(expected),channels=[] if capture_only else [1,13],complete_board_sequence=True,cleanup=True,physical_status='pending')
