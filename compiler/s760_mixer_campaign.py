"""Batched private-profile IC30 characterization, not an authored DSP program."""
import json
import struct
from pathlib import Path
from compiler import s760_audio_diagnostic as audio
from compiler.s760_compile import ROOT, digest
from compiler.s760_diagnostic_disk import extract

OS_SHA = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'


def cases():
    out = [dict(name='BASELINE', kind='baseline')]
    out += [dict(name=f'PAN {p:+d}', kind='pan', value=p) for p in (-32,-16,0,16,32)]
    out += [dict(name='LEFT ONLY',kind='mute',value=1),dict(name='RIGHT ONLY',kind='mute',value=0)]
    out += [dict(name=f'BOOST {db:+d} DB',kind='boost',value=i) for i,db in enumerate((-6,0,6,12))]
    out += [dict(name=f'{band.upper()} F{freq:+d} G{gain:+d}',kind='eq',band=band,freq=freq,gain=gain)
            for band in ('low','high') for freq in (-12,12) for gain in (-12,12)]
    out += [dict(name='SWAPPED DESTINATIONS',kind='route',value=1),
            dict(name='ROUTE OUT 3 AND 4',kind='route',value=2),
            dict(name='IMMEDIATE CAPTURE',kind='baseline',immediate=True),
            dict(name='RESET REPEAT A',kind='baseline'),dict(name='RESET REPEAT B',kind='baseline')]
    for i,c in enumerate(out):
        c.update(index=i,test=320+i*5,gate='25.3.5.6.3.3',
                 evidence='raw PCM, guards, program-field preservation and restoration',
                 settle_us=0 if c.get('immediate') else 3000000)
    return out


def control_source(raw):
    if digest_bytes(raw)!=OS_SHA:raise ValueError('unidentified original OS')
    def rd(page,a,n):
        off=0x4800+page*1024+(a&0x3fff);return raw[off:off+n]
    def word(page,a):return struct.unpack('<H',rd(page,a,2))[0]
    groups=[list(rd(0x2be,0xb45c+4*c,4)) for c in (1,13)]
    generated=[]
    for c in cases():
        lines=[]
        if c['kind']=='pan':
            for g in groups:
                for tag,base in ((g[0],0xb38a),(g[2],0xb41a)):
                    lines.append(f'coef({tag},{word(0x2be,base+2*c["value"])});')
        elif c['kind']=='mute':
            for tag in (groups[c['value']][0],groups[c['value']][2]):lines.append(f'coef({tag},0);')
        elif c['kind']=='boost':
            for tag in (0xbc,0x5d,0xbd,0x5e,0x1d,0x7e,0x1e,0x7f):
                lines.append(f'coef({tag},{word(0x2a6,0x84c0+2*c["value"])});')
        elif c['kind']=='eq':
            base,tagbase=(0x8ea6,0x85dc) if c['band']=='low' else (0x8000,0x85be)
            vals=struct.unpack('<3H',rd(0x2af,base+150*(c['freq']+12)+6*(c['gain']+12),6))
            for channel in range(8):
                for tag,v in zip(rd(0x2a6,tagbase+channel*3,3),vals):lines.append(f'coef({tag},{v});')
        elif c['kind']=='route':
            for g in groups:
                for side in range(2):
                    dest=(1-side) if c['value']==1 else 2+side
                    lines.append(f'route({g[side*2]},{g[side*2+1]},{dest});')
        generated.append(f'static void setting_{c["index"]}(void){{'+''.join(lines)+'}')
    generated.append('void campaign_setting(void){switch(campaign_case){'+''.join(
        f'case {c["index"]}:setting_{c["index"]}();break;' for c in cases())+'}}')
    return '\n'.join(generated)


def digest_bytes(raw):
    import hashlib
    return hashlib.sha256(raw).hexdigest()


