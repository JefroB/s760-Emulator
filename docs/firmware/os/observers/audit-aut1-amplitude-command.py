"""Audit the bounded command omission without assuming command semantics."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from decompiler.analyze_firmware_routines import analyze, write_views


def main():
    manifest = ROOT / 'scripts/firmware_manifests/os_amplitude_command_window.json'
    firmware = ROOT / 'roms/System/S760224.IMG'
    baseline = ROOT / 'compiler/dist/s760-input4-20261028/build/board-events.json'
    bus = ROOT / 'compiler/dist/s760-authored-audio-20261030/native-normal-True/audio-bus.json'
    result = analyze(firmware.read_bytes(), json.loads(manifest.read_text()))
    region = result['regions'][0]
    assert not region['warnings'] and not region['undecoded_ranges']
    instructions = {i['pc']: i for i in region['instructions']}
    # Independently pinned original bytes, including command restore immediate.
    for pc, expected in {0x85ba:'c30118d05e', 0x85d2:'effcc0',
                         0x85d5:'efeac0', 0x85e0:'a11b005e',
                         0x85e4:'c30118d05e', 0x85e9:'f0'}.items():
        assert instructions[pc]['bytes'] == expected
    original = json.loads(baseline.read_text())['note']
    commands = [r for r in original if r['kind']=='W' and r['physical']=='101018']
    assert any(r['fetch']=='002D' and r['pc']=='85BF' and r['data']=='000E' for r in commands)
    assert any(r['fetch']=='002D' and r['pc']=='85E9' and r['data']=='001B' for r in commands)
    actual = json.loads(bus.read_text())
    values = [r[2] for r in actual if r[:2]==[1,0xd018]]
    assert values == [0x19], values
    out = ROOT / 'temp/work/aut1-amplitude-command-audit'
    write_views(result, out)
    report = dict(task='25.3.5.6', bug='BUG-305',
        finding='AUT1 omits observed amplitude command bracketing; causal hardware test pending',
        original_command_pair=['000E','001B'], authored_commands=['0019'],
        instruction_starts=['002D:85BA','002D:85E4'],
        trace_post_store_pcs=['002D:85BF','002D:85E9'],
        warnings=0, undecoded_ranges=0,
        hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (manifest,firmware,baseline,bus)},
        limits=['No silicon command interpretation', 'No physical fix qualification',
                'No SDK default or disk change', 'Cross-window calls remain context-dependent'])
    (out/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
