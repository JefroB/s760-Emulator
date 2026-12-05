"""Bounded alternate input-control search against pinned original templates."""
import hashlib
import json
from pathlib import Path
import struct
import sys
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from compiler.s760_mixer_schedule_constraints import single_bit_controls

def audit(raw):
    sha = hashlib.sha256(raw).hexdigest()
    if sha != '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd':
        raise ValueError('unidentified OS')
    off = 0x4800+0x2a6*1024
    base = list(struct.unpack_from('<200I',raw,off+8))
    at = 0x4800+0x2be*1024+0x345c
    tags = raw[at:at+96]
    pairs = [(tags[v*4],tags[v*4+2]) for v in range(24)]
    programs = []
    for mode in range(3):
        words = base.copy()
        for tag,word in zip(raw[off+0x4e0:off+0x4e9],
                            struct.unpack_from('<9I',raw,off+0x4ea+36*mode)):
            words[tag] = word
        programs.append(words)
    candidates = single_bit_controls(programs,192,pairs)
    differences = []
    for voice,(left,right) in enumerate(pairs):
        slots = []
        for candidate in candidates:
            events = [i for i,w in enumerate(base[:192])
                      if w & (1 << candidate['bit']) == candidate['value']]
            slots.append(min(events,key=lambda s:(left-s)%192))
        if len(set(slots)) > 1:
            differences.append(dict(voice=voice,left_slot=left,
                                    candidate_slots_at_delay_zero=slots))
    return dict(os_sha256=sha,scope='hypothesis search, not hardware semantics',
        assignment_modes=3,period_assumed=192,bits_searched=list(range(9)),
        candidate_controls=candidates,discriminating_voices=differences,
        limitation='none of the predicted capture slots has been electrically observed')

if __name__ == '__main__':
    print(json.dumps(audit((ROOT/'roms/System/S760224.IMG').read_bytes()),indent=2))
