"""Bounded physical IC30 program-high-word observation; no invented DSP words.

The native device does not implement this readback. Native checks qualify boot,
bus discipline, journal fidelity and cleanup only, never IC30 semantics.
"""
import json
import struct
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler import s760_audio_diagnostic as audio
from compiler.s760_diagnostic_disk import extract

APP=r'''
#include <s760/startup.h>
#include <s760/runtime.h>
unsigned __s760_bsp_read16(unsigned);
void __s760_bsp_write16(unsigned,unsigned);
void __s760_board_audio_initial(void);
void __s760_board_audio_note(unsigned);
volatile unsigned mixer_group=65535,mixer_reads,mixer_selector_bad;
static unsigned snapshots[1000];
static void snapshot(unsigned group){
 unsigned selector=*(volatile unsigned *)0x10e;
 mixer_group=group;
 for(unsigned tag=0;tag<200;++tag){
  uint32_t irq=__s760_irq_save();
  __s760_bsp_write16(0xdc04,tag);
  /* The mapped ABI calls take longer than the original three-NOP settling
   * sequence. This is a settled read, not a zero-delay latency experiment. */
  snapshots[group*200+tag]=__s760_bsp_read16(0xdc02);
  __s760_irq_restore(irq);++mixer_reads;
 }
 if(*(volatile unsigned *)0x10e!=selector)mixer_selector_bad=1;
 mixer_group=65535;
 for(unsigned chunk=0;chunk<4;++chunk){
  int e=diag_start(250+group*4+chunk,1);if(e)fail_io(e);
  payload[0]=1;payload[1]=group;payload[2]=chunk*50;payload[3]=50;
  for(unsigned i=0;i<50;++i)payload[4+i]=snapshots[group*200+chunk*50+i];
  e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,108);if(e)fail_io(e);
 }
}
void app_run(void){
 int e=s760_console_open();if(e)fail_io(e);
 screen("S760 IC30 READBACK TEST");line(1,"NO AUDIO CABLES NEEDED");
 line(2,"KNOWN MIXER SETUP ONLY");line(3,"F1 START F2 CANCEL");audio_phase=1;
 unsigned armed=0;
 for(;;){s760_panel_state p;s760_pointer_state q;e=s760_console_input(&p,&q);if(e)fail_io(e);
  unsigned b=q.buttons&3;if(p.rows[2]&1)b|=1;if(p.rows[3]&1)b|=2;
  if(!b){armed=1;continue;}if(!armed)continue;
  if(b&2){screen("CANCELLED NO WRITES");audio_phase=98;for(;;){}}
  if(b&1)break;
 }
 audio_phase=2;screen("CHECKING SAVED RESULTS");
 if((e=s760_media_open(18,0x1000000UL,&media)))fail_io(e);
 if((e=diag_open(media,diagnostic_build_id)))fail_io(e);
 /* Prove writable logging before touching the mixer or wave controller. */
 if((e=diag_start(249,1)))fail_io(e);
 payload[0]=1;payload[1]=5;payload[2]=200;payload[3]=0xdc02;
 if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,8)))fail_io(e);
 /* Initialize the wave controller through its qualified read-only PIO path;
  * no sample words or SCSI media are overwritten. No playback starts. */
 if((e=s760_wave_transfer(media,0,BASE,original,2,30000)))fail_io(e);
 audio_phase=3;screen("READING MIXER WORDS");
 line(2,"NO MONITOR GAIN CHANGES");
 audio_stage=1;snapshot(0);
 audio_stage=2;__s760_board_audio_initial();snapshot(1);
 audio_stage=3;__s760_board_audio_note(1);snapshot(2);
 audio_stage=4;__s760_board_audio_note(13);snapshot(3);
 audio_stage=5;snapshot(4);
 unsigned changed=0;for(unsigned i=0;i<200;++i)if(snapshots[600+i]!=snapshots[800+i])++changed;
 if((e=diag_start(270,1)))fail_io(e);
 payload[0]=1;payload[1]=mixer_reads;payload[2]=mixer_selector_bad;payload[3]=changed;
 if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,8)))fail_io(e);
 if((e=s760_media_close(media)))fail_io(e);
 screen("MIXER READBACK LOG SAVED");hex(1,"READS MAP",mixer_reads,mixer_selector_bad);
 hex(2,"REPEAT CHANGED",changed,0);line(4,"MEASUREMENTS NOT A PASS");
 line(5,"POWER OFF AFTER GOTEK STOP");line(6,"RETURN USED IMAGE FOR LOG");
 audio_phase=6;for(;;){}
}
'''

