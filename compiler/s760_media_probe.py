"""Task21 authored media/DMA/audio acceptance and independent device oracles."""
from pathlib import Path
import json,shutil,struct
from compiler.s760_compile import ROOT,digest
from compiler.s760_startup_probe import build_fixture,run_fixture,assert_startup

def execute(work,runtime,optimization='O2',mutation=None,sectors=18,application=None,wave_method='dma-experimental'):
    if wave_method not in ('pio','dma-experimental'):raise ValueError('unknown wave method')
    if wave_method=='pio' and mutation=='dma':raise ValueError('DMA mutation requires experimental DMA')
    work=Path(work).resolve();source=work/'source';source.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(Path(application) if application is not None else ROOT/'compiler/examples/bsp_media',source)
    if wave_method=='pio':
        app=source/'application.cpp';app.write_text(app.read_text().replace('s760_wave_transfer_dma_experimental(', 's760_wave_transfer('))
    if sectors not in (9,18):raise ValueError('unsupported fixture geometry')
    if sectors==9:
        app=source/'application.cpp';text=app.read_text().replace('s760_media_open(18,','s760_media_open(9,').replace(',2000,',',1400,');app.write_text(text)
    for name in ['basic.c','media.c','io.asm','wave.asm']:shutil.copyfile(ROOT/'compiler/bsp'/name,source/name)
    shutil.copyfile(ROOT/'compiler/examples/bsp_basic/bridges.asm',source/'bridges.asm')
    if mutation:
        path=source/'media.c';text=path.read_text()
        if mutation=='scsi-dma-latch':
            # Replace the complete programmed-data stage with the deliberately
            # wrong legacy IC4 path, retaining real status/cleanup afterwards.
            # Stage5 is the boundary after FIFO transfer, independent of the
            # phase-wait helper selected for target-processing latency.
            a=text.index('  wr(0xe410,data_phase);');b=text.index(' __s760_scsi_stage=5;',a)
            text=text[:a]+'  dma(p,bytes);wr(0x11d,write?0x78:0x47);if((e=finished(ticks)))goto fail;\n }\n'+text[b:]
        else:
            if mutation=='scsi':
                path=source/'wave.asm';text=path.read_text()
            old,new={
            'floppy':('dma(p,512);','((unsigned char *)p)[0]^=1;dma(p,512);'),
            'scsi':('scsi_pio_wr:\n LDB [0x42],0x4c\n STB 0x4c,0xe416[0]',
                    'scsi_pio_wr:\n LDB [0x42],0x4c\n XORB #1,0x4c\n STB 0x4c,0xe416[0]'),
            'playback':('word(0xdc06,0x225)','word(0xdc06,0x226)'),
            'capture':('voice(20,right,frames,mode)','voice(20,left,frames,mode)'),
            'dma':('e=__s760_wave_dma(to_wave,address','e=__s760_wave_dma(0,address'),
            }[mutation]
            assert old in text;text=text.replace(old,new)
        path.write_text(text)
    image,symbols=build_fixture(work/'fixture',runtime,application=source,optimization=optimization,cxx_banked=True,cxx_irq_callback='media_irq',cxx_layout={'code_limit':0x7000,'sections':{'.text.c_bridges':{'runtime_addr':0xcf00,'bank_context':'run'}}})
    hd=work/'hd.img';hd.write_bytes(bytes(32*512));cd=work/'cd.iso';cd.write_bytes(bytes((i*37+41)&255 for i in range(4*2048)))
    floppy=work/'sample.img';floppy.write_bytes(bytes(160*sectors*512))
    env={k:'1' for k in ['S760_IC4_MIDI_EXPERIMENT','S760_NATIVE_ADC','S760_NATIVE_WAVE_MONITOR','S760_NATIVE_STEREO_MONITOR','S760_NATIVE_ENVELOPE_MONITOR','S760_NATIVE_LOOP_MONITOR']}
    observed=run_fixture(image,symbols,work/'fixture/native',arrays={'media_results':128,'media_count':1,'media_stage':1},scsi_media={'HD0.img':hd,'CD1.iso':cd},sample_floppy=floppy,observer_extension=ROOT/'compiler/targets/s760/media-observer.lua',environment=env)
    (work/'media-probe.json').write_text(json.dumps(dict(optimization=optimization,mutation=mutation,sectors=sectors,wave_method=wave_method,observer=digest(ROOT/'compiler/targets/s760/media-observer.lua')),indent=2)+'\n')
    return observed

def assert_results(o,work):
    work=Path(work);run=work/'fixture/native';image=work/'fixture/generated.img'
    assert_startup(o,image,run)
    assert '[LUA ERROR]' not in (run/'console.log').read_text(), 'MEDIA observer error'
    pattern=lambda seed,n:bytes((i*37+seed)&255 for i in range(n))
    sector=1400 if json.loads((work/'media-probe.json').read_text()).get('sectors',18)==9 else 2000
    expected=bytearray((work/'sample.img').read_bytes());expected[sector*512:(sector+1)*512]=pattern(17,512)
    assert (run/'floppy-export.img').read_bytes()==expected,'MEDIA floppy bytes'
    expected=bytearray(32*512);expected[3*512:4*512]=pattern(29,512)
    assert (run/'scsi-export.img').read_bytes()==expected,'MEDIA SCSI bytes'
    assert json.loads((run/'scsi-export.img.status').read_text())['ok'],'MEDIA SCSI export failed'
    wave=(run/'wave.bin').read_bytes();dma=(run/'dma-wave.bin').read_bytes()
    assert dma[2:514]==pattern(17,512) and dma[:2]==b'\0\0' and dma[514:]==b'\0\0\0','MEDIA wave DMA bytes/guards'
    for address,value in [(0x23ff1,1234),(0x25ff1,-2345)]:
        offset=address*2-0x3fffe
        assert wave[offset:offset+512]==struct.pack('<h',value)*256,'MEDIA captured PCM/channel'
        assert wave[offset-2:offset]==b'\0\0' and wave[offset+512:offset+514]==b'\0\0','MEDIA capture guard'
    meta=json.loads((run/'media-observed.json').read_text());assert meta['scsi_dma_pending']==0,'MEDIA stale SCSI DMA completion after close'
    origins=meta['origins'];assert origins,'MEDIA missing speaker output'
    for a,b in zip(origins,origins[1:]):assert a[0]+a[1]==b[0],'MEDIA audio discontinuity'
    samples=list(struct.iter_unpack('<ff',(run/'audio.f32').read_bytes()));assert len(samples)==sum(n for _,n in origins)
    times=dict(meta['times']);first=origins[0][0]
    start=int((times[3]+0.025)*44100)-first;end=int((times[4]-0.02)*44100)-first
    assert end-start>=1024 and 0<=start<end<=len(samples),'MEDIA insufficient steady playback'
    gain=(31866/32768)*(2047/2048)/(32768*24)
    for side in range(2):
        values=[v[side] for v in samples[start:end]]
        pattern=[((i-16)*512 if side==0 else (15-i)*256)*gain for i in range(32)]
        error=min(max(abs(v-pattern[(i+phase)%32]) for i,v in enumerate(values)) for phase in range(32))
        assert error<2e-9,('MEDIA playback PCM/routing/rate',side,error)
    expected=[0,3,0,0,0,1,0,0,0,0,0,0,0,0,11,10,0,0,0,1,1,0,0,0,3,0,0,0,0,0,0,0,256,0,0,0,0,1,3,147,0,0,0,4]
    assert o['media_count']==[len(expected)] and o['media_results'][:len(expected)]==expected,('MEDIA API results',o['media_results'][:o['media_count'][0]])
