"""Independently reduce the two stock-OS traces and the S760AUD1 hardware return.

No compiler decoder or emulator result verdict is used by this reducer.
All firmware addresses require the explicit fetch page and 0x4800 disk bias.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import struct
import zlib

import pypcode

ROOT = Path(__file__).resolve().parents[4]
OS_HASH = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
BUILD = '10cf242bf7bd54f1efbd44074be00967'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest(path.read_bytes()))


def trace(path, adc):
    run = json.loads((path/'trace-result.json').read_text())
    assert run['adc_model'] == adc and run['firmware_unchanged']
    assert run['counts']['dropped'] == 0
    assert run['inputs']['roms\\System\\S760224.IMG'] == OS_HASH
    rows = list(csv.DictReader((path/'recording-bus.tsv').open(), delimiter='\t'))
    sampling = [r for r in rows if r['fetch'] == '0074']
    controls = [r for r in sampling if r['kind'] == 'W' and
                r['physical'] in ['100004', '10001C', '10001E', '100000', '100002']]
    expected = [('100004','0003'), ('10001C','E008'), ('10001E','0070'),
                ('100004','0000'), ('100004','0003'), ('100004','0003'),
                ('100002','0010'), ('100000','0010'), ('100002','0000'),
                ('100000','0000'), ('100004','0000')]
    assert [(r['physical'], r['data']) for r in controls] == expected
    reads = [r for r in sampling if r['kind'] == 'R']
    assert any(r['physical'] == '100240' and r['pc'] == '6377' for r in reads)
    # Decode parameter/control writes from the actual selector/data bus stream.
    params, control, selected_param, selected_control = {}, {}, None, None
    for r in sampling:
        if r['kind'] != 'W':
            continue
        a, v = int(r['physical'],16)-0x100000, int(r['data'],16)
        if 0x400 <= a < 0x600:
            selected_param = ((a-0x400)//16, ((a-0x400)%16)//2)
        elif a == 0x14:
            assert selected_param is not None
            slot, index = selected_param
            params.setdefault(str(slot), {})[str(index)] = v
        elif 0x200 <= a < 0x400:
            selected_control = (a-0x200)//16
        elif a in (0x10, 0x12):
            assert selected_control is not None
            control.setdefault(str(selected_control), {})['low' if a==0x10 else 'high'] = v
    assert set(params) == {'4','20'} and set(control) == {'4','20'}
    assert control['4'] == dict(low=0x40, high=0x8000)
    assert control['20'] == dict(low=0x3040, high=0x83ff)
    samples = []
    for pc in ['5CC8','5CCF','5CD6','6377','637E','6385']:
        samples.append(next({k:r[k] for k in ['time','stage','pc','physical','data']}
                            for r in reads if r['pc']==pc))
    return dict(adc_model=adc, inputs=run['inputs'], events=run['events'],
                bus=identity(path/'recording-bus.tsv'), raw_rows=len(rows), capacity_drops=0,
                read_poll_values_limited_to_first_16_per_site_and_stage=True,
                controls=[{k:r[k] for k in ['time','stage','pc','physical','data']} for r in controls],
                read_examples=samples, final_slot_parameters=params,
                final_slot_controls=control, input_status=run['input_status'],
                screens=[identity(path/(name+'.png')) for name in ['armed','recording','stopped']])


def decode_anchors():
    path = ROOT/'roms/System/S760224.IMG'
    data = path.read_bytes()
    assert digest(data) == OS_HASH
    ctx = pypcode.Context('MCS96:LE:16:default')
    # Entry points/call destinations, excluding inline UI strings at 651A/6574.
    ranges = [('position-save',0x5cba,0x5ce5), ('position-progress',0x6369,0x6396),
              ('capture-controls',0x64de,0x650b), ('start',0x65c5,0x660f),
              ('stop',0x660f,0x6630), ('record-buffer-setup',0x6630,0x677d),
              ('record-endpoint',0x677d,0x67d6)]
    result = []
    for name,start,end in ranges:
        pc=start; offset=(0x74<<10)+(start&0x3fff)+0x4800; ins=[]
        while pc<end:
            off=(0x74<<10)+(pc&0x3fff)+0x4800
            i=ctx.disassemble(data[off:off+20],base_address=pc,max_instructions=1).instructions[0]
            ins.append(dict(pc=f'{pc:04X}', bytes=data[off:off+i.length].hex(),
                            mnemonic=i.mnem, operands=i.body))
            pc+=i.length
        assert pc==end
        result.append(dict(name=name, fetch_page='0074', start=f'{start:04X}',
                           end_exclusive=f'{end:04X}', disk_offset=f'{offset:X}',
                           bytes=end-start, sha256=digest(data[offset:offset+end-start]), instructions=ins))
    return result


def hardware(path):
    pristine = ROOT/'compiler/dist/s760-audio-20261026/S760AUD1.IMG'
    a,b = pristine.read_bytes(),path.read_bytes()
    assert len(a)==len(b)==1474560
    desc=b[2052*512:2053*512]
    assert desc[:8]==b'S76DIAG1' and desc[20:36].hex()==BUILD
    assert zlib.crc32(desc[:508])==struct.unpack_from('<I',desc,508)[0]
    assert struct.unpack_from('<6H',desc,8)==(1,18,2053,2848,2848,2880)
    changed=[n for n in range(2880) if a[n*512:(n+1)*512]!=b[n*512:(n+1)*512]]
    assert changed==list(range(2053,2063))
    records=[]; chunks={}; summary=None
    for n in range(2053,2848):
        s=b[n*512:(n+1)*512]
        if s[:8]!=b'S76LOG1\0':
            continue
        assert zlib.crc32(s[:508])==struct.unpack_from('<I',s,508)[0]
        seq,run,test,attempt=struct.unpack_from('<IIHH',s,8)
        phase,automatic,operator,version=s[20:24];size=struct.unpack_from('<H',s,24)[0]
        assert seq==len(records)+1 and run==attempt==version==1 and operator==0
        assert s[26:42].hex()==BUILD and phase==(1 if seq%2 else 2)
        assert test==160+(seq-1)//2 and n==2052+seq
        payload=s[42:42+size]
        records.append(dict(lba=n,sequence=seq,test=test,phase=phase,automatic=automatic,
                            payload_bytes=size,crc32=f'{zlib.crc32(s[:508]):08X}'))
        if phase==2 and test==160:
            assert automatic==2 and size==46
            summary=list(struct.unpack('<23H',payload))
        elif phase==2:
            assert automatic==0 and size==264
            ver,chunk,frames,count=struct.unpack_from('<4H',payload)
            assert (ver,chunk,frames,count)==(1,test-161,256,64)
            chunks[chunk]=list(struct.unpack_from('<128H',payload,8))
        else:
            assert automatic==0 and size==0
    assert len(records)==10 and len(chunks)==4
    raw=[v for n in range(4) for v in chunks[n]]
    assert len(raw)==512 and set(raw)=={0x5aa5}
    # Independent physical-data expectations: constant marker, no crossings or clipping.
    assert summary==[1,0,256,1,44100,256,0,1,23205,23205,0,0,23205,23205,0,0,3,3,3,0,0,0,0]
    return dict(returned=identity(path),pristine=identity(pristine),build_id=BUILD,
                changed_sectors=changed, changed_bytes=sum(x!=y for x,y in zip(a,b)),
                immutable_nonjournal=True,records=records,summary_words=summary,
                captured_words=512,marker_words=512,marker='5AA5',
                raw_interleaved_pcm_sha256=digest(struct.pack('<512H',*raw)),
                verdict='FAIL: unchanged prefilled capture marker; no analog capture established',
                scratch_restored_guest_report=True, physical_routing_unverified=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--adc-work',type=Path,required=True)
    ap.add_argument('--no-adc-work',type=Path,required=True)
    ap.add_argument('--returned',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    result=dict(date='2026-10-27',scope='Original OS2.24 recording contract and failed S760AUD1 return',
                traces=[trace(args.adc_work,True),trace(args.no_adc_work,False)],
                firmware_anchors=decode_anchors(),hardware_return=hardware(args.returned),
                limits=['Native execution is firmware-sequence evidence, not physical ADC acceptance.',
                        'CPU internal-port writes bypass this program-space observer; clock-latch evidence is static.',
                        'Tapped PCs are post-instruction; firmware anchors use instruction-start addresses.',
                        'Data selectors, not fetch pages, translate MMIO; only fetch0074 recording rows are reduced.',
                        'No production BSP, emulator, firmware image or frozen package changed.'])
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('Verified two control sequences,',sum(len(r['instructions']) for r in result['firmware_anchors']),
          'instruction anchors and 512 hardware-return sample words; wrote',args.output)


if __name__=='__main__':main()
