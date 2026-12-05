"""Recording-store positive controls paired with tail probes and resets."""
import struct
from compiler.s760_mixer_control_campaign import experiment as identify


def experiment(raw):
    identify(raw)
    program=struct.unpack_from('<200I',raw,0x4800+0x2a6*1024+8)
    rows=[dict(name='BASELINE',kind='baseline',patches=[])]
    for slot in (2,5,184,192,194,199):
        for dest in (31,32):
            before=program[slot]
            if before>>24!=128:raise ValueError('probe would replace existing store')
            rows.append(dict(name=f'SLOT {slot} REC {"L" if dest==31 else "R"}',
                kind='positive' if slot<192 else 'tail',
                patches=[(slot,before,(before&0xffffff)|(dest<<24))]))
            rows.append(dict(name=f'RESET AFTER {slot} {dest}',kind='baseline',patches=[]))
    for index,row in enumerate(rows):
        row.update(index=index,test=320+5*index,divisor=4,settle_us=3000000)
    return dict(cases=rows,title='S760 TAIL CONTROLS',image_name='S760CTL2.IMG',
                hardware_ready=False)
