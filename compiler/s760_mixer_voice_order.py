"""Conditional voice identities from CPU routing tags and candidate issue times.

This derives consistency constraints; it does not measure IC29 bus timing.
"""
from compiler.s760_mixer_schedule_constraints import single_latch_candidates

# Consumer-window identities, not an assertion about absolute serial phase.
# Derived from the pinned OS routing/issue constraints; ISO2 physically verifies
# channels 1/13 at 44.1 kHz. Other channels retain conditional model coverage.
S760_CONSUMER_VOICE_ORDER = tuple(range(20,24)) + tuple(range(20))


def derive(period,strobes,issue_pairs,delay):
    if type(delay) is not int or type(period) is not int or not 0<=delay<period:
        raise ValueError('explicit bounded integer phase required')
    strobes=tuple(sorted(strobes));pairs=tuple(tuple(p) for p in issue_pairs)
    allowed=single_latch_candidates(period,strobes,pairs)['candidate_delays']
    if delay not in allowed:raise ValueError('phase does not preserve distinct stereo voices')
    channel_to_ordinal=[strobes.index(min(strobes,key=lambda s:(pair[0]-delay-s)%period)) for pair in pairs]
    if len(strobes)!=len(pairs) or set(channel_to_ordinal)!=set(range(len(pairs))):
        raise ValueError('voice order is not a complete permutation')
    return dict(delay=delay,channel_to_ordinal=channel_to_ordinal,
                ordinal_to_channel=[channel_to_ordinal.index(i) for i in range(len(pairs))],
                physical_phase_qualified=False)


def consumer_order(period,strobes,order):
    """Normalize event identities AND their delay to consumer-visible windows.

    Equivalent absolute-phase descriptions must not be compared by rotating
    labels alone. This helper requires delays preserving the event-boundary set.
    """
    strobes=tuple(sorted(strobes));delay=order['delay'];channels=order['ordinal_to_channel']
    if type(period) is not int or period<=0 or not strobes or len(set(strobes))!=len(strobes):
        raise ValueError('nonempty bounded event pattern required')
    if {(s+delay)%period for s in strobes}!=set(strobes):
        raise ValueError('phase does not preserve canonical event boundaries')
    if len(channels)!=len(strobes) or set(channels)!=set(range(len(strobes))):
        raise ValueError('complete channel permutation required')
    return [channels[strobes.index(min(strobes,key=lambda s:(slot-delay-s)%period))]
            for slot in strobes]
