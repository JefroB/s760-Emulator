"""Non-mutating COMDAT selection and aligned per-input section composition."""
from dataclasses import replace
from collections import Counter
from types import SimpleNamespace
from compiler.mcs96_expressions import Value


def prepare(modules,layout):
    from compiler.mcs96_linker import LinkError,PlacementSection
    # First input wins 'any'; callers may deliberately control explicit order.
    owners={};discarded={};redirect={};selections=[]
    for i,module in enumerate(modules):
        for signature,group in sorted(module.groups.items()):
            if group['selection']!='any':raise LinkError(f'unsupported COMDAT selection in {module.name}: {signature}')
            if signature not in owners:
                owners[signature]=(i,group);continue
            winner,winning=owners[signature]
            public=lambda m,sections:{n for n,s in m.symbols.items() if s.section in sections and s.binding!='local'}
            if public(module,group['sections'])!=public(modules[winner],winning['sections']):raise LinkError(f'incompatible COMDAT exports for {signature}: {modules[winner].name}; {module.name}')
            for old in group['sections']:
                new=old
                discarded[i,old]=True
                if new in winning['sections']:redirect[i,old]=(winner,new)
            selections.append(dict(signature=signature,selected=modules[winner].name,discarded=module.name))
    counts=Counter(n for i,m in enumerate(modules) for n in m.sections if (i,n) not in discarded)
    names={};used=set(n for m in modules for n in m.sections)
    for i,module in enumerate(modules):
        for n in module.sections:
            if (i,n) in discarded:continue
            key=n
            if counts[n]>1:
                key=f'{n}@unit{i}'
                while key in used:key+='@'
                used.add(key)
            names[i,n]=key
    for key,destination in redirect.items():names[key]=names[destination]
    decls={s.name:s for s in getattr(layout,'sections',[])};generated=[];offsets={};records={};output=[]
    def mapped(i,n):
        if (i,n) not in names:raise LinkError('reference to discarded COMDAT-only section: '+n)
        return names[i,n]
    def value(i,v):
        if v is None:return None
        return Value(v.addend,{(d,mapped(i,n) if d=='section' else n):c for (d,n),c in v.terms.items()})
    for i,module in enumerate(modules):
        sections={};symbols={}
        for n,s in module.sections.items():
            if (i,n) in discarded:continue
            key=names[i,n];sections[key]=replace(s,name=key)
            decl=decls.get(n)
            if decl is None:continue # Existing placement diagnostic names the section.
            base=getattr(decl,'runtime_addr',None);off=offsets.get(n,0)
            if base is not None:
                # Keep the established error for a misaligned first declaration.
                if off or counts[n]>1:off=((base+off+s.alignment-1)//s.alignment)*s.alignment-base
            end=off+len(s.data)+s.zero_fill_size;offsets[n]=end
            cap=getattr(decl,'max_size',None)
            if cap is not None and end>cap:raise LinkError(f"section '{n}' composed size {end} exceeds max_size {cap}")
            new=PlacementSection(key,getattr(decl,'kind','code'),None if base is None else base+off,getattr(decl,'bank',0),None if getattr(decl,'file_offset',None) is None else decl.file_offset+off,getattr(decl,'fill_byte',None),None)
            new.bank_context=getattr(decl,'bank_context',None)
            new.physical_addr=None if getattr(decl,'physical_addr',None) is None else decl.physical_addr+off
            new.selector=getattr(decl,'selector',None)
            new.callable_entry=getattr(decl,'callable_entry',False)
            new.load_addr=None if getattr(decl,'load_addr',None) is None else decl.load_addr+off
            generated.append(new);records[key]=dict(module=module.name,section=n,input_offset=off,kind=s.kind,alignment=s.alignment,group=s.group,bank_context=s.bank_context,load_region=s.load_region,run_region=s.run_region)
        for n,s in module.symbols.items():
            if s.section is not None and (i,s.section) in discarded:
                if s.binding=='local':
                    if (i,s.section) in names:symbols[n]=replace(s,section=names[i,s.section])
                else:
                    # A discarded definition becomes a reference to the winner.
                    symbols[n]=replace(s,section=None,offset=0,value=None,expression=None,binding='extern')
            else:symbols[n]=replace(s,section=names[i,s.section] if s.section is not None else None)
        relocs=[replace(r,section=names[i,r.section],expression=value(i,r.expression)) for r in module.relocations if (i,r.section) not in discarded]
        # A section-relative reference into a discarded group cannot silently
        # address beyond the chosen replacement's extent.
        for r in relocs:
            if r.expression is not None:
                for (domain,n),coefficient in r.expression.terms.items():
                    if domain=='section':
                        for (unit,old),(winner,new) in redirect.items():
                            if unit==i and n==names[winner,new] and not 0<=r.expression.addend<=len(modules[winner].sections[new].data)+modules[winner].sections[new].zero_fill_size:
                                raise LinkError(f'{r.file}:{r.line}: COMDAT reference outside selected group')
        source_map=[dict(r,section=names[i,r['section']]) for r in module.source_map if (i,r['section']) not in discarded]
        unwind=[dict(r,section=names[i,r['section']]) for r in module.unwind if (i,r['section']) not in discarded]
        output.append(replace(module,sections=sections,symbols=symbols,relocations=relocs,source_map=source_map,unwind=unwind,groups={g:dict(v,sections=[names[i,n] for n in v['sections']]) for g,v in module.groups.items() if owners[g][0]==i}))
    # Preserve unused placement declarations and their validation contract.
    generated.extend(s for n,s in decls.items() if n not in offsets)
    view=SimpleNamespace(**{k:getattr(layout,k) for k in ('target','image_size','resident_window','runtime_to_file_delta','windows','profile','contexts','reservations','entry','entry_context','banking') if hasattr(layout,k)},sections=generated)
    return output,view,records,selections
