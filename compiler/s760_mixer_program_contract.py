"""Structural IC30 program constraints, deliberately not an ISA decoder.

No firmware bytes or instruction constants are embedded. Names `primary` and
`secondary` describe CPU routing roles; read/write operand and pipeline names
remain hypotheses. Relationships are checked against an identified image by
the companion auditor.
"""


def analyze(program, routing, high_eq, low_eq):
    if len(program) != 200 or any(not 0 <= w <= 0xffffffff for w in program):
        raise ValueError('expected 200 bounded program words')
    if len(routing) != 96 or len(high_eq) not in (24, 30) or len(low_eq) != len(high_eq):
        raise ValueError('invalid consumer-table extent')
    if len(set(routing)) != 96 or any(not 0 <= tag < 192 for tag in routing):
        raise ValueError('routing tags must be distinct within the observed schedule')
    if any(not 0 <= tag < 192 for tag in high_eq + low_eq):
        raise ValueError('EQ tag outside the observed schedule')
    pairs = [(routing[c*4+s*2], routing[c*4+s*2+1])
             for c in range(24) for s in range(2)]
    # Derive candidate circular periods rather than assuming the upload size
    # is the instruction execution period.
    periods = [period for period in range(max(routing)+1, len(program)+1)
               if all((a+2) % period == b for a,b in pairs)]
    if periods != [192]:
        raise ValueError('routing pair schedule changed')
    for i,(a,b) in enumerate(pairs):
        side = i % 2
        if (program[a] >> 16) & 255 != side or (program[b] >> 24) != side:
            raise ValueError('default destination fields disagree with CPU routing roles')
    # EQ consumers are interleaved with routing, not contiguous triples.
    sections = []
    for channel in range(len(high_eq) // 3):
        h = list(high_eq[channel*3:channel*3+3])
        l = list(low_eq[channel*3:channel*3+3])
        start = h[2]
        if h != [start+4,start+2,start] or l != [start+6,start+1,start+3]:
            raise ValueError('interleaved filter schedule changed')
        s0 = (program[start+1] >> 16) & 255
        s1 = (program[start-3] >> 16) & 255
        s2 = (program[start+2] >> 16) & 255
        x_in = (program[start+3] >> 16) & 255
        if (s0, s1, s2) != (0x62 + channel*3, 0x63 + channel*3, 0x64 + channel*3):
            raise ValueError('EQ state cell allocation changed')
        if ((program[start+6] >> 24) != s1 or
            (program[start+7] >> 24) != s0 or
            (program[start+8] >> 24) != s2):
            raise ValueError('EQ state writeback offsets changed')
        sections.append(dict(channel=channel, start=start,
                             high_offsets=[4,2,0], low_offsets=[6,1,3],
                             input_cell=x_in, state_cells=[s0, s1, s2]))
    # Every high-word byte across all 200 instructions is a 7-bit IRAM cell
    # (0x00..0x7F, matching the 128 state clears 0x400..0x47F) or 0x80.
    iram_bytes = [b for w in program for b in ((w >> 16) & 255, (w >> 24) & 255)]
    if any(b > 0x7f and b != 0x80 for b in iram_bytes):
        raise ValueError('high-word byte outside 7-bit IRAM + 0x80 domain')
    # Slots 128..135 transfer voice buses 0x00..0x07 to EQ inputs 0x08..0x0F
    # with a 3-slot writeback offset (slots 131..138), then slots 137..144
    # clear 0x00..0x07 with a 3-slot writeback offset (slots 140..147).
    if ([program[128+i] >> 16 & 255 for i in range(8)] != list(range(8)) or
        [program[131+i] >> 24 & 255 for i in range(8)] != list(range(8, 16)) or
        [program[137+i] >> 16 & 255 for i in range(8)] != list(range(8)) or
        [program[140+i] >> 24 & 255 for i in range(8)] != list(range(8))):
        raise ValueError('voice bus transfer/clear schedule changed')
    # Low-word bits 14..15 (framing clock) and bit 1 (24-voice serial sample
    # latch strobe) repeat with exact 96-slot half-frame period across 0..191.
    if any(((program[s] >> 14) & 3) != ((program[(s + 96) % 192] >> 14) & 3)
           for s in range(192)):
        raise ValueError('low-word bits 14..15 half-frame symmetry broken')
    voice_strobes = [s for s in range(192) if (program[s] >> 1) & 1]
    if (len(voice_strobes) != 24 or
        any(((program[s] >> 1) & 1) != ((program[(s + 96) % 192] >> 1) & 1)
            for s in range(192))):
        raise ValueError('low-word bit 1 24-voice strobe symmetry broken')
    tail = program[192:]
    return dict(uploaded_words=200, routing_pairs=48,
                two_slot_candidate_periods=periods,
                wrapped_pairs=sum(b<a for a,b in pairs),
                tail_words=len(tail), tail_identical=len(set(tail))==1,
                tail_referenced_by_known_controls=bool(set(range(192,200)) &
                    set(routing+high_eq+low_eq)),
                iram_domain_valid=True,
                bus_transfer_latency_slots=3,
                bus_clear_latency_slots=3,
                half_frame_period_slots=96,
                voice_latch_strobes=voice_strobes,
                filter_sections=sections[:8],
                all_filter_sections=sections,
                field_roles={'bits16_23':'candidate 7-bit IRAM read/primary cell (0x00..0x7F) or 0x80 field value',
                             'bits24_31':'candidate 7-bit IRAM write/secondary cell (0x00..0x7F) or 0x80 field value',
                             'bits14_15':'static 96-slot periodic bitfield across 0..191 (16x01, 2x00, 34x10, 44x00; candidate framing clock)',
                             'bit1':'static 24-position bitfield with +96 mod 192 pairing (candidate voice latch strobe)'},
                unresolved=['whether 192 is hardware execution period',
                            'whether two-slot relation is arithmetic pipeline latency',
                            'meaning of repeated tail instruction',
                            'all low-word instruction controls',
                            'internal address spaces and I/O timing'])


def reroute(program, primary, secondary, destination):
    """Represent the three CPU-proven field updates, retaining all other bits.

    This is an offline transaction plan. Hardware must use live reads, not a
    cached program word. The 0x80 intermediate is a traced value, not labelled
    NOP/mute/disable without silicon evidence.
    """
    if (len(program) != 200 or not 0 <= primary < 192 or
        secondary != (primary+2) % 192 or not 0 <= destination < 8):
        raise ValueError('unsupported routing pair or destination')
    first = (program[secondary] & 0x00ffffff) | 0x80000000
    second = (program[primary] & 0xff00ffff) | (destination << 16)
    third = (program[secondary] & 0x00ffffff) | (destination << 24)
    return [(secondary,first),(primary,second),(secondary,third)]
