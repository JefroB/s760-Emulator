"""Compare emitted scalar TVF transactions with an independently captured note.

This does not validate mixer silicon, or infer a meaning for D018 commands.
"""


def audit(rows, baseline, channels=(1,13)):
    expected=[]
    for r in baseline['note']:
        a=int(r['physical'],16)-0x100000+0xc000
        if r['kind']=='W' and 0xd000<=a<=0xd040 and a not in (0xd010,0xd012):
            expected.append((a,int(r['data'],16)))
    if not expected or expected[0]!=(0xd018,0xa) or expected[-1]!=(0xd030,0xbfff):
        raise ValueError('unidentified baseline scalar lifecycle')
    stop=next(i for i,r in enumerate(rows) if r[:3]==[1,0xc002,0x30])
    selected=[r for r in rows[:stop] if r[0]==1 and 0xd000<=r[1]<=0xd040
              and r[1] not in (0xd010,0xd012)]
    starts=[i for i,r in enumerate(selected) if r[1:3]==[0xd018,0xa]]
    if len(starts)!=len(channels):raise ValueError('missing note command lifecycle')
    minimum=None
    for start,ch in zip(starts,channels):
        actual=selected[start:start+len(expected)]
        want=[(a,ch if a==0xd040 else v) for a,v in expected]
        if [(r[1],r[2]) for r in actual]!=want:raise ValueError('scalar transaction order/value differs')
        if any(r[3]!=65535 for r in actual):raise ValueError('partial scalar write')
        intervals=[b[5]-a[5] for a,b in zip(actual,actual[1:])]
        # Original 46C2 contains fourteen NOPs; recorded largest adjacent
        # amplitude target-to-restore delay is 11.5us. This conservative bound
        # checks emitted helper spacing; it is not a hardware maximum/minimum.
        if min(intervals)<0.000012:raise ValueError('scalar settling interval below audit bound')
        minimum=min(intervals) if minimum is None else min(minimum,min(intervals))
    return dict(channels=list(channels),writes_per_note=len(expected),
                minimum_adjacent_seconds=minimum,activity_masks='owned by media.c',
                physical_qualified=False)
