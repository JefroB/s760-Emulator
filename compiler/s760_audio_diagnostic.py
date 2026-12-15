"""Bounded stereo duplex diagnostic. Native ingress is not analog qualification."""
import hashlib,json,math,shutil,struct
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_initialization
from compiler.s760_diagnostic_disk import prepare,extract

def build(work,runtime,mutation=None,board_profile=None,application_transform=None,media_transform=None,*,authored_profile=None):
    if board_profile is not None and authored_profile is not None:
        raise ValueError('choose one audio profile')
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    src=work/'source';src.mkdir()
    for p in (ROOT/'compiler/bsp').iterdir():
        if p.suffix in ('.c','.asm'):shutil.copyfile(p,src/p.name)
    for name in ('journal.c','journal.h','audio_metrics.h'):shutil.copyfile(ROOT/'compiler/diagnostic'/name,src/name)
    shutil.copyfile(ROOT/'compiler/diagnostic/audio/application.c',src/'application.c')
    if authored_profile is not None:
        from compiler.s760_authored_audio_profile import emit
        emit(src/'audio_profile.c',**authored_profile)
    if board_profile is not None:
        from compiler.s760_private_audio_profile import emit_board
        emit_board(board_profile,ROOT/'roms/System/S760224.IMG',src/'audio_profile.c')
        (work/'board-events.json').write_text(json.dumps(board_profile,indent=2)+'\n')
        app=src/'application.c'
        app.write_text(app.read_text().replace('S760 AUD5 POSITION TEST','S760 AUD6 CAPTURE TEST').replace('MIXER ROUTING UNVERIFIED','SDK OUTPUT SETUP INCLUDED'))
    if application_transform is not None:
        app=src/'application.c';app.write_text(application_transform(app.read_text()))
    if media_transform is not None:
        media=src/'media.c';media.write_text(media_transform(media.read_text()))
    if mutation:
        p=src/('application.c' if mutation in ('restore','deadline') else 'wave.asm' if mutation in ('write-selector','missing-clock-latch') else 'media.c');s=p.read_text()
        old,new={'restore':('audio_checks[5]=s760_wave_transfer(media,1,BASE,original,WORDS*2,30000);','audio_checks[5]=0;'),
                 'slot-conflict':('voice(5,play_left,play_frames,4);voice(21,play_right,play_frames,4);','voice(4,play_left,play_frames,4);voice(20,play_right,play_frames,4);'),
                 'deadline':('s760_audio_wait(media,30000,','s760_audio_wait(media,1,'),
                 'missing-filter-bypass':('word(0xd030,0xbfff);',''),
                 'missing-amplitude-start':('word(0xd034,0xfc7a);',''),
                 'missing-amplitude-companion':('word(0xd024,0x7c7a);',''),
                 'missing-playback-mask':('playback_enable(0x2002);',''),
                 'missing-voice-start':('if(mode==4)__s760_audio_voice_start(slot);',''),
                 'missing-record-control':('word(0xc004,3);','word(0xc004,0);'),
                 'missing-record-profile':('word(0xc01c,0xe008);','word(0xc01c,0xdc09);'),
                 'write-selector':('LD 0xc200[0x40],0','ST 0,0xc200[0x40]'),
                 'missing-clock-latch':('STB 0x42,0x10\n','NOP\n'),
                 'wrong-record-boundary':('lower=mode==8?start-1:start','lower=start'),
                 'missing-board-enable':('wr(15,rd(15)|0x10);wr(0xf000,rd(0xf000)|4);',''),
                 'missing-ras-ownership':('rd(0xf000)&~0x0c','rd(0xf000)&~4'),
                 'missing-adc-calibration':('adc_cal(0);__s760_audio_cal_delay();adc_cal(1);__s760_audio_cal_delay();adc_cal(0);','')}[mutation]
        assert old in s;p.write_text(s.replace(old,new))
    inputs={p.name:digest(p) for p in sorted(src.iterdir())}
    inputs['runtime.json']=digest(Path(runtime)/'runtime.json')
    inputs['producer']=digest(Path(__file__))
    identity=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).digest()[:16]
    (src/'build_id.h').write_text('static const unsigned char diagnostic_build_id[16]={'+','.join(map(str,identity))+'};\n')
    image,symbols=build_fixture(work/'fixture',runtime,application=src,cxx_banked=True,
        cxx_layout=dict(load_start=0x8000,load_limit=0xc000,bank_code_capacity=0x1380,
            data_regions=[(0x3400,0x4000),(0x6200,0x8000),(0xa000,0xc000)]))
    image=prepare(image,work/'fixture/build.map.json',work/('S760AUD6.IMG' if board_profile is not None else 'S760AUD5.IMG'),identity)
    meta=dict(image_name=image.name,build_id=identity.hex(),image_sha256=digest(image),symbols=symbols,inputs=inputs,mutation=mutation,physical_status='pending',private_board_profile=board_profile is not None)
    meta['authored_audio_profile']=authored_profile is not None
    (work/'package.json').write_text(json.dumps(meta,indent=2)+'\n');return image,meta

