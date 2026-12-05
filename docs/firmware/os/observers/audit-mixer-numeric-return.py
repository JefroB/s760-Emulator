"""NUM2 physical paired-tone analysis; rejects the invalid NUM1 stimulus."""
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from compiler.s760_mixer_campaign import decode
from compiler.s760_mixer_math import shelf, response


def analyze(image, package):
    package=Path(package)
    spec=importlib.util.spec_from_file_location('independent_return',package/'audit-mixer-campaign-return.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    audit=module.audit(image,package)
    manifest=json.loads((package/'manifest.json').read_text(encoding='utf-8'))
    if manifest['build_id']!='5fca28affb48ec17340c254921379615':
        raise ValueError('not the corrected NUM2 build; NUM1 stimulus is invalid')
    decoded=decode(image,manifest['build_id'])
    if len(audit['runs'])!=1 or not audit['runs'][0]['complete']:
        raise ValueError('expected one complete NUM2 run')
    cases=audit['runs'][0]['cases']
    if len(cases)!=25 or not all(c['transport_and_preservation_ok'] for c in cases):
        raise ValueError('transport/preservation incomplete')
    # Two separately implemented decoders must agree on every summary and
    # the physical PCM checksum; neither supplies a DSP pass verdict.
    import hashlib,struct
    for c,d in zip(cases,decoded['runs'][0]['cases']):
        pcm=b''.join(struct.pack('<hh',*pair) for pair in d['samples'])
        if c['summary']!=d['summary'] or hashlib.sha256(pcm).hexdigest()!=c['pcm_sha256']:
            raise ValueError('decoder disagreement')
    def amplitude(index,side,tone):
        channel=cases[index]['channels'][side]
        return channel['rms_ac']*math.sqrt(channel['tone_fractions'][tone])
    def ratio(a,b,side,tone):
        return 20*math.log10(amplitude(b,side,tone)/amplitude(a,side,tone))
    flags=[dict(cases=[i+1,i+2],gain_delta_db=[ratio(i,i+1,s,s) for s in (0,1)])
           for i in (9,11,13,15)]
    headroom=[dict(cases=[i+1,i+2],source_peak=4096//divisor,
                  gain_delta_db_by_output_and_tone=[[ratio(i,i+1,s,t) for t in (0,1)] for s in (0,1)])
              for i,divisor in zip((1,3,5,7),(16,8,4,1))]
    eq=[]
    for i,band,gain in ((17,'low',-6),(18,'low',6),(19,'high',-6),(20,'high',6)):
        for side,period in enumerate((32,16)):
            predicted=20*math.log10(abs(response(shelf(band,1000,gain,44100),1/period)))
            measured=ratio(0,i,side,side)
            eq.append(dict(case=i+1,channel=side+1,predicted_db=predicted,
                           measured_db=measured,error_db=measured-predicted))
    repeats=[dict(case=i+1,gain_delta_db=[ratio(0,i,s,s) for s in (0,1)]) for i in range(21,25)]
    return dict(return_audit=audit,flag_pairs=flags,headroom_pairs=headroom,authored_eq=eq,
                baseline_repeats=repeats,max_eq_error_db=max(abs(e['error_db']) for e in eq),
                max_flag_gain_delta_db=max(abs(v) for p in flags for v in p['gain_delta_db']),
                limitations=['No exact accumulator width, rounding, bit7 or overflow mechanism inferred.',
                    'No ADC rail clipping does not rule out upstream analog distortion.',
                    'Bit15 result applies only to these settled coefficient pairs.',
                    'EQ comparison uses fundamental amplitude at two frequencies, not full-band qualification.',
                    'No complete authored program or SDK-default qualification.'])


if __name__=='__main__':
    result=analyze(sys.argv[1],ROOT/'compiler/dist/s760-mixer-numeric2-20261029')
    with Path(sys.argv[2]).open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:result[k] for k in ('max_eq_error_db','max_flag_gain_delta_db')}))
