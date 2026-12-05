"""Bounded instruction execution versus saved physical EQ measurements.

No emulator qualification: parallel I/O and fixed-point arithmetic are absent.
The monitor counterexample deliberately records the candidate's current limit.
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
from compiler.s760_mixer_execution_candidate import Candidate
from compiler.s760_mixer_math import decode

OS_SHA = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'
RETURN_SHA = '32e8fa8bc95a9dc913a16dcf5f87a50a8dc483e8ae7376418cdde1870ac8d1e7'


def audit(raw, physical):
    if hashlib.sha256(raw).hexdigest() != OS_SHA:
        raise ValueError('unidentified OS')
    if physical['image_sha256'] != RETURN_SHA:
        raise ValueError('unidentified physical return')
    base = 0x4800 + 0x2a6*1024
    program = list(struct.unpack_from('<200I', raw, base+8))
    original = list(map(decode, struct.unpack_from('<200H', raw, base+0x328)))
    cases = physical['runs'][0]['cases']
    comparisons = []
    for index in range(12,20):
        high = index >= 16
        frequency = 12 if index % 4 >= 2 else -12
        gain = 12 if index % 2 else -12
        address = (0x8000 if high else 0x8ea6) + 150*(frequency+12) + 6*(gain+12)
        words = struct.unpack_from('<3H', raw, 0x4800+0x2af*1024+(address & 0x3fff))
        for channel, period in enumerate((32,16)):
            start = (39,48)[channel]
            coeff = original.copy()
            # The other shelf is explicitly neutral; do not depend on reset data.
            for offsets, values in (([4,2,0], words if high else (0x1400,0,0)),
                                    ([6,1,3], words if not high else (0x1400,0,0))):
                for offset, word in zip(offsets, values):
                    coeff[start+offset] = decode(word)
            source = (program[start+3] >> 16) & 255
            output = (program[start+8] >> 24) & 255
            model = Candidate()
            fundamental = 0j
            # Long settling accommodates the lowest-frequency saved filter.
            for n in range(9216):
                model.ram[source] = math.cos(2*math.pi*n/period)
                for t in range(start-3,start+9):
                    model.step(program[t], coeff[t])
                if n >= 8192:
                    fundamental += model.ram[output]*cmath.exp(-2j*math.pi*n/period)*2/1024
            predicted_db = 20*math.log10(abs(fundamental))
            actual, baseline = cases[index]['channels'][channel], cases[0]['channels'][channel]
            ratio = actual['rms_ac']/baseline['rms_ac']*math.sqrt(
                actual['tone_fractions'][channel]/baseline['tone_fractions'][channel])
            measured_db = 20*math.log10(ratio)
            comparisons.append(dict(case=index+1, channel=channel+1,
                predicted_db=predicted_db, measured_db=measured_db,
                error_db=predicted_db-measured_db))
    max_error = max(abs(c['error_db']) for c in comparisons)
    if max_error > .1:
        raise ValueError(f'instruction EQ versus physical gain error {max_error}')
    monitor = []
    for level in (0,.5,1):
        coeff = original.copy()
        coeff[118] = coeff[122] = level
        model = Candidate({0x64:1,0x67:2,0x7c:3,0x7f:4,0x5f:5,0x61:6})
        for t in range(113,125):
            model.step(program[t], coeff[t], parallel=0)
        monitor.append(dict(level=level, record=[model.ram[0x1f],model.ram[0x20]],
                            main=[model.ram[0x21],model.ram[0x22]]))
    return dict(os_sha256=OS_SHA, physical_image_sha256=RETURN_SHA,
        scope='bounded EQ instruction candidate versus prior physical gains; not whole-frame qualification',
        comparisons=comparisons, max_gain_error_db=max_error,
        monitor_counterexample=monitor,
        unresolved='With voices absent, monitor coefficients have no effect despite nonzero input states. Bit 0 as parallel-input selection is insufficient outside the tested EQ/voice slices.')


if __name__ == '__main__':
    result = audit((ROOT/'roms/System/S760224.IMG').read_bytes(), json.loads(
        (ROOT/'docs/condensed/validation/s760-mixer-campaign-physical-2026-10-29.json').read_text(encoding='utf-8')))
    result['source_sha256'] = {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        for name in ('compiler/s760_mixer_execution_candidate.py',
                     'docs/firmware/os/observers/audit-mixer-execution-candidate.py')}
    output = ROOT/'docs/condensed/validation/s760-mixer-execution-physical-comparison-2026-10-29.json'
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(comparisons=len(result['comparisons']), max_error_db=result['max_gain_error_db'],
                         monitor=result['monitor_counterexample'])))