HELPERS = r'''
#include <s760/startup.h>
#include <s760/runtime.h>
unsigned __s760_bsp_read16(unsigned);
void __s760_bsp_write16(unsigned,unsigned);
void __s760_board_audio_initial(void);
volatile unsigned campaign_case,campaign_done,campaign_failed;
static unsigned baseline[200],expected[200];
static unsigned routing_bad,restore_bad,guard_bad,first_case,last_case;
static void coef(unsigned tag,unsigned value){
 uint32_t irq=__s760_irq_save();
 __s760_bsp_write16(0xdc00,value);__s760_bsp_write16(0xdc02,0);
 __s760_bsp_write16(0xdc06,0x200|tag);__s760_irq_restore(irq);
}
static unsigned high(unsigned tag){
 uint32_t irq=__s760_irq_save();__s760_bsp_write16(0xdc04,tag);
 unsigned v=__s760_bsp_read16(0xdc02);__s760_irq_restore(irq);return v;
}
static void field(unsigned tag,unsigned mask,unsigned value){
 uint32_t irq=__s760_irq_save();__s760_bsp_write16(0xdc04,tag);
 unsigned v=__s760_bsp_read16(0xdc02);
 __s760_bsp_write16(0xdc02,(v&mask)|value);__s760_bsp_write16(0xdc06,tag);
 __s760_irq_restore(irq);expected[tag]=(expected[tag]&mask)|value;
}
static void route(unsigned primary,unsigned secondary,unsigned dest){
 field(secondary,255,0x8000);field(primary,0xff00,dest);field(secondary,255,dest<<8);
}
static void settle(void){
 if(campaign_case==22)return;
 unsigned prior=s760_timer_now();uint32_t elapsed=0;
 while(elapsed<3000000UL){unsigned now=s760_timer_now();elapsed+=(unsigned)(now-prior);prior=now;}
}
static void choose(void){
 unsigned armed=0,selected=0;first_case=0;last_case=25;audio_phase=1;
 line(3,"F1 ALL F2 SELECT RETRY");
 for(;;){s760_panel_state p;s760_pointer_state q;int e=s760_console_input(&p,&q);if(e)fail_io(e);
  unsigned b=q.buttons&3;if(p.rows[2]&1)b|=1;if(p.rows[3]&1)b|=2;
  if(!b){armed=1;continue;}if(!armed)continue;armed=0;
  if(b==2){selected=(selected+1)%27;hex(4,"RETRY 1 TO 25",selected,25);line(5,"26 CANCEL 0 ALL");}
  if(b==1){if(selected==26){audio_phase=98;screen("CANCELLED NO WRITES");for(;;){}}
   if(selected){first_case=selected-1;last_case=selected;}return;}
 }
}
'''

