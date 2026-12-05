"""Bounded instruction experiment manifest; not yet a hardware image builder.

Tail probes redirect a single retirement to a recording buffer, never a DAC
buffer or control register. Readback/restoration preflight is still required.
"""
import hashlib
import struct

OS_SHA256 = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'


def experiment(raw):
    if hashlib.sha256(raw).hexdigest() != OS_SHA256:
        raise ValueError('control experiment requires pinned original OS')
    program=struct.unpack_from('<200I',raw,0x4800+0x2a6*1024+8)
    rows=[dict(name='BASELINE',kind='baseline',divisor=4,patches=[])]
    for divisor in (16,4):
        for offset in (1,2,3,4):
            patches=[]
            for start in (39,48,57,66,75,84,98,107):
                slot=start+offset
                assert not program[slot]&0x80
                patches.append((slot,program[slot],program[slot]|0x80))
            rows.append(dict(name=f'EQ BIT7 O{offset} D{divisor}',kind='bit7',
                             divisor=divisor,patches=patches))
    for slot in range(192,200):
        rows.append(dict(name=f'TAIL {slot} REC L',kind='tail',divisor=4,
            patches=[(slot,program[slot],(program[slot]&0x00ffffff)|(31<<24))]))
    rows.append(dict(name='TAIL 199 REC R',kind='tail',divisor=4,
        patches=[(199,program[199],(program[199]&0x00ffffff)|(32<<24))]))
    rows += [dict(name=f'RESTORE BASE {i}',kind='baseline',divisor=4,patches=[])
             for i in range(7)]
    for index,row in enumerate(rows):
        row.update(index=index,test=320+5*index,settle_us=3000000)
    return dict(cases=rows,hardware_ready=False,
        required_checks=['compiled target instruction writes match manifest',
                         'baseline reupload covers all200 program/coefficient words',
                         'original low-word restoration evidence or explicit limitation',
                         'native journal, cancellation and restore-failure controls',
                         'physical PCM return and paired baseline analysis'])


def audit_patch_transactions(plan, transactions):
    """Check decoded *actual* PRAM commits, including their preserved fields.

    The capture decoder must supply the selected pre-write word and committed
    word, not merely the requested write values. Baseline initialization is
    audited separately; these are only the experiment's mutation transactions.
    """
    expected = {(row['index'], slot): (before, after)
                for row in plan['cases'] for slot, before, after in row['patches']}
    seen = set()
    for tx in transactions:
        key = (tx['case'], tx['slot'])
        if key not in expected or key in seen:
            raise ValueError('unexpected or duplicate program mutation')
        before, after = expected[key]
        if (tx['before'], tx['after']) != (before, after):
            raise ValueError('program mutation differs from pinned manifest')
        if not tx['interrupts_masked']:
            raise ValueError('unprotected staging transaction')
        seen.add(key)
    if seen != set(expected):
        raise ValueError('missing program mutation')
    return dict(commits=len(seen), hardware_semantics_qualified=False,
                restoration_qualified=False)


def validate_baseline(raw, profile):
    """Require complete baseline uploads, not just matching high halves."""
    experiment(raw)  # identity guard
    low = high = None
    program, coefficients = {}, {}
    for row in profile['initial']:
        if row['kind'] != 'W':
            continue
        address, value = int(row['physical'], 16), int(row['data'], 16)
        if address in (0x101c00, 0x101c02, 0x101c06) and int(row['mask'],16) != 65535:
            raise ValueError('partial baseline staging write')
        if address == 0x101c00: low = value
        elif address == 0x101c02: high = value
        elif address == 0x101c06 and (value < 200 or 512 <= value < 712):
            if low is None or high is None:
                raise ValueError('incomplete baseline staging')
            if value < 200: program[value] = low | (high << 16)
            else: coefficients[value-512] = low
    reference = struct.unpack_from('<200I', raw, 0x4800+0x2a6*1024+8)
    if program != dict(enumerate(reference)) or set(coefficients) != set(range(200)):
        raise ValueError('baseline must restore all 200 program and coefficient words')


def build(work, runtime, profile, fault=None, *, plan=None):
    from compiler import s760_mixer_campaign as campaign
    raw=(campaign.ROOT/'roms/System/S760224.IMG').read_bytes()
    validate_baseline(raw,profile)
    plan=experiment(raw) if plan is None else dict(plan)
    functions=['''static void instruction(unsigned slot,unsigned low,unsigned highword){
 uint32_t irq=__s760_irq_save();
 __s760_bsp_write16(0xdc00,low);__s760_bsp_write16(0xdc02,highword);
 __s760_bsp_write16(0xdc06,slot);__s760_irq_restore(irq);
 expected[slot]=highword;
}''']
    for row in plan['cases']:
        functions.append(f'static void setting_{row["index"]}(void){{'+''.join(
            f'instruction({slot},{after&65535},{after>>16});'
            for slot,before,after in row['patches'])+'}')
    functions.append('static int source_divisor(void){switch(campaign_case){'+''.join(
        f'case {r["index"]}:return {r["divisor"]};' for r in plan['cases'])+'}return 4;}')
    functions.append('void campaign_setting(void){switch(campaign_case){'+''.join(
        f'case {r["index"]}:setting_{r["index"]}();break;' for r in plan['cases'])+'}}')
    plan.update(controls='\n'.join(functions))
    plan.setdefault('title','S760 CONTROL CAMPAIGN')
    plan.setdefault('image_name','S760CTL1.IMG')
    return campaign.build(work,runtime,profile,fault,experiment=plan)
