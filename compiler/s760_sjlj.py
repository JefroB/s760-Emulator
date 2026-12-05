"""Validate final SJLJ tables and raw dispatch reachability after placement."""

def validate(located):
    from compiler.mcs96_linker import LinkError
    manifest=located.manifest;placed={p.name:p for p in located.placed}
    records=[]
    def fail(message):raise LinkError('SJLJ metadata: '+message)
    for section in manifest['sections']:
        if not section['section'].startswith('.data.sjlj.'):continue
        name=section['name'];p=placed[name];data=p.bytes;load=name
        if not data:
            runs=[s for s in manifest['symbols'] if s['section']==name and s['name'].startswith('s760_run_')]
            if len(runs)!=1:fail('missing initialized load source: '+name)
            load_name=runs[0]['name'].replace('s760_run_','s760_load_',1)
            sources=[s for s in manifest['symbols'] if s['name']==load_name and s['section'] in placed]
            if len(sources)!=1:fail('ambiguous initialized load source: '+name)
            load=sources[0]['section'];data=placed[load].bytes
        if len(data)<10 or len(data)%2:fail('truncated table: '+name)
        words=[int.from_bytes(data[i:i+2],'little') for i in range(0,len(data),2)]
        magic,version,size,sites,types=words[:5]
        if (magic,version,size)!=(0x9601,1,36) or not 0<sites<=128 or types>128:fail('invalid header: '+name)
        cursor=5;seen=set();entries=[]
        for _ in range(sites):
            if cursor+3>len(words):fail('truncated call site: '+name)
            low,high,count=words[cursor:cursor+3];cursor+=3
            if not low or high or low in seen or count>128:fail('invalid call site: '+name)
            seen.add(low)
            if cursor+count>len(words):fail('truncated actions: '+name)
            actions=words[cursor:cursor+count];cursor+=count
            if any(a>types for a in actions):fail('invalid action type: '+name)
            entries.append(dict(site=low,actions=list(reversed(actions))))
        if cursor+types!=len(words):fail('type table length: '+name)
        for address in words[cursor:]:
            if address and (address&1 or not any(s['kind'] in ('data','bss') and s['logical']<=address<s['logical']+s['initialized']+s['zero_fill'] for s in manifest['sections'])):fail('unreachable type data: '+name)
        records.append(dict(section=name,load_section=load,address=p.runtime_base,bytes=len(data),sites=entries,types=words[cursor:],retained=True))
        manifest['roots'].append(dict(section=name,reason='exception-table'))
    dispatch=[]
    for fixup in manifest['fixups']:
        if fixup['kind']!='eh16':continue
        targets=[t['name'] for t in fixup['expression']['terms'] if t['domain']=='section']
        if not targets:
            names=[t['name'] for t in fixup['expression']['terms'] if t['domain']=='symbol']
            targets=list({s['section'] for s in manifest['symbols'] if s['name'] in names and s['section'] in placed and s['kind']=='function'})
        if len(targets)!=1 or targets[0] not in placed:fail('unreachable raw dispatch')
        dispatch.append(dict(section=targets[0],address=int.from_bytes(bytes.fromhex(fixup['encoded']),'little'),context=next(s['context'] for s in manifest['sections'] if s['name']==targets[0])))
        manifest['roots'].append(dict(section=targets[0],reason='exception-dispatch'))
    if records:manifest['sjlj']=dict(version=1,tables=records,dispatch=dispatch,retention=manifest['retention'])
