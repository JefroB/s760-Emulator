"""S-760 native layout contracts; legacy flat placement remains separate.

Mappings model the audited native board path. Experimental reset selector values
are a native profile, not a measurement of physical gate-array reset state.
"""
from dataclasses import replace
from types import SimpleNamespace

LEGACY='legacy-flat-preload'
DISK='ic15-loaded-disk'
ROM='ic15-rom'
PROFILES=(LEGACY,DISK,ROM)
DISK_START=0x4800
LOAD_SIZE=0xfc000
RESET_SELECTORS=[0x780,0x790,0x7a0,0x7b0]
HANDOFF_FETCH=[0x780,0x790,0x7a0,0]
HANDOFF_DATA=[0x780,0x3f0,0x798,0x400]
HEADER=bytes.fromhex('0000000053373730204d5232354100502020532d3736302045584d504c452020566572332e3030')
PORTS={'VDP_REG_BASE':0xe800,'VDP_DATA_LOW':0xe800,'VDP_DATA_HIGH':0xe802,
       'VDP_ADDRESS_LOW':0xe804,'VDP_ADDRESS_HIGH':0xe806,'VDP_COMMAND':0xe808,
       'VDP_CURSOR_X_LOW':0xe80c,'VDP_CURSOR_Y':0xe80e,'VDP_CURSOR_X_HIGH':0xe810,
       'VDP_MATRIX_BASE':0xe812,'VDP_FONT_BASE':0xe814,'VDP_GRAPHICS_BASE':0xe816,
       'LCD_REG_BASE':0xf800,'LCD_PORT_DATA':0xf800,'LCD_PORT_COMMAND':0xf802,
       'GATE_ARRAY_LATCH':0xf000,'GATE_ARRAY_CONFIG':0xf00a,
       'SCSI_SPC_BASE':0xe400,'FDC_STATUS_CMD':0xe000,'FDC_FIFO_DATA':0xe002}


def fail(message):
    from compiler.mcs96_linker import LinkError
    raise LinkError('board layout: '+message)


def number(value,maximum=0xffffffff):
    if type(value) is not int or not 0<=value<=maximum:fail(f'invalid integer {value!r}')
    return value


def physical(logical,selectors):
    number(logical,65535)
    if not isinstance(selectors,(list,tuple)) or len(selectors)!=4:fail('selector array must have four words')
    return (number(selectors[logical>>14],65535)<<10)+(logical&0x3fff)


def canonical(address):
    return 0x1e0000+(address&0x7fff) if 0x1e0000<=address<0x200000 else address


def configure(layout,data):
    profile=data.get('profile',LEGACY)
    if profile not in PROFILES:fail(f'unknown profile {profile}')
    layout.profile=profile;layout.contexts=data.get('contexts',{});layout.reservations=data.get('reservations',[])
    layout.entry=data.get('entry');layout.entry_context=data.get('entry_context')
    layout.banking=data.get('banking')
    if profile==LEGACY:return layout
    if data.get('checksum') is not None:fail('native profiles do not support an unproven loader checksum override')
    if (profile==DISK)!=(layout.target=='os_disk'):fail('profile and container target disagree')
    if not isinstance(layout.contexts,dict) or not layout.contexts:fail('native profile requires named fetch/data contexts')
    for name,context in layout.contexts.items():
        if not isinstance(name,str) or not name or not isinstance(context,dict) or set(context)!={'fetch','data'}:fail('invalid named context')
        for kind in ('fetch','data'):
            physical(0,context[kind])
            for word in context[kind]:number(word,65535)
    if layout.entry_context not in layout.contexts or not isinstance(layout.entry,str) or not layout.entry:fail('native profile requires entry symbol/context')
    if not isinstance(layout.reservations,list):fail('reservations must be an array')
    kinds=set();names=set()
    for r in layout.reservations:
        if not isinstance(r,dict) or set(r)!={'name','kind','physical','size'}:fail('reservation requires name/kind/physical/size')
        if not isinstance(r['name'],str) or not r['name'] or r['name'] in names:fail('duplicate/invalid reservation name')
        names.add(r['name'])
        if not isinstance(r['kind'],str):fail('invalid reservation kind')
        kinds.add(r['kind'])
        if r['kind'] not in ('stack','heap','dma','control','vectors','reserved'):fail('invalid reservation kind')
        start=number(r['physical']);size=number(r['size'])
        if start+size>0x100000:fail('RAM reservation outside physical RAM')
        if r['kind'] in ('stack','dma','control') and not size:fail('stack/DMA/control reservations must be nonempty')
    if not {'stack','heap','dma','control'}<=kinds:fail('declare stack, heap (size0 allowed), DMA and control ownership')
    return layout


