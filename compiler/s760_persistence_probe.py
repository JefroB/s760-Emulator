"""Focused persistence disk: external panel input, independent bus and disk checks."""
import json
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_persistence_build import build
from compiler.s760_startup_probe import run_fixture,assert_initialization
from compiler.s760_diagnostic_disk import extract
from compiler.s760_floppy_completion import check_transfer

def observe(image,m,work,action='save'):
    work=Path(work);work.mkdir(parents=True,exist_ok=False)
    base=(ROOT/'compiler/targets/s760/floppy-completion-observer.lua').read_text()
    prefix=base.split('local exported=false')[0].replace('s.read_probe_active','s.persist_phase').replace('mode==0xd6','mode==0xd6 or mode==0xfa')
    finish=base[base.index('function peripheral_finish()'):]
    ui="""
local exported=false;local step=0;local age=0
emu.register_frame_done(function()
 age=age+1;local phase=p:read_u16(s.persist_phase)
 local function f1(v) m.ioport.ports[':PANEL2']:field(1):set_value(v) end
 local function f2(v) m.ioport.ports[':PANEL3']:field(1):set_value(v) end
 if step==0 and ACTION=='interrupted' and phase==9 then step=10;age=0
 elseif step==0 and phase==2 then
  if ACTION=='reboot' then step=10;age=0
  else f1(1);step=1 end
 elseif step==1 and phase==3 then f1(0);step=2;age=0
 elseif step==2 and age>=5 then f2(1);step=3
 elseif step==3 and phase==2 then f2(0);step=4;age=0
 elseif step==4 and age>=5 then
  if ACTION=='cancel' then step=10;age=0 else f1(1);step=5 end
 elseif step==5 and phase==3 then f1(0);step=6;age=0
 elseif step==6 and age>=5 then
  if ACTION=='protected' then m.ioport.ports[':NATIVE_MEDIA']:field(0x20):set_value(1) end
  f1(1);step=7
 elseif step==7 and (phase==5 or phase==9) then f1(0);step=10;age=0
 elseif step==10 and age>=5 and not exported then m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true end
end)
""".replace('ACTION',json.dumps(action))
    observer=work/'observer.lua';observer.write_text(prefix+ui+finish)
    arrays={name:1 for name in ['persist_phase','persist_prior','persist_error','persist_neighbors']}
    o=run_fixture(image,m['symbols'],work/'native',arrays=arrays,observer_extension=observer,max_frames=12000)
    assert_initialization(o,image,work/'native')
    after=work/'native/floppy-export.img';before=Path(image).read_bytes();raw=after.read_bytes()
    phase=o['persist_phase'][0];prior=o['persist_prior'][0]
    assert o['persist_error']==([12] if action=='protected' else [22] if action=='interrupted' else [0]),o
    assert phase==(5 if action=='save' else 9 if action in ('protected','interrupted') else 2),o
    parsed=extract(after);assert parsed['valid'],parsed
    if action=='save':
        assert o['persist_neighbors']==[1]
        first=2053+prior*2
        assert raw[:first*512]==before[:first*512] and raw[(first+2)*512:]==before[(first+2)*512:],'write escaped its two journal sectors'
        assert len(parsed['records'])==(prior+1)*2 and parsed['attempts'][-1]['status']=='pass',parsed
    else:assert raw==before,'unconfirmed or reboot operation changed disk'
    transfers=json.loads((work/'native/completion-trace.json').read_text());writes=0;reads=0
    for t in transfers:
        mode=t[0]['mode']
        if action=='protected' and mode==0xfa:
            try:check_transfer(t,mode=mode)
            except AssertionError:continue
            raise AssertionError('protected write unexpectedly succeeded')
        check_transfer(t,mode=mode)
        if mode==0xfa:writes+=1
        else:reads+=1
    assert writes==(2 if action=='save' else 0)
    result=dict(action=action,image_sha256=digest(image),export_sha256=digest(after),prior_runs=prior,reads=reads,writes=writes,phase=phase,error=o['persist_error'][0],native_sha256=o['native_sha256'],rom_sha256=o['rom_sha256'],extraction=parsed)
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return after,result

def execute(work,runtime):
    work=Path(work);work.mkdir(parents=True,exist_ok=False)
    image,m=build(work/'build',runtime);records=[]
    for name,action in [('cancel','cancel'),('protected','protected'),('first-save','save')]:
        exported,r=observe(image,m,work/name,action);records.append(r)
    persisted,r=observe(exported,m,work/'reboot','reboot');assert r['prior_runs']==1;records.append(r)
    assert extract(persisted)['attempts']==[dict(run=1,test=250,attempt=1,status='pass')]
    from compiler.s760_persistence_verify import verify
    verify(image,persisted)
    interrupted=work/'interrupted.img';raw=bytearray(exported.read_bytes());raw[2054*512:2055*512]=bytes(512)
    with interrupted.open('xb') as f:f.write(raw)
    _,r=observe(interrupted,m,work/'interrupted','interrupted');assert r['extraction']['attempts'][0]['status']=='unfinished';records.append(r)
    (work/'results.json').write_text(json.dumps(records,indent=2)+'\n');return image,m,records
