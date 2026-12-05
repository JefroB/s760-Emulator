"""Private two-profile diagnostic: working control, authored mixer, readback.

The control provisions local firmware resources; the resulting disk is private.
Native ADC ingress qualifies logging/guards only, never physical audio.
"""
import json
import struct
from pathlib import Path
from compiler import s760_audio_diagnostic as audio
from compiler.s760_failures_probe import application
from compiler.s760_compile import ROOT
from compiler.s760_diagnostic_disk import extract


SNAPSHOT = r'''
#include <s760/runtime.h>
#include <s760/startup.h>
void __s760_bsp_write16(unsigned,unsigned);
volatile unsigned mixer_case;
static unsigned mixer_snapshots[400];
void __s760_mixer_snapshot(unsigned group){
 for(unsigned tag=0;tag<200;++tag){
  uint32_t irq=__s760_irq_save();
  __s760_bsp_write16(0xdc04,tag);
  mixer_snapshots[group*200+tag]=__s760_bsp_read16(0xdc02);
  __s760_irq_restore(irq);
 }
}
static void save_snapshots(void){
 for(unsigned group=0;group<2;++group){
  int e=diag_start(280+group,1);if(e)fail_io(e);
  payload[0]=1;payload[1]=mixer_case;payload[2]=group;payload[3]=200;
  for(unsigned tag=0;tag<200;++tag)payload[tag+4]=mixer_snapshots[group*200+tag];
  if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,408)))fail_io(e);
 }
}
'''


