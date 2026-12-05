"""Assemble an explicit authored schedule; no firmware resources or BSP default.

192 slots are the supported scheduling envelope, not a claimed measured clock
period. CTL2 shows why required stores must not be placed in the uploaded tail.
Opaque controls and tail arithmetic remain explicit caller choices.
"""
import struct
from dataclasses import dataclass
from compiler.s760_mixer_program import Instruction, Operand, Addend
from compiler.s760_mixer_math import decode


@dataclass(frozen=True)
class ProgramImage:
    program: tuple
    coefficients: tuple

    def binary(self):
        return struct.pack('<200I200H',*self.program,*self.coefficients)


def assemble(requirements, *, controls, idle, idle_coefficient, tail):
    """No implicit bit7, serial input, frame-clock or tail instruction choice.

    Requirements use the sparse scheduler's field/coefficient dictionaries.
    All192 control words must be supplied, including otherwise unused slots.
    Tail consists of eight explicit (Instruction, encoded coefficient) pairs.
    """
    if not isinstance(idle,Instruction) or idle.read is not None or idle.write is not None:
        raise ValueError('idle instruction must not access RAM')
    idle.encode();decode(idle_coefficient)
    controls=tuple(controls);tail=tuple(tail)
    if len(controls)!=192 or len(tail)!=8:
        raise ValueError('requires192 active controls and eight explicit tail words')
    if any(type(slot) is not int or not 0<=slot<192 for slot in requirements):
        raise ValueError('required operation outside active scheduling envelope')
    words=[];coefficients=[]
    for slot in range(192):
        fields=dict(vars(idle));fields['controls']=controls[slot]
        demand=dict(requirements.get(slot,{}))
        coefficient=demand.pop('coefficient',idle_coefficient)
        if 'controls' in demand and demand['controls']!=controls[slot]:
            raise ValueError(f'conflicting explicit controls at slot{slot}')
        fields.update(demand)
        try:instruction=Instruction(**fields)
        except TypeError as exc:raise ValueError('unknown instruction field') from exc
        decode(coefficient)
        words.append(instruction.encode());coefficients.append(coefficient)
    for instruction,coefficient in tail:
        if not isinstance(instruction,Instruction) or instruction.read is not None or instruction.write is not None:
            raise ValueError('tail cannot contain required RAM operations')
        decode(coefficient)
        words.append(instruction.encode());coefficients.append(coefficient)
    return ProgramImage(tuple(words),tuple(coefficients))
