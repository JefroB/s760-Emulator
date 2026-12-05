"""Canonical S76O v1 JSON objects with strict ingestion and atomic publication.

This is a private SDK format, not ELF. Native object identity and source scope
are reconstructed per read; neither Python object IDs nor timestamps are stored.
"""
from dataclasses import fields
from pathlib import Path
import json,os,tempfile
from compiler.mcs96_expressions import Expr,Value


class ObjectError(ValueError):
    pass


PRODUCER='s760-python-assembler/3'
DIALECT='s760-source-first-v3'
MAX_BYTES=16*1024*1024
OPS={'integer','symbol','unary+','unary-','unary~','+','-','*','/','%','<<','>>','&','^','|'}


def identity():
    d=json.loads((Path(__file__).parent/'targets/s760/target.json').read_text(encoding='utf-8'))
    return d['target_id'],d['abi']['id']


def string(value,nullable=False):
    if value is None and nullable:return value
    if not isinstance(value,str) or not value or len(value)>4096 or '\0' in value:raise ObjectError('invalid object string')
    try:value.encode('utf-8')
    except UnicodeError as exc:raise ObjectError('invalid Unicode object string') from exc
    return value


def integer(value,low=0,high=65536):
    if type(value) is not int or not low<=value<=high:raise ObjectError(f'integer must be {low}..{high}')
    return value


def keys(value,expected):
    if not isinstance(value,dict) or set(value)!=set(expected):raise ObjectError(f'invalid object fields; expected {sorted(expected)}')


def sequence(value,limit=100000):
    if not isinstance(value,list) or len(value)>limit:raise ObjectError('invalid or oversized object array')
    return value


def span(data):
    keys(data,['file','line','include_stack','macro_stack'])
    string(data['file'],True)
    if data['line'] is not None:integer(data['line'],1,0x7fffffff)
    if (data['file'] is None)!=(data['line'] is None):raise ObjectError('incomplete source span')
    for name,count in [('include_stack',2),('macro_stack',3)]:
        for frame in sequence(data[name],32):
            if not isinstance(frame,list) or len(frame)!=count:raise ObjectError('invalid source stack frame')
            string(frame[0]);integer(frame[1],1,0x7fffffff)
            if count==3:string(frame[2])
    return dict(file=data['file'],line=data['line'],include_stack=tuple(tuple(x) for x in data['include_stack']),macro_stack=tuple(tuple(x) for x in data['macro_stack']))


def encode_ast(node):
    return None if node is None else dict(op=node.op,value=node.value,args=[encode_ast(a) for a in node.args])


def decode_ast(node,depth=0,budget=None):
    if node is None:return None
    budget=[0] if budget is None else budget;budget[0]+=1
    if depth>64 or budget[0]>256:raise ObjectError('expression AST exceeds limits')
    keys(node,['op','value','args']);op=node['op']
    if op not in OPS:raise ObjectError('unknown expression operator')
    args=sequence(node['args'],2)
    count=0 if op in ('integer','symbol') else (1 if op.startswith('unary') else 2)
    if len(args)!=count:raise ObjectError('invalid expression arity')
    if op=='integer':integer(node['value'],-(1<<256)+1,(1<<256)-1)
    elif op=='symbol':string(node['value'])
    elif node['value'] is not None:raise ObjectError('operator has a scalar value')
    decoded=tuple(decode_ast(a,depth+1,budget) for a in args)
    if any(a is None for a in decoded):raise ObjectError('missing AST operand')
    return Expr(op,node['value'],decoded)


def encode_value(value):
    return dict(addend=value.addend,terms=[dict(domain=k[0],name=k[1],coefficient=v) for k,v in sorted(value.terms.items())])


def decode_value(data):
    keys(data,['addend','terms']);integer(data['addend'],-(1<<256)+1,(1<<256)-1)
    terms={}
    for item in sequence(data['terms'],1):
        keys(item,['domain','name','coefficient'])
        if item['domain'] not in ('section','symbol'):raise ObjectError('invalid expression address domain')
        string(item['name']);integer(item['coefficient'],1,1)
        key=(item['domain'],item['name'])
        if key in terms:raise ObjectError('duplicate expression term')
        terms[key]=1
    return Value(data['addend'],terms)


def encode_span(item):
    return dict(file=item.file,line=item.line,include_stack=[list(x) for x in item.include_stack],macro_stack=[list(x) for x in item.macro_stack])


