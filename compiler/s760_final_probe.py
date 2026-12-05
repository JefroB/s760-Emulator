"""One-boot combined hardware matrix; provenance and individual gates stay explicit."""
import hashlib,json,math,re,shutil,struct
from pathlib import Path
from compiler.s760_compile import ROOT,digest,compile_source
from compiler.s760_integrated_probe import build as integrated_build,TESTS
from compiler.s760_diagnostic_disk import extract
from compiler.s760_input_diagnostic import application as input_application
from compiler.s760_private_audio_profile import emit_board

BASE_TESTS=TESTS+list(range(150,160))+[190,191]+list(range(210,215))+[220,221]
OPEN_GATES=['authored distributable audio profile','all configurations beyond declared hardware','DMA/duplex remain unqualified until this return is reviewed']


def audit_extra(native):
    """Actual VRAM, fetch-bank and speaker data; guest verdicts are insufficient."""
    native=Path(native);q=json.loads((native/'final-extra.json').read_text())
    assert q['visual']==[1,2,3,4],'final visual sequence'
    for which in range(1,5):
        raw=(native/f'pattern-{which}.vram').read_bytes();assert len(raw)==0x20000
        assert raw[:4096]==(native/'ready.vram').read_bytes()[:4096],'combined CRT changed inherited font'
        for y in range(200):
            for x in range(40):
                mask=0;color=7
                if which==2 and 40<=y<160:color=[7,3,6,2,5,1,4,0][x//5];mask=255
                if which==3 and 32<=y<168:
                    if y in (32,100,167):mask=255
                    elif 1<=x<=38:
                        mask=255 if (x//2+y//16)&1 else 0
                        if x in (1,20):mask|=128
                        if x==38:mask|=1
                if which==4 and 40<=y<160 and 1<=x<=38:
                    mask=0xaa if x<20 else 255 if y&1 else 0
                    if y>=120:mask=0xaa if y&1 else 0x55
                red=mask if color&1 else 0;green=mask if color&2 else 0;blue=mask if color&4 else 0
                got=struct.unpack_from('<HH',raw,2*(0xc00+80*y+2*x))
                assert got==(red|(green<<8),0xff00|blue),('final CRT pixels',which,x,y,got)
    trace=(native/'final-execution.log').read_text()
    hits=len(re.findall(r'(?im)^\s*0*3402:',trace))
    assert hits==4,('CPU-RAM overlay execution count',hits)
    pcm=list(struct.iter_unpack('<ff',(native/'playback.f32').read_bytes()));cursor=0;stages={1:[],2:[]}
    for stage,first,count,time in q['playback']:
        stages[stage].extend(pcm[cursor:cursor+count]);cursor+=count
    assert cursor==len(pcm)
    gain=(31866/32768)*(2047/2048)/(32768*24);errors=[]
    for stage,side in ((1,0),(2,1)):
        values=stages[stage];assert len(values)>120000,'sustained playback too short'
        # Exclude initial setup and stop, retaining a long steady-state witness.
        values=values[22050:110250]
        assert max(abs(v[1-side]) for v in values)==0,'playback leaked to opposite channel'
        wanted=[round(4096*math.sin(2*math.pi*i/32))*gain for i in range(32)]
        error=min(max(abs(v[side]-wanted[(i+phase)%32]) for i,v in enumerate(values)) for phase in range(32))
        assert error<2e-9,('final playback waveform',side,error);errors.append(error)
    return dict(patterns=4,words_per_pattern=16000,overlay_execution_entries=hits,playback_sample_errors=errors)


def build(work,runtime,cxx_runtime,profile):
    work=Path(work)
    def transform(src):
        for name in ('crt.c','crt.h','crt_timing.h','crt_boot_mode.asm','crt_fast_io.asm'):
            shutil.copyfile(ROOT/'compiler/diagnostic'/name,src/name)
        p=src/'crt.c';p.write_text(p.read_text().replace('static unsigned short packet[128];','extern unsigned short final_crt_packet[128];\n#define packet final_crt_packet'))
        shutil.copyfile(ROOT/'compiler/diagnostic/final/extra.c',src/'final_extra.c')
        p=src/'systems.c';t=p.read_text()
        t=t.replace('static unsigned short result_words[224],original[256],data_words[1024],check_words[256];',
            'extern unsigned short final_scratch[2112];\n#define result_words (*(unsigned short (*)[224])(final_scratch))\n#define original (*(unsigned short (*)[256])(final_scratch+224))\n#define data_words (*(unsigned short (*)[1024])(final_scratch+480))\n#define check_words (*(unsigned short (*)[256])(final_scratch+1504))')
        t=t.replace('static unsigned short wave_saved[26];','#define wave_saved (*(unsigned short (*)[26])(final_scratch+1760))')
        p.write_text(t)
        emit_board(profile,ROOT/'roms/System/S760224.IMG',src/'audio_profile.c')
        s=(ROOT/'compiler/diagnostic/audio/application.c').read_text()
        s=s.replace('S760 AUD5 POSITION TEST','S760 AUD6 CAPTURE TEST')
        s=input_application(s)
        # Arming work is dead after the guard comparison; raw capture and its
        # journal staging then share that storage without overlapping each other.
        s=s.replace('static unsigned short original[WORDS],work[WORDS],readback[WORDS];\nstatic unsigned short captured[512],payload[160];',
            'extern unsigned short final_scratch[2112];\n#define original (*(unsigned short (*)[WORDS])(final_scratch))\n#define readback (*(unsigned short (*)[WORDS])(final_scratch+704))\n#define work (*(unsigned short (*)[WORDS])(final_scratch+1408))\n#define captured (*(unsigned short (*)[512])(final_scratch+1408))\n#define payload (*(unsigned short (*)[160])(final_scratch+1920))')
        s=s.replace('void app_run(void){','extern volatile unsigned suite_failures,suite_skips;\nvoid final_capture(s760_media handle){')
        s=s.replace('int e= s760_console_open();if(e){audio_io_error=e;audio_phase=99;for(;;){}}','int e=0;media=handle;')
        s=s.replace(' if((e=s760_media_open(18,0x1000000UL,&media)))fail_io(e);','').replace(' if((e=diag_open(media,diagnostic_build_id)))fail_io(e);','')
        s=s.replace('input_round<3','input_round<4').replace('if(input_round && (e=diag_next_run()))','if((e=diag_next_run()))')
        s=s.replace('screen("S760 EXTERNAL INPUT TEST");','screen(input_round==3?"DUPLEX LOOPBACK TEST":"S760 EXTERNAL INPUT TEST");')
        s=s.replace('line(1,input_round==0?', 'line(1,input_round==3?"OUT1 TO L OUT2 TO R":input_round==0?')
        s=s.replace('line(2,input_round==0?', 'line(2,input_round==3?"REMOVE EXTERNAL SOURCE":input_round==0?')
        s=s.replace('line(5,"NO S760 OUTPUT NEEDED");','line(5,input_round==3?"THIS TEST NEEDS LOOPBACK":"NO S760 OUTPUT NEEDED");')
        s=s.replace('e=s760_audio_capture(media,BASE+162,BASE+434,FRAMES);','e=input_round==3?s760_audio_duplex(media,BASE+2,BASE+82,64,BASE+162,BASE+434,FRAMES):s760_audio_capture(media,BASE+162,BASE+434,FRAMES);')
        old='if(clip || ((input_round==side+1)?((long)hi-lo<256):((long)hi-lo>256)))audio_bad=1;'
        assert old in s
        s=s.replace(old,'if(input_round==3){if((long)hi-lo<64||clip||cross<(side?28:12)||cross>(side?36:20))audio_bad=1;}else '+old)
        s=s.replace('if((e=s760_media_close(media)))fail_io(e);','')
        s=s.replace('screen("CANCELLED NO WRITES");audio_phase=98;for(;;){}','screen("AUDIO SECTION SKIPPED");++suite_skips;audio_phase=0;return;')
        s=s.replace('unsigned pass=!audio_error&&!audio_bad&&audio_frames==FRAMES&&audio_restored;','unsigned pass=!audio_error&&!audio_bad&&audio_frames==FRAMES&&audio_restored;if(!pass)++suite_failures;')
        s=s.replace('audio_phase=6;for(;;){}','audio_phase=0;return;')
        (src/'final_audio.c').write_text(s)
        app=src/'application.c';s=app.read_text()
        s=s.replace('S760 COMBINED TESTS','S760 FINAL HARDWARE TEST')
        s=s.replace('line(6,"NO AUDIO CABLE NEEDED");','line(6,"AUDIO SETUP PROMPTS FOLLOW");')
        s=s.replace('void systems_run(s760_media);systems_run(media);','void systems_run(s760_media);systems_run(media);\n void final_run(s760_media);final_run(media);')
        s=s.replace('"BOUNDED SUITE PASSED"','"COMBINED TESTS PASSED"').replace('line(5,"FULL HARDWARE TEST PENDING");line(6,"SCSI AUDIO SAMPLING DMA");','line(5,"REVIEW LOG BEFORE CLOSURE");line(6,"KEEP IMAGE FOR RESULTS");')
        app.write_text(s)
        # Compile the already-qualified authored PC-relative overlay afresh.
        from types import SimpleNamespace as N
        from compiler.mcs96_assembler import Assembler,RelocKind
        from compiler.mcs96_linker import Linker
        b=compile_source(ROOT/'compiler/diagnostic/overlay_payload.c',work/'payload-compile',optimization='O2')
        module=Assembler().assemble_text(b.assembly.read_text().split('.section .s760.abi.')[0],source_name='compiled-overlay.asm')
        assert all(r.kind in (RelocKind.REL8,RelocKind.REL16) for r in module.relocations)
        for name in list(module.sections):
            if not module.sections[name].location_counter:del module.sections[name]
        linked=Linker().link([module],N(sections=[N(name=n,runtime_addr=0x3402,bank=0,kind='code') for n in module.sections]))
        assert len(linked.placed)==1
        blob=linked.placed[0].bytes;assert 0<len(blob)<=64 and len(blob)%2==0
        (src/'overlay_bytes.h').write_text('static const unsigned char overlay_bytes[]={'+','.join(map(str,blob))+'};\n')
        (work/'overlay-payload.bin').write_bytes(blob)
    image,meta=integrated_build(work,runtime,cxx_runtime,systems=True,source_transform=transform,
        layout_overrides=dict(data_regions=[(0x3600,0x4000),(0x6200,0x8000),(0xa000,0xc000)],
            contexts={f'core_{name}':dict(fetch=[0,16,bank,0],data=[0,16,32,1024]) for name,bank in (('a',512),('b',528))},
            sections={'.bss.final_exec':dict(runtime_addr=0x3400,bank_context='run'),'.bss.final_crt_packet':dict(runtime_addr=0x3500,bank_context='run')}))
    target=image.with_name('S760FIN1.IMG');image.rename(target)
    assert meta['symbols']['final_exec']==0x3400
    (work/'board-events.json').write_text(json.dumps(profile,indent=2)+'\n')
    meta.update(image_name=target.name,tests=BASE_TESTS,logical_runs='base then quiet/L/R/duplex; final900 completion',pending=OPEN_GATES,physical_status='pending final combined return',full_matrix_complete=False,overlay_hex=(work/'overlay-payload.bin').read_bytes().hex())
    (work/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    return target,meta


def audio_runs(records):
    from compiler.s760_audio_diagnostic import analyze
    out=[]
    for run in sorted({r['run'] for r in records if r['test']==160}):
        rows=[r for r in records if r['run']==run and 160<=r['test']<=164 and r['phase']==2]
        if [r['test'] for r in rows]!=list(range(160,165)):raise ValueError('incomplete combined audio group')
        s=list(struct.unpack('<53H',bytes.fromhex(rows[0]['payload_hex'])));samples=[]
        if s[0]!=3 or s[4:6]!=[44100,256]:raise ValueError('combined audio schema')
        for chunk,row in enumerate(rows[1:]):
            b=bytes.fromhex(row['payload_hex'])
            if len(b)!=264 or struct.unpack_from('<4H',b)!=(1,chunk,s[2],64) or row['automatic'] or row['operator']:raise ValueError('combined audio raw chunk')
            samples.extend(struct.iter_unpack('<hh',b[8:]))
        checksum=0
        for side in (0,1):
            for pair in samples:checksum=(((checksum<<1)|(checksum>>15))&65535)^(pair[side]&65535)
        if checksum!=s[6]:raise ValueError('combined audio checksum')
        measured=analyze(samples);channels=[]
        for side in (0,1):
            v=[p[side] for p in samples];mean=sum(v)/256;m=measured[side]
            if s[8+side*4:12+side*4]!=[min(v)&65535,max(v)&65535,m['crossings'],m['clipped']]:raise ValueError('combined audio statistics')
            channels.append(dict(min=min(v),max=max(v),rms_ac=math.sqrt(sum((x-mean)**2 for x in v)/256),markers=v.count(0x5aa5),clipped=m['clipped']))
        guest=s[1:4]==[0,256,1] and s[7]==0 and s[16:23]==[3,3,3,0,0,0,0]
        if rows[0]['automatic']!=(1 if guest else 2):raise ValueError('combined audio verdict')
        out.append(dict(run=run,guest_pass=guest,summary=s,channels=channels,tone_pass=all(c['passed'] for c in measured)))
    if len(out)==4:
        out[0]['signal_pass']=all(c['max']-c['min']<=256 and not c['markers'] and not c['clipped'] for c in out[0]['channels'])
        for index,side in ((1,0),(2,1)):
            a=out[index]['channels'][side];b=out[0]['channels'][side];other=out[index]['channels'][1-side]
            out[index]['signal_pass']=a['max']-a['min']>=256 and a['rms_ac']>=max(16,b['rms_ac']*10) and other['rms_ac']<=max(16,a['rms_ac']/10) and not a['clipped'] and not a['markers']
        out[3]['signal_pass']=out[3]['tone_pass']
    return out


def _decode_window(image,build_id,overlay_hex,selected=None):
    from compiler import s760_core_probe as core,s760_irq_probe as irq
    from compiler.s760_systems_probe import decode_records
    journal=extract(image)
    if not journal['valid']:raise ValueError('invalid final journal')
    if Path(image).read_bytes()[2052*512+20:2052*512+36].hex()!=build_id:raise ValueError('wrong final build')
    records=journal['records'] if selected is None else selected
    allowed=set(BASE_TESTS+list(range(160,165))+[900])
    if any(r['test'] not in allowed or (r['phase']==1 and r['payload_hex']) for r in records):raise ValueError('unexpected final record')
    done=[r for r in records if r['phase']==2];run_ids={r['run'] for r in records}
    base=[r for r in done if r['test'] in BASE_TESTS]
    c=[x for x in core.decode(image,build_id=build_id,allow_other_tests=True)['cases'] if x['run'] in run_ids];q=[x for x in irq.decode(image,build_id=build_id,allow_other_tests=True)['cases'] if x['run'] in run_ids];systems=decode_records(records)
    audio=audio_runs(records);ending=[r for r in done if r['test']==900]
    complete=list(dict.fromkeys(r['test'] for r in base))==BASE_TESTS and len(audio)==4 and len(ending)==1
    latest={r['test']:r for r in base}
    for row in base:
        data=bytes.fromhex(row['payload_hex']);test=row['test']
        if test==1:
            if len(data)!=6 or any(x not in (0,1) for x in data) or row['automatic']!=(1 if data==bytes([1]*6) else 3):raise ValueError('final pointer evidence')
        elif test==2:
            if data or row['automatic']:raise ValueError('final display evidence')
        elif test==3:
            if row['operator']==1:
                if len(data)!=10 or row['automatic']!=(1 if data==bytes([0,5,0,0,0x90,0x3c,0x40,0x80,0x3c,0]) else 2):raise ValueError('final MIDI evidence')
            elif data or row['automatic']!=3:raise ValueError('final MIDI skipped evidence')
    starts={(r['run'],r['test'],r['attempt']) for r in records if r['phase']==1}
    ends={(r['run'],r['test'],r['attempt']) for r in done}
    complete=complete and starts==ends
    for test in [1,2,3,190,191]+list(range(210,214)):
        complete=complete and test in latest and latest[test]['operator']==1
    extras=[]
    for row in base:
        test=row['test']
        if test<190:continue
        b=bytes.fromhex(row['payload_hex']);w=list(struct.unpack('<'+'H'*(len(b)//2),b));ok=False
        if not w or w[0]!=1:raise ValueError('combined extra schema')
        if test in (190,191):
            if len(w)!=5 or w[3:]!=[test-190,64]:raise ValueError('combined playback schema')
            ok=w[1:3]==[0,1]
        elif 210<=test<=213:
            if len(w)!=5:raise ValueError('combined CRT schema')
            ok=w[1:]==[0,0,0,0]
        elif test==214:
            if len(w)!=12 or w[10:]!=[128,8]:raise ValueError('combined timing schema')
            ok=w[1]==0 and all(w[i]|w[i+1]<<16 for i in (2,4,6,8))
        elif test in (220,221):
            if row['automatic']==3 and len(w)==1:
                extras.append(dict(test=test,passed=False,skipped=True));continue
            if len(w)!=208 or w[5]!=test-220:raise ValueError('combined wave schema')
            expected=list(w[16:80])
            if test==221:expected=[(0x51a7^(i*0x1021))&65535 for i in range(64)]
            else:
                expected[16:48]=[(0x55aa^(i*257))&65535 for i in range(32)]
                code=bytes.fromhex(overlay_hex)
                if len(code)!=w[4] or not 0<len(code)<=64:raise ValueError('combined overlay identity')
                expected[16:16+len(code)//2]=struct.unpack('<'+'H'*(len(code)//2),code)
            ok=w[1:3]==[0,1] and w[80:144]==expected and w[16:80]==w[144:208]
            if test==220:ok=ok and w[3]==4 and w[8:12]==[((x^0x7601)+0x1234)&65535 for x in (0,0x1234,0xffff,0x7601)]
        if row['automatic']!=(1 if ok else 2):raise ValueError('combined extra verdict mismatch')
        extras.append(dict(test=test,passed=ok,words=w))
    passed=complete and all(x['passed'] for x in c+q+systems) and all(x['guest_pass'] and x.get('signal_pass',False) for x in audio)
    passed=passed and all(x['passed'] for x in extras) and all(r['automatic']!=2 and r['operator'] not in (2,3) and r['automatic']!=3 for r in done)
    if ending:
        b=bytes.fromhex(ending[-1]['payload_hex'])
        if len(b)!=8 or struct.unpack('<4H',b)[::3]!=(1,0x760f):raise ValueError('final completion schema')
        status=struct.unpack('<4H',b);passed=passed and status[1:3]==(0,0) and ending[-1]['automatic']==1
    return dict(journal=journal,complete=complete,passed=bool(passed),core=c,irq=q,systems=systems,audio=audio,extras=extras,open_gates=OPEN_GATES)


def decode(image,build_id,overlay_hex):
    journal=extract(image)
    if not journal['valid']:raise ValueError('invalid final journal')
    roots=sorted({r['run'] for r in journal['records'] if r['test']==130 and r['phase']==1})
    attempts=[]
    for index,first in enumerate(roots):
        limit=roots[index+1] if index+1<len(roots) else 0x100000000
        rows=[r for r in journal['records'] if first<=r['run']<limit]
        item=_decode_window(image,build_id,overlay_hex,rows);item.pop('journal');item['first_run']=first
        attempts.append(item)
    result=dict(attempts[-1]) if attempts else _decode_window(image,build_id,overlay_hex,[])
    result.update(journal=journal,attempts=attempts,latest_passed=bool(attempts and attempts[-1]['passed']),all_attempts_passed=bool(attempts) and all(a['passed'] for a in attempts))
    return result


def execute(work,existing,scenario='normal',gb6=False):
    from compiler.s760_startup_probe import run_fixture,assert_initialization
    from compiler import s760_startup_probe as startup
    from compiler.s760_systems_probe import pattern,check_bus
    work=Path(work);work.mkdir(parents=True,exist_ok=False);existing=Path(existing)
    meta=json.loads((existing/'package.json').read_text());image=existing/meta['image_name']
    assert digest(image)==meta['image_sha256']
    if scenario not in ('normal','cancel','protected','swap','silence','input-skip','wrong-midi'):raise ValueError('unknown final scenario')
    lua=(ROOT/'compiler/targets/s760/integrated-observer.lua').read_text().replace('local systems=false','local systems=true')
    lua=lua.replace('elseif phase==5 then','elseif phase==5 or phase==7 then')
    if scenario in ('cancel','protected'):lua=lua.replace('local '+scenario+'=false','local '+scenario+'=true')
    if scenario=='wrong-midi':lua=lua.replace("local midi_mode='loopback'","local midi_mode='wrong'")
    # The final title differs; all other control/UI paths remain shared.
    protocol=(ROOT/'compiler/targets/s760/floppy-completion-observer.lua').read_text()
    prefix=protocol.split('local exported=false')[0].replace('s.read_probe_active','s.suite_phase').replace('mode==0xd6','mode==0xd6 or mode==0xfa')
    audio=(ROOT/'compiler/targets/s760/audio-diagnostic-observer.lua').read_text()
    audio=audio.replace("local scenario='normal'",f"local scenario='{ {'input-skip':'cancel'}.get(scenario,scenario) if scenario in ('swap','silence','input-skip') else 'normal'}'")
    audio=audio.replace('local gb6=false','local gb6='+str(gb6).lower())
    audio=audio.replace('local function snapshot(name)','local function snapshot(name)\n name=name.."-"..p:read_u16(s.input_round)')
    audio=audio.replace("  if scenario=='swap'then",'  local round=p:read_u16(s.input_round)\n  if round==0 then l,r=0,0 elseif round==1 then r=0 elseif round==2 then l=0 end\n'+"  if scenario=='swap'then")
    audio=audio.replace('r:read_u8(0x14)})','r:read_u8(0x14),p:read_u16(s.input_round)})')
    audio=audio.replace('emu.register_frame_done(function()','emu.register_frame_done(function()\n if not handoff or p:read_u16(s.suite_phase)~=8 then return end',1)
    audio=audio.replace('if (phase==6 or phase==98 or phase==99)and','if false and (phase==6 or phase==98 or phase==99)and')
    extra=(ROOT/'compiler/targets/s760/final-observer.lua').read_text()
    finish=protocol[protocol.index('function peripheral_finish()'):].replace(" assert(exported,'read-only probe did not finish/export')",'')
    finish=finish.replace('function peripheral_finish()','function peripheral_finish()\n suite_finish();audio_finish();final_finish()',1)
    observer=work/'observer.lua'
    observer.write_text((prefix+lua+'\nlocal suite_finish=peripheral_finish\ndo\n'+audio+'\nend\nlocal audio_finish=peripheral_finish\n'+extra+'\n'+finish))
    names=('suite_phase','suite_test','suite_error','suite_step','suite_ui','suite_selection','suite_failures','suite_skips','diag_log_stage','diag_log_lba','diag_log_reads','irq_hits','irq_callback_depth','irq_active','core_bank_visit','systems_stage','systems_progress','audio_phase','audio_stage','audio_error','audio_io_error','audio_frames','audio_restored','audio_bad','input_round','final_stage','final_visual_stage','final_play_stage','final_calls','final_exec','final_exec_stage')
    arrays={n:1 for n in names}
    for family in ('core','irq'):
        arrays.update({family+'_'+n:1 for n in ('phase','case','count','bad','error')});arrays[family+'_results']=80
    media={}
    for name,size in [('HD0.img',128*512),('HD50_512.img',128*512),('CD1.iso',4*2048)]:
        p=work/name;p.write_bytes(pattern(41,size));media[name]=p
    env={k:'1' for k in ('S760_IC4_MIDI_EXPERIMENT','S760_NATIVE_VALUE_ENCODER','S760_NATIVE_ADC','S760_NATIVE_WAVE_MONITOR','S760_NATIVE_STEREO_MONITOR','S760_NATIVE_ENVELOPE_MONITOR','S760_NATIVE_LOOP_MONITOR')};env['S760_POINTING_DEVICE']='gb6' if gb6 else 'mouse'
    old_rom=startup.ROM;options={}
    try:
        if gb6:
            from tests.toolchain.test_console_sdk import eeprom
            startup.ROM=ROOT/'temp/work/diag25-gb6-rom-check/IC15-GB6.BIN';options['nvram_source']=eeprom(work/'setup.eeprom',3)
        o=run_fixture(image,meta['symbols'],work/'native',arrays=arrays,observer_extension=observer,environment=env,scsi_media=media,max_frames=12000,debugger_trace=True,**options)
    finally:startup.ROM=old_rom
    assert_initialization(o,image,work/'native');native=work/'native'
    report=decode(native/'floppy-export.img',meta['build_id'],meta['overlay_hex'])
    raw=image.read_bytes();after=(native/'floppy-export.img').read_bytes();changed=[i for i in range(2880) if raw[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    if scenario in ('cancel','protected'):
        assert changed==[] and not report['journal']['records']
    else:
        assert o['suite_phase']==[6] and o['suite_error']==[0],o
        assert changed==list(range(2053,2053+len(report['journal']['records'])))
        assert report['passed']==(scenario=='normal'),report
        check_bus(native/'systems-bus.json',media,report)
        extra_audit=audit_extra(native)
        from compiler import s760_irq_probe as irq
        q=json.loads((native/'integrated-observation.json').read_text())
        irq.check_protocol(o,q)
        assert [e[0] for e in q['banks']]==[1,2,1,2,2,1,2,1]
        assert all(e[1]==(512 if e[0]==1 else 528) and 0x8000<=e[2]<0x8400 for e in q['banks'])
        assert len(q['states'])==16
        for i in range(8):assert q['states'][i*2][2:]==q['states'][i*2+1][2:],'combined caller state changed'
        assert q['serial']==([0x90] if scenario=='wrong-midi' else [0x90,0x3c,0x40,0x80,0x3c,0])
        from compiler.s760_audio_diagnostic import audit_protocol
        from compiler.s760_audio_board_audit import audit as board
        bus=json.loads((native/'audio-bus.json').read_text());observed=json.loads((native/'audio-observed.json').read_text())
        audio_audits=[]
        for index,run in enumerate(report['audio']):
            target=work/f'audio-audit-{index}';target.mkdir()
            (target/'audio-bus.json').write_text(json.dumps([r for r in bus if r[9]==index]))
            state=dict(observed);state['states']=observed['states'][index*2:index*2+2]
            (target/'audio-observed.json').write_text(json.dumps(state))
            audio_audits.append(dict(protocol=audit_protocol(target,capture_only=index!=3,summary=run['summary']),board=board(target,json.loads((existing/'board-events.json').read_text()),ROOT/'roms/System/S760224.IMG',capture_only=index!=3,initialize=index!=0)))
        (work/'audio-audits.json').write_text(json.dumps(audio_audits,indent=2)+'\n')
        for i in range(4 if scenario!='input-skip' else 0):assert (native/f'wave-before-{i}.bin').read_bytes()==(native/f'wave-restored-{i}.bin').read_bytes()
    from compiler.s760_floppy_completion import check_transfer
    transfers=json.loads((native/'completion-trace.json').read_text());reads=writes=0
    for transfer in transfers:
        mode=transfer[0]['mode'];check_transfer(transfer,mode=mode)
        if mode==0xfa:writes+=1
        else:reads+=1
    if scenario=='cancel':assert reads==writes==0
    elif scenario=='protected':assert reads==4 and writes==0
    else:
        assert writes==len(report['journal']['records'])+96
        assert reads==o['diag_log_reads'][0]+128
    result=dict(scenario=scenario,gb6=gb6,observed=o,decoded=report,changed_sectors=changed,floppy_protocol=dict(reads=reads,writes=writes),extra_audit=extra_audit if scenario not in ('cancel','protected') else None,image_sha256=meta['image_sha256'],returned_sha256=digest(native/'floppy-export.img'))
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
