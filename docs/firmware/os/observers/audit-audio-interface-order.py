"""Compare OS channel identities with the authored synthetic input ordering.

The event/latch and timing interpretation remains conditional, not silicon ISA.
"""
import hashlib
import json
import runpy
import struct
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from compiler.s760_authored_mixer import generate
from compiler.s760_mixer_bus_replay import render
from compiler.s760_mixer_voice_order import derive,consumer_order
from decompiler.analyze_firmware_routines import analyze


def main():
    firmware=ROOT/'roms/System/S760224.IMG';raw=firmware.read_bytes()
    deferred=Path(__file__).with_name('audit-mixer-deferred-voices.py')
    witness=runpy.run_path(str(deferred))['audit'](raw)
    manifest=ROOT/'scripts/firmware_manifests/os_audio_interface_research.json'
    analysis=analyze(raw,json.loads(manifest.read_text()))
    routing=analysis['regions'][0];instructions={i['pc']:i for i in routing['instructions']}
    anchors={0xaf69:'a15cb45e',0xaf6d:'a0865c',0xaf70:'09015c',
             0xb015:'ac8460',0xb01d:'a1bcb45e',0xb02b:'a1d4b45e'}
    for pc,expected in anchors.items():assert instructions[pc]['bytes']==expected,(hex(pc),instructions[pc])
    program=struct.unpack_from('<200I',raw,0x4800+0x2a6*1024+8)
    strobes=[s for s in range(192) if program[s]&2]
    image,parameters=generate(bit7=[True]*192,routing='main')
    coeff=list(image.coefficients);voices=[0]*24;voices[1]=.125;voices[13]=.0625
    coeff[parameters['voices'][1]['left_gain']]=0x7ff
    coeff[parameters['voices'][13]['right_gain']]=0x7ff
    identity=render(image.program,coeff,voices)[-1]
    assert identity[:2]==[.125*2047/2048,.0625*2047/2048]
    alternatives=[]
    for delay in witness['constraints']['candidate_delays']:
        order=derive(192,strobes,witness['input_issue_pairs'],delay)
        output=render(image.program,coeff,voices,voice_order=order['ordinal_to_channel'],input_delay=delay)[-1]
        assert set(order['channel_to_ordinal'][ch] for ch in (1,13))=={5,17}
        assert output==[0]*10
        alternatives.append(dict(order,authored_output=output,
            consumer_visible_order=consumer_order(192,strobes,order),matching_delay_applied=True))
    assert alternatives[0]['consumer_visible_order']==alternatives[1]['consumer_visible_order']
    bound,bindings=generate(bit7=[True]*192,routing='main',voice_order=alternatives[0]['consumer_visible_order'])
    assert bound.binary()==image.binary()
    checked=0
    for channel in range(24):
        values=[0]*24;sample=-.0625 if channel%2==0 else .03125;values[channel]=sample
        gains=list(bound.coefficients);left=channel%2==0;row=bindings['voices'][channel]
        gains[row['left_gain' if left else 'right_gain']]=0x7ff
        expected=([sample*2047/2048,0] if left else [0,sample*2047/2048])+[0]*8
        for phase in alternatives:
            assert render(bound.program,gains,values,frames=5,voice_order=phase['ordinal_to_channel'],input_delay=phase['delay'])[-1]==expected
            checked+=1
    report=dict(task='25.3.5.6',bug='BUG-305',
        finding='Both phase descriptions normalize to one consumer-visible order differing from authored identity',
        supersedes='2026-10-30 comparison rotated labels without applying the matching96-slot delay; corrected here',
        explicit_binding_probes=checked,program_and_initial_coefficients_unchanged=True,
        binding_silicon_qualified=False,
        original_model_scope=witness['scope'],synthetic_identity_output=identity,
        alternatives=alternatives,
        decoded_regions=[dict(name=r['name'],instructions=len(r['instructions']),
            warnings=len(r['warnings']),unresolved_edges=sum(not e['resolved'] for e in r['edges']))
            for r in analysis['regions']],
        assumptions=['192-slot envelope','bit1 events are candidate input boundaries',
                     'prior-slot operand selection and deferred scratch paths',
                     'channel identities follow CPU routing/pan table indexing'],
        limits=['Not measured IC29 bus timing','Not proof of a sole physical failure cause',
                'No hardware image or SDK default changed','Coefficient/low-word delivery and other control semantics still open'],
        hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (firmware,manifest,deferred,Path(__file__).resolve(),
                    ROOT/'compiler/s760_mixer_voice_order.py',ROOT/'compiler/s760_mixer_bus_replay.py')})
    output=ROOT/'docs/condensed/validation/s760-audio-interface-order-2026-10-31.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
