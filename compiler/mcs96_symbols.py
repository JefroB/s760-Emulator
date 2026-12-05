"""Scoped, deterministic in-memory symbol resolution; archive policy is task5."""
from compiler.mcs96_expressions import Value,evaluate


def resolve_modules(modules,bases,target_profile='s80c196kb'):
    from compiler.mcs96_linker import SymbolTable,LinkError
    from compiler.mcs96_objects import identity,DIALECT
    target,abi=identity()
    if target_profile=='mcs96-family-raw':target=target_profile
    for module in modules:
        if module.target_id not in (None,target) or module.abi_id not in (None,abi):
            raise LinkError(f'incompatible target/ABI in module {module.name}')
        if module.dialect_id not in (None,DIALECT):raise LinkError(f'incompatible assembly dialect in module {module.name}')
    errors=[];exports={};scopes={};active=[];cache={}
    def site(module,sym):return f'{module.name} ({sym.file}:{sym.line})'
    for module in modules:
        for name,sym in module.symbols.items():
            defined=sym.section is not None or sym.value is not None or sym.expression is not None
            if not defined or sym.binding=='local':continue
            previous=exports.get(name)
            if previous:
                oldmodule,old=previous
                if old.binding!='weak' and sym.binding!='weak':
                    errors.append(f"duplicate exported symbol '{name}': {site(oldmodule,old)}; {site(module,sym)}")
                if sym.binding=='weak' or old.binding!='weak':continue
            exports[name]=(module,sym)
    def lookup(module,name):
        local=module.symbols.get(name)
        if local and local.binding=='local':return resolve(module,local)
        if name in exports:return resolve(*exports[name])
        if local and local.binding=='weak':return Value()
        return Value(0,{('symbol',name):1})
    def resolve(module,sym):
        key=(module.scope_id,sym.name)
        if key in cache:return cache[key]
        if key in active:raise ValueError('symbol dependency cycle: '+' -> '.join(k[1] for k in active+[key]))
        if len(active)>=128:raise ValueError('symbol dependency depth exceeds 128')
        active.append(key)
        try:
            if sym.expression is not None:value=evaluate(sym.expression,lambda name:lookup(module,name)).representable()
            elif sym.section is not None:value=Value(sym.offset,{('section',sym.section):1})
            else:value=Value(sym.value or 0)
            cache[key]=value;return value
        finally:active.pop()
    def absolute(value,name):
        result=value.addend
        for (domain,section),coefficient in value.terms.items():
            if domain=='symbol':raise ValueError(f"undefined symbol '{section}' referenced by {name}")
            if section not in bases:raise ValueError(f"symbol '{name}' is in section '{section}' which has no declared runtime base")
            result+=coefficient*bases[section]
        return result
    table=SymbolTable();table.section_bases=dict(bases);table.scopes={}
    for module in modules:
        scope={}
        for name,sym in module.symbols.items():
            if sym.binding=='extern' and name not in exports:
                continue  # A declaration alone creates no link dependency.
            try:
                value=lookup(module,name);number=absolute(value,name)
                # Constants may be wide/negative; addresses must remain 16-bit.
                # Preserve the old manual SymbolDef absolute-address contract.
                if (value.terms or sym.expression is None and sym.binding!='extern') and not 0<=number<=65535:
                    raise ValueError(f"symbol '{name}' resolves to out-of-range address {number}")
                scope[name]=number
            except ValueError as exc:errors.append(f'{site(module,sym)}: {exc}')
        table.scopes[module.scope_id]=scope
    for name,(module,sym) in exports.items():
        if name in table.scopes[module.scope_id]:table[name]=table.scopes[module.scope_id][name]
    # Undefined references need not have an explicit .extern declaration.
    for module in modules:
        scope=table.scopes[module.scope_id]
        for reloc in module.relocations:
            names={key[1] for key in reloc.expression.terms if key[0]=='symbol'} if reloc.expression is not None else ({reloc.symbol} if reloc.symbol else set())
            for name in names:
                if name not in scope:
                    try:scope[name]=absolute(lookup(module,name),name)
                    except ValueError as exc:errors.append(f'{reloc.file}:{reloc.line}: {exc}')
    if any((m.producer_id or '').startswith('s760-clang-') for m in modules):
        anchor='__s760_runtime_abi_v1'
        if anchor not in exports:errors.append('required runtime ABI anchor '+anchor+' is missing')
        else:
            version=resolve(*exports[anchor])
            if not version.absolute or version.addend!=1:errors.append('runtime ABI revision mismatch: '+anchor+' must be absolute1')
    if errors:raise LinkError('symbol resolution failed:\n  - '+'\n  - '.join(dict.fromkeys(errors)))
    return table
