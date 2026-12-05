"""Compare an arithmetic hypothesis with pinned firmware and physical tones.

Exports relationships and errors, never proprietary coefficient arrays.
Run from repository root with python -m via runpy, or directly.
"""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from compiler.s760_mixer_math import decode, response

OS_SHA = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
RETURN_SHA = '32e8fa8bc95a9dc913a16dcf5f87a50a8dc483e8ae7376418cdde1870ac8d1e7'


def audit(raw, physical):
    if hashlib.sha256(raw).hexdigest() != OS_SHA:
        raise ValueError('unidentified OS')
    if physical['image_sha256'] != RETURN_SHA:
        raise ValueError('unidentified physical measurements')
    def words(page, address, count):
        offset = 0x4800 + page * 1024 + (address & 0x3fff)
        return struct.unpack('<' + 'H' * count, raw[offset:offset + count * 2])
    tables = []
    for page, base in ((0x2af, 0x8000), (0x2af, 0x8ea6),
                       (0x2a6, 0x85fa), (0x2a6, 0x94a0),
                       (0x2af, 0x9d4c), (0x2af, 0xabf2)):
        values = words(page, base, 1875)
        if any(v & 0xc000 != 0x8000 for v in values):
            raise ValueError('unexpected table flag bits')
        triples = [values[i:i + 3] for i in range(0, 1875, 3)]
        max_pole = max(abs(decode(v[2])) for v in triples)
        neutral_residue = max(abs(decode(triples[f*25+12][1]) +
                                  decode(triples[f*25+12][2])) for f in range(25))
        if max_pole >= 1 or neutral_residue > 1/2048:
            raise ValueError('unstable or nonneutral table')
        if any(decode(triples[f*25+12][0]) != 1 for f in range(25)):
            raise ValueError('neutral feedforward differs from unity')
        tables.append(dict(page=f'{page:04X}', base=f'{base:04X}', sections=625,
                           max_abs_pole=max_pole, neutral_residue=neutral_residue))
    cases = physical['runs'][0]['cases']
    comparisons = []
    for index in range(12, 20):
        high = index >= 16
        frequency = 12 if index % 4 >= 2 else -12
        gain = 12 if index % 2 else -12
        base = 0x8000 if high else 0x8ea6
        triple = words(0x2af, base + 150*(frequency+12) + 6*(gain+12), 3)
        for channel, period in enumerate((32, 16)):
            actual = cases[index]['channels'][channel]
            baseline = cases[0]['channels'][channel]
            # Isolate the expected fundamental, excluding measured hum/noise.
            ratio = actual['rms_ac'] / baseline['rms_ac'] * math.sqrt(
                actual['tone_fractions'][channel] / baseline['tone_fractions'][channel])
            measured_db = 20*math.log10(ratio)
            predicted_db = 20*math.log10(abs(response(triple, 1/period)))
            comparisons.append(dict(case=index+1, channel=channel+1,
                measured_db=measured_db, predicted_db=predicted_db,
                error_db=measured_db-predicted_db))
    max_error = max(abs(x['error_db']) for x in comparisons)
    if max_error > .1:
        raise ValueError(f'physical tone prediction error {max_error}')
    booster = [decode(v) for v in words(0x2a6, 0x84c0, 4)]
    if booster != [1, 2, 4, 8]:
        raise ValueError('booster ratios disagree')
    return dict(os_sha256=OS_SHA, physical_image_sha256=RETURN_SHA,
                scope='bounded numeric interpretation, not DSP ISA or fixed-point execution',
                tables=tables, sections=3750, coefficient_words=11250,
                neutral_sections=150, booster_relative_gains=booster,
                tone_comparisons=comparisons, max_tone_error_db=max_error,
                unresolved=['bit15 operation meaning', 'bit14', 'instruction fields',
                            'rounding/saturation', 'pipeline/state',
                            'generated shelf hardware qualification'])


if __name__ == '__main__':
    result = audit((ROOT/'roms/System/S760224.IMG').read_bytes(), json.loads(
        (ROOT/'docs/condensed/validation/s760-mixer-campaign-physical-2026-10-29.json').read_text()))
    print(json.dumps(result, indent=2))
