"""Independent multi-translation-unit C applications on actual S-760 startup."""
import json,math,struct,argparse,shutil
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup
from compiler.mcs96_objects import read_object

EXAMPLES=ROOT/'compiler/examples/c_native'


def expected_packets():
    return [8,4,11,(-20)&65535,24,0x89abcdef+0x10003,9,(-17)&65535,0x89abcdef,
            0x7610,22,31,13,0,math.comb(12,5),65533+17+255+0x12345678+7+65533,
            37*3+7,(0x1234*2)^0xa55a,(51*3+7)^0x55aa,1,2,81,
            0x760,0x761,0x761,1,9,10,0,1,20,0xfedcba9876543210//0x1234567,0xfedcba9876543210%0x1234567,
            (-300>>3)&65535,1,1,83,10,1,31,0,1,0x33,0xcba9]


def expected_numeric():
    result=[]
    for i in range(8):
        a=i-4;b=(7-i)/8
        result += [struct.unpack('<I',struct.pack('<f',a+b))[0],
                   struct.unpack('<Q',struct.pack('<d',a*2-b))[0],
                   ((0x1122334455667788+i)*3+7)//5,
                   int(a+b)&0xffff]
    return result


def expected_sequencer():
    events=[(0,60,90),(2,64,100),(4,67,70),(6,72,120),(7,55,80),(11,60,0),
            (12,76,110),(16,64,0),(20,55,0),(23,79,60),(28,72,0),(31,76,0)]
    voices=[dict(note=0,velocity=0,start=0,end=0) for _ in range(4)]
    stolen=energy=0;fingerprint=2166136261;result=[]
    for tick in range(40):
        for when,note,velocity in events:
            if when!=tick:continue
            if not velocity:
                for voice in voices:
                    if voice['note']==note:voice['velocity']=0
            else:
                free=[i for i,v in enumerate(voices) if v['velocity']==0]
                slot=free[0] if free else min(range(4),key=lambda i:voices[i]['start'])
                stolen+=not free
                voices[slot]=dict(note=note,velocity=velocity,start=tick,end=tick+17)
        active=[v for v in voices if v['velocity'] and v['end']>tick]
        for voice in voices:
            if voice['end']<=tick:voice['velocity']=0
        levels=[v['velocity']*(v['note']+1) for v in active]
        value=sum(levels);energy+=sum(x*x for x in levels)
        fingerprint=((fingerprint^value)*16777619)&0xffffffff;result.append(value)
    return result+[stolen,energy,fingerprint]+[v['note']+(v['velocity']<<8) for v in voices]


def execute(work,runtime,*,application='packets',optimization='O2',wrong_result=False,omit_store=False,verify=True,source=None):
    work=Path(work).resolve();source=Path(source) if source is not None else EXAMPLES/application
    # Controls compile changed authored source; observation stays read-only.
    if wrong_result or omit_store:
        source=work.with_name(work.name+'-source');shutil.copytree(EXAMPLES/application,source)
        if wrong_result:
            if application!='sequencer':raise ValueError('wrong-result control requires sequencer')
            path=source/'engine.c';text=path.read_text();assert '16777619UL' in text;path.write_text(text.replace('16777619UL','16777621UL'))
        if omit_store:
            if application!='packets':raise ValueError('volatile control requires packets')
            path=source/'application.c';text=path.read_text();old='tx_word=(uint16_t)(b^0xffff);';assert old in text;path.write_text(text.replace(old,'; /* missing store control */'))
    image,symbols=build_fixture(work,runtime,optimization=optimization,application=source,
                                cxx_banked=application=='numeric')
    meta_path=work/'fixture.json';meta=json.loads(meta_path.read_text(encoding='utf-8'))
    meta.update(c_application=application,c_probe_sha256=digest(ROOT/'compiler/s760_c_probe.py'),
                c_negative_control='wrong-result' if wrong_result else 'missing-store' if omit_store else None)
    meta_path.write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    arrays=dict(app_results=256,app_count=1);bus=None
    if application=='packets':
        module=read_object(work/'project/src/app-application.s76o');size=module.sections['.text.app_run'].location_counter
        bus=dict(stage='app_stage',start=symbols['app_run'],end=symbols['app_run']+size,ports=[('tx_byte',1),('tx_word',2)])
    native=work/'native';o=run_fixture(image,symbols,native,arrays=arrays,bus=bus)
    if verify:assert_c(o,image,native,application=application)
    return o


def assert_c(o,image,native,*,application):
    assert_startup(o,image,native)
    expected={'packets':expected_packets,'sequencer':expected_sequencer,'numeric':expected_numeric}[application]()
    assert o['app_count']==[len(expected)],'application record count mismatch'
    words=o['app_results'];values=[sum(words[i*4+j]<<(16*j) for j in range(4)) for i in range(64)]
    if application=='packets':
        a=o['symbols']['tx_byte'];b=o['symbols']['tx_word']
        expected_bus=[1,a,0x11,255,1,b,0x3456,65535,0,a,0x11,255,1,a,0x33,255,0,b,0x3456,65535,1,b,0xcba9,65535]
        assert o['application_bus']==expected_bus,'C volatile bus width/order/count mismatch'
    assert values==expected+[0]*(64-len(expected)),f'{application} results mismatch: '+str([(i,a,b) for i,(a,b) in enumerate(zip(values,expected)) if a!=b])


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True)
    p.add_argument('--application',choices=['packets','sequencer','numeric'],default='packets');p.add_argument('-O',choices=['0','1','2','s'],default='2');a=p.parse_args(argv)
    o=execute(a.work,a.runtime,application=a.application,optimization='O'+a.O)
    print(json.dumps(dict(result='passed',application=a.application,results=o['app_count'][0],observation=str(a.work/'native/diagnostic.json')),indent=2))


if __name__=='__main__':main()