OBSERVER=r'''
local scenario='normal';local gb6=false
local last=-1;local age=0;local exported=false;local events={}
local function input(port,mask,value)m.ioport.ports[port]:field(mask):set_value(value)end
local function record(kind,a,d,mask)
 if not handoff or p:read_u16(s.mixer_group)>=5 or p:read_u16(0x10e)~=0x400 then return end
 events[#events+1]=array({p:read_u16(s.mixer_group),kind,a,d,mask,cpu.state['PSW'].value&0x200})
end
_G.mixer_select=p:install_write_tap(0xdc04,0xdc05,'mixer-read-select',function(a,d,mask)record(1,a,d,mask)end)
_G.mixer_read=p:install_read_tap(0xdc02,0xdc03,'mixer-read-value',function(a,d,mask)record(0,a,d,mask)end)
emu.register_frame_done(function()
 local phase=p:read_u16(s.audio_phase)
 if phase~=last then last=phase;age=0 end;age=age+1
 if handoff and phase==1 then
  local button=scenario=='cancel' and 2 or 1
  if gb6 then input(':NATIVE_MOUSE_BUTTONS',0x10,0);input(':NATIVE_MOUSE_BUTTONS',0x20,0)
  else input(':PANEL2',1,0);input(':PANEL3',1,0)end
  if age==12 then
   if scenario=='protected' then input(':NATIVE_MEDIA',0x20,1)end
   if gb6 then input(':NATIVE_MOUSE_BUTTONS',button==2 and 0x20 or 0x10,1)
   else input(button==2 and ':PANEL3' or ':PANEL2',1,1)end
  end
 end
 if (phase==6 or phase==98 or phase==99) and age==120 and not exported then
  local pixels=m.screens[':crt_screen']:pixels()
  local f=assert(io.open('final.bgra','wb'));f:write(pixels);f:close()
  pixels=m.screens[':lcd_screen']:pixels()
  f=assert(io.open('final-lcd.bgra','wb'));f:write(pixels);f:close()
  input(':NATIVE_MEDIA',2,1);exported=true;frames=11996
 end
end)
function peripheral_finish()
 local f=assert(io.open('mixer-readback-observed.json','w'))
 f:write('{"phase":'..p:read_u16(s.audio_phase)..',"io_error":'..p:read_u16(s.audio_io_error)..',"exported":'..tostring(exported)..',"events":['..table.concat(events,',')..']}');f:close()
end
'''


