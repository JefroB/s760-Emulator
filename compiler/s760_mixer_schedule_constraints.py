"""Timing-hypothesis constraints, not a silicon model or code generator."""

def single_latch_candidates(period, strobes, stereo_slots):
    """Find delays for a single held sample, one distinct sample per voice.

    At issue slot t, the most recent strobe at/before t-delay supplies the
    multiplier. Both stereo operations must see the same sample; different
    voices must use distinct strobes. Tests all integer delays modulo period.
    A failure rejects this model only, not FIFO/multiple-latch alternatives.
    """
    if type(period) is not int or period <= 0:
        raise ValueError('positive integer period required')
    if not strobes or len(set(strobes)) != len(strobes):
        raise ValueError('nonempty distinct strobe slots required')
    slots = list(strobes) + [t for pair in stereo_slots for t in pair]
    if any(type(t) is not int or not 0 <= t < period for t in slots):
        raise ValueError('slots outside period')
    if not stereo_slots or any(len(pair) != 2 for pair in stereo_slots):
        raise ValueError('stereo pairs required')
    candidates = []
    best_distinct = 0
    stereo_consistent = []
    for delay in range(period):
        assignments = [tuple(min(strobes, key=lambda s: (t-delay-s)%period)
                             for t in pair) for pair in stereo_slots]
        if all(left == right for left, right in assignments):
            stereo_consistent.append(delay)
            count = len({left for left, right in assignments})
            best_distinct = max(best_distinct, count)
            if count == len(stereo_slots):
                candidates.append(delay)
    return dict(candidate_delays=candidates,
                stereo_consistent_delays=stereo_consistent,
                maximum_distinct_samples_when_stereo_consistent=best_distinct)


def two_tap_candidates(period, strobes, stereo_slots, selectors):
    """Broader hypothesis: bit selector chooses one of two fixed FIFO taps.

    Tap zero has offset zero; common tap displacement is absorbed into delay.
    Returns possible (delay, relative tap offset) under distinct-voice and
    same-stereo-sample constraints. Does not assume taps exist in hardware.
    """
    single_latch_candidates(period, strobes, stereo_slots)  # validate domain
    if len(selectors) != len(stereo_slots) or any(
        len(pair) != 2 or any(s not in (0,1) for s in pair) for pair in selectors):
        raise ValueError('two binary selectors per stereo pair required')
    ordered = sorted(strobes)
    found = []
    for delay in range(period):
        indices = [tuple(ordered.index(min(ordered,key=lambda s:(t-delay-s)%period))
                         for t in pair) for pair in stereo_slots]
        for tap in range(len(ordered)):
            assignments = [tuple((index+tap*selector)%len(ordered)
                                 for index,selector in zip(pair,choice))
                           for pair,choice in zip(indices,selectors)]
            if (all(l == r for l,r in assignments) and
                len({l for l,r in assignments}) == len(stereo_slots)):
                found.append((delay,tap))
    return found


def single_bit_controls(programs, period, stereo_slots, bit_count=9):
    """Enumerate single-bit latch-enable predicates consistent in every mode.

    Returns surviving predicates/delays, not decoded control definitions.
    A positive result is deliberately non-unique evidence.
    """
    if not programs or any(len(p) < period for p in programs):
        raise ValueError('complete program schedules required')
    survivors = []
    for bit in range(bit_count):
        for value in (0, 1 << bit):
            common = set(range(period))
            for program in programs:
                strobes = [s for s in range(period) if program[s] & (1 << bit) == value]
                common &= (set(single_latch_candidates(period, strobes, stereo_slots)
                               ['candidate_delays']) if strobes else set())
                if not common:
                    break
            if common:
                survivors.append(dict(bit=bit, value=value, delays=sorted(common)))
    return survivors
