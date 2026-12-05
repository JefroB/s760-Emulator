"""Generated static IC30 I/O pattern candidate, not electrical qualification.

No original instruction array. Bit7 and tail execution are intentionally not
supplied. The caller must not promote this pattern to a complete upload.
"""

PATTERN_MASK = 0xc602  # frame fields14/15, output fields9/10, voice marker1


def control_pattern():
    """Construct192 slots from observed half-frame spans and event roles.

    Three output tags are correlations with retirement slots, not proven pin
    numbers. Output tag0 also occurs at ordinary non-output instructions.
    """
    words = [0]*192
    for slot in range(192):
        phase = (slot-3)%96
        words[slot] = (1 if phase < 16 else 2 if 18 <= phase < 52 else 0)<<14
    for start in (4,11,19,27,34,42,50,59,69,77,84,92):
        for slot in (start,start+96):
            words[slot] |= 2
    for tag, slots in ((1,(31,95,128,190)),(2,(32,96,129,191)),(3,(33,97))):
        for slot in slots:
            words[slot] |= tag<<9
    return tuple(words)


def check_control_pattern(program):
    """Check the observed pattern only; preserve the distinction from ISA proof."""
    program = tuple(program)
    if len(program) != 200 or any(type(w) is not int or not 0 <= w <= 0xffffffff for w in program):
        raise ValueError('expected200 bounded upload words')
    for slot, expected in enumerate(control_pattern()):
        if program[slot] & PATTERN_MASK != expected:
            raise ValueError(f'control pattern mismatch at slot{slot}')
    return dict(active_candidate_slots=192, uploaded_words=200,
                tail_execution_qualified=False, electrical_semantics_qualified=False)
