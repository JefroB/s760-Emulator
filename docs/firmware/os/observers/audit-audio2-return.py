"""Independent S760AUD2 return audit and stock-OS recording gate reduction.

Uses no compiler modules or production journal decoder. Input images are read-only.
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
BUILD = '87e4147bf7daf1923a978c2653fad870'
PRISTINE = 'ea6e3ac7ea19407f5de7e3ffacf9b429740490bc90382fc412333a102913b78e'
RETURNED = '7863ea62d59113b15f7ba5d4b67a396d1006634f035729e7c17f0386e7c548c7'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha(path.read_bytes()))


def audit(original, returned):
    assert len(original) == len(returned) == 1474560
    desc = returned[2052*512:2053*512]
    assert desc[:8] == b'S76DIAG1' and desc[20:36].hex() == BUILD
    assert zlib.crc32(desc[:508]) == struct.unpack_from('<I', desc, 508)[0]
    assert struct.unpack_from('<6H', desc, 8) == (1,18,2053,2848,2848,2880)
    changed = [n for n in range(2880) if original[n*512:(n+1)*512] != returned[n*512:(n+1)*512]]
    assert changed == list(range(2053,2063))
    records, chunks, summary = [], {}, None
    for n in range(2053,2848):
        s = returned[n*512:(n+1)*512]
        if s[:8] != b'S76LOG1\0':
            assert s == original[n*512:(n+1)*512]
            continue
        assert zlib.crc32(s[:508]) == struct.unpack_from('<I', s, 508)[0]
        seq, run, test, attempt = struct.unpack_from('<IIHH', s, 8)
        phase, automatic, operator, version = s[20:24]
        size = struct.unpack_from('<H', s, 24)[0]
        assert seq == len(records)+1 and run == attempt == version == 1 and operator == 0
        assert s[26:42].hex() == BUILD and phase == (1 if seq%2 else 2)
        assert test == 160+(seq-1)//2 and n == 2052+seq
        payload = s[42:42+size]
        records.append(dict(lba=n, sequence=seq, test=test, phase=phase,
                            automatic=automatic, payload_bytes=size, crc32=f'{zlib.crc32(s[:508]):08X}'))
        if phase == 2 and test == 160:
            assert automatic == 2 and size == 46
            summary = list(struct.unpack('<23H', payload))
        elif phase == 2:
            assert automatic == 0 and size == 264
            assert struct.unpack_from('<4H', payload) == (1,test-161,87,64)
            chunks[test-161] = list(struct.unpack_from('<128H', payload, 8))
        else:
            assert automatic == 0 and size == 0
    assert len(records) == 10 and len(chunks) == 4
    raw = [v for n in range(4) for v in chunks[n]]
    assert len(raw) == 512 and set(raw) == {0x5aa5}
    assert summary == [1,7,87,1,44100,256,0,1,23205,23205,0,0,23205,23205,0,0,3,3,3,0,0,0,0]
    return dict(changed_sectors=changed, changed_bytes=sum(a!=b for a,b in zip(original,returned)),
                immutable_nonjournal=True, records=records, summary_words=summary,
                captured_words=512, marker_words=512, marker='5AA5',
                raw_interleaved_pcm_sha256=sha(struct.pack('<512H', *raw)),
                driver_error=7, driver_reported_frames=87, requested_frames=256,
                verdict='FAIL: timeout and unchanged prefill; analog capture not established',
                scratch_restored_guest_report=True, physical_routing_unverified=True)


def controls(original, returned):
    results = []
    for name,lba,offset,recrc in [('bad-crc',2056,90,False), ('wrong-build',2054,26,True),
                                 ('wrong-sequence',2056,8,True), ('program-changed',100,0,False),
                                 ('summary-changed',2054,44,True), ('raw-changed',2056,50,True)]:
        b = bytearray(returned); b[lba*512+offset] ^= 1
        if recrc:
            struct.pack_into('<I', b, lba*512+508, zlib.crc32(b[lba*512:lba*512+508]))
        try:
            audit(original, b)
        except AssertionError:
            results.append(dict(mutation=name, rejected=True))
        else:
            raise AssertionError('Accepted mutation: '+name)
    return results


def gate_trace(path):
    run = json.loads((path/'trace-result.json').read_text())
    assert run['firmware_unchanged'] and run['counts']['dropped'] == 0
    rows = list(csv.DictReader((path/'recording-bus.tsv').open(), delimiter='\t'))
    enabled = [r for r in rows if r['kind']=='W' and r['fetch']=='0074' and
               r['physical']=='100000' and r['data']=='0010']
    assert len(enabled) == 1
    start = float(enabled[0]['time'])
    stop = next(float(r['time']) for r in rows if r['kind']=='W' and r['fetch']=='0074' and
                r['physical']=='100000' and r['data']=='0000' and float(r['time'])>start)
    writes = [r for r in rows if r['kind']=='W' and r['physical']=='103000' and int(r['mask'],16)&255]
    before = [r for r in writes if float(r['time']) <= start][-1]
    during = [r for r in writes if start < float(r['time']) <= stop]
    assert all(int(r['data'],16)&8 == 0 for r in [before]+during)
    after = next(r for r in writes if float(r['time'])>stop and int(r['data'],16)&8)
    keys = ['time','stage','fetch','pc','physical','data','mask']
    return dict(adc_model=run['adc_model'], bus=identity(path/'recording-bus.tsv'),
                rows=len(rows), dropped=0, enable_time=start, stop_time=stop,
                gate_at_enable={k:before[k] for k in keys}, gate_writes_while_enabled=len(during),
                first_later_bit3_set={k:after[k] for k in keys},
                bit3_low_entire_recording=True,
                bit2_at_enable=(int(before['data'],16)>>2)&1)


def anchors():
    path = ROOT/'roms/System/S760224.IMG'; data = path.read_bytes()
    assert sha(data) == '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
    ctx = pypcode.Context('MCS96:LE:16:default'); rows = []
    for name,page,start,end in [('acquire-ras',0x3b,0x6f90,0x6fb0),
                               ('release-ras',0,0xc8fc,0xc909),
                               ('paired-port-selection',0x166,0xa3dd,0xa411),
                               ('bit2-helper',0x166,0xa4b2,0xa4d1),
                               ('internal-vco-selection',0x166,0xa411,0xa42c),
                               ('adc-calibration',0x166,0xa42c,0xa489)]:
        pc=start; offset=(page<<10)+(pc&0x3fff)+0x4800; ins=[]
        while pc<end:
            off=(page<<10)+(pc&0x3fff)+0x4800
            i=ctx.disassemble(data[off:off+20],base_address=pc,max_instructions=1).instructions[0]
            ins.append(dict(pc=f'{pc:04X}',bytes=data[off:off+i.length].hex(),mnemonic=i.mnem,operands=i.body));pc+=i.length
        assert pc==end
        rows.append(dict(name=name,fetch_page=f'{page:04X}',start=f'{start:04X}',end_exclusive=f'{end:04X}',
                         file_offset=offset,sha256=sha(data[offset:offset+end-start]),instructions=ins))
    return dict(input=identity(path),ranges=rows)


def port_context(path):
    rows=list(csv.DictReader((path/'ports.tsv').open(),delimiter='\t'))
    run=json.loads((path/'trace-result.json').read_text())
    assert run['firmware_unchanged'] and run['counts']['dropped']==0
    calibration=[r for r in rows if r['fetch']=='0166' and r['pc']=='A488']
    assert len(calibration)==6 and [r['data'] for r in calibration]==['00C2','00C3','00C2']*2
    intervals=[float(calibration[i+1]['time'])-float(calibration[i]['time']) for i in (0,1,3,4)]
    assert all(0.13<t<0.15 for t in intervals)
    paired=[r for r in rows if r['fetch']=='0166' and r['pc'] in ('A3F7','A4D0') and 8.25<float(r['time'])<8.26]
    assert len(paired)==2 and paired[0]['data']=='1800' and paired[1]['data']=='00DD'
    gate=gate_trace(path)
    before=[r for r in rows if r['address']=='F000' and float(r['time'])<=gate['enable_time']][-1]
    assert (before['data'],before['port1'],before['port2'])==('00D5','18','C2')
    return dict(trace=identity(path/'ports.tsv'),observer=identity(path/'runtime-observer.lua'),
        result=identity(path/'trace-result.json'),inputs=run['inputs'],rows=len(rows),
        tap_semantics='Port snapshots precede the write; data/mask identify the written value.',
        calibration=calibration,calibration_intervals_seconds=intervals,
        paired_enable=paired,gate_at_recording_start=before,recording_gate=gate,
        schematic=dict(source=identity(ROOT/'Manuals/ROLAND_S-760_SERVICE_NOTES.pdf'),printed_page=18,
          signals={'P1.4':'ANALOG MUTE through reset/logic to MUTE','P1.5':'VCO_SELECT',
                   'P1.6/7':'FOUT0/FOUT1','P2.0':'A/D_CAL through reset/logic to A/D_PWD',
                   'P2.6':'PLL_PLUS','IC20 PA2':'D/A_INT','IC20 PA3':'RAS_CNT'}))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--returned',type=Path,required=True)
    ap.add_argument('--trace-root',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--ports',type=Path,required=True)
    args=ap.parse_args()
    package=ROOT/'compiler/dist/s760-audio2-20261027'
    pristine=package/'S760AUD2.IMG'; a=pristine.read_bytes();b=args.returned.read_bytes()
    assert sha(a)==PRISTINE and sha(b)==RETURNED
    verified=0
    for line in (package/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split(None,1);name=name.lstrip('*')
        assert sha((package/name).read_bytes())==digest,name
        verified+=1
    result=dict(date='2026-10-27',scope='S760AUD2 physical return and existing original-OS gate context',
                returned=identity(args.returned),pristine=identity(pristine),build_id=BUILD,
                frozen_package_files_verified=verified,hardware=audit(a,b),negative_controls=controls(a,b),
                traces=[gate_trace(args.trace_root/name) for name in ('run3','no-adc')],firmware=anchors(),
                startup_context=port_context(args.ports),
                reducer=identity(Path(__file__)),
                limits=['Gate timing is observed original firmware behavior in native runs, not proof of hardware causality.',
                        'Schematic signal names and observed firmware levels do not prove which omission caused physical failure.',
                        '87 is the driver position report, not 87 independently verified captured frames.',
                        'No physical playback or analog cable diagnosis follows from unchanged prefill.',
                        'K: returned image and frozen AUD2 package were not modified.'])
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('Audited failed return, six negative controls,',verified,'package files and both original traces:',args.output)


if __name__=='__main__':main()