RUN = r'''
static void run_case(void){
 int e;audio_error=0;audio_frames=0;audio_restored=0;audio_bad=0;
 routing_bad=0;restore_bad=0;guard_bad=0;
 for(unsigned i=0;i<512;++i)captured[i]=0;
 for(unsigned i=0;i<12;++i)audio_checks[i]=0;
 if((e=diag_start(320+campaign_case*5,1)))fail_io(e);
 audio_stage=1;transfer(0,original);if(audio_error)goto finish;
 __s760_board_audio_initial();
 for(unsigned i=0;i<200;++i)expected[i]=baseline[i]=high(i);
 for(unsigned i=0;i<WORDS;++i)work[i]=original[i];
 /* Lower than prior duplex probe: headroom for the +12 dB case. */
 for(unsigned i=0;i<64;++i){work[2+i]=sine[i&31]/4;work[82+i]=sine[(i*2)&31]/4;}
 for(unsigned i=0;i<FRAMES;++i){work[162+i]=0x5aa5;work[434+i]=0x5aa5;}
 audio_stage=2;transfer(1,work);if(audio_error)goto restore;
 transfer(0,readback);if(audio_error)goto restore;
 for(unsigned i=0;i<WORDS;++i)if(work[i]!=readback[i]){audio_error=40;goto restore;}
 audio_stage=3;
 e=s760_audio_duplex(media,BASE+2,BASE+82,64,BASE+162,BASE+434,FRAMES);
 if(e){audio_error=e;goto restore;}
 settle();
 e=s760_audio_wait(media,30000,(unsigned *)&audio_frames);if(e)audio_error=e;
 audio_stage=4;audio_checks[3]=s760_audio_stop(media);transfer(0,readback);
 for(unsigned i=0;i<WORDS;++i)if(!((i>=162&&i<418)||(i>=434&&i<690))&&work[i]!=readback[i])++guard_bad;
 for(unsigned i=0;i<FRAMES;++i){captured[i]=readback[162+i];captured[FRAMES+i]=readback[434+i];}
 for(unsigned i=0;i<200;++i)if(high(i)!=expected[i])++routing_bad;
restore:
 audio_stage=5;audio_checks[4]=s760_audio_stop(media);
 audio_checks[5]=s760_wave_transfer(media,1,BASE,original,WORDS*2,30000);
 audio_checks[6]=s760_wave_transfer(media,0,BASE,readback,WORDS*2,30000);
 audio_restored=!audio_checks[4]&&!audio_checks[5]&&!audio_checks[6];
 for(unsigned i=0;i<WORDS;++i)if(original[i]!=readback[i])audio_restored=0;
 __s760_board_audio_initial();
 for(unsigned i=0;i<200;++i)if(high(i)!=baseline[i])++restore_bad;
finish:
 audio_stage=6;for(unsigned i=0;i<160;++i)payload[i]=0;
 payload[0]=1;payload[1]=campaign_case;payload[2]=audio_error;payload[3]=audio_frames;
 payload[4]=audio_restored;payload[5]=guard_bad;payload[6]=routing_bad;payload[7]=restore_bad;
 payload[8]=checksum(captured,512);payload[9]=audio_checks[3];
 for(unsigned i=0;i<3;++i)payload[10+i]=audio_checks[4+i];
 /* Measurement only. Pan/mute/EQ cases must not use the baseline tone verdict. */
 if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,26)))fail_io(e);
 for(unsigned chunk=0;chunk<4;++chunk){
  if((e=diag_start(321+campaign_case*5+chunk,1)))fail_io(e);
  payload[0]=1;payload[1]=campaign_case;payload[2]=chunk;payload[3]=audio_frames;
  for(unsigned i=0;i<64;++i){payload[4+i*2]=captured[chunk*64+i];payload[5+i*2]=captured[256+chunk*64+i];}
  if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,264)))fail_io(e);
 }
 ++campaign_done;if(audio_error||guard_bad||routing_bad||restore_bad||!audio_restored)++campaign_failed;
 if(!audio_restored||restore_bad){screen("STOPPED RESTORE FAILED");hex(2,"CASE ERROR",campaign_case+1,audio_error);audio_phase=97;for(;;){}}
}
void app_run(void){
 int e=s760_console_open();if(e)fail_io(e);
 screen("S760 MIXER CAMPAIGN");line(1,"OUT 1 2 TO INPUT 1 2");line(2,"25 CASES KEEP LEVEL FIXED");
 line(6,"3 SEC TONES PLUS SAVING");choose();audio_phase=2;
 if((e=s760_media_open(18,0x1000000UL,&media)))fail_io(e);
 if((e=diag_open(media,diagnostic_build_id)))fail_io(e);
 if((e=diag_start(300,1)))fail_io(e);
 payload[0]=1;payload[1]=first_case;payload[2]=last_case;payload[3]=25;
 if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,8)))fail_io(e);
 audio_phase=3;
 for(campaign_case=first_case;campaign_case<last_case;++campaign_case){
  screen("MIXER CAMPAIGN RUNNING");hex(1,"CASE OF 25",campaign_case+1,25);
  case_label();line(4,"3 SEC TONE PLUS DISK IO");run_case();
 }
 if((e=s760_media_close(media)))fail_io(e);
 screen("CAMPAIGN LOG SAVED");hex(1,"DONE FLAGS",campaign_done,campaign_failed);
 line(3,"HOST MUST ANALYZE RAW PCM");line(5,"POWER OFF AFTER GOTEK STOP");audio_phase=6;for(;;){}
}
'''


