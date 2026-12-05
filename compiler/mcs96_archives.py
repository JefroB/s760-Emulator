"""Deterministic private S76A archives and order-independent lazy extraction.

Archives index definitions, not declarations. Explicit semantic roots pull their
members even without a reference; weak undefined references do not pull members.
There is deliberately no section garbage collection at this stage.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,os,tempfile
from compiler import mcs96_objects as obj
from compiler.mcs96_expressions import Resolver,evaluate


def defined(symbol):
    return symbol.section is not None or symbol.value is not None or symbol.expression is not None


def exports(module):
    return sorted(n for n,s in module.symbols.items() if defined(s) and s.binding in ('global','weak'))


ROOT_PREFIXES=('.vectors','.startup','.init','.fini','.init_array','.fini_array','.preinit_array','.ctors','.dtors','.thunks',
               '.eh_frame','.gcc_except_table','.exception','.runtime','.vtable','.rtti')


def semantic_roots(module):
    """Semantic section names form the v3 retention convention; no GC is run."""
    result={n for n in module.sections if any(n==p or n.startswith(p+'.') for p in ROOT_PREFIXES)}
    result.update(f['section'] for f in module.unwind)
    return sorted(result)


@dataclass(frozen=True)
class StaticArchive:
    name: str
    members: tuple


def dumps(archive):
    members=[];names=set()
    for name,module in sorted(archive.members,key=lambda item:item[0]):
        obj.string(name)
        if name in names:raise obj.ObjectError(f'duplicate archive member {name}')
        names.add(name);payload=obj.dumps(module)
        members.append(dict(name=name,object=json.loads(payload),sha256=hashlib.sha256(payload).hexdigest(),exports=exports(module),roots=semantic_roots(module)))
    target,abi=obj.identity()
    return (json.dumps(dict(format='S76A',version=1,target_id=target,abi_id=abi,members=members),sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode('utf-8')


def loads(payload,name='<archive>'):
    if len(payload)>64*1024*1024:raise obj.ObjectError('archive exceeds 64MiB')
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise obj.ObjectError(f'duplicate archive field {k}')
            result[k]=v
        return result
    try:
        data=json.loads(payload,object_pairs_hook=unique)
        obj.keys(data,['format','version','target_id','abi_id','members'])
        target,abi=obj.identity()
        if data['format']!='S76A' or type(data['version']) is not int or data['version']!=1 or (data['target_id'],data['abi_id'])!=(target,abi):raise obj.ObjectError('incompatible archive format/target/ABI')
        members=[];names=set()
        for record in obj.sequence(data['members'],4096):
            obj.keys(record,['name','object','sha256','exports','roots']);member=obj.string(record['name'])
            if member in names:raise obj.ObjectError(f'duplicate archive member {member}')
            names.add(member);module=obj.ingest(record['object']);canonical=obj.dumps(module)
            if record['sha256']!=hashlib.sha256(canonical).hexdigest() or record['exports']!=exports(module) or record['roots']!=semantic_roots(module):raise obj.ObjectError(f'corrupt archive index for {member}')
            members.append((member,module))
        return StaticArchive(name,tuple(sorted(members)))
    except (ValueError,TypeError,KeyError,RecursionError) as exc:
        if isinstance(exc,obj.ObjectError):raise
        raise obj.ObjectError(f'invalid archive: {exc}') from exc


def write_archive(path,archive):
    path=Path(path);payload=dumps(archive)
    # Validate the entire archive before publishing, including member identities.
    loads(payload)
    if path.suffix.lower()!='.s76a':raise obj.ObjectError('archive output must use .s76a extension')
    path.parent.mkdir(parents=True,exist_ok=True);temporary=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix=path.name+'.',delete=False) as stream:
            temporary=Path(stream.name);stream.write(payload)
        os.replace(temporary,path)
    finally:
        if temporary is not None and temporary.exists():temporary.unlink()


def read_archive(path):
    path=Path(path)
    if path.stat().st_size>64*1024*1024:raise obj.ObjectError('archive exceeds 64MiB')
    return loads(path.read_bytes(),str(path))


def unresolved(modules):
    provided={n for m in modules for n in exports(m)};needed=set();groups=set();discarded={}
    selected={}
    for module in modules:
        removed=set()
        for signature,group in module.groups.items():
            if signature in groups:removed.update(group['sections'])
            else:groups.add(signature)
        discarded[module.scope_id]=removed
        for n,s in module.symbols.items():
            if defined(s) and s.binding!='local' and s.section not in removed:
                if n not in selected or selected[n][1].binding=='weak' and s.binding!='weak':selected[n]=(module,s)
    for module in modules:
        resolver=Resolver(module.symbols)
        removed=discarded[module.scope_id]
        values=[r.expression for r in module.relocations if r.expression is not None and r.section not in removed]
        values += [resolver.symbol(r.symbol) for r in module.relocations if r.expression is None and r.symbol and r.section not in removed]
        # Exported aliases can themselves depend on archive definitions.
        for n,s in module.symbols.items():
            if defined(s) and s.expression is not None and s.section not in removed and (s.binding=='local' or selected.get(n,(None,None))[0] is module):
                values.append(evaluate(s.expression,resolver.symbol).representable())
        for value in values:
            for domain,n in value.terms:
                if domain!='symbol' or n in provided:continue
                declaration=module.symbols.get(n)
                if declaration is not None and declaration.binding=='weak':continue
                needed.add(n)
    return needed


def extract(inputs, *, roots=()):
    """Select members to a global fixed point, preserving input provenance.

    Archive/member spelling breaks ties deterministically. Explicit object order
    remains significant for ordinary section concatenation. A member extracted
    once is never removed; all its strong conflicts remain linker diagnostics.
    """
    modules=[m for m in inputs if not isinstance(m,StaticArchive)]
    pending=sorted(((a.name,n,m) for a in inputs if isinstance(a,StaticArchive) for n,m in a.members),key=lambda item:item[:2])
    identities=[(a,n) for a,n,m in pending]
    if len(identities)!=len(set(identities)):
        from compiler.mcs96_linker import LinkError
        raise LinkError('duplicate archive/member identity')
    selected=[]
    while True:
        needed=unresolved(modules) | (set(roots)-{n for m in modules for n in exports(m)});chosen=None
        for i,(archive,name,module) in enumerate(pending):
            if semantic_roots(module) or needed.intersection(exports(module)):
                chosen=i;break
        if chosen is None:break
        archive,name,module=pending.pop(chosen)
        from dataclasses import replace
        module=replace(module,name=f'{archive}({name}):{module.name}')
        modules.append(module);selected.append(dict(archive=archive,member=name,module=module.name))
    return modules,selected