def build(work,runtime,profile,wrong_selector=False):
    # Refuse a compatibility baseline that could enable analog-input feedback.
    low=0;monitor={}
    for row in profile['initial']:
        address=int(row['physical'],16);value=int(row['data'],16)
        if address==0x101c00:low=value
        elif address==0x101c06 and value in (0x276,0x27a):monitor[value]=low
    if monitor!={0x276:0,0x27a:0}:raise ValueError('input monitor must remain zero')
    application=APP.replace('__s760_bsp_write16(0xdc04,tag);','__s760_bsp_write16(0xdc04,0);') if wrong_selector else APP
    image,meta=audio.build(work,runtime,board_profile=profile,
        application_transform=lambda s:s[:s.index('void app_run(void)')]+application)
    target=image.with_name('S760MEQ1.IMG');image.rename(target)
    meta.update(image_name=target.name,probe='settled IC30 high-word readback',
                semantic_status='physical observation pending; native readback is unimplemented')
    (Path(work)/'package.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    return target,meta


def decode(image,build_id=None):
    report=extract(image);assert not report['problems'],report['problems']
    if build_id is not None:assert report['build_id']==build_id,'wrong readback build'
    run_ids=sorted({r['run'] for r in report['records']});assert run_ids
    runs=[]
    for run in run_ids:
        records=[r for r in report['records'] if r['run']==run]
        assert len(records)==44 and all(r['attempt']==1 for r in records)
        complete=[r for r in records if r['phase']==2]
        assert [r['test'] for r in complete]==list(range(249,271))
        assert all(r['automatic']==r['operator']==0 for r in complete)
        assert struct.unpack('<4H',bytes.fromhex(complete[0]['payload_hex']))==(1,5,200,0xdc02)
        values=[]
        for n,row in enumerate(complete[1:21]):
            payload=bytes.fromhex(row['payload_hex']);assert len(payload)==108
            words=struct.unpack('<54H',payload);assert words[:4]==(1,n//4,(n%4)*50,50)
            values.extend(words[4:])
        summary=struct.unpack('<4H',bytes.fromhex(complete[-1]['payload_hex']))
        assert summary[:3]==(1,1000,0) and summary[3]==sum(a!=b for a,b in zip(values[600:800],values[800:1000]))
        runs.append(dict(run=run,summary=list(summary),snapshots=[values[i:i+200] for i in range(0,1000,200)]))
    return dict(runs=runs,build_id=report['build_id'],records=len(report['records']),
                status='observation; no ISA qualification')


def execute(work,existing,scenario='normal',gb6=True):
    from compiler import s760_startup_probe as startup
    from tests.toolchain.test_console_sdk import eeprom
    work=Path(work);work.parent.mkdir(parents=True,exist_ok=True)
    existing=Path(existing);meta=json.loads((existing/'package.json').read_text())
    observer=work.with_suffix('.lua');observer.write_text(OBSERVER.replace("local scenario='normal'",f"local scenario='{scenario}'").replace('local gb6=false',f"local gb6={'true' if gb6 else 'false'}"),encoding='utf-8')
    old=startup.ROM;options={}
    try:
        if gb6:
            startup.ROM=ROOT/'temp/work/diag25-gb6-rom-check/IC15-GB6.BIN'
            options['nvram_source']=eeprom(work.with_suffix('.eeprom'),3)
        result=startup.run_fixture(existing/meta['image_name'],meta['symbols'],work,
            arrays={'audio_phase':1,'audio_stage':1,'audio_io_error':1,'mixer_group':1},observer_extension=observer,
            environment={'S760_POINTING_DEVICE':'gb6' if gb6 else 'mouse'},max_frames=12000,**options)
    finally:startup.ROM=old
    observed=json.loads((work/'mixer-readback-observed.json').read_text());assert observed['exported']
    expected={'normal':6,'cancel':98,'protected':99}[scenario];assert observed['phase']==expected
    if scenario=='normal':
        decoded=decode(work/'floppy-export.img',meta['build_id']);events=observed['events']
        assert len(decoded['runs'])==1
        assert len(events)==2000
        for group in range(5):
            stream=[e for e in events if e[0]==group];assert len(stream)==400
            for tag in range(200):
                w,r=stream[tag*2:tag*2+2]
                assert w==[group,1,0xdc04,tag,65535,0],'readback selector sequence'
                assert r[:3]==[group,0,0xdc02] and r[4:]==[65535,0]
                assert decoded['runs'][0]['snapshots'][group][tag]==r[3]
        result['readback']=decoded
    elif scenario in ('cancel','protected'):
        assert digest(work/'floppy-export.img')==digest(existing/meta['image_name'])
        assert not observed['events']
        if scenario=='protected':assert observed['io_error']==12  # S760_READ_ONLY
    return result
