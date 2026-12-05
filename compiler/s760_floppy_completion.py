"""Independent observed-bus contract for successful authored floppy reads.

This checks protocol evidence, not electrical timing or silicon behavior.
"""
def check_transfer(events, *, mode=0xd7):
    kinds=[e['kind'] for e in events]
    def fail(message):raise AssertionError('FDC completion: '+message)
    if not events or kinds[0]!='arm':fail('missing transfer arm')
    if mode not in (0xd7,0xfa) or events[0]['count']!=512 or events[0]['mode']!=mode:fail('not the expected bounded transfer')
    try:
        zero=next(i for i,e in enumerate(events) if e['kind']=='count' and e['value']==0)
        read=next(i for i,e in enumerate(events) if e['kind']=='latch-read')
        ack=next(i for i,e in enumerate(events) if e['kind']=='ack')
        result=next(i for i,e in enumerate(events) if e['kind']=='result')
    except StopIteration:fail('missing count, latch read, acknowledgment or results')
    writes=[(i,e) for i,e in enumerate(events) if e['kind']=='latch-write']
    if len(writes)!=2:fail('need exactly two completion latch writes')
    (high,h),(low,l)=writes
    if not 0<zero<read<high<low<ack<result:fail('completion/result ordering')
    initial=events[read]['value']
    if h['value']!=(initial|3) or l['value']!=((initial|3)&0xfd):fail('wrong latch masks or unrelated bits changed')
    if any(e.get('irq_enabled') or e.get('mask0') or e.get('mask1') for e in events[zero:ack+1]):fail('completion critical section interrupted')
    values=[e['value'] for e in events if e['kind']=='result']
    if len(values)!=7:fail('incomplete result phase')
    if values[0]&0xc0 or values[1] or values[2]:fail('controller error was suppressed')
    return dict(qualified='observed software protocol only',result=values,latch_initial=initial,latch_final=l['value'])

def check_trace(transfers,expected):
    if len(transfers)!=expected:raise AssertionError('FDC completion: wrong transfer count')
    return [check_transfer(v) for v in transfers]
