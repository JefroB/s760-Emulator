"""Capture-only memory-boundary witness; does not claim analog qualification."""
import json,struct
from pathlib import Path
from compiler import s760_audio_diagnostic as audio
from compiler.s760_diagnostic_disk import extract

def application(source,fault=False):
    source=source.replace('captured[512],payload[160]','captured[512],payload[232]')
    source=source.replace('static s760_media media;','static s760_media media;\nstatic unsigned short guard_after[WORDS];')
    start=source.index(' screen("S760 AUD6 CAPTURE TEST")');end=source.index(' unsigned armed=0;',start)
    source=source[:start]+''' screen("S760 CAPTURE BOUNDS TEST");line(1,"DISCONNECT BOTH INPUTS");
 line(2,"NO AUDIO SOURCE NEEDED");line(4,"F1 START F2 CANCEL");
 line(6,"SAVES EXACT MEMORY CHANGES");audio_phase=1;
'''+source[end:]
    source=source.replace('screen("PLAY AND CAPTURE");line(2,"KEEP CABLES CONNECTED")','screen("CHECKING CAPTURE BOUNDS");line(2,"SINGLE AUTOMATIC CAPTURE")')
    source=source.replace('work[i]=original[i]','work[i]=0x4d00^(i*73)')
    source=source.replace('for(unsigned i=0;i<64;++i){work[offsets[0]+i]=sine[i&31];work[offsets[1]+i]=sine[(i*2)&31];}','')
    source=source.replace(' audio_stage=2;transfer(1,work);',' for(unsigned i=0;i<WORDS;++i)guard_after[i]=work[i];\n audio_stage=2;transfer(1,work);')
    source=source.replace('s760_audio_duplex(media,BASE+2,BASE+82,64,BASE+162,BASE+434,FRAMES)','s760_audio_capture(media,BASE+162,BASE+434,FRAMES)')
    source=source.replace(' audio_stage=4;audio_checks[3]',(' {unsigned short changed=0x1234;s760_wave_transfer(media,1,BASE+418,&changed,2,30000);}\n' if fault else '')+' audio_stage=4;audio_checks[3]')
    source=source.replace(' for(unsigned i=0;i<WORDS;++i)if(!((i>=162', ' for(unsigned i=0;i<WORDS;++i)guard_after[i]=readback[i];\n for(unsigned i=0;i<WORDS;++i)if(!((i>=162')
    source=source.replace('if((long)hi-lo<64 || clip || cross<(side?28:12) || cross>(side?36:20))audio_bad=1;','/* Input level is irrelevant to this memory-boundary witness. */')
    save='''
 line(0,"SAVING BOUNDARY RESULTS");
 for(unsigned chunk=0;chunk<7;++chunk){
  unsigned first=chunk*112,count=WORDS-first;if(count>112)count=112;
  if((e=diag_start(170+chunk,1)))fail_io(e);
  payload[0]=1;payload[1]=chunk;payload[2]=first;payload[3]=count;
  for(unsigned i=0;i<count;++i){payload[4+i*2]=work[first+i];payload[5+i*2]=guard_after[first+i];}
  if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,8+count*4)))fail_io(e);
 }
'''
    source=source.replace(' if((e=s760_media_close(media)))fail_io(e);',save+' if((e=s760_media_close(media)))fail_io(e);')
    source=source.replace('screen(pass?"AUDIO MEASURED LOG SAVED":"AUDIO FAILED LOG SAVED")','screen("CAPTURE BOUNDS LOG SAVED")')
    source=source.replace('line(4,"HOST MUST CHECK RAW PCM")','line(4,"RETURN IMAGE FOR ANALYSIS")')
    return source

def original_record_endpoints(source):
    # Current shared BSP already contains the hardware-qualified correction.
    # Historical private sources still need it; never decrement twice.
    correction='if(mode==8){--end;--last;}'
    if correction in source:
        if source.count(correction)!=1:raise ValueError('duplicate recording endpoint correction')
        return source
    anchor='uint32_t lower=mode==8?start-1:start;'
    if source.count(anchor)!=1:raise ValueError('recording endpoint anchor')
    source=source.replace(anchor,anchor+'\n /* Original OS0074:667B/6790: inclusive end and preceding compare. */\n if(mode==8){--end;--last;}')
    source=source.replace('B=start+frames is the exclusive bound: params5/6=B<<8, params0/1=B-1.','This private candidate uses params5/6=(start+frames-1)<<8, params0/1=start+frames-2.')
    return source

