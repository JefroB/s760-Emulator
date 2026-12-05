"""Test the two-scratch-cell voice schedule hypothesis against pinned bytes."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from compiler.s760_mixer_schedule_constraints import single_latch_candidates


def audit(raw):
    if hashlib.sha256(raw).hexdigest() != '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd':
        raise ValueError('unidentified OS')
    base = 0x4800+0x2a6*1024
    program = struct.unpack_from('<200I',raw,base+8)
    coefficients = struct.unpack_from('<200H',raw,base+0x328)
    at = 0x4800+0x2be*1024+0x345c
    tags = raw[at:at+96]
    pairs, deferred = [], []
    for voice in range(24):
        issues = []
        for primary in (tags[4*voice],tags[4*voice+2]):
            prior = (primary-1)%192
            selector = (program[prior]>>2)&3
            if selector == 0:
                issues.append(prior)
                continue
            if selector != 1:
                raise ValueError('unexpected voice operand selector')
            # Candidate read latch ignores the paired ALU bus-read operations.
            read_slot = prior
            while program[read_slot]&1:
                read_slot = (read_slot-1)%192
                if read_slot == prior:
                    raise ValueError('no candidate RAM latch load')
            cell = (program[read_slot]>>16)&255
            stores = [s for s in range(192) if program[s]>>24 == cell]
            if len(stores) != 1:
                raise ValueError('deferred cell must have one producer')
            store = stores[0]
            issue = (store-3)%192
            if ((program[issue]>>2)&3 != 0 or
                    coefficients[(issue+1)%192] != 0x1400 or
                    (program[(issue+1)%192]>>5)&3 != 3):
                raise ValueError('deferred producer is not the candidate unity copy')
            deferred.append(dict(voice_zero_based=voice, primary=primary,
                read_slot=read_slot, cell=cell, store=store, input_issue=issue))
            issues.append(issue)
        pairs.append(issues)
    strobes = [s for s in range(192) if program[s]&2]
    result = single_latch_candidates(192,strobes,pairs)
    wrong = [pair.copy() for pair in pairs]
    wrong[13] = wrong[12].copy()
    negative = single_latch_candidates(192,strobes,wrong)
    if result['candidate_delays'] != [0,96] or negative['candidate_delays']:
        raise ValueError('unexpected schedule constraints')
    return dict(scope='static candidate; no measured bus timing or full ISA claim',
        deferred_operations=deferred, input_issue_pairs=pairs,
        constraints=result, duplicate_scratch_negative_control_rejected=True,
        interpretation='Two deferred stereo voices resolve the earlier 22-of-24 single-latch failure. Absolute half-frame phase remains ambiguous.')


if __name__ == '__main__':
    raw = (ROOT/'roms/System/S760224.IMG').read_bytes()
    result = audit(raw)
    result['os_sha256'] = hashlib.sha256(raw).hexdigest()
    result['observer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (ROOT/'docs/condensed/validation/s760-mixer-deferred-voices-2026-10-29.json').write_text(
        json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result['constraints']))