def prepare(layout):
    if getattr(layout,'profile',LEGACY)==LEGACY:return layout
    contexts=layout.contexts;sections=[];windows={};context_ids={n:i for i,n in enumerate(sorted(contexts))}
    for decl in layout.sections:
        if decl.kind not in ('code','data'):sections.append(decl);continue
        if decl.bank_context not in contexts:fail(f'{decl.name} requires a named bank_context')
        base=decl.runtime_addr
        if base is None:fail(f'{decl.name} has no runtime address')
        context=contexts[decl.bank_context];selectors=context['fetch' if decl.kind=='code' else 'data']
        address=physical(base,selectors);bank=1+context_ids[decl.bank_context]*4+(base>>14)
        windows[bank]=((base>>14)<<14,((base>>14)+1)*0x4000-1)
        load=getattr(decl,'load_addr',None)
        if load is None:load=address
        file_offset=load+DISK_START if layout.profile==DISK else load&0x7fff
        if layout.profile==DISK and load!=address:fail('disk initialized load/run addresses must agree with ROM DMA')
        if layout.profile==ROM and getattr(decl,'load_addr',None) is not None and not 0x1e0000<=load<0x200000:fail('ROM load_addr must name EPROM storage')
        for field,expected in [('physical_addr',address),('file_offset',file_offset),('selector',selectors[base>>14])]:
            given=getattr(decl,field,None)
            if given is not None and given!=expected:fail(f'{decl.name} {field} contradicts selector/loader mapping')
        sections.append(replace(decl,bank=bank,physical_addr=address,file_offset=file_offset,selector=selectors[base>>14]))
    view=SimpleNamespace(**vars(layout));view.sections=sections;view.windows=windows
    view.resident_window=(0,65535)
    return view


def metadata(table,layout):
    if getattr(layout,'profile',LEGACY)!=LEGACY:table.board_layout=layout


def near_reference(table,source,destination,logical,access):
    layout=getattr(table,'board_layout',None)
    if layout is None:return None
    context=layout.contexts[source['context']]
    return canonical(physical(logical,context[access]))==canonical(destination['physical']+logical-destination['base'])