def analyze(samples):
    results=[]
    for side,period in enumerate((32,16)):
        values=[x[side] for x in samples];mean=sum(values)/len(values)
        x=[v-mean for v in values];energy=sum(v*v for v in x)
        def power(p):
            a=sum(v*math.cos(2*math.pi*i/p) for i,v in enumerate(x))
            b=sum(v*math.sin(2*math.pi*i/p) for i,v in enumerate(x))
            return 2*(a*a+b*b)/(len(x)*energy) if energy else 0
        lo=min(values);hi=max(values);mid=lo+(hi-lo)//2
        crossings=sum((values[i]>mid)!=(values[i-1]>mid) for i in range(1,len(values)))
        clip=sum(abs(v)>32000 for v in values);wanted=power(period);other=power(16 if side==0 else 32)
        results.append(dict(min=lo,max=hi,mean=mean,crossings=crossings,clipped=clip,
            expected_hz=44100/period,expected_tone_fraction=wanted,other_tone_fraction=other,
            passed=hi-lo>=64 and not clip and wanted>=0.70 and other<=0.10))
    return results


def hysteretic_crossings(values):
    lo=min(values);hi=max(values);middle=lo+(hi-lo)//2;band=(hi-lo)//8;state=None;crossings=0
    for value in values:
        next_state=1 if value>middle+band else 0 if value<middle-band else state
        if state is not None and next_state!=state:crossings+=1
        state=next_state
    return crossings

def decode(image,build_id=None):
    journal=extract(image)
    if not journal['valid']:raise ValueError('invalid audio journal')
    if build_id and Path(image).read_bytes()[2052*512+20:2052*512+36].hex()!=build_id:raise ValueError('wrong audio build')
    return decode_journal(journal)


