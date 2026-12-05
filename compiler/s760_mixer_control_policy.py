"""Explicit experimental binding of authored dataflow to the observed I/O grid.

No policy is selected implicitly by the SDK. CTL1 constrains only its tested
bit7 mutations, not every instruction in a relocated authored schedule.
"""
from compiler.s760_mixer_io_candidate import control_pattern, PATTERN_MASK


def bind(requirements, *, bit7, serial_inputs):
    """Return copied requirements and192 controls, rejecting conflicting owners.

    bit7 is a full192-boolean policy. serial_inputs maps issue slots to explicit
    selector1/2. Electrical pin meaning remains a qualification requirement.
    """
    bit7=tuple(bit7)
    if len(bit7)!=192 or any(type(v) is not bool for v in bit7):
        raise ValueError('supply192 explicit boolean bit7 choices')
    for slot,selector in serial_inputs.items():
        if type(slot) is not int or not 0<=slot<192 or type(selector) is not int or selector not in (1,2):
            raise ValueError('invalid serial issue slot or selector')
    controls=[p|(128 if bit7[s] else 0)|(16 if s in serial_inputs else 0)
              for s,p in enumerate(control_pattern())]
    result={}
    for slot,demand in requirements.items():
        if type(slot) is not int or not 0<=slot<192:
            raise ValueError('dataflow outside active envelope')
        row=dict(demand)
        if 'controls' in row:
            local=row['controls']
            if type(local) is not int or local&~0x90 or local!=(controls[slot]&0x90):
                raise ValueError('local controls conflict with explicit policy')
        row['controls']=controls[slot]
        if slot in serial_inputs:
            if row.get('operand')!=serial_inputs[slot]:
                raise ValueError('serial selector disagrees with dataflow')
        result[slot]=row
    if not set(serial_inputs)<=set(result):
        raise ValueError('serial issue lacks an authored operation')
    assert all((c&PATTERN_MASK)==p for c,p in zip(controls,control_pattern()))
    return result,tuple(controls)