def validate(located,layout):
    profile=getattr(layout,'profile',LEGACY)
    if profile==LEGACY:return
    spans=[];placements={s['name']:s for s in located.manifest['sections']}
    # CPU register-file and IC4 interception are logical, not ordinary RAM.
    for ps in located.placed:
        if not ps.size:continue
        m=placements[ps.name];logical=ps.runtime_base;end=logical+ps.size
        if logical<0x120 or end>65536 or logical>>14!=(end-1)>>14:fail(f'{ps.name} crosses a logical window or register/IC4 region')
        context=layout.contexts[m['context']];access='fetch' if m['kind']=='code' else 'data'
        address=physical(logical,context[access]);last=physical(end-1,context[access])
        if address!=m['physical'] or last!=address+ps.size-1:fail(f'{ps.name} mapping is not contiguous')
        ram=address+ps.size<=0x100000
        rom=0x1e0000<=address and address+ps.size<=0x200000
        decl=next(s for s in layout.sections if s.name==ps.name)
        if (decl.kind=='code')!=(m['kind']=='code'):fail(f'{ps.name} source/layout code/data kind mismatch')
        if not ram and not (profile==ROM and rom):fail(f'{ps.name} occupies MMIO/unmapped memory')
        if m['kind']=='bss' and not ram:fail('BSS requires writable RAM storage')
        run_region='RAM' if ram else 'ROM'
        load_region='RAM' if profile==DISK else 'ROM'
        if m['run_region'] not in (None,run_region) or m['load_region'] not in (None,load_region):fail(f'{ps.name} load/run region contradicts physical storage')
        start=canonical(address)
        m['load_physical']=(ps.file_offset-DISK_START if profile==DISK else 0x1e0000+ps.file_offset) if ps.bytes else None
        if rom and (start&0x7fff)+ps.size>0x8000:fail('ROM section crosses a mirrored EPROM boundary')
        spans.append((start,start+ps.size,ps.name))
        if profile==DISK and ps.bytes and address+len(ps.bytes)>LOAD_SIZE:fail(f'{ps.name} is outside the ROM loader copy')
        if profile==ROM and ps.bytes:
            load=ps.file_offset
            if load+len(ps.bytes)>0x8000:fail('ROM load storage crosses EPROM extent')
            if ram and m['kind']=='code':fail('ROM entry code cannot execute uninitialized RAM')
            if ram:
                original=next(s for s in layout.sections if s.name==ps.name)
                if getattr(original,'load_addr',None) is None:fail('initialized ROM data in RAM requires explicit EPROM load_addr')
                spans.append((0x1e0000+load,0x1e0000+load+len(ps.bytes),ps.name+' EPROM load'))
        if m['stable_callable']:
            if any(canonical(physical(logical,c['fetch']))!=start or canonical(physical(end-1,c['fetch']))!=start+ps.size-1 for c in layout.contexts.values()):fail(f'{ps.name} is not resident in every declared fetch context')
    reservations=list(layout.reservations)
    # Reserve the vector/CCR window in every operand-data context. An interrupt
    # vector producer will need an explicit ownership adapter in task12.
    vector_ranges=set(physical(0x2000,c['data']) for c in layout.contexts.values())
    for start in vector_ranges:
        if start<0x100000:reservations.append(dict(name='CPU vectors',kind='vectors',physical=start,size=0x80))
    for r in reservations:
        if r['size']:spans.append((r['physical'],r['physical']+r['size'],'reservation:'+r['name']))
    if profile==ROM:spans.append((0x1e2000,0x1e2080,'reserved ROM vectors/CCR'))
    for i,(lo,hi,name) in enumerate(spans):
        for other_lo,other_hi,other_name in spans[i+1:]:
            if max(lo,other_lo)<min(hi,other_hi):fail(f'physical ownership collision: {name}; {other_name}')
    entry=located.symbol_map.get(layout.entry)
    expected=0xc000 if profile==DISK else 0x2080
    if entry!=expected:fail(f'entry {layout.entry} must resolve to {expected:#06x}')
    context=layout.contexts[layout.entry_context]
    if profile==DISK and (context['fetch']!=HANDOFF_FETCH or context['data']!=HANDOFF_DATA):fail('disk handoff context differs from observed IC15 v1.11 selector words')
    if profile==ROM and (context['fetch']!=RESET_SELECTORS or context['data']!=RESET_SELECTORS):fail('native IC15 reset profile requires audited experimental reset selectors')
    entry_physical=canonical(physical(entry,context['fetch']))
    if not any(s['name']==layout.entry and s['section'] in placements and placements[s['section']]['kind']=='code' and s['physical'] is not None and canonical(s['physical'])==entry_physical for s in located.manifest['symbols']):fail('entry symbol is not backed by executable storage in its handoff/reset context')
    if not any(m['kind']=='code' and canonical(m['physical'])<=entry_physical<canonical(m['physical'])+m['initialized'] for m in placements.values()):fail('entry is not backed by initialized executable bytes')
    located.manifest['board']=dict(profile=profile,contexts=layout.contexts,reservations=reservations,entry=dict(symbol=layout.entry,logical=entry,physical=entry_physical,context=layout.entry_context),reset_qualification='native experimental' if profile==ROM else 'observed IC15 v1.11 loader handoff',loader=dict(file_start=DISK_START,size=LOAD_SIZE) if profile==DISK else None)
    ram_owned=sum(hi-lo for lo,hi,_ in spans if 0<=lo<hi<=0x100000)
    located.manifest['board']['physical_resources']=dict(ram_capacity=0x100000,ram_owned=ram_owned,ram_unowned=0x100000-ram_owned,rom_capacity=0x8000 if profile==ROM else 0,logical_window_budgets='per-context views; not independent physical capacity')
    if profile==ROM:
        owned=sum(hi-lo for lo,hi,_ in spans if 0x1e0000<=lo<hi<=0x1e8000)
        located.manifest['board']['physical_resources'].update(rom_owned=owned,rom_unowned=0x8000-owned)
    located.manifest['placement_contract']='validated native selector/loader/ownership profile: '+profile


def finish_image(image,layout):
    profile=getattr(layout,'profile',LEGACY)
    if profile==DISK:
        if image[:len(HEADER)]!=HEADER:fail('invalid authored IC15-compatible system header')
    elif profile==ROM:
        if image[0x2018]!=0xff:fail('IC15 native profile requires explicit disabled-EPROM CCR byte FF at2018')
