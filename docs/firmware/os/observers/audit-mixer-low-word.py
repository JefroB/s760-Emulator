"""Independent static low-word observations; no instruction semantics asserted."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

def audit(raw):
    digest = hashlib.sha256(raw).hexdigest()
    if digest != "3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd":
        raise ValueError("unrecognized original OS")
    def offset(page, address):
        return 0x4800 + page * 1024 + (address & 0x3fff)
    words = struct.unpack_from("<200I", raw, offset(0x2a6, 0x8008))
    at = offset(0x2be, 0xb45c)
    routing = raw[at:at+96]
    fields = [(w >> 14) & 3 for w in words[:192]]
    starts = [39,48,57,66,75,84,98,107,10,19]
    return dict(source_sha256=digest, evidence="static bytes only",
        circular_periods=[n for n in range(1,193)
            if all(fields[i] == fields[(i+n)%192] for i in range(192))],
        bit7_clear_active_slots=[i for i,w in enumerate(words[:192]) if not w & 128],
        tail_bit7=[bool(w & 128) for w in words[192:]],
        bit1_positions=[i for i,w in enumerate(words) if w & 2],
        routing_primary_x_candidates=sorted({(words[routing[i]] >> 2) & 7 for i in range(0,96,2)}),
        eq_low9=[[w & 511 for w in words[s:s+9]] for s in starts],
        eq_low9_without_bit1=[[w & 509 for w in words[s:s+9]] for s in starts],
        serial_candidate_fields=[[i,(w >> 9)&3] for i,w in enumerate(words) if (w>>9)&3])

if __name__ == "__main__":
    print(json.dumps(audit((ROOT/"roms/System/S760224.IMG").read_bytes()), indent=2))
