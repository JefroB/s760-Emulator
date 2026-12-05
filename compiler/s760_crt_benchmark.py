"""Nominal Timer1 throughput measurement with independent native elapsed-time checks."""
import json,struct
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_diagnostic_build import build
from compiler.s760_diagnostic_disk import extract
from compiler.s760_startup_probe import run_fixture,assert_initialization

def decode(report):
    rows=[]
    for r in report['records']:
        if r['phase']!=2:continue
        b=bytes.fromhex(r['payload_hex']);assert len(b)==40 and b[:8]==b'S76CRT1\0',r
        version,case,fast,words,frames,state=struct.unpack_from('<6H',b,8)
        ticks,verify,fps=struct.unpack_from('<3I',b,20);gap=struct.unpack_from('<H',b,32)[0];hz=struct.unpack_from('<I',b,34)[0]
        assert version==1 and case==r['test'] and 100<=case<=105 and not state and ticks and verify and hz==1000000
        assert r['automatic']==1 and r['operator']==0 and struct.unpack_from('<H',b,38)[0]==0
        assert fps==((frames*100000000)//ticks if case>=102 else 0)
        rows.append(dict(case=case,batched=bool(fast),words_per_update=words,updates=frames,ticks=ticks,verify_ticks=verify,updates_per_second=fps/100,timer_hz_nominal=hz,max_sample_gap_ticks=gap))
    return rows

def execute(work,runtime,mutation=None,existing=None):
    work=Path(work);work.mkdir(parents=True,exist_ok=False)
    if existing:
        base=Path(existing);image=base/'S760DIAG.IMG';m=json.loads((base/'package.json').read_text())
    else:image,m=build(work/'build',runtime,profile='crt-bench',crt_mutation=mutation)
    base=(ROOT/'compiler/diagnostic/crt_observer.lua').read_text().split('local allow_hires=true')[0]
    lua=base+"""
local exported=false;local age=0;local pressed=false;local invalid_before;local invalid_after;local timings={}
_G.perf_mark_tap=p:install_write_tap(s.perf_mark,s.perf_mark+1,'perf-mark',function(a,d,mask)
 if d==10 then invalid_before={status_reads,word_writes,word_reads}
 elseif d==11 then invalid_after={status_reads,word_writes,word_reads}
 elseif d==1 or d==2 then timings[#timings+1]='['..p:read_u16(s.perf_case)..','..d..','..string.format('%.9f',m.time:as_double())..']' end
end)
_G.perf_phase_tap=p:install_write_tap(s.perf_phase,s.perf_phase+1,'perf-phase',function(a,d,mask) if d==3 then snapshot('benchmark-final') end end)
emu.register_frame_done(function()
 local phase=p:read_u16(s.perf_phase)
 if phase==1 then age=age+1;if age>=6 and not pressed then snapshot('before');m.ioport.ports[':PANEL2']:field(1):set_value(1);pressed=true end
 elseif phase==2 then m.ioport.ports[':PANEL2']:field(1):set_value(0);age=0
 elseif phase==5 or phase==9 then
  m.ioport.ports[':PANEL2']:field(1):set_value(0);age=age+1
  if age>5 and not exported then snapshot('complete');m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true end
 end
end)
function peripheral_finish()
 local f=assert(io.open('benchmark-observer.json','w'))
 f:write('{"protocol_violations":'..violations..',"timings":['..table.concat(timings,',')..']')
 if invalid_before and invalid_after then f:write(',"invalid_before":['..table.concat(invalid_before,',')..'],"invalid_after":['..table.concat(invalid_after,',')..']') end
 f:write('}');f:close();assert(exported,'CRT benchmark did not finish/export')
end
"""
    obs=work/'observer.lua';obs.write_text(lua)
    arrays={n:1 for n in ['crt_test_active','perf_phase','perf_mark','perf_case','perf_error','perf_state_errors']}
    o=run_fixture(image,m['symbols'],work/'native',arrays=arrays,observer_extension=obs,environment={'S760_NATIVE_VALUE_ENCODER':'1'},max_frames=12000)
    assert_initialization(o,image,work/'native');native=work/'native';q=json.loads((native/'benchmark-observer.json').read_text());assert q['protocol_violations']==0,q
    export=native/'floppy-export.img';report=extract(export);assert report['valid'],report
    if mutation in ('busy','restore'):
        assert o['perf_phase']==[9] and o['perf_error']==([7] if mutation=='busy' else [31]),o
        assert export.read_bytes()==image.read_bytes() and not report['records']
        result=dict(image_sha256=digest(image),mutation=mutation,rejected_by_guest=True,error=o['perf_error'][0],state=o['perf_state_errors'][0],protocol=q,rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'])
    else:
        assert o['perf_phase']==[5] and o['perf_error']==[0] and o['perf_state_errors']==[0],o
        assert q['invalid_before']==q['invalid_after'],'invalid calls touched VDP'
        rows=decode(report);assert [r['case'] for r in rows]==list(range(100,106)),rows
        mismatches=[]
        for row in rows:
            t=[v[2] for v in q['timings'] if v[0]==row['case']];assert len(t)==2 and t[1]>t[0]
            elapsed=t[1]-t[0];error=abs(row['ticks']/1000000-elapsed)
            if error>0.002+elapsed*0.02:mismatches.append(dict(case=row['case'],guest=row['ticks']/1000000,native_elapsed=elapsed))
            row['native_elapsed_seconds']=elapsed
            assert row['max_sample_gap_ticks']<60000,'sampling gap risks unobserved wrap'
        if mutation=='timing':assert mismatches,'wrong guest timebase escaped independent oracle'
        else:assert not mismatches,mismatches
        assert rows[1]['ticks']<rows[0]['ticks'],'batch control failed to improve native equal workload'
        if mutation!='timing':assert min(rows[4]['updates_per_second'],30)*0.85<=rows[5]['updates_per_second']<=30.2,rows[5]
        before=image.read_bytes();after=export.read_bytes();assert before[:2053*512]==after[:2053*512] and before[2065*512:]==after[2065*512:]
        snapshot=(native/'benchmark-final.vram').read_bytes();inherited=(native/'inherited.vram').read_bytes();assert snapshot[:4096]==inherited[:4096]
        expected=bytearray(bytes([0x55,0x55,0x55,0xff])*16000)
        for y in range(80,112):
            for x in range(16):
                v=255 if x==(89%16) else 0;offset=2*(y*80+24+x*2);expected[offset:offset+4]=bytes([v,v,v,255])
        assert snapshot[0x1800:0x11200]==expected,'independent final framebuffer mismatch'
        result=dict(image_sha256=digest(image),mutation=mutation,rejected_by_host=bool(mismatches),timing_mismatches=mismatches,rows=rows,native_equal_workload_speedup=rows[0]['ticks']/rows[1]['ticks'],protocol=q,extraction=report,rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'])
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return image,m,result

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extract',required=True,type=Path)
    args=parser.parse_args()
    report=extract(args.extract)
    if not report['valid']:raise SystemExit(json.dumps(report,indent=2))
    print(json.dumps(dict(journal=report,measurements=decode(report)),indent=2))
