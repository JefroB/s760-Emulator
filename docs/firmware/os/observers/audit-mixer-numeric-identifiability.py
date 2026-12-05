"""Can saved gain measurements select a finite-precision policy?

These are competing mathematical filters, not IC30 numeric implementations.
Internal amplitude and quantization locations are not calibrated by MIX1.
"""
import cmath
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from compiler.s760_mixer_math import decode


def quantize(value, fractional_bits, rounding, overflow):
    if fractional_bits not in range(1,32) or rounding not in ('floor','nearest') or overflow not in ('saturate','wrap'):
        raise ValueError('unsupported numerical experiment')
    scale = 1 << fractional_bits
    integer = math.floor(value*scale) if rounding == 'floor' else round(value*scale)
    if overflow == 'saturate':
        integer = max(-scale,min(scale-1,integer))
    else:
        integer = (integer+scale)%(2*scale)-scale
    return integer/scale


def gain(words, period, amplitude, fractional_bits, rounding, overflow='saturate'):
    b0,b1,feedback = map(decode,words)
    xp = yp = 0
    output = 0j
    for n in range(9216):
        x = amplitude*math.cos(2*math.pi*n/period)
        y = quantize(b0*x+b1*xp+feedback*yp,fractional_bits,rounding,overflow)
        if n >= 8192:
            output += y*cmath.exp(-2j*math.pi*n/period)*2/1024
        xp,yp = x,y
    return 20*math.log10(abs(output)/amplitude)


def audit(raw, physical):
    if hashlib.sha256(raw).hexdigest() != '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd':
        raise ValueError('unidentified OS')
    if physical['image_sha256'] != '32e8fa8bc95a9dc913a16dcf5f87a50a8dc483e8ae7376418cdde1870ac8d1e7':
        raise ValueError('unidentified physical return')
    cases = physical['runs'][0]['cases']
    comparisons = []
    for index in range(12,20):
        frequency = 12 if index%4 >= 2 else -12
        gain_db = 12 if index%2 else -12
        address = (0x8000 if index >= 16 else 0x8ea6)+150*(frequency+12)+6*(gain_db+12)
        words = struct.unpack_from('<3H',raw,0x4800+0x2af*1024+(address&0x3fff))
        for channel,period in enumerate((32,16)):
            actual,base = cases[index]['channels'][channel],cases[0]['channels'][channel]
            measured = 20*math.log10(actual['rms_ac']/base['rms_ac']*math.sqrt(
                actual['tone_fractions'][channel]/base['tone_fractions'][channel]))
            predictions = {}
            for bits in (15,23):
                for rounding in ('floor','nearest'):
                    # One possible internal level, explicitly not an inferred one.
                    predictions[f'q{bits}_{rounding}'] = gain(words,period,1/32,bits,rounding)
            comparisons.append(dict(case=index+1,channel=channel+1,measured_db=measured,
                predictions_db=predictions))
    policies = {policy: max(abs(c['predictions_db'][policy]-c['measured_db']) for c in comparisons)
                for policy in comparisons[0]['predictions_db']}
    return dict(scope='identifiability experiment only; not a recovered numeric contract',
        assumed_input_amplitude=1/32,quantization_location='each first-order filter output/state',
        max_error_db_by_policy=policies,
        policies_within_existing_point_one_db_gate=[p for p,e in policies.items() if e < .1],
        all_physical_cases_unclipped=all(ch['clipped']==0 for c in cases for ch in c['channels']),
        comparisons=comparisons,
        conclusion='Agreement cannot select IC30 width, rounding location, rounding rule or overflow. The absolute internal amplitude is uncalibrated.')


if __name__ == '__main__':
    raw = (ROOT/'roms/System/S760224.IMG').read_bytes()
    physical = json.loads((ROOT/'docs/condensed/validation/s760-mixer-campaign-physical-2026-10-29.json').read_text(encoding='utf-8'))
    result = audit(raw,physical)
    result['os_sha256'] = hashlib.sha256(raw).hexdigest()
    result['observer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (ROOT/'docs/condensed/validation/s760-mixer-numeric-identifiability-2026-10-29.json').write_text(
        json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result['max_error_db_by_policy']))
