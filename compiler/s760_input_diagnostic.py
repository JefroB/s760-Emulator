"""Capture-only quiet/left/right diagnostic for an independent analog source."""
import json,math,struct
from pathlib import Path
from compiler import s760_audio_diagnostic as audio

def application(source):
    source=source.replace('static s760_media media;','static s760_media media;\nvolatile unsigned input_round;')
    start=source.index(' screen("S760 AUD6 CAPTURE TEST")')
    end=source.index(' unsigned armed=0;',start)
    source=source[:start]+''' screen("CHECKING SAVED RESULTS");audio_phase=2;
 if((e=s760_media_open(18,0x1000000UL,&media)))fail_io(e);
 if((e=diag_open(media,diagnostic_build_id)))fail_io(e);
 for(input_round=0;input_round<3;++input_round){
 if(input_round && (e=diag_next_run()))fail_io(e);
 audio_error=audio_bad=audio_frames=audio_restored=0;
 for(unsigned i=0;i<12;++i)audio_checks[i]=0;
 screen("S760 EXTERNAL INPUT TEST");
 line(1,input_round==0?"DISCONNECT BOTH INPUTS":input_round==1?"SYNTH OUTPUT TO INPUT L":"SYNTH OUTPUT TO INPUT R");
 line(2,input_round==0?"QUIET BASELINE": "HOLD A STEADY NOTE");
 line(3,"REC LEVEL MID THEN ADJUST");line(4,"F1 READY F2 CANCEL");
 line(5,"NO S760 OUTPUT NEEDED");line(6,"RAW SAMPLES WILL BE SAVED");audio_phase=1;
'''+source[end:]
    source=source.replace('screen("PLAY AND CAPTURE")','screen("CAPTURING EXTERNAL INPUT")')
    repeated=' screen("CHECKING SAVED RESULTS");audio_phase=2;\n if((e=s760_media_open(18,0x1000000UL,&media)))fail_io(e);\n if((e=diag_open(media,diagnostic_build_id)))fail_io(e);'
    # The first occurrence is the new one-time startup; remove the old one
    # inside the per-round body, leaving media and journal ownership intact.
    first=source.index(repeated);second=source.index(repeated,first+len(repeated))
    source=source[:second]+source[second+len(repeated):]
    source=source.replace(' if((e=s760_media_close(media)))fail_io(e);','')
    source=source.replace('screen("CANCELLED NO WRITES");','if((e=s760_media_close(media)))fail_io(e);screen("CANCELLED NO WRITES");')
    source=source.replace('s760_audio_duplex(media,BASE+2,BASE+82,64,BASE+162,BASE+434,FRAMES)','s760_audio_capture(media,BASE+162,BASE+434,FRAMES)')
    old='if((long)hi-lo<64 || clip || cross<(side?28:12) || cross>(side?36:20))audio_bad=1;'
    assert old in source
    source=source.replace(old,'if(clip || ((input_round==side+1)?((long)hi-lo<256):((long)hi-lo>256)))audio_bad=1;')
    old='audio_phase=6;for(;;){}\n}'
    assert old in source
    source=source.replace(old,'}\n if((e=s760_media_close(media)))fail_io(e);\n screen("INPUT TEST LOG SAVED");line(2,"RETURN IMAGE FOR ANALYSIS");audio_phase=6;for(;;){}\n}')
    return source

def build(work,runtime,profile):
    image,meta=audio.build(work,runtime,board_profile=profile,application_transform=application)
    destination=image.with_name('S760IN4.IMG');image.rename(destination)
    meta.update(image_name=destination.name,capture_only=True,rounds=['quiet','left','right'])
    (Path(work)/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    return destination,meta

def decode(image,build_id):
    # Retain the base checksums/identities/raw-stat checks, but the external
    # synthesizer is not required to emit the earlier fixed sine frequencies.
    report=audio.decode(image,build_id)
    if not report['runs'] or len(report['runs'])%3:
        raise ValueError('incomplete external-input attempt: three complete rounds required')
    rounds=[]
    for index,run in enumerate(report['runs']):
        assert run['complete'];s=run['summary'];samples=run['samples']
        channels=[]
        for side in (0,1):
            v=[p[side] for p in samples];mean=sum(v)/len(v)
            channels.append(dict(min=min(v),max=max(v),mean=mean,rms_ac=math.sqrt(sum((x-mean)**2 for x in v)/len(v)),markers=sum(x==0x5aa5 for x in v),clipped=sum(abs(x)>32000 for x in v)))
        verdict=s[1]==0 and s[2]==256 and s[3]==1 and not s[7]
        rounds.append(dict(round=['quiet','left','right'][index%3],attempt=index//3+1,run=run.get('run',index+1),guest_pass=verdict,summary=s,channels=channels))
    attempts=[]
    for start in range(0,len(rounds),3):
        group=rounds[start:start+3]
        for i,side in ((1,0),(2,1)):
            active=group[i]['channels'][side];baseline=group[0]['channels'][side];other=group[i]['channels'][1-side]
            group[i]['signal_pass']=active['max']-active['min']>=256 and active['rms_ac']>=max(16,baseline['rms_ac']*10) and other['rms_ac']<=max(16,active['rms_ac']/10) and not active['clipped'] and not active['markers']
        quiet=all(c['max']-c['min']<=256 and not c['markers'] and not c['clipped'] for c in group[0]['channels'])
        attempts.append(dict(attempt=start//3+1,rounds=group,passed=quiet and all(r['guest_pass'] for r in group) and all(r['signal_pass'] for r in group[1:])))
    return dict(rounds=rounds,attempts=attempts,passed=all(a['passed'] for a in attempts),latest_passed=attempts[-1]['passed'],journal=report['journal'])