def decode_journal(journal):
    """Decode an already validated journal, including selected complete runs."""
    if not journal['valid']:raise ValueError('invalid audio journal')
    runs=[]
    for run in sorted({r['run'] for r in journal['records']}):
        rows=[r for r in journal['records'] if r['run']==run];complete=[r for r in rows if r['phase']==2]
        if [r['test'] for r in complete]!=list(range(160,165)):
            runs.append(dict(run=run,complete=False,passed=False,reason='incomplete audio records'));continue
        if len(rows)!=10 or any(r['attempt']!=1 for r in rows):raise ValueError('unexpected audio record sequence')
        payload=bytes.fromhex(complete[0]['payload_hex'])
        if len(payload) not in (46,64,106,112):raise ValueError('unsupported audio summary length')
        summary=struct.unpack('<'+str(len(payload)//2)+'H',payload)
        if (summary[0],len(summary)) not in ((1,23),(2,32),(3,53),(4,56)) or summary[4:6]!=(44100,256):raise ValueError('unsupported audio schema')
        samples=[]
        for chunk,r in enumerate(complete[1:]):
            b=bytes.fromhex(r['payload_hex']);v=struct.unpack('<4H',b[:8])
            if len(b)!=264 or v!=(1,chunk,summary[2],64) or r['automatic'] or r['operator']:raise ValueError('invalid raw capture')
            samples.extend(struct.iter_unpack('<hh',b[8:]))
        checksum=0
        for side in (0,1):
            for row in samples:checksum=(((checksum<<1)|(checksum>>15))&65535)^(row[side]&65535)
        if checksum!=summary[6]:raise ValueError('capture checksum mismatch')
        measurements=analyze(samples)
        for side in (0,1):
            m=measurements[side];expected=(m['min']&65535,m['max']&65535,m['crossings'],m['clipped'])
            if summary[8+side*4:12+side*4]!=expected:raise ValueError('capture statistics mismatch')
        if summary[0]==4:
            counts=[hysteretic_crossings([v[side] for v in samples]) for side in (0,1)]
            if summary[53] not in (0,1) or list(summary[54:56])!=counts:raise ValueError('audio guard/hysteresis telemetry')
            expected_bad=bool(summary[53] or any(m['max']-m['min']<64 or m['clipped'] or not low<=count<=high for m,count,low,high in zip(measurements,counts,(12,28),(20,36))))
            if summary[7]!=int(expected_bad):raise ValueError('audio hysteresis verdict mismatch')
        guest_pass=summary[1]==0 and summary[2]==256 and summary[3]==1 and summary[7]==0
        if complete[0]['automatic']!=(1 if guest_pass else 2):raise ValueError('audio verdict mismatch')
        passed=guest_pass and all(m['passed'] for m in measurements) and summary[16:23]==(3,3,3,0,0,0,0)
        runs.append(dict(run=run,complete=True,passed=passed,summary=list(summary),channels=measurements,samples=samples))
    return dict(journal=journal,runs=runs,passed=bool(runs) and all(r['passed'] for r in runs),physical_status='requires return provenance; native ADC injection is not analog evidence')

def audit_native(native,report,scenario,mutation):
    """Independent speaker samples, wave guards, capture identity and caller state."""
    native=Path(native);m=json.loads((native/'audio-observed.json').read_text())
    states=m['states'];assert len(states)==2 and states[0][1:]==states[1][1:],'AUDIO caller state'
    origins=m['origins'];assert origins,'AUDIO missing speaker capture'
    for a,b in zip(origins,origins[1:]):assert a[0]+a[1]==b[0],'AUDIO discontinuity'
    samples=list(struct.iter_unpack('<ff',(native/'audio.f32').read_bytes()))
    assert len(samples)==sum(n for _,n in origins)
    # Bounds come from observed bus enable/disable transactions, not guest Pass.
    intervals=[];errors=[];gain=(31866/32768)*(2047/2048)/(32768*24)
    for side,addr in enumerate((0xc000,0xc002)):
        events=[];value=0
        for a,d,mask,t in m['enables']:
            if a!=addr:continue
            value=(value&(~mask&65535))|(d&mask)
            # A word store commits once; legacy images used two byte stores.
            if mask in (65280,65535):events.append((value,t))
        start=next(t for d,t in events if d==0x30)
        stop=next(t for d,t in events if t>start and d==0)
        a=math.ceil(start*44100)+3-origins[0][0];b=math.floor(stop*44100)-3-origins[0][0]
        assert b-a>=(32 if scenario=='timeout' else 200) and 0<=a<b<=len(samples),'AUDIO playback duration'
        pattern=[round(4096*math.sin(2*math.pi*i/(32 if side==0 else 16)))*gain for i in range(32)]
        error=min(max(abs(v[side]-pattern[(i+phase)%32]) for i,v in enumerate(samples[a:b])) for phase in range(32))
        assert error<2e-9,('AUDIO independent playback PCM/routing/rate',side,error)
        intervals.append(b-a);errors.append(error)
        # Stop must actually silence the device, before the next IO operation.
        end=math.ceil(stop*44100)+3-origins[0][0]
        assert max(abs(v[side]) for v in samples[end:end+128])==0,'AUDIO stop failed'
    before=(native/'wave-before.bin').read_bytes();armed=(native/'wave-armed.bin').read_bytes()
    got=(native/'wave-captured.bin').read_bytes();restored=(native/'wave-restored.bin').read_bytes()
    assert (before==restored)==(mutation!='restore'),'AUDIO wave restoration'
    for i in range(len(before)):
        owned=4+162*2<=i<4+418*2 or 4+434*2<=i<4+690*2
        assert owned or got[i]==armed[i],'AUDIO capture escaped channel buffers'
    raw=report['runs'][0]['samples']
    for side,offset in enumerate((162,434)):
        actual=list(struct.unpack('<256h',got[4+offset*2:4+(offset+256)*2]))
        assert actual==[s[side] for s in raw],'AUDIO raw journal mismatch'
        if scenario=='silence':expected=[0]*32
        else:
            period=(16 if side==0 else 32) if scenario=='swap' else 8 if scenario=='wrong-frequency' else 32 if side==0 else 16
            dc=0 if scenario=='wrong-frequency' else (-50 if side==0 else 100) if scenario=='swap' else (100 if side==0 else -50)
            expected=[round(4096*math.sin(2*math.pi*i/period))+dc for i in range(32)]
        if scenario=='timeout':
            n=actual.index(0x5aa5);assert report['runs'][0]['summary'][2]<=n<256
            assert actual[n:]==[0x5aa5]*(256-n),'AUDIO timeout writes beyond progress'
            actual=actual[:n]
        assert any(all(v==expected[(i+phase)%32] for i,v in enumerate(actual)) for phase in range(32)),'AUDIO independent ADC identity'
    if scenario=='timeout':
        assert report['runs'][0]['summary'][1]==7 and 0<report['runs'][0]['summary'][2]<256,'AUDIO timeout missing'
    return dict(playback_frames_checked=intervals,max_sample_error=errors,capture_words_checked=512,guards_checked=True,caller_state_restored=True,scratch_restored=before==restored)

def audit_protocol(native,capture_only=False,summary=None):
    """Original OS bus contract, independent of the ADC model and guest verdict.

    The trace includes data-bank writes, so a remap between selector/data fails.
    Bounds are derived here from this diagnostic's declared buffers, not the
    adapter's generated constants. Hardware bitfield semantics remain pending.
    """
    bus=json.loads((Path(native)/'audio-bus.json').read_text())
    def triplet(r):return tuple(r[:3])
    def require(ok,message):assert ok,'AUDIO original recording contract: '+message
    require(bool(bus),'missing trace')
    mmio=[r for r in bus if r[1]!=0x10e]
    require(all(r[3]==65535 for r in mmio if r[1] not in (0x0e,0x10,0xf000)),'split MMIO word')
    require(all(r[6:9]==[0,0,0] for r in mmio),'unprotected transaction')
    mask=0x10 if capture_only else 0x30
    starts=[i for i,r in enumerate(bus) if triplet(r) in ((1,0xc002,mask),(1,0xc000,mask))]
    require(len(starts)==2 and [bus[i][1] for i in starts]==[0xc002,0xc000],'enable order')
    setup=bus[:starts[0]]
    # Internal port taps are pre-write; apply the mask to reconstruct levels.
    observed=json.loads((Path(native)/'audio-observed.json').read_text())
    before=observed['states'][0];p1,p2,pa=before[1],before[6],before[7]
    calibration=[];ras_active=[];enabled=False
    for i,r in enumerate(bus):
        k,a,d,mask=r[:4]
        if k!=1:continue
        if a==0x0e and mask&0xff00:p1=(d>>8)&255
        if a==0x10 and mask&255:
            new=d&255
            # Latch pulse changes bit6; calibration writes preserve it.
            if i<starts[0] and (new^p2)&0x40==0:calibration.append((new&1,r[5]))
            p2=new
        if a==0xf000 and mask&255:pa=d&255
        if i==starts[0]:
            require(p1&0xf0==0x10 and p2&0x41==0x40 and pa&0x0c==4,'board levels before enable')
            enabled=True
        if enabled:ras_active.append((pa&8)==0)
        if i>starts[-1] and a==0xc000 and d==0:enabled=False
    require([x[0] for x in calibration]==[0,1,0],'ADC calibration low/high/low')
    require(all(0.13<=b[1]-a[1]<=0.16 for a,b in zip(calibration,calibration[1:])),'ADC calibration settling')
    require(bool(ras_active) and all(ras_active),'RAS ownership through recording')
    require((p1,p2,pa)==(before[1],before[6],before[7]),'board release')
    if summary is None:summary=decode(Path(native)/'floppy-export.img')['runs'][0]['summary']
    require(summary[23:26]==[before[1],before[6],before[7]] and summary[29:32]==summary[23:26],'board telemetry restoration')
    require(summary[26]&0xf0==0x10 and summary[27]&0x41==0x40 and summary[28]&0x0c==4,'board telemetry active')
    for address,value in ((0xc004,3),(0xc01c,0xe008),(0xc01e,0x70)):
        writes=[r[2] for r in setup if r[:2]==[1,address]]
        require(bool(writes) and writes[-1]==value,f'recording setup {address:04X}')
    parameters={};position_writes=[];polls=[]
    for i,row in enumerate(bus):
        k,a,d=triplet(row)
        if k==1 and 0xc400<=a<0xc600:
            require(i+1<len(bus) and bus[i+1][:2]==[1,0xc014],'parameter selector/data separation')
            parameters[(a-0xc400)//16,(a&15)//2]=bus[i+1][2]
        if 0xc200<=a<0xc400:
            slot=(a-0xc200)//16
            require(i+2<len(bus) and bus[i+1][:2]==[k,0xc010] and bus[i+2][:2]==[k,0xc012],'position selector/low/high separation')
            if i<starts[0]:
                require(k==1,'initial position must write selector');position_writes.append(slot)
            else:
                require(k==0,'poll must read selector');polls.append(slot)
    require(position_writes==([4,20] if capture_only else [5,21,4,20]),'slot ownership')
    require(bool(polls) and len(polls)%2==0 and polls==[4,20]*(len(polls)//2),'stereo position reads')
    for slot,start in ((4,0x100a2),(20,0x101b2)):
        # Original descriptor extent256: inclusive end S+255, compare S+254.
        # Both stereo descriptor sets and BND2 hardware validate this relation.
        expected=[(start+254)&65535,(start+254)>>16,0x4000,((start-1)<<8)&65535,(start-1)>>8,((start+255)<<8)&65535,(start+255)>>8]
        require([parameters.get((slot,p)) for p in range(7)]==expected,'recording boundary')
    tail=[triplet(r) for r in bus[starts[-1]+1:] if r[0]==1 and r[1] in (0xc002,0xc000,0xd012,0xd010,0xc004,0xc01c,0xc01e)]
    require(tail==[(1,0xc002,0),(1,0xc000,0),(1,0xd012,0),(1,0xd010,0),(1,0xc004,0),(1,0xc01c,0xdc09),(1,0xc01e,0x70)],'recording cleanup')
    return dict(transactions=len(bus),protected_word_mmio=len(mmio),position_polls=len(polls),recording_setup=True,recording_bounds=True,cleanup=True,board_restored=True,calibration_intervals=[b[1]-a[1] for a,b in zip(calibration,calibration[1:])],source='original OS0074 recording plus OS0166 startup/OS003B RAS contract')

def audit_playback(native):
    """Observed OS channel prerequisites; does NOT validate IC30 routing."""
    bus=json.loads((Path(native)/'audio-bus.json').read_text())
    def require(ok,message):assert ok,'AUDIO playback prerequisites: '+message
    start=next(i for i,r in enumerate(bus) if r[:3]==[1,0xc002,0x30])
    channels={};selected=None
    for r in bus[:start]:
        if r[0]!=1:continue
        if r[1]==0xd040:selected=r[2];channels.setdefault(selected,[])
        elif 0xd020<=r[1]<=0xd036 or r[1] in (0xd008,0xd00a):
            require(selected is not None,'unselected channel')
            channels[selected].append((r[1],r[2]))
    require(set(channels)=={1,13},'channel ownership')
    # Independent trace contract from OS001F/002D, not driver constants.
    required=[(0xd032,0),(0xd030,0x8000),(0xd00a,0),(0xd008,0xfff),
              (0xd026,0),(0xd024,0),(0xd036,0),(0xd034,0xfc7a),
              (0xd026,0),(0xd024,0x7c7a),(0xd00a,0),(0xd008,0xfff),
              (0xd032,0),(0xd030,0xbfff),(0xd036,0),(0xd034,0x7c7a)]
    for channel,writes in channels.items():require(writes==required,f'channel {channel} sequence')
    masks=[r[1:3] for r in bus[:start] if r[0]==1 and r[1] in (0xd012,0xd010)]
    require(masks[-2:]==[[0xd012,0x2002],[0xd010,0]],'active mask')
    require([r[1:3] for r in bus[start:] if r[0]==1 and r[1] in (0xd012,0xd010)]==[[0xd012,0],[0xd010,0]],'mask cleanup')
    selected_aux=None;aux=[]
    for row in bus[:start]:
        if row[0]!=1:continue
        if 0xc600<=row[1]<0xc800:selected_aux=(row[1]-0xc600)//2
        elif row[1]==0xc01a:aux.append((selected_aux,row[2]))
    require(aux==[(5*8+2,0x1fff),(21*8+2,0x1fff)],'wave auxiliary voice start')
    return dict(channels=[1,13],voice_auxiliary_start=True,ordered_prerequisites=True,mask_cleanup=True,mixer_program_qualified=False)

def audit_helpers(image,manifest):
    """Decode emitted bytes independently; check OS selector spacing/clock pulse.

    Internal PORT writes bypass the program bus taps. This is instruction
    evidence for the latch, not a measurement of its electrical timing.
    """
    import pypcode
    ctx=pypcode.Context('MCS96:LE:16:default');raw=Path(image).read_bytes();result={}
    def require(ok,message):assert ok,'AUDIO original recording contract: '+message
    for section in json.loads(Path(manifest).read_text())['sections']:
        name=section['name']
        if not name.startswith('.text.__s760_audio_'):continue
        blob=raw[section['file_offset']:section['file_offset']+section['initialized']]
        instructions=ctx.disassemble(blob,base_address=section['logical']).instructions
        rows=[dict(pc=i.addr.offset,mnemonic=i.mnem,operands=i.body) for i in instructions]
        ops=[(i.mnem,i.body) for i in instructions]
        require(sum(i.length for i in instructions)==len(blob),'incomplete helper decode')
        if name.endswith('_cal_delay'):
            require([a for a,b in ops]==['CLRB','NOP','INCB','CLRB','NOP','INCB','CMPB','JNE','CMPB','JNE','RET'],'bounded ADC settling outside interrupt mask')
            require([b for a,b in ops if a=='CMPB']==['R42, #-0x1','R40, #-0x1'],'ADC settling counts')
            result[name]=dict(file_offset=section['file_offset'],selector=section['selector'],instructions=rows)
            continue
        expected_restores=2 if name.endswith('_clock') else 1
        require(sum(a=='PUSHA' for a,b in ops)==1 and sum(a=='POPA' for a,b in ops)==expected_restores,'helper IRQ protection')
        if name.endswith('_voice_start'):
            selector=next(i for i,(a,b) in enumerate(ops) if a=='ST' and '0xc604' in b)
            require(ops[selector+1:selector+4]==[('NOP','')]*3,'voice auxiliary settling')
            require(ops[selector+4:selector+6]==[('LD','RW42, #0x1fff'),('ST','RW42, 0xc01a, TABLE[ZR]')],'voice auxiliary start value')
            require(ops[selector+6:selector+8]==[('NOP','')]*2,'voice auxiliary data settling')
        elif name.endswith('_clock'):
            ports=[(a,b) for a,b in ops if a=='STB' and ('PORT1' in b or 'PORT2' in b)]
            require(ports==[('STB','R42, PORT1'),('STB','R42, PORT2'),('STB','R42, PORT2')],'clock latch writes')
            low=ops.index(('ANDB','R42, #-0x41'));high=ops.index(('ORB','R42, #0x40'))
            require(low<high and ops[low+1]==('STB','R42, PORT2') and ops[high+1]==('STB','R42, PORT2'),'clock latch polarity')
            delay=ops[low+2:high]
            require(('CLRB','R44') in delay and ('CMPB','R44, #-0x1') in delay and any(a=='JNE' for a,b in delay),'clock latch delay')
            restore=next(i for i,(a,_) in enumerate(delay) if a=='POPA')
            masked=next(i for i,(a,_) in enumerate(delay) if a=='DI')
            require(restore<delay.index(('CLRB','R44'))<delay.index(('CMPB','R44, #-0x1'))<masked,
                    'clock settling must run with caller IRQ state before masking the final latch write')
        else:
            selector=next(i for i,(a,b) in enumerate(ops) if '0xc200,' in b or (a=='ST' and b=='ZR, [RW40]'))
            require(ops[selector+1:selector+3]==[('NOP','')]*2,'selector settling')
            data=selector+3
            require('0xc014,' in ops[data][1] or '0xc010,' in ops[data][1],'selector data')
            require(ops[data+1:data+3]==[('NOP','')]*2,'data settling')
            if name.endswith('_get'):
                require(ops[selector][0]=='LD' and ops[data][0]=='LD' and ops[data+3]==('LD','RW22, 0xc012, TABLE[ZR]'),'latched position read')
                require(ops[-3:]==[('SHLL','RL20, #0x5'),('SHRL','RL20, #0x8'),('RET','')],'position mode mask')
        result[name]=dict(file_offset=section['file_offset'],selector=section['selector'],instructions=rows)
    require(len(result)==6,'missing audio helper')
    return result

def execute(work,existing,scenario='normal',nvram=None,controller='mouse'):
    if scenario not in ('normal','swap','silence','wrong-frequency','timeout','cancel','protected'):raise ValueError('scenario')
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False);existing=Path(existing)
    meta=json.loads((existing/'package.json').read_text());image=existing/meta.get('image_name','S760AUD1.IMG')
    assert (scenario=='timeout')==(meta['mutation']=='deadline'),'timeout requires a short-deadline guest variant'
    assert digest(image)==meta['image_sha256']
    lua=(ROOT/'compiler/targets/s760/audio-diagnostic-observer.lua').read_text().replace("local scenario='normal'",f"local scenario='{scenario}'")
    lua=lua.replace('local gb6=false','local gb6='+('true' if controller=='gb6' else 'false'))
    observer=work/'observer.lua';observer.write_text(lua)
    arrays={n:1 for n in ('audio_phase','audio_stage','audio_error','audio_io_error','audio_frames','audio_restored','audio_bad','diag_log_stage','diag_log_lba')}
    arrays['audio_checks']=12
    env={k:'1' for k in ('S760_NATIVE_ADC','S760_NATIVE_WAVE_MONITOR','S760_NATIVE_STEREO_MONITOR','S760_NATIVE_ENVELOPE_MONITOR','S760_NATIVE_LOOP_MONITOR','S760_NATIVE_VALUE_ENCODER')}
    env['S760_POINTING_DEVICE']=controller
    if meta.get('authored_audio_profile'):env['S760_NATIVE_PROGRAM_MIXER']='1'
    o=run_fixture(image,meta['symbols'],work/'native',arrays=arrays,observer_extension=observer,environment=env,nvram_source=nvram,max_frames=12000)
    assert_initialization(o,image,work/'native')
    native=work/'native';report=decode(native/'floppy-export.img',meta['build_id'])
    before=image.read_bytes();after=(native/'floppy-export.img').read_bytes()
    changed=[i for i in range(2880) if before[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    if scenario in ('cancel','protected'):
        assert not changed and not report['journal']['records'];assert o['audio_phase']==([98] if scenario=='cancel' else [99])
    else:
        assert o['audio_phase']==[6] and o['audio_io_error']==[0],o
        assert changed==list(range(2053,2063)),changed
        audit=audit_native(native,report,scenario,meta['mutation'])
        audit['original_os_protocol']=audit_protocol(native)
        if meta.get('private_board_profile'):
            from compiler.s760_audio_board_audit import audit as audit_board
            audit['playback_prerequisites']=audit_board(native,json.loads((existing/'board-events.json').read_text()),ROOT/'roms/System/S760224.IMG')
        elif meta.get('authored_audio_profile'):
            from compiler.s760_authored_mixer import generate
            from compiler.s760_authored_audio_profile import audit_upload
            emitted=json.loads((existing/'source/authored-mixer-map.json').read_text())
            program,parameters=generate(bit7=[True]*192,routing='main',voice_order=emitted['voice_order'])
            audit['playback_prerequisites']=audit_upload(json.loads((native/'audio-bus.json').read_text()),program,parameters)
            audit['mixer_scope']='experimental playback pipeline; ADC bypasses mixer; no silicon qualification'
        else:audit['playback_prerequisites']=audit_playback(native)
        helpers=audit_helpers(image,existing/'fixture/build.map.json')
        (work/'audio-instructions.json').write_text(json.dumps(helpers,indent=2)+'\n')
        assert report['passed']==(scenario=='normal' and not meta['mutation']),'AUDIO unexpected verdict'
    result=dict(scenario=scenario,mutation=meta['mutation'],observed=o,decoded=report,changed_sectors=changed,native_audit=audit if scenario not in ('cancel','protected') else None)
    (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('image');p.add_argument('--build-id');a=p.parse_args()
    print(json.dumps(decode(a.image,a.build_id),indent=2))