def build(work,runtime,profile,*,voice_order=None):
    work=Path(work).resolve()
    def app(source):
        source=application(source,include_dma=False)
        source=source.replace('captured[512],payload[160]','captured[512],payload[208]')
        source=source.replace('void app_run(void){',SNAPSHOT+'\nstatic void run_case(void){\n'
            'audio_stage=audio_error=audio_io_error=audio_frames=audio_restored=audio_bad=0;\n'
            'for(unsigned i=0;i<12;++i)audio_checks[i]=0;\n')
        source=source.replace('screen("S760 AUD5 POSITION TEST");',
            'screen(mixer_case?"2 OF 2 AUTHORED MIXER":"1 OF 2 WORKING CONTROL");')
        source=source.replace('line(5,"MIXER ROUTING UNVERIFIED");',
            'line(5,"LISTEN FOR STEADY TONES");')
        source=source.replace('int e= s760_console_open();if(e){audio_io_error=e;audio_phase=99;for(;;){}}',
            'int e=0;')
        source=source.replace('if((e=s760_media_close(media)))fail_io(e);',
            'save_snapshots();if((e=s760_media_close(media)))fail_io(e);')
        source=source.replace('audio_phase=6;for(;;){}','audio_phase=5;return;')
        source+='''
void app_run(void){
 int e=s760_console_open();if(e)fail_io(e);
 for(mixer_case=0;mixer_case<2;++mixer_case){
  run_case();
  if(audio_error||!audio_restored){screen("STOPPED PRESERVE RESULTS");audio_phase=99;for(;;){}}
 }
 screen("BOTH MIXER TESTS SAVED");line(2,"RETURN IMAGE FOR ANALYSIS");
 line(4,"POWER OFF AFTER GOTEK STOP");audio_phase=6;for(;;){}
}
'''
        return source
    def media(source):
        src=work/'source'
        candidate=src/'audio_profile.c'
        candidate.write_text(candidate.read_text().replace('__s760_board_audio_', '__s760_candidate_audio_'))
        from compiler.s760_private_audio_profile import emit_board
        private=src/'private_mixer.c'
        emit_board(profile,ROOT/'roms/System/S760224.IMG',private)
        private.write_text(private.read_text().replace('__s760_board_audio_', '__s760_compat_audio_'))
        raw=(ROOT/'roms/System/S760224.IMG').read_bytes()
        left=raw[0xb74bc:0xb74d4];right=raw[0xb74d4:0xb74ec]
        wrapper='''#include <s760/runtime.h>
extern volatile unsigned mixer_case;
void __s760_compat_audio_initial(void);void __s760_compat_audio_note(unsigned);
void __s760_candidate_audio_initial(void);void __s760_candidate_audio_note(unsigned);
void __s760_candidate_audio_gains(unsigned,unsigned,unsigned);
void __s760_bsp_write16(unsigned,unsigned);
void __s760_board_audio_initial(void){if(mixer_case)__s760_candidate_audio_initial();else __s760_compat_audio_initial();}
void __s760_board_audio_note(unsigned ch){if(mixer_case)__s760_candidate_audio_note(ch);else __s760_compat_audio_note(ch);}
'''
        wrapper+='static const unsigned char left[]={'+','.join(map(str,left))+'};\n'
        wrapper+='static const unsigned char right[]={'+','.join(map(str,right))+'};\n'
        wrapper+='''void __s760_board_audio_gains(unsigned ch,unsigned l,unsigned r){
 if(ch>=24)return;
 if(mixer_case){__s760_candidate_audio_gains(ch,l,r);return;}
 uint32_t irq=__s760_irq_save();
 __s760_bsp_write16(0xdc00,l);__s760_bsp_write16(0xdc02,0);__s760_bsp_write16(0xdc06,0x200|left[ch]);
 __s760_bsp_write16(0xdc00,r);__s760_bsp_write16(0xdc02,0);__s760_bsp_write16(0xdc06,0x200|right[ch]);
 __s760_irq_restore(irq);
}
'''
        (src/'mixer_select.c').write_text(wrapper)
        (src/'audio_board_profile.h').write_text('#define S760_AUTHORED_MIXER 1\n'
            'void __s760_board_audio_initial(void);void __s760_board_audio_note(unsigned);\n'
            'void __s760_board_audio_gains(unsigned,unsigned,unsigned);\n')
        source='extern volatile unsigned mixer_case;\nvoid __s760_mixer_snapshot(unsigned);\n'+source
        source=source.replace('voice(5,play_left,play_frames,4);',
            '__s760_mixer_snapshot(0);voice(5,play_left,play_frames,4);')
        source=source.replace('playback_enable(0x2002);','__s760_mixer_snapshot(1);playback_enable(0x2002);')
        return source
    image,meta=audio.build(work,runtime,application_transform=app,media_transform=media,
        authored_profile=dict(bit7=[True]*192,control8=0x58bd,control10=0x9f,note_policy='scalar-lifecycle',voice_order=list(range(24)) if voice_order is None else voice_order))
    target=image.with_name('S760ISO1.IMG' if voice_order is None else 'S760ISO2.IMG');image.rename(target)
    meta.update(image_name=target.name,private_control=True,summary_schema=4,
        cases=['working compatibility control','authored scalar lifecycle and mixer'],
        readback='200 settled high words before and after notes for each case',physical_status='pending',
        authored_voice_order=None if voice_order is None else list(voice_order),
        input_order_qualified=False)
    (work/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    (work/'board-events.json').write_text(json.dumps(profile,indent=2)+'\n')
    from compiler.s760_authored_mixer import generate
    candidate,_=generate(bit7=[True]*192,routing='main',voice_order=voice_order)
    high={};value=0
    for row in profile['initial']:
        a=int(row['physical'],16);v=int(row['data'],16)
        if a==0x101c02:value=v
        elif a==0x101c06 and v<200:high[v]=value
    if set(high)!=set(range(200)):raise ValueError('missing compatibility program')
    expected=[[high[i] for i in range(200)],[w>>16 for w in candidate.program]]
    (work/'expected-readback.json').write_text(json.dumps(expected)+'\n')
    return target,meta


def decode(image,build_id):
    journal=extract(image)
    if not journal['valid']:raise ValueError('invalid isolation journal')
    raw=Path(image).read_bytes()
    if raw[2052*512+20:2052*512+36].hex()!=build_id:raise ValueError('wrong isolation build')
    cases=[]
    runs=sorted({r['run'] for r in journal['records']})
    if len(runs)!=2:raise ValueError('two complete cases required')
    # Reuse the raw PCM decoder on an independently filtered journal view.
    # No image bytes are rewritten and original readback records remain checked.
    for case,run in enumerate(runs):
        rows=[r for r in journal['records'] if r['run']==run]
        if len(rows)!=14 or [r['test'] for r in rows if r['phase']==2]!=[160,161,162,163,164,280,281]:
            raise ValueError('incomplete isolation case')
        filtered=dict(journal,records=[r for r in rows if r['test']<280])
        result=audio.decode_journal(filtered)
        snapshots=[]
        for group,test in enumerate((280,281)):
            pair=[r for r in rows if r['test']==test]
            if [r['phase'] for r in pair]!=[1,2] or any(r['automatic'] or r['operator'] for r in pair):
                raise ValueError('bad readback record phases/verdicts')
            words=struct.unpack('<204H',bytes.fromhex(pair[1]['payload_hex']))
            if words[:4]!=(1,case,group,200):raise ValueError('bad readback identity')
            snapshots.append(list(words[4:]))
        cases.append(dict(case=case,run=run,audio=result['runs'][0],snapshots=snapshots))
    return dict(journal=journal,cases=cases)


def audit_readback(rows,snapshots):
    """Check bus readback against committed high words and saved snapshots."""
    high={};staged=0;selected=None;reads=[]
    for r in rows:
        kind,address,value,mask=r[:4]
        if address not in (0xdc02,0xdc04,0xdc06):continue
        if mask!=65535 or r[6:9]!=[0,0,0]:raise ValueError('unprotected/partial mixer readback')
        if kind and address==0xdc04:
            selected=value
            if value in high:staged=high[value]
        elif kind and address==0xdc02:staged=value
        elif kind and address==0xdc06 and value<200:high[value]=staged
        elif not kind and address==0xdc02:
            if selected not in high or value!=high[selected]:raise ValueError('readback differs from uploaded high word')
            reads.append((selected,value))
    blocks=[]
    for i,(tag,value) in enumerate(reads):
        if tag==0 and [t for t,v in reads[i:i+200]]==list(range(200)):
            blocks.append([v for t,v in reads[i:i+200]])
    if blocks!=snapshots:raise ValueError('saved readback differs from bus')
    return dict(readback_words=400,groups=2,committed_high_words_checked=True,
                scope='native protocol/shadow readback; physical return required')


def compare_readback(report,expected):
    if len(expected)!=2 or any(len(x)!=200 for x in expected):raise ValueError('bad expected programs')
    return [dict(case=c['case'],groups=[dict(group=g,
            mismatches=sum(a!=b for a,b in zip(values,expected[c['case']])),
            first_mismatch=next((i for i,(a,b) in enumerate(zip(values,expected[c['case']])) if a!=b),None))
            for g,values in enumerate(c['snapshots'])]) for c in report['cases']]


def audit_profiles(work,profile,*,voice_order=None):
    """Retain the full captured control contract plus the exact AUT2 candidate."""
    work=Path(work);bus=json.loads((work/'audio-bus.json').read_text())
    rows=[r[:9] for r in bus if r[9]==0]
    # Remove only independently checked 200-word readback bursts. Ordinary
    # note read/modify/write accesses remain in the control contract.
    remove=set()
    downstream=[(i,r) for i,r in enumerate(rows) if 0xd000<=r[1]<=0xdc0a]
    for start,(i,r) in enumerate(downstream):
        if r[:3]!=[1,0xdc04,0]:continue
        burst=downstream[start:start+400]
        if len(burst)==400 and all(w[:3]==[1,0xdc04,tag] and v[:2]==[0,0xdc02]
                for tag,((_,w),(_,v)) in enumerate(zip(burst[::2],burst[1::2]))):
            remove.update(i for i,r in burst)
    if len(remove)!=800:raise ValueError('missing control readback bursts')
    rows=[r for i,r in enumerate(rows) if i not in remove]
    enable=next(i for i,r in enumerate(rows) if r[:3]==[1,0xc002,0x30])
    tail=[i for i,r in enumerate(rows[:enable]) if 0xd000<=r[1]<=0xdc0a][-14:]
    # The selector wrapper completes high=0 on each CRAM gain store, whereas
    # the historical caller wrote only low+selector. Verify these extra words
    # before comparing the remaining original transaction stream.
    for n in (1,4,7,10):
        i=tail[n]
        if rows[i][:4]!=[1,0xdc02,0,65535]:raise ValueError('unexpected control gain high word')
    rows=[r for i,r in enumerate(rows) if i not in {tail[n] for n in (1,4,7,10)}]
    directory=work/'control-contract';directory.mkdir(exist_ok=True)
    (directory/'audio-bus.json').write_text(json.dumps(rows))
    from compiler.s760_audio_board_audit import audit as audit_control
    control=audit_control(directory,profile,ROOT/'roms/System/S760224.IMG')
    rows=[r[:9] for r in bus if r[9]==1]
    from compiler.s760_authored_mixer import generate
    from compiler.s760_authored_audio_profile import audit_upload
    from compiler.s760_note_lifecycle_audit import audit as audit_note
    program,parameters=generate(bit7=[True]*192,routing='main',voice_order=voice_order)
    return dict(control=control,authored_upload=audit_upload(rows,program,parameters),
                authored_note=audit_note(rows,profile))


def execute(work,existing,scenario='normal',gb6=True):
    from compiler import s760_startup_probe as startup
    from tests.toolchain.test_console_sdk import eeprom
    work=Path(work);work.parent.mkdir(parents=True,exist_ok=True)
    existing=Path(existing);meta=json.loads((existing/'package.json').read_text())
    image=existing/meta['image_name']
    if audio.digest(image)!=meta['image_sha256']:raise ValueError('changed image')
    observer=(ROOT/'compiler/targets/s760/audio-diagnostic-observer.lua').read_text()
    observer=observer.replace("local scenario='normal'",f"local scenario='{scenario}'")
    observer=observer.replace('local gb6=false',f'local gb6={str(gb6).lower()}')
    observer=observer.replace("r:read_u8(0x14)})","r:read_u8(0x14),p:read_u16(s.mixer_case)})")
    observer_path=work.with_suffix('.lua');observer_path.write_text(observer)
    options={};old=startup.ROM
    try:
        if gb6:
            startup.ROM=ROOT/'temp/work/diag25-gb6-rom-check/IC15-GB6.BIN'
            options['nvram_source']=eeprom(work.with_suffix('.eeprom'),3)
        observed=startup.run_fixture(image,meta['symbols'],work,
            arrays={k:1 for k in ('audio_phase','audio_stage','audio_error','audio_io_error','mixer_case')},
            observer_extension=observer_path,max_frames=12000,
            environment={**{k:'1' for k in ('S760_NATIVE_ADC','S760_NATIVE_WAVE_MONITOR',
                'S760_NATIVE_STEREO_MONITOR','S760_NATIVE_ENVELOPE_MONITOR','S760_NATIVE_LOOP_MONITOR')},
                'S760_POINTING_DEVICE':'gb6' if gb6 else 'mouse'},**options)
    finally:startup.ROM=old
    startup.assert_initialization(observed,image,work)
    expected={'cancel':98,'protected':99}.get(scenario,6)
    assert observed['audio_phase']==[expected],observed
    exported=work/'floppy-export.img'
    if scenario in ('cancel','protected'):
        assert exported.read_bytes()==image.read_bytes()
        result=dict(scenario=scenario,phase=expected,unchanged=True)
    else:
        report=decode(exported,meta['build_id'])
        comparisons=compare_readback(report,json.loads((existing/'expected-readback.json').read_text()))
        assert all(g['mismatches']==0 for c in comparisons for g in c['groups'])
        assert len(report['journal']['records'])==28
        before=image.read_bytes();after=exported.read_bytes()
        assert [i for i in range(2880) if before[512*i:512*(i+1)]!=after[512*i:512*(i+1)]]==list(range(2053,2081))
        bus=json.loads((work/'audio-bus.json').read_text());checks=[]
        state_trace=json.loads((work/'audio-observed.json').read_text())
        for case in report['cases']:
            c=case['case'];rows=[r[:9] for r in bus if r[9]==c]
            audit_dir=work/f'case-{c}';audit_dir.mkdir()
            (audit_dir/'audio-bus.json').write_text(json.dumps(rows))
            (audit_dir/'audio-observed.json').write_text(json.dumps(dict(states=state_trace['states'][c*2:c*2+2])))
            check=audit_readback(rows,case['snapshots'])
            check['recording_protocol']=audio.audit_protocol(audit_dir,summary=case['audio']['summary'])
            assert case['audio']['passed']==(scenario=='normal')
            assert case['audio']['summary'][1:4]==[0,256,1]
            assert case['audio']['summary'][53]==0
            checks.append(check)
        profiles=audit_profiles(work,json.loads((existing/'board-events.json').read_text()),voice_order=meta.get('authored_voice_order'))
        result=dict(scenario=scenario,phase=expected,checks=checks,decoded=report,readback_comparison=comparisons,profiles=profiles,
            limits='injected ADC and native high-word shadow qualify protocol only; audible playback not qualified')
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