def document(module):
    from compiler.mcs96_assembler import RelocKind
    target,abi=identity()
    sections=[];symbols=[];fixups=[]
    for name,sec in sorted(module.sections.items()):
        if sec.location_counter not in (0,len(sec.data)+sec.zero_fill_size):raise ObjectError('section counter disagrees with storage')
        sections.append(dict(name=name,kind=sec.kind,flags=list(sec.flags),alignment=sec.alignment,initialized=bytes(sec.data).hex(),zero_fill=sec.zero_fill_size,load_region=sec.load_region,run_region=sec.run_region,bank_context=sec.bank_context,group=sec.group))
    for name,sym in sorted(module.symbols.items()):
        symbols.append(dict(name=name,section=sym.section,offset=sym.offset,value=sym.value,binding=sym.binding,kind=sym.kind,visibility=sym.visibility,size=sym.size,expression=encode_ast(sym.expression),source=encode_span(sym)))
    for r in module.relocations:
        relative=r.kind in (RelocKind.REL8,RelocKind.REL11,RelocKind.REL16)
        address_spaces={RelocKind.FAR32:'far-data',RelocKind.BANK16:'bank-selector',RelocKind.FUNC16:'callable-code',RelocKind.EH16:'unwind-code'}
        bits=r.bit_width or {RelocKind.ABS8:8,RelocKind.ABS16:16,RelocKind.ABS32:32,RelocKind.ABS64:64,RelocKind.REL8:8,RelocKind.REL11:11,RelocKind.REL16:16,RelocKind.FAR32:32,RelocKind.BANK16:16,RelocKind.FUNC16:16,RelocKind.EH16:16}[r.kind]
        value=r.expression if r.expression is not None else Value(r.addend,{('symbol',r.symbol):1} if r.symbol else {})
        fixups.append(dict(section=r.section,offset=r.offset,kind=r.kind.value,symbol=r.symbol,expression=encode_value(value),bit_width=bits,minimum=r.minimum if r.minimum is not None else 0,maximum=r.maximum if r.maximum is not None else (65535 if relative else (1<<bits)-1),alignment=r.alignment,mask=r.mask,pc_bias=r.pc_bias,signedness=r.signedness or ('signed' if relative else ('bit-pattern' if r.minimum is not None and r.minimum<0 else 'unsigned')),address_space=r.address_space or address_spaces.get(r.kind,('near-code' if relative else 'operand-field')),source=encode_span(r)))
    return dict(format='S76O',schema_version=1,target_id=getattr(module,'target_id',None) or target,abi_id=getattr(module,'abi_id',None) or abi,producer_id=getattr(module,'producer_id',None) or PRODUCER,dialect_id=getattr(module,'dialect_id',None) or DIALECT,name=module.name,sections=sections,symbols=symbols,fixups=fixups,groups=module.groups,source_files={str(k):v for k,v in module.source_files.items()},source_map=module.source_map,unwind=module.unwind)


