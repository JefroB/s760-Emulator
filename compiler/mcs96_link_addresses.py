"""Typed logical/physical addresses using explicit layout context contracts.

No selector formula or loader profile is inferred here. Task6 supplies verified
board layouts; opaque bank identifiers are never treated as hardware selectors.
"""
from compiler.mcs96_expressions import Value,evaluate
from compiler.mcs96_archives import defined


def address_metadata(modules,decls,table):
    from compiler.mcs96_linker import LinkError
    table.contexts={};table.address_values={};table.functions=set();exports={};cache={};active=set()
    for module in modules:
        for n,s in module.symbols.items():
            if defined(s) and s.binding!='local' and (n not in exports or exports[n][1].binding=='weak' and s.binding!='weak'):exports[n]=(module,s)
        for n,s in module.sections.items():
            if n not in decls:continue
            decl=decls[n];context=getattr(decl,'bank_context',None) or str(decl.bank)
            if s.bank_context is not None and s.bank_context!=context:raise LinkError(f'{module.name}: section {n} requires bank context {s.bank_context}, layout has {context}')
            physical=getattr(decl,'physical_addr',None);selector=getattr(decl,'selector',None)
            if physical is not None and (type(physical) is not int or physical<0 or physical+len(s.data)+s.zero_fill_size>1<<32):raise LinkError(f'invalid physical extent for {n}')
            if selector is not None and (type(selector) is not int or not 0<=selector<=65535):raise LinkError(f'invalid hardware selector for {n}')
            table.contexts[n]=dict(context=context,bank=decl.bank,physical=physical,selector=selector,callable=getattr(decl,'callable_entry',False),kind=s.kind,base=decl.runtime_addr,size=len(s.data)+s.zero_fill_size)
            for sym in module.symbols.values():
                if sym.section==n and sym.kind=='function':table.functions.add((n,sym.offset))
    def lookup(module,n):
        sym=module.symbols.get(n)
        if sym is None or sym.binding!='local':
            if n in exports:module,sym=exports[n]
        if sym is None or not defined(sym):return Value()
        key=module.scope_id,n
        if key in cache:return cache[key]
        if key in active:raise LinkError(f'address alias cycle at {n}')
        active.add(key)
        try:
            if sym.expression is not None:v=evaluate(sym.expression,lambda name:lookup(module,name))
            elif sym.section is not None:v=Value(sym.offset,{('section',sym.section):1})
            else:v=Value(sym.value or 0)
            cache[key]=v;return v
        finally:active.remove(key)
    for module in modules:
        table.address_values[module.scope_id]={n:lookup(module,n) for n in table.for_module(module)}


def fixup_value(module,reloc,table,number):
    """Validate context and transform a logical target for address encodings."""
    from compiler.mcs96_assembler import RelocKind
    from compiler.mcs96_linker import LinkError
    special=reloc.kind in (RelocKind.FAR32,RelocKind.BANK16,RelocKind.FUNC16,RelocKind.EH16)
    contexts=getattr(table,'contexts',{})
    if not contexts:
        if special:raise LinkError('typed address fixup requires explicit placement/context metadata')
        return number
    value=reloc.expression or Value(reloc.addend,{('symbol',reloc.symbol):1} if reloc.symbol else {})
    terms={};offset=value.addend
    for (domain,n),coefficient in value.terms.items():
        address=Value(0,{('section',n):1}) if domain=='section' else table.address_values.get(module.scope_id,{}).get(n,Value())
        offset+=coefficient*address.addend
        for key,c in address.terms.items():terms[key]=terms.get(key,0)+coefficient*c
    terms={k:v for k,v in terms.items() if v}
    if not terms:
        if special:raise LinkError('address fixup requires a section-backed target')
        return number
    if len(terms)!=1 or next(iter(terms.values()))!=1:raise LinkError('ambiguous target address context')
    domain,target=next(iter(terms));destination=contexts.get(target);source=contexts.get(reloc.section)
    if domain!='section' or destination is None or source is None:raise LinkError('missing target/source bank context')
    if special and not 0<=offset<destination['size']:raise LinkError('address target lies outside its section')
    if reloc.kind is RelocKind.FAR32:
        if destination['physical'] is None:raise LinkError('far address requires explicit physical placement')
        return destination['physical']+offset
    if reloc.kind is RelocKind.BANK16:
        if destination['selector'] is None:raise LinkError('bank address requires explicit hardware selector')
        return destination['selector']
    if reloc.kind is RelocKind.EH16:
        if destination['kind']!='code' or (target,offset) not in table.functions or number&1:
            raise LinkError('unwind address requires an aligned typed saved-context code entry')
        return number
    if reloc.kind is RelocKind.FUNC16:
        if not destination['callable'] or destination['kind']!='code' or (target,offset) not in table.functions:raise LinkError('function address requires a typed stable resident callable entry/veneer')
        if number&1:raise LinkError('canonical callable entry must be word-aligned')
        return number
    from compiler.mcs96_board import near_reference
    mapped=near_reference(table,source,destination,number,'fetch' if reloc.address_space=='near-code' else 'data')
    if mapped is False or mapped is None and source['context']!=destination['context']:raise LinkError(f"invalid near reference from context {source['context']} to {destination['context']}; use explicit far address or resident callable entry")
    return number
