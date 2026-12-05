"""Independent native bank execution reference and read-only acceptance CLI."""
import argparse,json
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup

def reference(which,n,wide):
    # Separate arithmetic recurrence; no target implementation imports.
    if n==0:return ((wide^(wide>>16))+(11 if which==0 else 19))&65535
    step=0x10001 if which==0 else 0x20003
    return (reference(1-which,n-1,(wide+step)&0xffffffff)+(3 if which==0 else 7))&65535


def assert_banked(o,image,native):
    assert_startup(o,image,native)
    result=o['bank_results']
    expected=[reference(0,3,0x12345678),reference(1,2,0xabcdefff),1,1,32,
              0] # byte hash below is independent of guest code
    data=[(i*7+3)&255 for i in range(32)];hash=0
    for byte in data:hash=(hash*33+byte)&65535
    expected[5]=hash;expected += [32,37,reference(0,1,0x87654321),reference(0,3,0x12345678),0xbeef,0xcafe]
    assert result[:12]==expected,'banked call/result/sentinel mismatch'
    assert result[12]>=15 and result[14]>result[12]
    assert result[13]==reference(0,1,0x12345678) and result[15]==160
    assert result[16]==result[14]*11 and result[17]==1 and result[18:]==[0]*14,'banked ISR call/pointer identity failed'
    assert o['output']==[data[i]|data[i+1]<<8 for i in range(0,32,2)],'far boundary bytes mismatch'
    events=o['bank_events'];assert events
    assert all(e[5]&0x2ff==0 and e[6]==0 for e in events),'selector update without exclusion'
    assert any(e[0]==0x10c and e[1]==240 for e in events)
    assert any(e[0]==0x10c and e[1]==256 for e in events)
    assert any(e[0]==0x10c and e[1]==32 for e in events)
    irq=o['irq_events'];assert {64,80}<={e[8] for e in irq}
    s=o['symbols']
    assert any(s['__s760_bank_enter']<=e[-1]<s['s760_bank_setjmp'] for e in irq),'no asynchronous bank entry/return interruption'
    assert all(e[14:22]==list(reversed(e[6:14])) for e in irq),'IRQ saved selector mismatch'
    assert min(e[4] for e in events)>=0x1108,'bank/IRQ stack budget exceeded'



def execute(work,runtime,optimization='O2'):
    work=Path(work)
    image,symbols=build_fixture(work,runtime,application=ROOT/'compiler/examples/banked',optimization=optimization)
    observed=run_fixture(image,symbols,work/'native',arrays={'bank_results':32,'output':16},bank_observation=True)
    assert_banked(observed,image,work/'native')
    return observed

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('-O',choices=['0','1','2','s'],default='2')
    args=parser.parse_args(argv)
    o=execute(args.work,args.runtime,'O'+args.O)
    print(json.dumps(dict(result='passed',irq_entries=len(o['irq_events']),selector_updates=len(o['bank_events']),observation=str(args.work/'native/diagnostic.json')),indent=2))

if __name__=='__main__':main()
