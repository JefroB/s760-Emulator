"""Recheck original descriptor arithmetic independently of the BSP oracle.

Read-only: pinned original OS, preserved bus captures, frozen AUD4 sources.
Does not interpret unknown DSP opcodes or claim physical wrap behavior.
"""
import csv
import hashlib
import json
from pathlib import Path
import pypcode

ROOT = Path(__file__).resolve().parents[4]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = ROOT / 'roms/System/S760224.IMG'
    assert sha(source) == '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
    raw = source.read_bytes()
    ctx = pypcode.Context('MCS96:LE:16:default')
    anchors = []
    for page, start, end in [(0x74, 0x5ce5, 0x5d60), (0x74, 0x6369, 0x649f),
                             (0x74, 0x6630, 0x67d6), (0x1f, 0x523c, 0x537c)]:
        offset = (page << 10) + (start & 0x3fff) + 0x4800
        instructions = ctx.disassemble(raw[offset:offset+end-start], base_address=start).instructions
        assert sum(i.length for i in instructions) == end-start
        anchors.extend(dict(page=page, pc=i.addr.offset, mnemonic=i.mnem, operands=i.body)
                       for i in instructions)
    by_pc = {(r['page'], r['pc']): (r['mnemonic'], r['operands']) for r in anchors}
    expected = {
        0x665c: ('SHLL', 'RL28, #0x8'),
        0x667b: ('SUB', 'RW28, #0x100'),
        0x6693: ('ADD', 'RW28, #0x100'),
        0x66fa: ('SUB', 'RW28, #0x100'),
        0x6728: ('LD', 'RW28, [RW48]+'),
        0x672f: ('ST', 'ZR, 0xc40a, TABLE[RW4A]'),
        0x6790: ('SUB', 'RW28, #0x100'),
        0x6797: ('SHRL', 'RL28, #0x8'),
        0x5d04: ('CMPL', 'RL2C, RL28'),
        0x5d09: ('JNH', '0x5d17'),
    }
    for pc, instruction in expected.items():
        assert by_pc[0x74, pc] == instruction, (hex(pc), by_pc[0x74, pc])

    # Derive each descriptor from the independently captured original writes.
    bus = ROOT / 'temp/work/original-recording-20261027/run3/recording-bus.tsv'
    params = {}; controls = {}; selected = slot = None
    for r in csv.DictReader(bus.open(), delimiter='\t'):
        if r['fetch'] != '0074' or r['kind'] != 'W':
            continue
        a, v = int(r['physical'], 16)-0x100000, int(r['data'], 16)
        if 0x400 <= a < 0x600: selected = ((a-0x400)//16, ((a-0x400)%16)//2)
        elif a == 0x14: params[selected] = v
        elif 0x200 <= a < 0x400: slot = (a-0x200)//16
        elif a in (0x10, 0x12): controls[slot, a] = v
    starts = {s: (((controls[s, 0x12] << 16) | controls[s, 0x10]) & 0x7ffffff) >> 3 for s in (4,20)}
    extent = starts[20]-starts[4]
    assert starts == {4: 8, 20: 0x7fe608} and extent == 0x7fe600
    witnesses = []
    for s in (4,20):
        start = starts[s]
        observed = [params[s,i] for i in range(7)]
        def descriptor(shift):
            # Original end descriptor S+N-1; final parameter0 is another word lower.
            end = start+extent-1+shift
            return [(end-1)&65535, (end-1)>>16, 0x4000,
                    ((start-1)<<8)&65535, (start-1)>>8, (end<<8)&65535, end>>8]
        assert observed == descriptor(0)
        assert observed != descriptor(1), 'BSP exclusive-bound hypothesis unexpectedly matches OS'
        witnesses.append(dict(slot=s, start=start, extent=extent, observed=observed,
                              original_descriptor=descriptor(0), bsp_formula=descriptor(1)))

    frozen = ROOT / 'compiler/dist/s760-audio4-20261027'
    for line in (frozen/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ',1)
        assert sha(frozen/name) == digest, name
    media = (frozen/'source/media.c').read_text()
    assert 'last=start+frames-1,end=start+frames' in media
    assert 'if(count>=capture_frames)' in media
    # Preserve evidence of the mistaken qualification expectation, not just source prose.
    producer = (frozen/'producers/s760_audio_diagnostic.py').read_text()
    assert '(start+255)&65535' in producer and '((start+256)<<8)&65535' in producer

    stock = ROOT/'temp/work/audio-controls-20261027/stock/native/downstream.tsv'
    globals_ = []
    addresses = {0x101014,0x101016,0x101018,0x101800,0x101804,0x101806}
    for r in csv.DictReader(stock.open(), delimiter='\t'):
        if int(r['physical'],16) in addresses and float(r['seconds']) < 8:
            globals_.append(r)
    pairs = {(int(r['physical'],16),int(r['data'],16)) for r in globals_}
    assert {(0x101014,0x17),(0x101016,0),(0x101018,0x19),
            (0x101800,4),(0x101800,0x104),(0x101804,0x206),(0x101806,0xfff0)} <= pairs
    report = dict(os_sha256=sha(source), recording_bus_sha256=sha(bus),
                  stock_downstream_sha256=sha(stock), anchors=anchors,
                  descriptor_witnesses=witnesses, startup_witnesses=globals_,
                  frozen_aud4_verified=True, bsp_boundary_formula_matches_original=False,
                  physical_wrap_proven=False, mixer_program_qualified=False,
                  conclusion='Reopen recording boundary/completion qualification. Native stop-at-end and BSP-derived oracle cannot qualify original wrap-aware progress. Global TVF/MEQ startup remains omitted.')
    output=ROOT/'docs/condensed/validation/s760-audio-boundary-audit-2026-10-27.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(output=str(output),anchors=len(anchors),descriptor_witnesses=len(witnesses),
                          original_matches=True,bsp_formula_rejected=True,physical_wrap_proven=False)))


if __name__ == '__main__':
    main()
