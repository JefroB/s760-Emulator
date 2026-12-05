"""Reproducible source-aware link manifest for explicitly supplied layouts."""
from compiler.mcs96_objects import encode_span,encode_value
from compiler.mcs96_archives import ROOT_PREFIXES
from compiler.mcs96_expressions import Value


def manifest(modules,placed,table,units,archives,comdat,root_symbols,windows,target,image_size):
    sections=[];symbols=[];fixups=[];sources=[];unwind=[];roots=[]
    placements={s.name:s for s in placed}
    for section in sorted(placed,key=lambda s:(s.bank,s.runtime_base,s.name)):
        context=table.contexts[section.name];original=units[section.name]
        sections.append(dict(name=section.name,**original,logical=section.runtime_base,physical=context['physical'],file_offset=section.file_offset,initialized=len(section.bytes),zero_fill=section.zero_fill_size,context=context['context'],bank=section.bank,selector=context['selector'],stable_callable=context['callable']))
        if any(original['section']==p or original['section'].startswith(p+'.') for p in ROOT_PREFIXES):roots.append(dict(section=section.name,reason='semantic-section'))
    for module in modules:
        for n,sym in sorted(module.symbols.items()):
            values=table.for_module(module)
            if n not in values:continue
            value=table.address_values[module.scope_id].get(n)
            section=next((key[1] for key in value.terms if key[0]=='section'),None) if value is not None else None
            context=table.contexts.get(section,{})
            offset=values[n]-context.get('base',0)
            physical=context.get('physical')
            symbols.append(dict(module=module.name,name=n,binding=sym.binding,visibility=sym.visibility,kind=sym.kind,logical=values[n],section=section,context=context.get('context'),physical=None if physical is None else physical+offset,source=encode_span(sym)))
        for r in module.relocations:
            ps=placements[r.section];width=(r.bit_width+7)//8 if r.bit_width else (1 if r.kind.name in ('ABS8','REL8') else (4 if r.kind.name in ('ABS32','FAR32') else (8 if r.kind.name=='ABS64' else 2)))
            bits=r.bit_width or (11 if r.kind.name=='REL11' else width*8);relative=r.kind.name.startswith('REL')
            minimum=r.minimum if r.minimum is not None else 0
            maximum=r.maximum if r.maximum is not None else (65535 if relative else (1<<bits)-1)
            signedness=r.signedness or ('signed' if relative else ('bit-pattern' if minimum<0 else 'unsigned'))
            expression=r.expression if r.expression is not None else Value(r.addend,{('symbol',r.symbol):1} if r.symbol else {})
            fixups.append(dict(module=module.name,section=r.section,offset=r.offset,logical=ps.runtime_base+r.offset,file_offset=ps.file_offset+r.offset,context=table.contexts[r.section]['context'],kind=r.kind.value,expression=encode_value(expression),encoded=ps.bytes[r.offset:r.offset+width].hex(),bit_width=bits,signedness=signedness,minimum=minimum,maximum=maximum,alignment=r.alignment,mask=r.mask,pc_bias=r.pc_bias,source=encode_span(r)))
        for record in module.source_map:
            ps=placements[record['section']]
            sources.append(dict(module=module.name,section=record['section'],offset=record['offset'],file=module.source_files[record['file_id']],line=record['line'],column=record['column'],logical=ps.runtime_base+record['offset'],file_offset=ps.file_offset+record['offset'],context=table.contexts[record['section']]['context']))
        for frame in module.unwind:
            ps=placements[frame['section']]
            unwind.append(dict(module=module.name,**frame,logical_start=ps.runtime_base+frame['start'],logical_end=ps.runtime_base+frame['end'],context=table.contexts[frame['section']]['context']))
            roots.append(dict(section=frame['section'],reason='unwind-frame'))
    for name in sorted(set(root_symbols)):roots.append(dict(symbol=name,logical=table[name],reason='explicit-symbol'))
    resources=[dict(bank=bank,window_start=lo,window_end=hi,capacity=hi-lo+1,initialized=sum(len(s.bytes) for s in placed if s.bank==bank),zero_fill=sum(s.zero_fill_size for s in placed if s.bank==bank),used=sum(s.size for s in placed if s.bank==bank),free=hi-lo+1-sum(s.size for s in placed if s.bank==bank)) for bank,(lo,hi) in sorted(windows.items())]
    # Fixed traversal plus explicit sorting avoids JSON dictionary insertion
    # order becoming observable after a canonical object round trip.
    import json
    stable=lambda rows:sorted(rows,key=lambda row:json.dumps(row,sort_keys=True))
    return dict(format='S76-link-map',version=1,target=target,image_size=image_size,placement_contract='explicit-layout; board qualification is separate',sections=sections,symbols=stable(symbols),fixups=stable(fixups),sources=stable(sources),unwind=stable(unwind),roots=stable(roots),archives=stable(archives),comdat=stable(comdat),resources=resources,retention='all sections in selected objects; no garbage collection')
