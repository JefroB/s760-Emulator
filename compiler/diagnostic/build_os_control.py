"""Make a one-label control from the user's working S-760 2.24-family image.

No executable bytes, boot header, offsets, length or terminators are changed.
The expected menu descriptor must be present; unfamiliar layouts are rejected.
"""
from pathlib import Path
import argparse
import hashlib
import json

OFFSET = 0x8D6E6
OLD = b'Performance'
NEW = b'CONTROL OK!'


def build(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if source == output:
        raise ValueError('source and output must differ')
    raw = source.read_bytes()
    if len(raw) != 1474560 or raw[OFFSET-3:OFFSET] != b'\x01\x02\xf0' or raw[OFFSET:OFFSET+12] != OLD+b'\0':
        raise ValueError('expected 2.24-family Mode-menu descriptor not present')
    patched = raw[:OFFSET]+NEW+raw[OFFSET+len(OLD):]
    assert len(OLD) == len(NEW) and len(patched) == len(raw)
    assert patched[:OFFSET] == raw[:OFFSET] and patched[OFFSET+11:] == raw[OFFSET+11:]
    with output.open('xb') as stream:
        stream.write(patched)
    return dict(input=str(source), input_sha256=hashlib.sha256(raw).hexdigest(),
                output=str(output), output_sha256=hashlib.sha256(patched).hexdigest(),
                changed_offsets=[i for i,(a,b) in enumerate(zip(raw,patched)) if a!=b],
                label_offset=OFFSET, old_label=OLD.decode(), new_label=NEW.decode())


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(build(args.input,args.output),indent=2))