def build(work,runtime,profile,fault=False,record_end_fix=False):
    image,meta=audio.build(work,runtime,board_profile=profile,application_transform=lambda s:application(s,fault),media_transform=original_record_endpoints if record_end_fix else None)
    target=image.with_name('S760BND2.IMG' if record_end_fix else 'S760BND1.IMG');image.rename(target)
    meta.update(image_name=target.name,capture_only=True,boundary_witness=True,injected_guard_fault=fault,private_original_record_endpoints=record_end_fix)
    (Path(work)/'package.json').write_text(json.dumps(meta,indent=2)+'\n')
    return target,meta

def decode(image,build_id):
    journal=extract(image)
    if not journal['valid']:raise ValueError('invalid boundary journal')
    if Path(image).read_bytes()[2052*512+20:2052*512+36].hex()!=build_id:raise ValueError('wrong boundary build')
    runs=[]
    for run in sorted({r['run'] for r in journal['records']}):
        records=[r for r in journal['records'] if r['run']==run];done=[r for r in records if r['phase']==2]
        if [r['test'] for r in done]!=list(range(160,165))+list(range(170,177)):
            runs.append(dict(run=run,complete=False));continue
        if len(records)!=24:raise ValueError('boundary record count')
        if any(r['attempt']!=1 or r['operator'] or (r['phase']==1 and (r['automatic'] or r['payload_hex'])) for r in records):raise ValueError('boundary record status')
        if any(r['automatic'] for r in done[1:]):raise ValueError('raw boundary verdict')
        summary=list(struct.unpack('<53H',bytes.fromhex(done[0]['payload_hex'])))
        if summary[0]!=3 or summary[4:6]!=[44100,256]:raise ValueError('boundary summary')
        before=[];after=[]
        for index,r in enumerate(done[5:]):
            payload=bytes.fromhex(r['payload_hex']);version,chunk,first,count=struct.unpack_from('<4H',payload)
            if (version,chunk,first,count)!=(1,index,index*112,min(112,704-index*112)) or len(payload)!=8+4*count:raise ValueError('boundary chunk')
            for expected,actual in struct.iter_unpack('<HH',payload[8:]):before.append(expected);after.append(actual)
        changed=[i for i in range(704) if before[i]!=after[i]]
        guards=[dict(index=i,physical_word=0x10000+i,expected=before[i],actual=after[i]) for i in changed if not(162<=i<418 or 434<=i<690)]
        for i,value in enumerate(before):
            expected=0x5aa5 if 162<=i<418 or 434<=i<690 else (0x4d00^(i*73))&65535
            if value!=expected:raise ValueError('wrong boundary canary')
        samples=[]
        for index,r in enumerate(done[1:5]):
            payload=bytes.fromhex(r['payload_hex'])
            if len(payload)!=264 or struct.unpack_from('<4H',payload)!=(1,index,summary[2],64):raise ValueError('raw capture chunk')
            samples.extend(struct.iter_unpack('<HH',payload[8:]))
        checksum=0
        for side,start in enumerate((162,434)):
            values=[p[side] for p in samples]
            if values!=after[start:start+256]:raise ValueError('raw capture differs from memory witness')
            for value in values:checksum=(((checksum<<1)|(checksum>>15))&65535)^value
        if checksum!=summary[6]:raise ValueError('raw capture checksum')
        expected_verdict=1 if summary[1]==0 and summary[2]==256 and summary[3]==1 and summary[7]==0 else 2
        if done[0]['automatic']!=expected_verdict:raise ValueError('boundary summary verdict')
        if summary[1]==0 and summary[3]==1 and summary[16:23]==[3,3,3,0,0,0,0] and bool(guards)!=bool(summary[7]):raise ValueError('guard verdict inconsistent with memory')
        runs.append(dict(run=run,complete=True,summary=summary,memory_before=before,memory_after=after,guard_changes=guards,guard_change_count=len(guards),capture_markers_remaining=sum(after[i]==0x5aa5 for i in range(704) if 162<=i<418 or 434<=i<690),scratch_restored=bool(summary[3]),error=summary[1],reported_frames=summary[2],boundary_pass=not guards and summary[1]==0 and summary[2]==256 and summary[3]==1 and summary[7]==0))
    return dict(journal=journal,runs=runs,physical_status='requires preserved hardware provenance')
