"""Focused physical duplex and wave-DMA follow-up; prior passes are not rerun."""
import json,struct
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler import s760_audio_diagnostic as audio
from compiler.s760_diagnostic_disk import extract


WARMUP='''
static void settle(void){
 unsigned prior=s760_timer_now();unsigned long elapsed=0;
 while(elapsed<3000000UL){unsigned now=s760_timer_now();elapsed+=(unsigned)(now-prior);prior=now;}
}
static unsigned ready(void){
 unsigned armed=0,confirm=0;audio_phase=7;
 line(1,"128 BYTES OWNED SCRATCH");line(2,"F1 RUN DMA F2 SKIP");
 for(;;){s760_panel_state p;s760_pointer_state q;
  int e=s760_console_input(&p,&q);if(e)fail_io(e);
  unsigned b=q.buttons&3;if(p.rows[2]&1)b|=1;if(p.rows[3]&1)b|=2;
  if(!b){armed=1;continue;}if(!armed)continue;armed=0;
  if(b==1){if(confirm){confirm=0;line(2,"F1 RUN DMA F2 SKIP");}else return 1;}
  if(b==2){if(confirm)return 0;confirm=1;line(2,"F2 CONFIRM SKIP F1 BACK");}
 }
}
static void checkpoint(unsigned stage,unsigned error){
 int e;payload[0]=1;payload[1]=stage;payload[2]=error;
 payload[3]=__s760_bsp_read16(0x118);payload[4]=__s760_bsp_read(0x11d);
 payload[5]=__s760_bsp_read(0xf000);
 if((e=diag_start(222,stage)))fail_io(e);
 if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,12)))fail_io(e);
}
static void dma_check(void){
 int e=0,cleanup=0;unsigned saved=0,restored=0,bad=65535;
 audio_stage=20;screen("EXPERIMENTAL WAVE DMA");
 if((e=diag_next_run()))fail_io(e);
 if(!ready()){
  if((e=diag_start(221,1)))fail_io(e);
  payload[0]=1;if((e=diag_complete(DIAG_NOT_TESTED,DIAG_NOT_TESTED,(unsigned char *)payload,2)))fail_io(e);
  audio_phase=6;screen("DMA SKIPPED LOG SAVED");return;
 }
 audio_phase=8;line(2,"SAVING SCRATCH");
 e=s760_wave_transfer(media,0,0x19000UL,original,128,30000);saved=!e;
 for(unsigned i=0;i<64;++i)work[i]=0x51a7U^(i*0x1021U);
 if(!e){checkpoint(1,0);audio_stage=21;line(2,"DMA WRITE TO WAVE");
  e=s760_wave_transfer_dma_experimental(media,1,0x19000UL,work,128,30000);checkpoint(2,e);}
 if(!e){
  cleanup=s760_wave_transfer(media,0,0x19000UL,readback,128,30000);if(cleanup)e=cleanup;
  for(unsigned i=0;i<64;++i)if(work[i]!=readback[i]&&bad==65535)bad=i;
  if(bad!=65535&&!e)e=S760_IO;
 }
 if(!e){checkpoint(3,0);audio_stage=22;line(2,"DMA READ FROM WAVE");
  e=s760_wave_transfer_dma_experimental(media,0,0x19000UL,readback,128,30000);checkpoint(4,e);
  for(unsigned i=0;i<64;++i)if(work[i]!=readback[i]&&bad==65535)bad=i;
  if(bad!=65535&&!e)e=S760_IO;
 }
 /* Keep the actual DMA readback before the PIO restoration overwrites it. */
 for(unsigned i=0;i<64;++i)captured[i]=readback[i];
 if(saved){cleanup=s760_wave_transfer(media,1,0x19000UL,original,128,30000);
  if(!cleanup)cleanup=s760_wave_transfer(media,0,0x19000UL,readback,128,30000);
  restored=!cleanup;for(unsigned i=0;i<64;++i)if(original[i]!=readback[i])restored=0;}
 checkpoint(5,cleanup);audio_stage=23;
 payload[0]=1;payload[1]=e;payload[2]=restored;payload[3]=bad;
 for(unsigned i=0;i<64;++i){payload[4+i]=work[i];payload[68+i]=captured[i];}
 if((cleanup=diag_start(221,1)))fail_io(cleanup);
 if((cleanup=diag_complete(e||!restored?DIAG_FAIL:DIAG_PASS,DIAG_NONE,(unsigned char *)payload,264)))fail_io(cleanup);
 screen(e||!restored?"DMA FAILED LOG SAVED":"DMA PASSED LOG SAVED");
 hex(2,"ERR RESTORE",e,restored);hex(3,"BAD INDEX",bad,0);audio_phase=6;
}
'''


