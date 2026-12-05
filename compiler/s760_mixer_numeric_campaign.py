"""Batched coefficient experiments; never changes IC30 instruction words."""
from compiler.s760_mixer_math import encode, shelf
from compiler import s760_mixer_campaign as campaign


def cases():
    rows=[dict(name='BASELINE',kind='baseline',divisor=4)]
    for divisor in (16,8,4,1):
        for gain in (1,8):
            rows.append(dict(name=f'HEAD D{divisor} G{gain}',kind='headroom',
                             divisor=divisor,gain=gain,output_gain=1/gain))
    for band in ('low','high'):
        for gain in (0,6):
            for marked in (False,True):
                rows.append(dict(name=f'{band.upper()} G{gain} FLAG {int(marked)}',
                    kind='flag',band=band,gain_db=gain,marked=marked,divisor=4))
    for band in ('low','high'):
        for gain in (-6,6):
            rows.append(dict(name=f'AUTH {band.upper()} {gain:+d}',kind='authored',
                band=band,gain_db=gain,marked=True,divisor=4))
    rows += [dict(name=f'RESET REPEAT {i}',kind='baseline',divisor=4) for i in range(4)]
    for i,row in enumerate(rows):
        row.update(index=i,test=320+5*i,settle_us=3000000,gate='25.3.5.6.3',
                   evidence='paired raw PCM; no fixed-point or authored-program qualification')
    return rows


def experiment():
    rows=cases()
    functions=[]
    for row in rows:
        writes=[]
        if row['kind']=='headroom':
            # Both sides of the two established playback voices. Compensate at
            # the final booster, leaving ADC input level nominally unchanged.
            writes += [(t,encode(row['gain'])) for t in (46,47,172,173)]
            writes += [(t,encode(row['output_gain'])) for t in (188,93,189,94,29,126,30,127)]
        if row['kind'] in ('flag','authored'):
            values=shelf(row['band'],1000,row['gain_db'],44100)
            if not row['marked']:values=tuple(v&0x7fff for v in values)
            for start in (39,48,57,66,75,84,98,107):
                offsets=(6,1,3) if row['band']=='low' else (4,2,0)
                writes += [(start+offset,value) for offset,value in zip(offsets,values)]
        row['coefficient_writes']=writes
        functions.append(f'static void setting_{row["index"]}(void){{'+
                         ''.join(f'coef({tag},{value});' for tag,value in writes)+'}')
    functions.append('static int source_divisor(void){switch(campaign_case){'+
        ''.join(f'case {r["index"]}:return {r["divisor"]};' for r in rows)+'}return 4;}')
    functions.append('void campaign_setting(void){switch(campaign_case){'+
        ''.join(f'case {r["index"]}:setting_{r["index"]}();break;' for r in rows)+'}}')
    return dict(cases=rows,controls='\n'.join(functions),title='S760 NUMERIC CAMPAIGN',image_name='S760NUM2.IMG')


def build(work,runtime,profile,fault=None):
    return campaign.build(work,runtime,profile,fault,experiment=experiment())
