"""Owned diagnostic disk layout and strict, read-only journal extraction.

This format is independent of the Roland filesystem. Preparing an image requires
the authored linker map; it never modifies an input image or reuses an output.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import zlib

SECTOR = 512
SECTORS = 2880
DESCRIPTOR = 2052
LOG_START, LOG_END = 2053, 2848
SCRATCH_START, SCRATCH_END = 2848, 2880
PAYLOAD = 466


def crc_sector(data):
    return struct.pack('<I', zlib.crc32(data[:508]))


def prepare(image, link_map, output, build_id):
    image, output = Path(image), Path(output)
    raw = image.read_bytes()
    manifest = json.loads(Path(link_map).read_text(encoding='utf-8'))
    if len(raw) != SECTORS * SECTOR or len(build_id) != 16:
        raise ValueError('expected 1.44MB authored image and 16-byte build ID')
    sections = manifest.get('sections', [])
    if not sections:
        raise ValueError('missing authored section map')
    for section in sections:
        count = section['initialized']
        offset = section['file_offset']
        if count and (offset is None or offset < 0 or offset + count > DESCRIPTOR * SECTOR):
            raise ValueError('program overlaps diagnostic owned sectors')
    if any(raw[DESCRIPTOR * SECTOR:]):
        raise ValueError('diagnostic tail is not empty; refusing replacement')
    header = bytearray(SECTOR)
    header[:8] = b'S76DIAG1'
    struct.pack_into('<6H', header, 8, 1, 18, LOG_START, LOG_END, SCRATCH_START, SCRATCH_END)
    header[20:36] = build_id
    header[36:68] = hashlib.sha256(raw[:DESCRIPTOR * SECTOR]).digest()
    header[508:] = crc_sector(header)
    with output.open('xb') as stream:
        stream.write(raw[:DESCRIPTOR * SECTOR] + header + raw[(DESCRIPTOR + 1) * SECTOR:])
    return output


def extract(image):
    raw = Path(image).read_bytes()
    if len(raw) != SECTORS * SECTOR:
        raise ValueError('incorrect disk geometry')
    h = raw[DESCRIPTOR * SECTOR:(DESCRIPTOR + 1) * SECTOR]
    if (h[:8] != b'S76DIAG1' or h[508:] != crc_sector(h)
            or struct.unpack_from('<6H', h, 8) != (1, 18, LOG_START, LOG_END, SCRATCH_START, SCRATCH_END)
            or any(h[68:508])):
        raise ValueError('invalid diagnostic descriptor')
    if hashlib.sha256(raw[:DESCRIPTOR * SECTOR]).digest() != h[36:68]:
        raise ValueError('immutable program region changed')
    records, problems, attempts = [], [], {}
    occupied = 0
    gap = False
    for lba in range(LOG_START, LOG_END):
        b = raw[lba * SECTOR:(lba + 1) * SECTOR]
        if not any(b):
            gap = True
            continue
        occupied += 1
        seq, run, test, attempt = struct.unpack_from('<IIHH', b, 8)
        phase, automatic, operator, version = b[20:24]
        size = struct.unpack_from('<H', b, 24)[0]
        if (gap or b[:8] != b'S76LOG1\0' or b[508:] != crc_sector(b)
                or b[26:42] != h[20:36] or version != 1 or seq != lba - LOG_START + 1
                or not run or not test or not attempt or phase not in (1, 2)
                or automatic not in range(5) or operator not in range(5)
                or size > PAYLOAD or any(b[42 + size:508])):
            problems.append({'sector': lba, 'error': 'invalid or discontinuous record'})
            gap = True
            continue
        key = (run, test, attempt)
        record = dict(sector=lba, sequence=seq, run=run, test=test, attempt=attempt,
                      phase=phase, automatic=automatic, operator=operator,
                      payload_hex=b[42:42 + size].hex())
        records.append(record)
        if phase == 1:
            if key in attempts or automatic or operator:
                problems.append({'sector': lba, 'error': 'invalid or duplicate start'})
            else:
                attempts[key] = dict(run=run, test=test, attempt=attempt, status='unfinished')
        elif key not in attempts or attempts[key]['status'] != 'unfinished':
            problems.append({'sector': lba, 'error': 'completion without unique start'})
        else:
            # 0=not applicable, 1=pass, 2=fail, 3=not tested, 4=retry.
            status = ('fail' if 2 in (automatic, operator) else
                      'retry' if 4 in (automatic, operator) else
                      'not-tested' if 3 in (automatic, operator) or not (automatic or operator) else 'pass')
            attempts[key]['status'] = status
    return dict(format_version=1, image_sha256=hashlib.sha256(raw).hexdigest(),
                build_id=h[20:36].hex(), program_sha256=h[36:68].hex(),
                valid=not problems, records=records, problems=problems,
                attempts=list(attempts.values()), free_sectors=LOG_END-LOG_START-occupied,
                appendable=not problems and LOG_END-LOG_START-occupied>=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--json', type=Path, required=True)
    args = parser.parse_args()
    report = extract(args.image)
    with args.json.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    for attempt in report['attempts']:
        print('Run {run}, test {test}, attempt {attempt}: {status}'.format(**attempt))
    for problem in report['problems']:
        print('Sector {sector}: {error}'.format(**problem))
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
