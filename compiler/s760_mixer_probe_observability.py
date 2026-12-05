"""Conditional probe predictions, never a hardware frame-period verdict."""
import math
import struct
from compiler.s760_mixer_control_campaign import experiment
from compiler.s760_mixer_execution_candidate import PipelinedOperandCandidate
from compiler.s760_mixer_math import decode


def analyze(raw, plan=None):
    identified=experiment(raw)  # pins original bytes
    plan=identified if plan is None else plan
    offset=0x4800+0x2a6*1024
    original=list(struct.unpack_from('<200I',raw,offset+8))
    coefficients=[float(decode(v)) for v in struct.unpack_from('<200H',raw,offset+0x328)]

    def run(program,period):
        model=PipelinedOperandCandidate()
        captured=[[],[]]
        for frame in range(384):
            # Explicit synthetic ingress; not a model of ADC or IC29 timing.
            inputs={1:math.sin(2*math.pi*frame/32)/4,
                    2:math.sin(2*math.pi*frame/16)/4}
            for slot in range(period):
                value=model.step(program[slot],coefficients[slot],parallel=0,
                                 serial_inputs=inputs)
                if frame>=128 and slot in (33,97):
                    captured[0 if slot==33 else 1].append(value)
        return captured

    baselines={period:run(original,period) for period in (192,200)}
    rows=[]
    for case in plan['cases']:
        if case['kind'] not in ('tail','positive'):continue
        program=original.copy()
        slot,before,after=case['patches'][0]
        program[slot]=after
        destination=after>>24
        consumer=30 if destination==31 else 94
        # Walk across wrap, excluding the probe itself and the consumer.
        intervening=(list(range(slot+1,consumer)) if slot<consumer else
                     list(range(slot+1,200))+list(range(consumer)))
        overwrites=[s for s in intervening if original[s]>>24==destination]
        predictions={}
        for period in (192,200):
            samples=run(program,period)
            predictions[str(period)]=[
                math.sqrt(sum((a-b)**2 for a,b in zip(channel,reference))/len(channel))
                for channel,reference in zip(samples,baselines[period])]
        rows.append(dict(case=case['index'],slot=slot,destination=destination,
                         consumer=consumer,intervening_overwrites=overwrites,
                         capture_difference_rms=predictions))
    return dict(probes=rows,hardware_period_qualified=False,
                assumptions=['candidate operand/store timing',
                             'recording observations at slots33 and97',
                             'explicit synthetic serial ingress; parallel bus zero',
                             'unbounded floating arithmetic; no silicon precision claim'])
