"""Read-only, byte-anchored CPU-side mixer audit; not an IC30 ISA decoder.

Run from the checkout: python docs/firmware/os/observers/audit-mixer-cpu-contract.py
No original program or coefficient arrays are exported.
"""
import hashlib
import json
import struct
from pathlib import Path
import pypcode

ROOT = Path(__file__).resolve().parents[4]
OS_SHA = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'


def audit(raw):
    if len(raw) != 0x168000 or hashlib.sha256(raw).hexdigest() != OS_SHA:
        raise ValueError('unidentified original OS')
    def read(page, address, length):
        offset = 0x4800 + page * 1024 + (address & 0x3fff)
        return raw[offset:offset + length]
    def words(page, address, count):
        return struct.unpack('<' + 'H' * count, read(page, address, count * 2))
    ctx = pypcode.Context('MCS96:LE:16:default')
    decoded = {}
    for start, end in ((0xaf69, 0xb044), (0xb044, 0xb247), (0xb247, 0xb4ec)):
        for i in ctx.disassemble(read(0x2d, start, end-start), base_address=start).instructions:
            decoded[i.addr.offset] = (i.mnem, i.body)
    anchors = {
        0xaf8a: ('ANDB', 'R5E, #0x7f'),
        0xafb6: ('LDB', 'R5F, #-0x80'),
        0xafd7: ('LDB', 'R5E, R6B'),
        0xaff8: ('LDB', 'R5F, R6B'),
        0xb007: ('CMPB', 'R6B, #0x8'),
        0xb010: ('CMPB', 'R6A, #0x2'),
        0xb1ef: ('CMPB', 'R5C, #0x20'),
        0xb1f7: ('CMPB', 'R5C, #-0x20'),
        0xb204: ('LD', 'RW5E, 0xb38a, TABLE[RW5C]'),
        0xb20e: ('LD', 'RW5E, 0xb41a, TABLE[RW5C]'),
        0xb39e: ('MULUB', 'RW5C, #-0x6a'),
        0xb3a1: ('MULUB', 'RW60, #0x6'),
        0xb3e4: ('CMPB', 'R6A, #0x3'),
        0xb43d: ('MULUB', 'RW5C, #-0x6a'),
        0xb440: ('MULUB', 'RW60, #0x6'),
        0xb483: ('CMPB', 'R6A, #0x3'),
    }
    for pc, expected in anchors.items():
        if decoded.get(pc) != expected:
            raise ValueError(f'instruction anchor changed at 002D:{pc:04X}')
    midi_anchors = {
        0x2944: ('CMPB', 'R76, ZRlo'),
        0x2950: ('CMPB', 'R76, #0x7'),
        0x295f: ('STB', 'R73, 0x8fb5, LOOKUP[ZR]'),
        0x29b4: ('MULUB', 'RW5C, R73, #0x18'),
        0x29b8: ('DIVUB', 'RW5C, #0x7b'),
        0x29bb: ('SUBB', 'R6A, R5C, #0xc'),
        0x29bf: ('LD', 'RW5C, #0x8fd4'),
        0x29c5: ('LDB', 'R60, #0x20'),
        0x29c8: ('CMPB', 'R76, [RW5C]+'),
        0x29cd: ('STB', 'R6A, [RW5E]'),
        0x29ef: ('LCALL', '-0x4d67'),
        0x2a33: ('CMPB', 'R78, 0x8f96, LOOKUP[ZR]'),
        0x2a3a: ('SCALL', '0x2944'),
        0x2a78: ('LJMP', '0x2c53'),
        0x2c9e: ('LDB', 'R6A, 0x4040, LOOKUP[RW5E]'),
        0x2ca3: ('ANDB', 'R6A, #-0x80'),
        0x2ca6: ('ORB', 'R6A, R73'),
        0x2ca9: ('STB', 'R6A, 0x4040, LOOKUP[RW5E]'),
    }
    midi_decoded = {i.addr.offset:(i.mnem,i.body) for i in ctx.disassemble(
        read(0x000f,0x2944,0x2cb2-0x2944),base_address=0x2944).instructions}
    for pc, expected in midi_anchors.items():
        if midi_decoded.get(pc) != expected:
            raise ValueError(f'MIDI instruction anchor changed at 000F:{pc:04X}')
    # R84 is the byte-table channel index; RW86 is its doubled counterpart.
    groups = [tuple(read(0x2be, 0xb45c + 4*c, 4)) for c in range(24)]
    left = read(0x2be, 0xb4bc, 24)
    right = read(0x2be, 0xb4d4, 24)
    if any((g[0], g[2]) != (left[c], right[c]) for c,g in enumerate(groups)):
        raise ValueError('routing and coefficient tables disagree')
    l = words(0x2be, 0xb38a - 64, 65)
    r = words(0x2be, 0xb41a - 64, 65)
    if l != r[::-1] or l[0] != 0x7ff or l[-1] != 0:
        raise ValueError('pan table contract changed')
    # Initial screen121 is discovered from the real index/descriptor format,
    # not the heuristic title scanner. Invocation and postprocessing remain
    # conditional; this is not a whole-image bound on arbitrary writers.
    if words(0x219, 0x8000 + 4*0x121, 2) != (0x27c, 0x8056):
        raise ValueError('system parameter descriptor changed')
    descriptor = words(0x27c, 0x8056, 8)
    if descriptor[6] != 0x8192 or words(0x27c, 0x8192, 1) != (0x81ea,):
        raise ValueError('system parameter tuple pointer changed')
    bindings = []
    for address, metadata, lower, upper, label in (
            (0x8f98, 0x5a90, 0, 2,'Master Frequency'), (0x8fb8, 0x5b3e, 0, 1,'Output Assign'),
            (0x8fb5, 0x5aa0, 0, 127,'Master Level'),
            (0x8fb9, 0x5b46, 0, 3,'Digital Booster'), (0x8fc7, 0x5bc4, 0, 127,'Analog Input Monitor')):
        tuples = read(0x27c, 0x81ea, 11*6)
        found = [i for i in range(11) if struct.unpack_from('<HH',tuples,i*6)==(metadata,address)]
        if len(found) != 1:
            raise ValueError('missing or ambiguous mixer parameter binding')
        display, edit, lo, hi = words(0x2db, metadata, 4)
        if (edit,lo,hi) != (0x8069,lower,upper):
            raise ValueError('numeric metadata changed')
        bindings.append(dict(parameter=f'0299:{address:04X}',label=label,metadata=f'02DB:{metadata:04X}',
                             tuple_index=found[0],edit='01EC:8069',lower=lo,upper=hi,
                             display=f'01EC:{display:04X}'))
    # Enumerate the actual seven-byte field records and their variable-size
    # tuples for initial Perform EQ screen003A. Stop at the record terminator.
    if words(0x219,0x8000+4*0x3a,2)!=(0x233,0x8c16):
        raise ValueError('Perform EQ descriptor changed')
    eq_descriptor=words(0x233,0x8c16,8)
    if eq_descriptor[5:7]!=(0x8d3c,0x8d3e):
        raise ValueError('EQ field pointer slots changed')
    field=words(0x233,eq_descriptor[5],1)[0]
    tup=words(0x233,eq_descriptor[6],1)[0]
    eq_offsets=[];fields=0
    while read(0x233,field,1)!=b'\xff':
        if fields>=80:raise ValueError('unterminated EQ fields')
        record=read(0x233,field,7);kind=record[3]&15
        size={1:2,2:4,3:6,4:2}.get(kind)
        if size is None:raise ValueError('unknown EQ field type')
        if kind==3:
            metadata,address,flags=words(0x233,tup,3)
            if metadata in (0x4b3a,0x4b42,0x4b4a):
                display,edit,lo,hi=words(0x2db,metadata,4)
                if (lo,hi)!=(0xfff4,12):raise ValueError('EQ limits changed')
                eq_offsets.append(address)
        fields+=1;field+=7;tup+=size
    if sorted(eq_offsets)!=list(range(32)):
        raise ValueError('EQ parameter offset coverage')
    initial_cc = read(0x299,0x8fd4,32)
    if initial_cc != bytes(list(range(24,32))+list(range(78,86))+list(range(16,24))+list(range(70,78))):
        raise ValueError('initial EQ CC assignments changed')
    if read(0x2db,0x5b7e,16)!=b' -6\0  0\0 +6\0+12\0':
        raise ValueError('Digital Booster display changed')
    eq_resources=[]
    for mode,page,high,low in ((0,0x2af,0x8000,0x8ea6),
                               (1,0x2a6,0x85fa,0x94a0),
                               (2,0x2af,0x9d4c,0xabf2)):
        for band,base in (('high',high),('low',low)):
            resource=read(page,base,25*25*6)
            eq_resources.append(dict(mode=mode,band=band,page=f'{page:04X}',
                start=f'{base:04X}',end_exclusive=f'{base+3750:04X}',
                records=625,bytes=len(resource),sha256=hashlib.sha256(resource).hexdigest()))
    # Classify field overlap without interpreting any IC30 opcode.
    tags = [x for group in groups for x in group]
    program_tags = sorted(set(tags))
    return {
        'schema': 1, 'original_os_sha256': OS_SHA,
        'scope': 'static CPU producers/consumers; IC30 execution unqualified',
        'instruction_page': '002D', 'anchored_instructions': len(anchors),
        'midi_anchored_instructions':len(midi_anchors),
        'midi': {
            'control_channel_gate':'R78 equals0299:8F96',
            'cc7_control_channel_destination':'0299:8FB5; not8FC7 in this fixed handler',
            'cc7_part_volume':'preserve bit7 and replace low7 bits of assignment4040',
            'assigned_eq_map':'0299:8FD4 + parameter offset0..31',
            'eq_value_formula':'floor(24*CC_value/123)-12 for incoming0..127',
            'eq_value_range':[-12,12],
            'initial_eq_cc_ranges':{'high_gain':[24,31],'high_frequency':[78,85],
                                    'low_gain':[16,23],'low_frequency':[70,77]},
            'refresh':'000F:29EF ->002D:B299 under timer-service fetch context',
            'limitation':'initial assignments can change; native invocation and silicon meaning separate',
        },
        'initial_eq_ui':{'screen':'003A','fields':fields,'parameter_offsets':32,
                         'signed_limits':[-12,12],'bounds_scope':'normal edit metadata; postprocess/alternate writers separate'},
        'eq_resource_bounds':eq_resources,
        'routing': {
            'channels': 24, 'program_fields_per_channel': 4,
            'distinct_program_tags': len(program_tags),
            'tag_range': [min(tags), max(tags)],
            'all_tags_within_uploaded_200_words': max(tags) < 200,
            'coefficient_tags_share_primary_program_indices': True,
            'primary_highword_low_byte': 'replace with output index; preserve high byte',
            'secondary_highword_high_byte': 'write 80 during handoff, then output index; preserve low byte',
            'paired_output_increment': '8 wraps to 0 after first side',
            'early_out_comparison': 'primary highword low byte masked with 7F',
            'unproved': 'IC30 field execution, meaning of bit7/80, full output-index producer bounds',
        },
        'pan': {
            'signed_index_min': -32, 'signed_index_max': 32,
            'words_per_side': 65, 'right_is_reverse_of_left': True,
            'endpoint_code': 0x7ff, 'center_code': l[32],
            'endpoint_ratio_center': l[32] / 0x7ff,
            'numeric_law': 'code values only; physical gain/rounding not established',
        },
        'initial_ui_bindings': bindings,
        'digital_booster_display_db':[-6,0,6,12],
        'ui_bounds_scope': 'initial descriptor121 and normal numeric clamp; invocation, postprocess and other writers unresolved',
        'equalizer_cpu_lookup': {
            'branches': ['B34B..B3E9', 'B3EA..B488'],
            'byte_index_formula': 'base + 150*((byte_a+12)&255) + 6*((byte_b+12)&255), modulo 65536',
            'words_per_submission': 3,
            'first_branch_tag_base': '02A6:85DC + 3*(id&15)',
            'second_branch_tag_base': '02A6:85BE + 3*(id&15)',
            'ids_visited': list(range(8)) + list(range(16,24)),
            'bounds': '25x25 records for bounded UI/MIDI inputs; alternate writers and physical transfer law unresolved',
        },
        'remaining': ['instruction/control bit definitions', 'coefficient arithmetic and saturation',
                      'pipeline/delay/state memory', 'serial input/output and clock mapping',
                      'readback latency and commit atomicity', 'authored-program physical qualification'],
    }


if __name__ == '__main__':
    print(json.dumps(audit((ROOT/'roms/System/S760224.IMG').read_bytes()), indent=2))
