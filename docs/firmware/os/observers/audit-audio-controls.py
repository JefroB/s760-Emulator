"""Independently reduce the unchanged-OS/AUD3 downstream audio captures.

Uses no compiler/BSP decoder and makes no model or guest-state changes.
Checks the observed control sequences, not a claimed chip emulation law.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[4]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_trace(path):
    result = []
    channel = None
    low = high = 0
    with path.open() as stream:
        for line, raw in enumerate(csv.DictReader(stream, delimiter='\t'), 2):
            row = {k: int(v, 16) for k, v in raw.items() if k != 'seconds'}
            row.update(seconds=float(raw['seconds']), line=line)
            assert row['mask'] == 0xffff
            address, value = row['physical'], row['data']
            if address == 0x101040:
                channel = value
            row['channel'] = channel
            if address == 0x101c00:
                low = value
            if address == 0x101c02:
                high = value
            if address == 0x101c06:
                row['command_words'] = [value, low, high]
            result.append(row)
    assert all(a['seconds'] <= b['seconds'] for a, b in zip(result, result[1:]))
    return result


def ordered(rows, pairs):
    """Return trace witnesses for the specified ordered writes."""
    found = []
    for row in rows:
        if (row['physical'], row['data']) == pairs[len(found)]:
            found.append(row)
            if len(found) == len(pairs):
                return found
    raise AssertionError('missing ordered writes: ' + repr(pairs[len(found):]))


def compact(row):
    return dict(line=row['line'], seconds=row['seconds'],
                fetch=f"{row['fetch']:04X}", post_instruction_pc=f"{row['pc']:04X}",
                physical=f"{row['physical']:06X}", data=f"{row['data']:04X}",
                channel=row['channel'])


def audit_case(rows, case, index):
    window = [r for r in rows if case['note_on'] <= r['seconds'] < case['end']]
    own = [r for r in window if r['channel'] == index]
    gain = 0x118a if case['velocity'] == 32 else 0x7c7a
    envelope = ordered(own, [(0x101036, 0), (0x101034, gain | 0x8000),
                            (0x101026, 0), (0x101024, gain), (0x101034, gain)])
    active = ordered(window, [(0x101012, 1 << index), (0x101010, 0),
                              (0x101012, 0), (0x101010, 0)])
    assert active[-1]['seconds'] > case['note_off']
    if index < 4:
        filt = ordered(own, [(0x10100a, 0), (0x101008, 0xfff),
                             (0x101032, 0), (0x101030, 0xbfff)])
    else:
        mode = 0 if index < 6 else (0x400 if index == 6 else 0x200)
        resonance = 0x55 if index == 5 else 0xfff
        cutoff = 0x1ae if index < 6 else 0xb
        filt = ordered(own, [(0x10100a, mode), (0x101008, resonance),
                             (0x101032, 0), (0x101030, cutoff)])
    left_tag = [0x25, 0x2e, 0x37, 0x40, 0x49, 0x52, 0x5b, 0x60][index]
    commands = [r for r in window if r['physical'] == 0x101c06]
    wanted = [left_tag+2, left_tag, left_tag+2,
              left_tag+3, left_tag+1, left_tag+3, left_tag+0x200, left_tag+0x201]
    assert [r['data'] for r in commands[:8]] == wanted
    pan = [0x7ff, 0] if index == 0 else [0, 0x7ff] if index == 1 else [0x596, 0x596]
    assert [r['command_words'][1] for r in commands[6:8]] == pan
    return dict(**case, channel=index, gain=f'{gain:04X}',
                envelope_witnesses=list(map(compact, envelope)),
                filter_witnesses=list(map(compact, filt)),
                activity_witnesses=list(map(compact, active)),
                first_mixer_commands=[dict(**compact(r),
                    words=[f'{v:04X}' for v in r['command_words']]) for r in commands[:8]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.work = args.work.resolve()
    stock = args.work / 'stock'
    aud3 = args.work / 'aud3'
    identities = []
    for run in (stock, aud3):
        provenance = json.loads((run / 'provenance.json').read_text())
        assert provenance['firmware_unchanged'] and not provenance['guest_state_forcing']
        for name, expected in provenance['inputs'].items():
            assert sha(ROOT / name) == expected, name
        identities.append(provenance)
    sp = stock / 'native/downstream.tsv'
    ap = aud3 / 'run/native/downstream.tsv'
    original, candidate = read_trace(sp), read_trace(ap)
    cases = json.loads((stock / 'native/cases.json').read_text())
    assert [c['label'] for c in cases] == ['off-left', 'off-right', 'off-soft',
        'off-loud', 'lp64', 'lp64-res64', 'bp-sweep', 'hp-sweep']
    checked = [audit_case(original, c, i) for i, c in enumerate(cases)]
    for case in checked:
        path = stock / 'native' / (case['label'] + '.f32')
        pcm = list(struct.iter_unpack('<ff', path.read_bytes()))
        assert all(math.isfinite(v) for frame in pcm for v in frame)
        peaks = [max(abs(frame[i]) for frame in pcm) for i in (0, 1)]
        assert peaks == case['peak'] and max(peaks) > 0
        case['pcm_sha256'] = sha(path)
    assert checked[0]['peak'][1] == checked[1]['peak'][0] == 0
    assert checked[3]['peak'][0] > checked[2]['peak'][0]
    rejected = []
    faults = {
        'off-command': lambda r: r['physical'] == 0x101030 and r['data'] == 0xbfff,
        'amplitude-start': lambda r: r['physical'] == 0x101034 and r['data'] & 0x8000,
        'amplitude-companion': lambda r: r['physical'] == 0x101024 and r['data'] != 0,
        'activity': lambda r: r['physical'] == 0x101012 and r['data'] != 0,
        'routing-command': lambda r: r['physical'] == 0x101c06 and r['data'] == 0x27,
    }
    for label, remove in faults.items():
        broken = [r for r in original if not remove(r)]
        try:
            audit_case(broken, cases[0], 0)
        except AssertionError:
            rejected.append(label)
        else:
            raise AssertionError('accepted missing ' + label)
    # Program/coefficient streams: compare by explicit command tag, not row offsets.
    groups = {}
    for label, fetch, pc, count, first in [
            ('boot_program', 0x790, 0x5505, 400, 0),
            ('boot_coefficients', 0x790, 0x552b, 400, 0x200),
            ('os_program', 0x166, 0x9d34, 200, 0),
            ('os_coefficients', 0x166, 0x9d5a, 200, 0x200)]:
        words = [r['command_words'] for r in original if
                 r['physical'] == 0x101c06 and (r['fetch'], r['pc']) == (fetch, pc)]
        assert len(words) == count and [w[0] for w in words] == list(range(first, first+count))
        groups[label] = words
    assert Counter(tuple(w[1:]) for w in groups['boot_program']) == {
        (0xe4, 0x8080): 300, (0x80e4, 0x8080): 68, (0x40e4, 0x8080): 32}
    assert all(w[1:] == [0, 0] for w in groups['boot_coefficients'])
    differences = sum(a != b for a, b in zip(groups['boot_program'], groups['os_program']))
    assert differences == 192
    app = [r for r in candidate if r['fetch'] == 0x50]
    assert len(app) == 16
    absent = [0x101008, 0x10100a, 0x101024, 0x101026, 0x101030, 0x101032]
    assert not any(r['physical'] in absent for r in candidate)
    assert not any(r['physical'] in (0x101010, 0x101012) and r['data'] for r in candidate)
    assert not any(r['physical'] == 0x101034 and r['data'] & 0x8000 for r in candidate)
    assert [r['data'] for r in app if r['physical'] == 0x101c06] == [0x22e, 0x22f, 0x2ac, 0x2ad]
    result = dict(date='2026-10-27', original_os_only=True, physical_pass=False,
        identities=identities, cases=checked, negative_controls_rejected=rejected,
        traces=[dict(path=str(p.relative_to(ROOT)), sha256=sha(p), rows=len(r))
                for p, r in [(sp, original), (ap, candidate)]],
        startup_streams={k: dict(count=len(v), first_tag=f'{v[0][0]:04X}',
            last_tag=f'{v[-1][0]:04X}', words_sha256=hashlib.sha256(
                b''.join(struct.pack('<HHH', *w) for w in v)).hexdigest()) for k,v in groups.items()},
        boot_vs_os_program_differences= differences,
        aud3=dict(application_writes=list(map(compact, app)),
            absent_addresses=[f'{a:06X}' for a in absent],
            nonzero_activity_writes=0, amplitude_start_bit_writes=0,
            mixer_program_or_route_commands=0, native_acceptance_passed=True),
        auditor_sha256=sha(Path(__file__)), limits=[
            'Write observations and software sequence requirements, not inferred electrical semantics.',
            'Stock PCM is native audition, not a physical filter/gain/routing measurement.',
            'TVF activity bitmap is observed; silicon gating and exact update latch are unproved.',
            'No complete IC30 instruction interpreter or author-owned routing replacement is established.',
            'Missing playback setup does not alone explain recording timeout or prove a cable fault.'])
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(cases=len(checked), rejected=rejected,
        trace_rows=[len(original), len(candidate)], app_writes=len(app),
        boot_vs_os_program_differences=differences)))


if __name__ == '__main__':
    main()
