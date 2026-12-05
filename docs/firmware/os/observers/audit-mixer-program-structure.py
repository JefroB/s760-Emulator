"""Read-only consumer/schedule audit. No raw instruction arrays exported."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import pypcode
from functools import reduce

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from compiler.s760_mixer_program_contract import analyze, reroute

OS_SHA = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'


def audit(raw):
    if hashlib.sha256(raw).hexdigest() != OS_SHA:
        raise ValueError('unidentified OS')
    def read(page, address, size):
        offset = 0x4800+page*1024+(address&0x3fff)
        return raw[offset:offset+size]
    program = list(struct.unpack('<200I',read(0x2a6,0x8008,800)))
    routing = list(read(0x2be,0xb45c,96))
    high = list(read(0x2a6,0x85be,30))
    low = list(read(0x2a6,0x85dc,30))
    result = analyze(program,routing,high,low)
    decoded = {i.addr.offset:(i.mnem,i.body) for i in
        pypcode.Context('MCS96:LE:16:default').disassemble(
            read(0x166,0x9da5,0xcc),base_address=0x9da5).instructions}
    anchors = {
        0x9da5:('LDB','RDA, 0x1ba4, LOOKUP[ZR]'),
        0x9daa:('LDB','RDB, 0x8fb8, LOOKUP[ZR]'),
        0x9db3:('CMPB','RDA, #0x1'),
        0x9db8:('LD','RW36, #0x2'),
        0x9dc3:('LD','RW36, #0x1'),
        0x9dee:('MULUB','RW32, R36, #0x24'),
        0x9e18:('CMP','RW34, #0x9'),
        0x9e30:('LDB','R30, 0x855c, LOOKUP[RW36]'),
        0x9e37:('ADDB','RDB, R34, #0x2'),
        0x9e3e:('SHRB','RDA, RDB'),
        0x9e48:('LD','RWDA, #0x1400'),
        0x9e66:('CMP','RW34, #0x6'),
    }
    for pc, expected in anchors.items():
        if decoded.get(pc) != expected:
            raise ValueError(f'output assignment instruction changed: {pc:04X}')
    patch_tags = list(read(0x2a6,0x84e0,9))
    coefficients = list(read(0x2a6,0x8556,6))
    masks = read(0x2a6,0x855c,3)
    modes = []
    for mode in range(3):
        replacement = struct.unpack('<9I',read(0x2a6,0x84ea+36*mode,36))
        modes.append(dict(mode=mode,
            changed_slots=[tag for tag,word in zip(patch_tags,replacement) if program[tag]!=word],
            changed_bit_mask=f'{reduce(int.__or__,(program[tag]^word for tag,word in zip(patch_tags,replacement)),0):08X}',
            rd_sources=[(word >> 16) & 255 for word in replacement],
            coefficient_enable=[bool(masks[mode] & (1 << (i+2))) for i in range(6)]))
    result['global_assignment'] = dict(instruction_anchors=len(anchors),
        branch='mode2 if CPU RAM 1BA4==1; otherwise mode1 if 0299:8FB8==0, else mode0',
        program_tags=patch_tags, coefficient_tags=coefficients,
        modes=modes, note='RAM 1BA4 is the startup-latched output-mode parameter; source words omitted')
    # Startup's mapped parameter latch, including selector-preserving callees.
    producer_anchors = {
        (0,0xc136):('LD','RW1C, #0x299'),
        (0,0xc13a):('ST','RW1C, 0x10c, TABLE[ZR]'),
        (0,0xc19f):('LDB','RDA, 0x8fb6, LOOKUP[ZR]'),
        (0,0xc1a4):('STB','RDA, 0x1ba4, LOOKUP[ZR]'),
        (0x3b,0x58ba):('PUSH','0x10c, TABLE[ZR]'),
        (0x3b,0x58eb):('POP','0x10c, TABLE[ZR]'),
        (0x3b,0x5975):('PUSH','0x10c, TABLE[ZR]'),
        (0x3b,0x598e):('POP','0x10c, TABLE[ZR]'),
        (0x3b,0x59a2):('PUSH','0x10c, TABLE[ZR]'),
        (0x3b,0x59bb):('POP','0x10c, TABLE[ZR]'),
        (0x3b,0x59d0):('PUSH','0x10c, TABLE[ZR]'),
        (0x3b,0x59e3):('POP','0x10c, TABLE[ZR]'),
        (0x3b,0x5a00):('PUSH','0x10c, TABLE[ZR]'),
        (0x3b,0x5a19):('POP','0x10c, TABLE[ZR]'),
        (0x1ec,0xaff6):('MULUB','RWE2, RDA, #0xa'),
        (0x1ec,0xaffa):('ADD','RWE2, #0x5b4e'),
        (0x1ec,0xb01a):('MULUB','RWE2, RDA, #0x4'),
        (0x1ec,0xb01e):('ADD','RWE2, #0x5b76'),
    }
    for (page,pc), expected in producer_anchors.items():
        ins = pypcode.Context('MCS96:LE:16:default').disassemble(
            read(page,pc,8),base_address=pc,max_instructions=1).instructions[0]
        if (ins.mnem,ins.body) != expected:
            raise ValueError(f'output-mode producer changed: {page:04X}:{pc:04X}')
    if struct.unpack('<3H',read(0x27c,0x8202,6)) != (0x5b36,0x8fb6,0x406):
        raise ValueError('output-mode UI parameter tuple changed')
    if struct.unpack('<4H',read(0x2db,0x5b36,8)) != (0xafed,0x8069,0,3):
        raise ValueError('output-mode UI bounds changed')
    labels = [read(0x2db,0x5b4e+i*10,10).rstrip(b'\0').decode('ascii').strip()
              for i in range(4)]
    if labels != ['4st','MIX','1st+6outs','8outs']:
        raise ValueError('output-mode display labels changed')
    if read(0x2db,0x5b76,8) != b'A/B\0C/D\0':
        raise ValueError('assignment labels changed')
    result['global_assignment']['assignment_labels'] = ['A/B','C/D']
    result['global_assignment']['producer'] = dict(
        parameter='0299:8FB6', latch='CPU RAM 1BA4', copy_pc='0000:C19F-C1A4',
        labels=labels, template_2_selection='startup-latched MIX (1)',
        instruction_anchors=len(producer_anchors),
        limit='startup path only; other runtime writers and full output-mode DSP semantics remain open')
    # Exhaustive OS code-region (0x04800..0x847FF) scan for indexed 0xDC00..0xDC0A MMIO.
    mmio_hits = {}
    for port_lo in (0x00, 0x02, 0x04, 0x06, 0x08, 0x0a):
        pat = bytes([0x01, port_lo, 0xdc])
        pos = 0x4800
        offsets = []
        while True:
            idx = raw.find(pat, pos, 0x84800)
            if idx < 0:
                break
            if not (0x012b69 <= idx <= 0x0130eb or 0x05fc1e <= idx <= 0x0603a0):
                raise ValueError(f'unexpected IC30 MMIO instruction outside 002D/0166: {idx:06X}')
            offsets.append(idx)
            pos = idx + 1
        mmio_hits[f'DC{port_lo:02X}'] = len(offsets)
    if sum(mmio_hits.values()) != 89:
        raise ValueError('IC30 MMIO instruction count changed')
    # Audit the remaining 0166:9E71..A3A0 producers and their 02A6/02BE tables.
    extra_producers = {
        (0x166, 0x9e92): ('LDBZE', 'RW30, 0x8fb9, LOOKUP[ZR]'),
        (0x166, 0x9eab): ('LD', 'RW30, 0x84c0, TABLE[RW30]'),
        (0x166, 0x9ebc): ('LDBZE', 'RW32, 0x84b8, LOOKUP[RW34]'),
        (0x166, 0x9f0f): ('LD', 'RW30, 0x84ca, TABLE[RW30]'),
        (0x166, 0x9f20): ('LDBZE', 'RW32, 0x84c8, LOOKUP[RW34]'),
        (0x166, 0xa05f): ('ADDB', 'R34, #0x8'),
        (0x166, 0xa065): ('ADD', 'RW34, #0x85dc'),
        (0x166, 0xa0d4): ('ADDB', 'R34, #0x8'),
        (0x166, 0xa0da): ('ADD', 'RW34, #0x85be'),
        (0x166, 0xa145): ('LDBZE', 'RW30, 0x855f, LOOKUP[RW34]'),
        (0x166, 0xa14e): ('ST', 'RW30, 0xdc04, TABLE[ZR]'),
        (0x166, 0xa157): ('LD', 'RW32, 0x8564, TABLE[RW36]'),
        (0x166, 0xa15c): ('ST', 'RW32, 0xdc02, TABLE[ZR]'),
        (0x166, 0xa161): ('ST', 'RW30, 0xdc06, TABLE[ZR]'),
        (0x166, 0xa23d): ('LD', 'RW30, 0xb23c, TABLE[RW30]'),
        (0x166, 0xa25f): ('LDBZE', 'RW32, 0x856c, LOOKUP[RW34]'),
        (0x166, 0xa2c1): ('LDBZE', 'RW30, 0x856e, LOOKUP[RW34]'),
        (0x166, 0xa2ca): ('ST', 'RW30, 0xdc04, TABLE[ZR]'),
        (0x166, 0xa2dc): ('ST', 'RW32, 0xdc00, TABLE[ZR]'),
        (0x166, 0xa2e1): ('ST', 'RW30, 0xdc06, TABLE[ZR]'),
        (0x166, 0xa2f7): ('ST', 'RW30, 0xdc04, TABLE[ZR]'),
        (0x166, 0xa30d): ('ST', 'RW32, 0xdc02, TABLE[ZR]'),
        (0x166, 0xa312): ('ST', 'RW30, 0xdc06, TABLE[ZR]'),
        (0x166, 0xa337): ('LD', 'RW32, 0x8574, TABLE[RW36]'),
        (0x166, 0xa360): ('LD', 'RW32, 0x8574, TABLE[RW36]'),
    }
    for (page, pc), expected in extra_producers.items():
        ins = pypcode.Context('MCS96:LE:16:default').disassemble(
            read(page, pc, 8), base_address=pc, max_instructions=1).instructions[0]
        if (ins.mnem, ins.body) != expected:
            raise ValueError(f'0166 producer anchor changed: {page:04X}:{pc:04X}')
    booster_tags = list(read(0x2a6, 0x84b8, 8))
    booster_words = list(struct.unpack('<4H', read(0x2a6, 0x84c0, 8)))
    in_gain_tags = list(read(0x2a6, 0x84c8, 2))
    in_gain_words = list(struct.unpack('<11H', read(0x2a6, 0x84ca, 22)))
    preview_tags = list(read(0x2a6, 0x855f, 4))
    preview_words = list(struct.unpack('<4H', read(0x2a6, 0x8564, 8)))
    in_mon_tags = list(read(0x2a6, 0x856c, 2))
    in_mode_tags = list(read(0x2a6, 0x856e, 5))
    in_mode_words = list(struct.unpack('<5H', read(0x2a6, 0x8574, 10)))
    control_pairs = list(struct.unpack('<4H', read(0x2a6, 0x8000, 8)))
    if (booster_tags != [188, 93, 189, 94, 29, 126, 30, 127] or
        booster_words != [0x1400, 0x2400, 0x3200, 0x3400] or
        in_gain_tags != [116, 117] or len(in_gain_words) != 11 or
        preview_tags != [149, 152, 152, 153] or
        preview_words != [0x801f, 0x8020, 0x0400, 0x0400] or
        in_mon_tags != [118, 122] or
        in_mode_tags != [31, 127, 34, 130, 181] or
        in_mode_words != [0x82f8, 0x80f8, 0x1b01, 0x1a02, 0x191e] or
        control_pairs != [0x58bd, 0x009f, 0x5abd, 0x009f]):
        raise ValueError('02A6 producer control tables changed')
    result['complete_producer_inventory'] = dict(
        os_mmio_instruction_counts=mmio_hits,
        confined_modules=['002D:AF69..B4EB', '0166:9C1E..A3A0'],
        extra_producer_anchors=len(extra_producers),
        digital_booster=dict(tags=booster_tags, words=booster_words,
            lr_slot_deltas=[(booster_tags[2*i+1] - booster_tags[2*i]) % 192 for i in range(4)]),
        sampling_input_gain=dict(tags=in_gain_tags, words=in_gain_words),
        sampling_input_eq=dict(sections=[8, 9], starts=[10, 19],
            high_tags=high[24:], low_tags=low[24:]),
        sampling_preview_switch=dict(tags=preview_tags, replacement_words=preview_words,
            partial_latch_proof='0166:A14E writes DC04=slot, DC02=hi, DC06=slot without writing DC00'),
        analog_input_monitor=dict(tags=in_mon_tags, table='02BE:B23C', entries=128),
        input_interface_switch=dict(tags=in_mode_tags, replacement_words=in_mode_words,
            dc08_dc0a_pairs=[control_pairs[:2], control_pairs[2:]],
            partial_latch_proof='0166:A2CA writes DC04=slot, DC00=lo, DC06=slot at [31,127]; 0166:A2F7 writes DC04=slot, DC02=hi, DC06=slot at [34,130,181]'),
    )
    for channel in range(24):
        for side in range(2):
            a,b = routing[channel*4+side*2:channel*4+side*2+2]
            for destination in range(8):
                changed = program.copy()
                for tag,word in reroute(changed,a,b,destination): changed[tag]=word
                assert (changed[a]^program[a]) & ~0x00ff0000 == 0
                assert (changed[b]^program[b]) & ~0xff000000 == 0
                assert changed[a] >> 16 & 255 == destination
                assert changed[b] >> 24 == destination
    result.update(os_sha256=OS_SHA,offline_routing_cases=384,
                  evidence_layer='static CPU-consumer relationships; no new silicon execution claim')
    return result


if __name__ == '__main__':
    print(json.dumps(audit((ROOT/'roms/System/S760224.IMG').read_bytes()),indent=2))