def build(work,runtime,profile,fault=None,*,experiment=None):
    if fault not in (None,'restore'):raise ValueError('unsupported campaign fault')
    # Reuse its feedback guard without altering a released image/producer.
    low=0;monitor={}
    for row in profile['initial']:
        a=int(row['physical'],16);v=int(row['data'],16)
        if a==0x101c00:low=v
        elif a==0x101c06 and v in (0x276,0x27a):monitor[v]=low
    if monitor!={0x276:0,0x27a:0}:raise ValueError('input monitor must remain zero')
    table=cases() if experiment is None else experiment['cases']
    if len(table)!=25 or [c['index'] for c in table]!=list(range(25)):
        raise ValueError('campaign requires 25 ordered cases')
    controls=control_source((ROOT/'roms/System/S760224.IMG').read_bytes()) if experiment is None else experiment['controls']
    labels='static void case_label(void){switch(campaign_case){'+''.join(
        f'case {c["index"]}:line(2,"{c["name"].replace("-","M").replace("+","P")}");break;' for c in table)+'}}'
    def app(s):
        source=s[:s.index('void app_run(void)')]+HELPERS+controls+labels+RUN
        if experiment is not None:
            source=source.replace(' if(campaign_case==22)return;', '')
            source=source.replace('sine[i&31]/4', 'sine[i&31]/source_divisor()')
            source=source.replace('sine[(i*2)&31]/4', 'sine[(i*2)&31]/source_divisor()')
            source=source.replace('S760 MIXER CAMPAIGN',experiment['title'])
        if fault=='restore':
            old='audio_checks[5]=s760_wave_transfer(media,1,BASE,original,WORDS*2,30000);'
            assert old in source
            source=source.replace(old,'audio_checks[5]=0; /* deliberate negative control */')
        # Keep each bounded helper in its own bank; LLVM otherwise folds the
        # entire campaign and its coefficient writes into oversized functions.
        import re
        return re.sub(r'static (void|unsigned) (\w+)\(',r'__attribute__((noinline)) static \1 \2(',source)
    def media(s):
        marker=' playback_enable(0x2002);'
        assert s.count(marker)==1
        return 'void campaign_setting(void);\n'+s.replace(marker,' campaign_setting();\n'+marker)
    image,meta=audio.build(work,runtime,board_profile=profile,application_transform=app,media_transform=media)
    target=image.with_name('S760MIX1.IMG' if experiment is None else experiment['image_name']);image.rename(target)
    meta.update(image_name=target.name,cases=table,campaign_fault=fault,scope='private mixer characterization; authored profile pending')
    (Path(work)/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    return target,meta


def decode(image,build_id):
    j=extract(image)
    if j['problems'] or j['build_id']!=build_id:raise ValueError('invalid campaign identity/journal')
    runs=[]
    for run in sorted({r['run'] for r in j['records']}):
        rows=[r for r in j['records'] if r['run']==run]
        done=[r for r in rows if r['phase']==2]
        if not done or done[0]['test']!=300:raise ValueError('missing campaign header')
        header=struct.unpack('<4H',bytes.fromhex(done[0]['payload_hex']))
        if header[0]!=1 or header[3]!=25 or not 0<=header[1]<header[2]<=25:raise ValueError('campaign range')
        tests=[300]+list(range(320+header[1]*5,320+header[2]*5))
        sequence=[(test,phase) for test in tests for phase in (1,2)]
        if [(r['test'],r['phase']) for r in rows]!=sequence[:len(rows)] or len(rows)>len(sequence):
            raise ValueError('campaign record sequence')
        if any(r['automatic'] or r['operator'] or r['attempt']!=1 for r in rows):raise ValueError('campaign verdict/attempt')
        results=[]
        for pos in range(1,len(done),5):
            group=done[pos:pos+5]
            if len(group)!=5:break
            idx=header[1]+len(results)
            if idx>=header[2] or [r['test'] for r in group]!=list(range(320+idx*5,325+idx*5)):raise ValueError('campaign order')
            if any(r['automatic'] or r['operator'] or r['attempt']!=1 for r in group):raise ValueError('unexpected verdict')
            w=struct.unpack('<13H',bytes.fromhex(group[0]['payload_hex']))
            if w[:2]!=(1,idx):raise ValueError('summary schema')
            pcm=[]
            for chunk,r in enumerate(group[1:]):
                b=bytes.fromhex(r['payload_hex'])
                if len(b)!=264 or struct.unpack('<4H',b[:8])!=(1,idx,chunk,w[3]):raise ValueError('PCM chunk')
                pcm.extend(struct.iter_unpack('<hh',b[8:]))
            check=0
            for side in (0,1):
                for pair in pcm:check=(((check<<1)|(check>>15))&65535)^(pair[side]&65535)
            if check!=w[8]:raise ValueError('PCM checksum')
            results.append(dict(case=idx,summary=list(w),samples=pcm,measurements=audio.analyze(pcm)))
        runs.append(dict(run=run,cases=results,complete=len(rows)==len(sequence),requested=list(header[1:3]),
                         uncompleted=list(range(header[1]+len(results),header[2]))))
    return dict(runs=runs,records=len(j['records']),status='measurements, not authored-profile qualification')


def execute(work,existing,scenario='normal',retry=0):
    from compiler import s760_startup_probe as startup
    from tests.toolchain.test_console_sdk import eeprom
    work=Path(work).resolve();work.parent.mkdir(parents=True,exist_ok=True)
    existing=Path(existing);meta=json.loads((existing/'package.json').read_text())
    image=existing/meta['image_name']
    if digest(image)!=meta['image_sha256']:raise ValueError('candidate changed')
    if scenario not in ('normal','protected','cancel','restore'):raise ValueError('scenario')
    lua=(ROOT/'compiler/targets/s760/audio-diagnostic-observer.lua').read_text()
    lua=lua.replace("io.open(name..'.bin','wb')","io.open('case-'..p:read_u16(s.campaign_case)..'-'..name..'.bin','wb')")
    lua=lua.replace('local gb6=false','local gb6=true')
    # Retry selection is an actual series of released GB-6 button presses.
    count=26 if scenario=='cancel' else retry
    start=lua.index('  if age>=15 and age<24 then')
    end=lua.index('\n elseif stage>=1',start)
    lua=lua[:start]+f'''
  local n=(age-15)//10
  if age>=15 and n<={count} and (age-15)%10<3 then
   input(':NATIVE_MOUSE_BUTTONS',n<{count} and 0x20 or 0x10,1)
  end
 '''+lua[end:]
    lua=lua.replace("local scenario='normal'",f"local scenario='{scenario}'")
    lua=lua.replace('phase==6 or phase==98 or phase==99','phase==6 or phase==97 or phase==98 or phase==99')
    lua+='''
local campaign_bus={}
local campaign_all_bus={}
_G.campaign_bus=p:install_write_tap(0xdc00,0xdc0b,'campaign-mixer',function(a,d,mask)
 if handoff and p:read_u16(s.audio_phase)==3 and p:read_u16(0x10e)==0x400 then
  campaign_all_bus[#campaign_all_bus+1]=array({p:read_u16(s.campaign_case),p:read_u16(s.audio_stage),a,d,mask,cpu.state['PSW'].value&0x200})
 end
 if handoff and p:read_u16(s.audio_phase)==3 and p:read_u16(s.audio_stage)==3 and p:read_u16(0x10e)==0x400 then
  campaign_bus[#campaign_bus+1]=array({p:read_u16(s.campaign_case),a,d,mask,cpu.state['PSW'].value&0x200})
 end
end)
local old_finish=peripheral_finish
function peripheral_finish()
 old_finish()
 local f=assert(io.open('campaign-bus.json','w'));f:write('['..table.concat(campaign_bus,',')..']');f:close()
 local g=assert(io.open('campaign-all-bus.json','w'));g:write('['..table.concat(campaign_all_bus,',')..']');g:close()
end
'''
    observer=work.with_suffix('.lua');observer.write_text(lua)
    env={k:'1' for k in ('S760_NATIVE_ADC','S760_NATIVE_WAVE_MONITOR','S760_NATIVE_STEREO_MONITOR','S760_NATIVE_ENVELOPE_MONITOR','S760_NATIVE_LOOP_MONITOR','S760_NATIVE_VALUE_ENCODER')}
    env['S760_POINTING_DEVICE']='gb6'
    old=startup.ROM
    try:
        startup.ROM=ROOT/'temp/work/diag25-gb6-rom-check/IC15-GB6.BIN'
        result=startup.run_fixture(image,meta['symbols'],work,arrays={n:1 for n in
            ('audio_phase','audio_stage','audio_error','audio_io_error','campaign_case','campaign_done','campaign_failed')},
            observer_extension=observer,environment=env,nvram_source=eeprom(work.with_suffix('.eeprom'),3),max_frames=12000)
    finally:startup.ROM=old
    expected={'normal':6,'protected':99,'cancel':98,'restore':97}[scenario]
    assert result['audio_phase']==[expected],{k:result[k] for k in ('audio_phase','audio_stage','audio_error','audio_io_error','campaign_case','campaign_done')}
    returned=work/'floppy-export.img'
    if scenario in ('cancel','protected'):
        assert digest(returned)==digest(image)
        return result
    report=decode(returned,meta['build_id'])
    if scenario=='restore':
        assert not report['runs'][0]['complete'] and len(report['runs'][0]['cases'])==1
        assert report['runs'][0]['cases'][0]['summary'][4]==0
        assert report['records']==12 and result['campaign_done']==[1]
        return result
    assert len(report['runs'])==1 and report['runs'][0]['complete']
    assert len(report['runs'][0]['cases'])==(1 if retry else 25)
    bus=json.loads((work/'campaign-bus.json').read_text())
    assert bus and all(r[3:]==[65535,0] for r in bus),'unprotected/split mixer access'
    for c in report['runs'][0]['cases']:
        w=c['summary']
        assert w[2:6]==[0,256,1,0] and w[7]==0 and w[9:]==[0,0,0,0],w
        assert w[6]==0,('routing program high-word readback mismatch',w)
        prefix=work/f'case-{c["case"]}'
        before=Path(str(prefix)+'-wave-before.bin').read_bytes()
        restored=Path(str(prefix)+'-wave-restored.bin').read_bytes()
        assert before==restored,'independent sample RAM restoration'
        captured=Path(str(prefix)+'-wave-captured.bin').read_bytes()
        for side,offset in enumerate((162,434)):
            values=struct.unpack_from('<256h',captured,4+offset*2)
            assert list(values)==[p[side] for p in c['samples']],'independent captured PCM journal identity'
    result['campaign']=report
    (work/'campaign-decoded.json').write_text(json.dumps(report,indent=2)+'\n')
    return result
