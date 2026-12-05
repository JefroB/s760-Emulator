"""Identify opaque audio resources without republishing original firmware bytes.

This audits the private baseline's bus protocol. It is not a mixer instruction
decoder, authored replacement, or proof of silicon semantics.
"""
import hashlib,struct


def _events(rows):
    out=[]
    for row in rows:
        kind=row['kind'];address=int(row['physical'],16)-0x100000+0xc000;value=int(row['data'],16)
        if kind not in ('R','W') or address&1 or not 0xd000<=address<=0xdc0a or not 0<=value<=65535:
            raise ValueError('invalid audio bus transaction')
        if int(row.get('mask','FFFF'),16)!=65535:raise ValueError('partial audio bus transaction')
        out.append((kind,address,value,row['fetch'],row['pc']))
    return out


def analyze(profile):
    initial=_events(profile['initial']);note=_events(profile['note'])
    if len(initial)!=2398 or len(note)!=76:raise ValueError('unsupported baseline shape')
    tvf=[x for x in initial if 0xd000<=x[1]<0xd800]
    output=[x for x in initial if 0xd800<=x[1]<0xdc00]
    mixer=[x for x in initial if x[1]>=0xdc00]
    if len(tvf)!=681 or len(output)!=51 or len(mixer)!=1666:raise ValueError('missing initialization stage')
    if [x[2] for x in tvf if x[1]==0xd040]!=list(range(32)):raise ValueError('TVF reset slot coverage')
    commits=[];low=high=None;have_low=have_high=False;controls=[]
    for kind,address,value,page,pc in mixer:
        if kind!='W':raise ValueError('unexpected initialization read')
        if address==0xdc00:low=value;have_low=True
        elif address==0xdc02:high=value;have_high=True
        elif address==0xdc06:
            if not have_low or not have_high:raise ValueError('mixer commit without both words')
            commits.append(dict(selector=value,low=low,high=high,page=page,pc=pc))
            have_low=have_high=False
        elif address in (0xdc08,0xdc0a):controls.append((address,value))
        else:raise ValueError('unexpected mixer initialization port')
    if len(commits)!=554:raise ValueError('mixer commit count')
    def group(pc,selectors):
        rows=[x for x in commits if x['page']=='0166' and x['pc']==pc]
        if [x['selector'] for x in rows]!=list(selectors):raise ValueError('mixer resource selector coverage '+pc)
        return rows
    clear=group('9D09',range(0x400,0x480))
    if any(x['low'] or x['high'] for x in clear):raise ValueError('nonzero reset range')
    words=group('9D34',range(200));coefficients=group('9D5A',range(0x200,0x2c8))
    if any(x['high'] for x in coefficients):raise ValueError('coefficient width')
    if len(controls)!=4 or controls[:2]!=[(0xdc08,0),(0xdc0a,0)] or [x[0] for x in controls[2:]]!=[0xdc08,0xdc0a]:
        raise ValueError('mixer control ordering')
    def identity(rows,wide):
        raw=b''.join(struct.pack('<HH',x['low'],x['high']) if wide else struct.pack('<H',x['low']) for x in rows)
        return dict(entries=len(rows),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    note_reads=[x for x in note if x[0]=='R']
    if len(note_reads)!=7 or any(x[1]!=0xdc02 for x in note_reads):raise ValueError('per-note live read shape')
    return dict(initial_transactions=len(initial),note_transactions=len(note),tvf_reset_transactions=len(tvf),
        output_transactions=len(output),mixer_transactions=len(mixer),mixer_commits=len(commits),
        reset=dict(selector_start=0x400,entries=len(clear),source='zero stores; no resource bytes needed'),
        opaque_32bit_resource=dict(identity(words,True),helper='0166:9D14',source_logical='8008',
            selector_start=0,source_data_bank='requires caller-context audit',meaning='not an established instruction encoding'),
        opaque_16bit_resource=dict(identity(coefficients,False),helper='0166:9D3D',source_logical='8328',
            selector_start=0x200,source_data_bank='requires caller-context audit'),
        post_load_commits=len(commits)-1-len(clear)-len(words)-len(coefficients),live_note_reads=len(note_reads),
        status='resource boundary audit only; no authored mixer implementation or physical acceptance')


def locate_resources(profile,original_os):
    """Identify source bytes by exact whole-resource matching, not guessed pages."""
    report=analyze(profile)
    if hashlib.sha256(original_os).hexdigest()!='3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd':
        raise ValueError('unidentified original OS')
    rows=_events(profile['initial']);found=[]
    for pc,width,logical,key in [('9D34',4,0x8008,'opaque_32bit_resource'),('9D5A',2,0x8328,'opaque_16bit_resource')]:
        data=[]
        for i,row in enumerate(rows):
            if row[1:2]==(0xdc06,) and row[3:]==('0166',pc):
                data.append(struct.pack('<HH',rows[i-2][2],rows[i-1][2]) if width==4 else struct.pack('<H',rows[i-2][2]))
        blob=b''.join(data);offset=original_os.find(blob)
        if offset<0 or original_os.find(blob,offset+1)>=0:raise ValueError('resource source not uniquely identified')
        delta=offset-0x4800-(logical&0x3fff)
        if delta<0 or delta%1024:raise ValueError('resource source alignment')
        report[key].update(file_offset=offset,matching_data_page=delta//1024,
            source_match='complete unique byte match; caller selector propagation not yet audited')
        found.append(delta//1024)
    if found[0]!=found[1]:raise ValueError('resource source pages differ')
    return report