def application(s,include_dma=True):
    s='#include "audio_metrics.h"\nstatic unsigned stable_crossings[2];\n'+s
    old='if((long)hi-lo<64 || clip || cross<(side?28:12) || cross>(side?36:20))audio_bad=1;'
    assert old in s
    s=s.replace(old,'''unsigned stable=diag_hysteretic_crossings((const int16_t *)captured+side*FRAMES,FRAMES);stable_crossings[side]=stable;
 if((long)hi-lo<64 || clip || stable<(side?28:12) || stable>(side?36:20))audio_bad=1;''')
    s=s.replace('payload[0]=3;payload[1]=audio_error;', 'payload[0]=4;payload[1]=audio_error;')
    s=s.replace('stats(0,payload+8);stats(1,payload+12);', 'payload[53]=audio_bad;stats(0,payload+8);stats(1,payload+12);payload[54]=stable_crossings[0];payload[55]=stable_crossings[1];')
    s=s.replace('(unsigned char *)payload,106)', '(unsigned char *)payload,112)')
    extension=WARMUP if include_dma else WARMUP[:WARMUP.index('static unsigned ready')]
    s=s.replace('void app_run(void){',
        'unsigned __s760_bsp_read(unsigned);unsigned __s760_bsp_read16(unsigned);\n'+extension+'\nvoid app_run(void){')
    s=s.replace('S760 AUD6 CAPTURE TEST','S760 TWO TEST FOLLOWUP' if include_dma else 'S760 DUPLEX GUARD TEST')
    s=s.replace('SDK OUTPUT SETUP INCLUDED','DUPLEX THEN DMA ONLY' if include_dma else 'DUPLEX ONLY NO DMA')
    s=s.replace('line(6,"SAVES RAW CAPTURE TO DISK");','line(6,"LISTEN THREE SECOND TONE");')
    s=s.replace('audio_checks[0]=s760_audio_play', 'settle();\n audio_checks[0]=s760_audio_play')
    s=s.replace(' if((e=s760_media_close(media)))fail_io(e);','')
    old='line(4,"HOST MUST CHECK RAW PCM");line(5,"POWER OFF AFTER GOTEK STOP");line(6,"RETURN USED IMAGE FOR LOG");audio_phase=6;for(;;){}'
    assert old in s
    s=s.replace(old,'''line(4,"DUPLEX RESULT SAVED");
 '''+('dma_check();' if include_dma else '')+'''
 if((e=s760_media_close(media)))fail_io(e);
 line(4,pass?"DUPLEX CAPTURE PASSED":"DUPLEX CAPTURE FAILED");
 line(5,"POWER OFF AFTER GOTEK STOP");line(6,"RETURN USED IMAGE FOR LOG");audio_phase=6;for(;;){}''')
    return s


