"""Program-aware offline candidate fed by native MMIO, not original slot tags.

This checks compiled uploads against bounded arithmetic expectations. It does
not replace native PCM or qualify unknown IC30 numeric/electrical semantics.
"""
from fractions import Fraction
from compiler.s760_mixer_execution_candidate import PipelinedOperandCandidate
from compiler.s760_mixer_math import decode


def load_before_enable(rows):
    program={};coefficients={};ram={};pending={};enabled=False
    for row in rows:
        write,address,value,mask=row[:4]
        if write and address==0xc002 and value==0x30:
            enabled=True;break
        if not write or address not in (0xdc00,0xdc02,0xdc06):continue
        if mask!=65535:raise ValueError('partial mixer transaction')
        if address!=0xdc06:pending[address]=value;continue
        if set(pending)!={0xdc00,0xdc02}:raise ValueError('incomplete staging')
        word=pending[0xdc00]|pending[0xdc02]<<16;pending={}
        if value<200:program[value]=word
        elif 0x200<=value<0x2c8:
            if word>65535:raise ValueError('wide coefficient')
            coefficients[value-0x200]=word
        elif 0x400<=value<0x480:
            if word:raise ValueError('nonzero RAM initialization unsupported')
            ram[value-0x400]=0
        else:raise ValueError('unsupported mixer selector')
    if not enabled or pending or len(program)!=200 or len(coefficients)!=200 or len(ram)!=128:
        raise ValueError('incomplete initialized program')
    return [program[i] for i in range(200)],[coefficients[i] for i in range(200)]


def render(program,coefficients,voices,serial=(0,0),frames=12,*,voice_order=None,input_delay=0):
    """Supply an explicit candidate input order; omitted order is synthetic identity.

    Identity is retained for mathematical fixtures, not an established OS channel
    mapping. Original CPU tags constrain a different order under the same model.
    """
    if len(voices)!=24:raise ValueError('24 parallel input samples required')
    if type(input_delay) is not int or not 0<=input_delay<192:
        raise ValueError('input delay must be an explicit slot offset0..191')
    order=tuple(range(24)) if voice_order is None else tuple(voice_order)
    if len(order)!=24 or any(type(v) is not int for v in order) or set(order)!=set(range(24)):
        raise ValueError('explicit 24-voice permutation required')
    strobes=[i for i,w in enumerate(program[:192]) if w&2]
    if len(strobes)!=24:raise ValueError('unsupported voice strobe count')
    event_index={s:i for i,s in enumerate(strobes)}
    prior=min(strobes,key=lambda s:(191-input_delay-s)%192)
    model=PipelinedOperandCandidate();held=voices[order[event_index[prior]]];result=[]
    for frame in range(frames):
        outputs={}
        for slot,word in enumerate(program[:192]):
            event=(slot-input_delay)%192
            if event in event_index:held=voices[order[event_index[event]]]
            # Two analog serial arrivals, separated by the half-frame.
            value=model.step(word,decode(coefficients[slot]),parallel=held,
                             serial_inputs={1:Fraction(serial[0 if slot<96 else 1]),2:0})
            if slot in (190,95,191,96,31,128,32,129,33,97):outputs[slot]=value
        result.append([outputs[s] for s in (190,95,191,96,31,128,32,129,33,97)])
    return result