def ingest(data,expected_target=None,expected_abi=None):
    from compiler.mcs96_assembler import ObjectModule,SectionData,SymbolDef,Relocation,RelocKind
    keys(data,['format','schema_version','target_id','abi_id','producer_id','dialect_id','name','sections','symbols','fixups','groups','source_files','source_map','unwind'])
    target,abi=identity()
    if data['format']!='S76O' or type(data['schema_version']) is not int or data['schema_version']!=1:raise ObjectError('unsupported S76O schema')
    if data['target_id']!=(expected_target or target) or data['abi_id']!=(expected_abi or abi):raise ObjectError('incompatible target/ABI identity')
    if data['dialect_id']!=DIALECT:raise ObjectError('incompatible assembly dialect')
    string(data['producer_id']);module=ObjectModule(string(data['name']))
    module.target_id=data['target_id'];module.abi_id=data['abi_id'];module.producer_id=data['producer_id']
    module.dialect_id=data['dialect_id']
    for s in sequence(data['sections'],1024):
        keys(s,['name','kind','flags','alignment','initialized','zero_fill','load_region','run_region','bank_context','group'])
        name=string(s['name'])
        if name in module.sections:raise ObjectError('duplicate object section')
        if s['kind'] not in ('code','data','bss'):raise ObjectError('unknown section kind')
        alignment=integer(s['alignment'],1,65536)
        if alignment&(alignment-1):raise ObjectError('invalid section alignment')
        raw=s['initialized']
        if not isinstance(raw,str) or len(raw)>131072 or len(raw)%2 or any(ch not in '0123456789abcdef' for ch in raw):raise ObjectError('invalid canonical section bytes')
        content=bytes.fromhex(raw);zero=integer(s['zero_fill'])
        if len(content)+zero>65536 or s['kind']=='bss' and content or s['kind']!='bss' and zero:raise ObjectError('invalid initialized/BSS storage')
        for key in ['load_region','run_region','bank_context','group']:string(s[key],True)
        section=SectionData(name,bytearray(content),location_counter=len(content)+zero,alignment=alignment,kind=s['kind'],zero_fill_size=zero,group=s['group'],load_region=s['load_region'],run_region=s['run_region'],bank_context=s['bank_context'])
        if s['flags']!=list(section.flags):raise ObjectError('incompatible section flags')
        module.sections[name]=section
    def section(name):
        if name not in module.sections:raise ObjectError(f'unknown object section {name}')
        return module.sections[name]
    for s in sequence(data['symbols'],65536):
        keys(s,['name','section','offset','value','binding','kind','visibility','size','expression','source'])
        name=string(s['name'])
        if name in module.symbols:raise ObjectError('duplicate object symbol')
        if s['binding'] not in ('global','local','extern','weak') or s['kind'] not in ('notype','function','object') or s['visibility'] not in ('default','hidden'):raise ObjectError('invalid symbol attributes')
        integer(s['offset'],-(1<<256)+1 if s['expression'] is not None else 0,(1<<256)-1)
        if s['value'] is not None:integer(s['value'],-(1<<256)+1,(1<<256)-1)
        if s['size'] is not None:integer(s['size'])
        expression=decode_ast(s['expression'])
        if s['section'] is not None:
            owner=section(s['section'])
            if expression is None and s['offset']>owner.location_counter:raise ObjectError('symbol offset outside section')
            owner.local_symbols.append(name)
        if s['binding']=='extern' and (s['section'] is not None or s['value'] is not None or expression is not None):raise ObjectError('extern symbol contains a definition')
        module.symbols[name]=SymbolDef(name,s['section'],s['offset'],s['value'],binding=s['binding'],expression=expression,kind=s['kind'],visibility=s['visibility'],size=s['size'],**span(s['source']))
    occupied={}
    for f in sequence(data['fixups']):
        keys(f,['section','offset','kind','symbol','expression','bit_width','minimum','maximum','alignment','mask','pc_bias','signedness','address_space','source'])
        owner=section(f['section']);offset=integer(f['offset']);bits=integer(f['bit_width'],1,64)
        try:kind=RelocKind(f['kind'])
        except (ValueError,TypeError) as exc:raise ObjectError('unknown fixup encoding') from exc
        expected={RelocKind.ABS8:8,RelocKind.ABS16:16,RelocKind.ABS32:32,RelocKind.ABS64:64,RelocKind.REL8:8,RelocKind.REL11:11,RelocKind.REL16:16,RelocKind.FAR32:32,RelocKind.BANK16:16,RelocKind.FUNC16:16,RelocKind.EH16:16}[kind]
        if bits!=expected or offset+(bits+7)//8>len(owner.data):raise ObjectError('fixup width/site outside initialized section')
        minimum=integer(f['minimum'],-(1<<63),(1<<64)-1);maximum=integer(f['maximum'],minimum,(1<<64)-1)
        if kind.name.startswith('ABS') and (minimum<-(1<<(bits-1)) or maximum>(1<<bits)-1):raise ObjectError('fixup range exceeds encoding')
        alignment=integer(f['alignment'],1,65536)
        if alignment&(alignment-1):raise ObjectError('invalid fixup alignment')
        if f['mask'] is not None:
            integer(f['mask'],1,255)
            if bits!=8 or kind is not RelocKind.ABS8 or maximum>f['mask']:raise ObjectError('invalid fixup field mask')
        integer(f['pc_bias'],0,65536)
        if f['signedness'] not in ('signed','unsigned','bit-pattern'):raise ObjectError('invalid fixup signedness')
        if kind.name.startswith('ABS') and (f['signedness']=='unsigned' and minimum<0 or f['signedness']=='signed' and maximum>(1<<(bits-1))-1):raise ObjectError('fixup signedness/range mismatch')
        spaces={RelocKind.FAR32:'far-data',RelocKind.BANK16:'bank-selector',RelocKind.FUNC16:'callable-code',RelocKind.EH16:'unwind-code'}
        if f['address_space'] not in ('near-code','operand-field','near-data','far-data','bank-selector','callable-code','unwind-code'):raise ObjectError('unsupported fixup address space')
        if kind in spaces and (f['address_space']!=spaces[kind] or minimum<0 or maximum>(1<<bits)-1 or f['mask'] is not None):raise ObjectError('invalid address fixup contract')
        if kind not in spaces and f['address_space'] in spaces.values():raise ObjectError('address space requires typed address fixup')
        masks=[7,255] if kind is RelocKind.REL11 else ([f['mask']] if f['mask'] is not None else [255]*((bits+7)//8))
        for index,mask in enumerate(masks):
            key=(f['section'],offset+index)
            if occupied.get(key,0)&mask:raise ObjectError('overlapping fixup fields')
            occupied[key]=occupied.get(key,0)|mask
        symbol=f['symbol']
        if not isinstance(symbol,str) or len(symbol)>4096:raise ObjectError('invalid fixup symbol')
        value=decode_value(f['expression'])
        for domain,name in value.terms:
            if domain=='section':section(name)
        module.relocations.append(Relocation(f['section'],offset,kind,symbol,expression=value,bit_width=bits,minimum=minimum,maximum=maximum,alignment=alignment,mask=f['mask'],pc_bias=f['pc_bias'],signedness=f['signedness'],address_space=f['address_space'],**span(f['source'])))
    groups=data['groups']
    if not isinstance(groups,dict) or len(groups)>4096:raise ObjectError('invalid object groups')
    members=set()
    for name,g in groups.items():
        string(name);keys(g,['selection','sections'])
        if g['selection']!='any':raise ObjectError('unsupported COMDAT selection')
        for member in sequence(g['sections'],1024):
            sec=section(member)
            if member in members or sec.group!=name:raise ObjectError('inconsistent COMDAT membership')
            members.add(member)
    if any(s.group is not None and s.name not in members for s in module.sections.values()):raise ObjectError('missing COMDAT membership')
    files=data['source_files']
    if not isinstance(files,dict) or len(files)>65535:raise ObjectError('invalid source file map')
    for key,value in files.items():
        if not isinstance(key,str) or not key.isascii() or not key.isdigit() or str(int(key))!=key:raise ObjectError('invalid source file id')
        integer(int(key),1,65535);module.source_files[int(key)]=string(value)
    for m in sequence(data['source_map']):
        keys(m,['section','offset','file_id','line','column']);sec=section(m['section']);integer(m['offset'],0,sec.location_counter)
        if type(m['file_id']) is not int or m['file_id'] not in module.source_files:raise ObjectError('unknown source file id')
        integer(m['line'],1,0x7fffffff);integer(m['column'],0,0x7fffffff)
    for frame in sequence(data['unwind']):
        keys(frame,['section','start','end','operations']);sec=section(frame['section']);integer(frame['start'],0,sec.location_counter);integer(frame['end'],frame['start'],sec.location_counter)
        for op in sequence(frame['operations']):
            keys(op,['offset','operation','values']);integer(op['offset'],frame['start'],frame['end'])
            if op['operation'] not in ('.cfi_def_cfa','.cfi_offset','.cfi_restore'):raise ObjectError('unknown unwind operation')
            values=sequence(op['values'],2)
            if len(values)!=(1 if op['operation']=='.cfi_restore' else 2):raise ObjectError('invalid unwind arity')
            integer(values[0],0,255)
            if len(values)>1:integer(values[1],-65536,65536)
    module.groups=groups;module.source_map=data['source_map'];module.unwind=data['unwind']
    return module


def dumps(module):
    data=document(module);ingest(data)
    result=(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode('utf-8')
    if len(result)>MAX_BYTES:raise ObjectError('object exceeds 16MiB')
    return result


def loads(payload,**expected):
    if not isinstance(payload,(str,bytes)) or len(payload)>MAX_BYTES:raise ObjectError('invalid or oversized object document')
    def unique(pairs):
        d={}
        for key,value in pairs:
            if key in d:raise ObjectError(f'duplicate JSON field {key}')
            d[key]=value
        return d
    try:return ingest(json.loads(payload,object_pairs_hook=unique),**expected)
    except (TypeError,KeyError,UnicodeError,RecursionError,ValueError) as exc:
        if isinstance(exc,ObjectError):raise
        raise ObjectError(f'invalid object document: {exc}') from exc


def write_object(path,module):
    payload=dumps(module);path=Path(path)
    if path.suffix.lower()!='.s76o':raise ObjectError('object output must use .s76o extension')
    path.parent.mkdir(parents=True,exist_ok=True);temporary=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix=path.name+'.',delete=False) as handle:
            temporary=Path(handle.name);handle.write(payload)
        os.replace(temporary,path)
    finally:
        if temporary is not None and temporary.exists():temporary.unlink()


def read_object(path,**expected):
    path=Path(path)
    if path.stat().st_size>MAX_BYTES:raise ObjectError('object exceeds 16MiB')
    return loads(path.read_bytes(),**expected)