def build(work,runtime,profile,fault=None):
    if fault not in (None,'dma-no-request'):raise ValueError('unknown focused fault')
    def transform_media(s):
        if fault:
            p=Path(work).resolve()/'source/wave.asm';t=p.read_text()
            t=t.replace('LDB #0xa7,0x4e','LDB #0,0x4e').replace('LDB #0xbc,0x4e','LDB #0,0x4e');p.write_text(t)
        return s
    image,meta=audio.build(work,runtime,board_profile=profile,application_transform=application,media_transform=transform_media)
    target=image.with_name('S760TWO1.IMG');image.rename(target)
    meta.update(image_name=target.name,groups=['duplex','wave-dma'],duplex_settle_us=3000000,
                pending=['physical duplex','physical DMA and recovery'],physical_status='pending',fault=fault)
    (Path(work)/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    return target,meta


def decode(image,build_id):
    j=extract(image)
    if not j['valid']:raise ValueError('invalid focused journal')
    if Path(image).read_bytes()[2052*512+20:2052*512+36].hex()!=build_id:raise ValueError('wrong focused build')
    if any(r['test'] not in [160,161,162,163,164,221,222] for r in j['records']):raise ValueError('unexpected focused test')
    a=audio.decode(image,build_id)
    captures=[x for x in a['runs'] if x['complete']]
    dma=[]
    for row in j['records']:
        if row['phase']!=2 or row['test']!=221:continue
        w=list(struct.unpack('<'+'H'*(len(row['payload_hex'])//4),bytes.fromhex(row['payload_hex'])))
        if row['automatic']==3 and row['operator']==3 and w==[1]:
            dma.append(dict(run=row['run'],skipped=True,passed=False));continue
        if len(w)!=132 or w[0]!=1:raise ValueError('bad DMA summary')
        expected=[(0x51a7^(i*0x1021))&65535 for i in range(64)]
        ok=w[1:4]==[0,1,65535] and w[4:68]==expected and w[68:132]==expected
        if row['automatic']!=(1 if ok else 2) or row['operator']:raise ValueError('DMA verdict mismatch')
        dma.append(dict(run=row['run'],passed=ok,words=w))
    progress=[dict(run=r['run'],stage=r['attempt'],words=list(struct.unpack('<6H',bytes.fromhex(r['payload_hex']))))
              for r in j['records'] if r['test']==222 and r['phase']==2]
    for x in progress:
        if x['words'][:2]!=[1,x['stage']] or not 1<=x['stage']<=5:raise ValueError('DMA checkpoint schema')
    for x in dma:
        if x.get('skipped'):continue
        stages=[v['stage'] for v in progress if v['run']==x['run']]
        if x['passed'] and stages!=[1,2,3,4,5]:raise ValueError('missing DMA progress')
    return dict(journal=j,captures=captures,dma=dma,progress=progress,
                passed=bool(captures and dma and captures[-1]['passed'] and dma[-1]['passed']))


def execute(work,existing,scenario='normal',gb6=True):
    from compiler.s760_startup_probe import run_fixture,assert_initialization
    from compiler import s760_startup_probe as startup
    from tests.toolchain.test_console_sdk import eeprom
    work=Path(work);work.mkdir(parents=True,exist_ok=False);existing=Path(existing)
    meta=json.loads((existing/'package.json').read_text());image=existing/meta['image_name']
    assert digest(image)==meta['image_sha256']
    lua=(ROOT/'compiler/targets/s760/audio-diagnostic-observer.lua').read_text()
    lua=lua.replace('local gb6=false','local gb6='+str(gb6).lower())
    lua=lua.replace("local scenario='normal'",f"local scenario='{scenario}'")
    # Focused DMA prompt ignores motion and runs only after release/F1.
    lua=lua.replace('if phase==1 then','if phase==7 then\n  if age>=15 and age<20 then input(gb6 and ":NATIVE_MOUSE_BUTTONS" or ":PANEL2",gb6 and 0x10 or 1,1) end\n elseif phase==1 then')
    lua+='''
local dma_commands={};local dma_before=nil;local dma_after=nil
local function wave_bytes()
 local b={};for i=0x31ffc,0x32083 do b[#b+1]=string.char(wave:read(i))end
 return table.concat(b)
end
_G.two_stage=p:install_write_tap(s.audio_stage,s.audio_stage+1,'two-stage',function(a,d,mask)
 if d==20 then dma_before=wave_bytes()elseif d==23 then dma_after=wave_bytes()end
end)
_G.two_dma=p:install_write_tap(0x11c,0x11d,'two-dma',function(a,d,mask)
 local control=(d>>8)&255
 if mask&0xff00~=0 and (control==0xbc or control==0xa7)then
  dma_commands[#dma_commands+1]=array({control,p:read_u16(0x118),p:read_u8(0xf000),m.time:as_double()})
 end
end)
local previous_finish=peripheral_finish
function peripheral_finish()
 previous_finish()
 local f=assert(io.open('two-dma.json','w'));f:write('['..table.concat(dma_commands,',')..']');f:close()
 if dma_before then f=assert(io.open('dma-before.bin','wb'));f:write(dma_before);f:close()end
 if dma_after then f=assert(io.open('dma-after.bin','wb'));f:write(dma_after);f:close()end
end
'''
    observer=work/'observer.lua';observer.write_text(lua)
    env={k:'1' for k in ('S760_NATIVE_ADC','S760_NATIVE_WAVE_MONITOR','S760_NATIVE_STEREO_MONITOR','S760_NATIVE_ENVELOPE_MONITOR','S760_NATIVE_LOOP_MONITOR','S760_NATIVE_VALUE_ENCODER')}
    env['S760_POINTING_DEVICE']='gb6' if gb6 else 'mouse'
    old=startup.ROM;options={}
    try:
        if gb6:
            startup.ROM=ROOT/'temp/work/diag25-gb6-rom-check/IC15-GB6.BIN';options['nvram_source']=eeprom(work/'setup.eeprom',3)
        o=run_fixture(image,meta['symbols'],work/'native',arrays={k:1 for k in ('audio_phase','audio_stage','audio_error','audio_io_error','audio_frames','audio_restored','audio_bad')},
            observer_extension=observer,environment=env,max_frames=12000,**options)
    finally:startup.ROM=old
    assert_initialization(o,image,work/'native')
    result=decode(work/'native/floppy-export.img',meta['build_id'])
    if scenario!='cancel':
        assert o['audio_phase']==[6] and o['audio_io_error']==[0]
        assert len(result['captures'])==1 and len(result['dma'])==1
        timeout=meta.get('fault')=='dma-no-request'
        assert result['dma'][0]['passed']!=timeout
        assert [x['stage'] for x in result['progress']]==([1,2,5] if timeout else [1,2,3,4,5])
        if timeout:
            assert result['dma'][0]['words'][1:3]==[7,1],'DMA timeout and scratch restoration'
            assert result['progress'][1]['words'][2:4]==[7,0],'DMA timeout releases count'
        raw=audio.decode(work/'native/floppy-export.img',meta['build_id'])
        witness=audio.audit_native(work/'native',raw,scenario,None)
        assert min(witness['playback_frames_checked'])>=132300,'three second duplex exposure'
        result['native_witness']=witness
        result['recording_protocol']=audio.audit_protocol(work/'native',summary=result['captures'][0]['summary'])
        commands=json.loads((work/'native/two-dma.json').read_text())
        assert [x[0] for x in commands]==([] if timeout else [0xbc,0xa7]),'DMA direction/order'
        assert all(x[1]==128 and not x[2]&8 for x in commands),'DMA extent/RAS gate'
        assert (work/'native/dma-before.bin').read_bytes()==(work/'native/dma-after.bin').read_bytes(),'DMA physical scratch/guards restoration'
        result['dma_bus_witness']=commands
        original=image.read_bytes();returned=(work/'native/floppy-export.img').read_bytes()
        changes=[i for i in range(2880) if original[i*512:(i+1)*512]!=returned[i*512:(i+1)*512]]
        assert changes==list(range(2053,2053+len(result['journal']['records'])))
    (work/'decoded.json').write_text(json.dumps(result,indent=2)+'\n')
    return dict(observed=o,decoded=result)
