"""Authored source expressions, typed operand fields and stable layout.

The byte encoder stays shared with the export adapter. This frontend supplies
only validated numeric operands to it; unresolved values retain their own field
contract and source site. Symbolic indexes default to explicit 16-bit width.
"""
from dataclasses import dataclass, replace
import re
from compiler import mcs96_isa as isa
from compiler.mcs96_expressions import Expr,Value,Resolver,parse_expression
from compiler.mcs96_target import instruction_manifest,validate_register_operands


@dataclass
class Field:
    value: Value
    offset: int = 0
    width: int = 1
    minimum: int = 0
    maximum: int = 255
    alignment: int = 1
    mask: int | None = None
    relative: int = 0
    pc_bias: int = 0
    source_symbol: str = ''


def _value(text,resolver):
    # Keep the established R40/RW40/RL40 register spelling as a lexical literal.
    text=re.sub(r'\bR[WL]?([0-9A-F]+)\b',lambda m:str(int(m[1],16)),text)
    return resolver.expression(text)


def preserve_group_reference(value,text,symbols,group_symbols):
    if value.absolute:return value
    candidates=[n for n in parse_expression(text).names() if n in group_symbols and symbols[n].section is not None and value.terms=={('section',symbols[n].section):1}]
    if len(candidates)==1:
        n=candidates[0];return Value(value.addend-symbols[n].offset,{('symbol',n):1})
    return value


def encode_authored(assembler,mnemonic,operands,symbols,location=0,file=None,line=None,section=None,sizing=False,group_symbols=()):
    from compiler.mcs96_assembler import Relocation,RelocKind,_BRANCH_RELOC_KIND
    if mnemonic not in isa.MCS96_MNEMONICS:raise ValueError(f"Unrecognized MCS-96 instruction mnemonic: '{mnemonic}'")
    if mnemonic in isa.NO_OPERAND_ENCODINGS:
        if operands.strip():raise ValueError(f"Zero-operand instruction '{mnemonic}' does not take operands: '{operands}'")
        return isa.EncodedInstruction(data=isa.NO_OPERAND_ENCODINGS[mnemonic])
    resolver=Resolver(symbols,Value(location,{('section',section):1}) if section else Value(location))
    fields=[];rendered=[]
    def term(text):
        text=text.strip()
        if sizing and parse_expression(text).names() and not re.fullmatch(r'R[WL]?[0-9A-F]+',text):
            value=Value(0,{('symbol','::sizing'):1})
        else:value=preserve_group_reference(_value(text,resolver),text,symbols,group_symbols)
        names=parse_expression(text).names()-{'.'}
        fields.append(Field(value,source_symbol=next(iter(names)) if len(names)==1 else ''))
        return value.addend if value.absolute else 0x40
    for token in isa._split_operands(operands):
        token=token.strip()
        if '[' in token:
            m=re.fullmatch(r'(.*?)\[([^\[\]]+)\](\+?)',token)
            if not m:raise ValueError(f'invalid memory operand {token!r}')
            disp,reg,increment=m.groups()
            if disp:
                if increment:raise ValueError('indexed operand cannot also autoincrement')
                forced=None
                if disp.endswith((':8',':16')):disp,forced=disp.rsplit(':',1)
                number=term(disp)
                # An expression which depends on layout or a linked value never
                # silently shrinks on the emission pass. An explicit :8 opts in.
                if forced is None and (not fields[-1].value.absolute or parse_expression(disp).names()):forced='16'
                prefix=str(number)+(f':{forced}' if forced else '')
            else:prefix=''
            rendered.append(f'{prefix}[{term(reg)}]{increment}')
        else:
            immediate=token.startswith('#')
            rendered.append(('#' if immediate else '')+str(term(token[1:] if immediate else token)))
    form,ops=isa.classify_operands(', '.join(rendered),mnemonic)
    # The placeholder must satisfy each semantic domain. Shift immediate and
    # bit/key fields cannot use the generic register placeholder 40H.
    if mnemonic in isa.SHIFT_OPCODES and ops[1].is_immediate and not fields[1].value.absolute:
        ops[1].value=0
    if mnemonic in ('JBC','JBS') and not fields[1].value.absolute:ops[1].value=0
    result=isa.encode(mnemonic,form,ops)
    validate_register_operands(mnemonic,form,ops,assembler.target_profile)
    n=len(result.data)
    def field(i,offset,width=1,minimum=0,maximum=None,alignment=1,mask=None,relative=0):
        f=fields[i];f.offset=offset;f.width=width;f.minimum=minimum
        f.maximum=(1<<(8*width))-1 if maximum is None else maximum
        f.alignment=alignment;f.mask=mask;f.relative=relative;f.pc_bias=n-offset
    if mnemonic in _BRANCH_RELOC_KIND and mnemonic not in ('JBC','JBS','DJNZ','DJNZW'):
        bits={'SJMP':11,'SCALL':11,'LJMP':16,'LCALL':16}.get(mnemonic,8)
        field(0,0 if bits==11 else 1,1 if bits==8 else 2,relative=bits)
    elif mnemonic in ('JBC','JBS'):
        field(0,1);field(1,0,maximum=7,mask=7);field(2,2,relative=8)
    elif mnemonic in ('DJNZ','DJNZW'):
        field(0,1);field(1,2,relative=8)
    elif mnemonic in isa.SHIFT_OPCODES:
        field(0,2);field(1,1,minimum=0 if ops[1].is_immediate else (0 if mnemonic=='NORML' else 24),maximum=15 if ops[1].is_immediate else 255)
    elif mnemonic in isa.SINGLE_OPERAND_OPCODES or mnemonic=='IDLPD':field(0,1)
    elif mnemonic in ('CMPL','BMOV','BMOVI'):
        field(0,2);field(1,1)
    elif mnemonic=='BR':field(0,1,maximum=254,alignment=2,mask=254)
    else:
        start=1 if mnemonic in isa.STORE_BASE_OPCODES else 0
        offset=2 if mnemonic in isa.FE_MULDIV_MNEMONICS else 1
        if form in (isa.OperandForm.INDEXED_SHORT,isa.OperandForm.INDEXED_LONG):
            width=1 if form is isa.OperandForm.INDEXED_SHORT else 2
            field(start,offset+1,width,-128 if width==1 else -32768,127 if width==1 else 65535)
            field(start+1,offset,maximum=254,alignment=2,mask=254)
            end=start+2;offset+=1+width
        elif form in (isa.OperandForm.INDIRECT,isa.OperandForm.INDIRECT_AUTOINC):
            field(start,offset,maximum=254,alignment=2,mask=254);end=start+1;offset+=1
        elif form is isa.OperandForm.IMMEDIATE:
            width=2 if mnemonic=='PUSH' else isa._immediate_width(mnemonic)
            field(start,offset,width,-(1<<(width*8-1)));end=start+1;offset+=width
        else:field(start,offset);end=start+1;offset+=1
        for i in range(end,len(fields)):field(i,offset);offset+=1
        if start:field(0,n-1)
    # Apply primary target register alignment to every field, including unresolved
    # ones. Manifest roles use parsed operand order, as does the flattened list.
    entry=next((e for e in instruction_manifest()['instructions'] if e['mnemonic']==mnemonic),None)
    if entry and assembler.target_profile=='s80c196kb':
        mode={isa.OperandForm.DIRECT:'direct',isa.OperandForm.IMMEDIATE:'immediate',isa.OperandForm.INDIRECT:'indirect',isa.OperandForm.INDIRECT_AUTOINC:'autoincrement',isa.OperandForm.INDEXED_SHORT:'indexed-short',isa.OperandForm.INDEXED_LONG:'indexed-long'}[form]
        forms={f['id']:f for f in entry['forms']}
        key=f'{len(ops)-(1 if "indexed" in mode else 0)}-{mode}'
        selected=forms.get(key) or forms.get(mode)
        if selected is None and 'immediate-count' in forms:selected=forms['immediate-count' if ops[-1].is_immediate else 'register-count']
        if selected is None and len(forms)==1:selected=next(iter(forms.values()))
        pos=0
        if selected:
            for role in selected['operands']:
                if role['domain'] in ('direct','register-byte-address'):
                    fields[pos].alignment=role.get('alignment',1)
                pos+=2 if role['domain'].startswith('indexed-') else 1
    fixes=[]
    for f in fields:
        if not f.relative and f.value.absolute:
            v=f.value.addend
            if not f.minimum<=v<=f.maximum or v%f.alignment:
                raise ValueError(f'{mnemonic} field requires {f.minimum}..{f.maximum}, alignment {f.alignment}; got {v}')
        if f.relative or not f.value.absolute:
            kind={8:RelocKind.REL8,11:RelocKind.REL11,16:RelocKind.REL16}.get(f.relative,RelocKind.ABS8 if f.width==1 else RelocKind.ABS16)
            symbol=f.source_symbol or next((key[1] for key in f.value.terms if key[0]=='symbol'),'')
            fixes.append(Relocation(section or '',f.offset,kind,symbol,expression=f.value,bit_width=f.relative or f.width*8,minimum=f.minimum,maximum=f.maximum,alignment=f.alignment,mask=f.mask,pc_bias=f.pc_bias,file=file,line=line,signedness='signed' if f.relative or f.maximum==127 else ('bit-pattern' if f.minimum<0 else 'unsigned'),address_space='near-code' if f.relative else 'operand-field'))
    result.fixups=fixes
    data=bytearray(result.data)
    for f in fixes:
        if f.kind in (RelocKind.REL8,RelocKind.REL11,RelocKind.REL16):continue
        if f.mask is not None:data[f.offset]&=~f.mask
        else:data[f.offset:f.offset+f.bit_width//8]=bytes(f.bit_width//8)
    result.data=bytes(data)
    # Preserve the legacy single-site API for existing callers only when exact.
    result.relocation=None;result.symbol=None;result.addend=0
    if len(fixes)==1:
        f=fixes[0];result.relocation=(f.offset,1 if f.kind is RelocKind.REL8 else (2 if f.kind in (RelocKind.REL11,RelocKind.REL16) else f.bit_width//8))
        result.symbol=f.symbol;result.addend=f.expression.addend
        if f.symbol:
            base=resolver.symbol(f.symbol)
            if base.terms==f.expression.terms:result.addend-=base.addend
        elif f.expression.terms:
            result.relocation=None  # A section anchor requires the typed view.
        if f.mask is not None:result.relocation=None
    return result


def assemble_parsed(assembler,parsed,module):
    from compiler.mcs96_assembler import Directive as D,SymbolDef,AssemblerError,DEFAULT_SECTION,Relocation,RelocKind
    from compiler.mcs96_directives import WIDTHS,METADATA,section_spec,string_bytes
    from compiler.mcs96_preprocessor import split_arguments
    bindings={};binding_sites={};scope=None;scopes={():None};lines=[];section_options={}
    def error(exc,source):
        calls=''.join(f'\n  expanded {name} at {file}:{number}' for file,number,name in getattr(source,'macro_stack',()))
        return AssemblerError(str(exc)+calls,source.file,source.line)
    # Dot-prefixed local labels are scoped by the preceding non-dot label, and
    # remain local to the module even when two input files use identical names.
    def qualify(text):
        def name(m):
            n=m[0]
            if n.startswith('.') and n!='.':
                if scope is None:raise ValueError(f'local label {n} has no enclosing label')
                return scope+n
            return n
        return re.sub(r'(?<![\w.])[A-Za-z_.$][\w.$]*',name,text)
    for original in parsed:
        pl=replace(original)
        context=pl.macro_stack
        parent=context
        while parent not in scopes:parent=parent[:-1]
        scope=scopes.get(context,scopes[parent])
        try:
            if pl.label:
                if pl.label.startswith('.'):
                    pl.label=qualify(pl.label);bindings[pl.label]='local'
                else:scope=pl.label;scopes[context]=scope
            if pl.mnemonic:pl.operands=qualify(pl.operands)
            if pl.directive is D.SECTION:
                name,attrs=section_spec(pl.directive_operand)
                previous=section_options.setdefault(name,{})
                for key,value in attrs.items():
                    if key in previous and previous[key]!=value:raise ValueError(f'conflicting section attribute {name} {key}')
                    previous[key]=value
                pl.directive_operand=name
            if pl.directive not in (D.SECTION,D.INCLUDE,D.PAGE,D.ASCII,D.ASCIZ,D.FILE,D.LOC) and pl.directive_operand:
                pl.directive_operand=qualify(pl.directive_operand)
            if pl.directive in (D.GLOBAL,D.LOCAL,D.EXTERN,D.WEAK):
                for name in pl.directive_operand.split(','):
                    name=name.strip();binding=pl.directive.value[1:]
                    previous=bindings.get(name)
                    # .extern plus .weak is a weak declaration; a later local
                    # definition is accepted and gets weak binding.
                    if previous and previous!=binding and {previous,binding}!={'extern','weak'}:
                        raise ValueError(f'conflicting binding for symbol {name}')
                    bindings[name]='weak' if 'weak' in (previous,binding) else binding
                    binding_sites[name]=pl
            if pl.directive is D.EQU:
                name,text=pl.directive_operand.split(',',1);name=name.strip()
                assembler._check_duplicate(module,name,pl.file,pl.line)
                expression=parse_expression(text)
                if '.' in expression.names():
                    anchor=f'::location:{len(lines)}'
                    def bind_current(e):
                        return Expr('symbol',anchor) if e.op=='symbol' and e.value=='.' else replace(e,args=tuple(bind_current(a) for a in e.args))
                    expression=bind_current(expression)
                module.symbols[name]=SymbolDef(name,None,file=pl.file,line=pl.line,expression=expression,include_stack=pl.include_stack,macro_stack=pl.macro_stack)
            lines.append(pl)
        except ValueError as exc:raise error(exc,pl) from exc
    # Resolve forward absolute equates before measuring any instruction. Cycles
    # are diagnosed before allocating bytes, even when an equate is unused.
    # Predeclare sections so forward label differences retain their class.
    declared_section=DEFAULT_SECTION
    for index,pl in enumerate(lines):
        if pl.label:
            assembler._check_duplicate(module,pl.label,pl.file,pl.line)
            module.symbols[pl.label]=SymbolDef(pl.label,declared_section,file=pl.file,line=pl.line,include_stack=pl.include_stack,macro_stack=pl.macro_stack)
        if pl.directive is D.EQU:
            sym=module.symbols[pl.directive_operand.split(',',1)[0].strip()]
            anchor=f'::location:{index}'
            if anchor in sym.expression.names():
                module.symbols[anchor]=SymbolDef(anchor,declared_section,file=pl.file,line=pl.line,binding='local')
        if pl.directive is D.SECTION:declared_section=pl.directive_operand
    for name,sym in module.symbols.items():sym.binding=bindings.get(name,sym.binding)
    resolver=Resolver(module.symbols)
    for name in module.symbols:
        try:resolver.symbol(name)
        except ValueError as exc:
            sym=module.symbols[name];raise error(exc,sym) from exc
    current=assembler._get_section(module,DEFAULT_SECTION);locations={};ready=set()
    for name,attrs in section_options.items():
        section=assembler._get_section(module,name)
        section.kind=attrs.get('kind','bss' if name=='.bss' else ('data' if name in ('.data','.rodata') else 'code'))
        for key,value in attrs.items():setattr(section,{'load':'load_region','run':'run_region','bank':'bank_context'}.get(key,key),value)
        if section.group:module.groups.setdefault(section.group,{'selection':'any','sections':[]})['sections'].append(name)
    def available(name,active=()):
        if name=='.':return True
        if name in active:return False
        sym=module.symbols.get(name)
        if sym is None:return False
        if sym.section is not None:return name in ready
        return sym.expression is not None and all(available(n,active+(name,)) for n in sym.expression.names())
    def integer(text,pl):
        if not all(available(name) for name in parse_expression(text).names()):
            raise ValueError(f'layout directive requires resolved absolute constant: {text}')
        value=Resolver(module.symbols,Value(current.location_counter,{('section',current.name):1})).expression(text)
        if not value.absolute:raise ValueError(f'layout directive requires absolute constant: {text}')
        if not 0<=value.addend<=65536:raise ValueError('layout constant must be 0..65536')
        return value.addend
    for index,pl in enumerate(lines):
        try:
            locations[index]=(current.name,current.location_counter)
            if pl.label:
                module.symbols[pl.label].offset=current.location_counter
                current.local_symbols.append(pl.label);ready.add(pl.label)
            if pl.directive is D.EQU:
                anchor=f'::location:{index}'
                if anchor in module.symbols[pl.directive_operand.split(',',1)[0].strip()].expression.names():
                    module.symbols[anchor].offset=current.location_counter;ready.add(anchor)
            if pl.directive is D.SECTION:current=assembler._get_section(module,pl.directive_operand)
            elif pl.directive is D.ORG:
                target=integer(pl.directive_operand,pl)
                if target<current.location_counter:raise ValueError('cannot move location counter backward')
                current.location_counter=target
            elif pl.directive is D.ALIGN:current.location_counter=assembler._align_up(current.location_counter,integer(pl.directive_operand,pl),pl)
            elif pl.directive is D.SPACE:current.location_counter+=integer(pl.directive_operand,pl)
            elif pl.directive and pl.directive.value in WIDTHS:
                if current.kind=='bss':raise ValueError('initialized data is not permitted in BSS')
                current.location_counter+=len(split_arguments(pl.directive_operand))*WIDTHS[pl.directive.value]
            elif pl.directive in (D.ASCII,D.ASCIZ):
                if current.kind=='bss':raise ValueError('initialized strings are not permitted in BSS')
                current.location_counter+=len(string_bytes(pl.directive_operand,pl.directive is D.ASCIZ))
            elif pl.mnemonic:
                if current.kind=='bss':raise ValueError('instructions are not permitted in BSS')
                from compiler.mcs96_target import validate_instruction
                validate_instruction(pl.mnemonic,assembler.target_profile)
                current.location_counter+=len(encode_authored(assembler,pl.mnemonic,pl.operands,module.symbols,current.location_counter,pl.file,pl.line,current.name,sizing=True).data)
            if current.location_counter>65536:raise ValueError('section exceeds 65536 bytes')
        except ValueError as exc:raise error(exc,pl) from exc
    for name,binding in bindings.items():
        if name not in module.symbols:
            if binding not in ('extern','weak'):raise AssemblerError(f'declared {binding} symbol {name} has no definition')
            site=binding_sites[name]
            module.symbols[name]=SymbolDef(name,None,binding=binding,file=site.file,line=site.line,include_stack=site.include_stack,macro_stack=site.macro_stack)
        else:
            if binding=='extern':raise AssemblerError(f'extern symbol {name} is also defined')
            module.symbols[name].binding=binding
    # Validate all equates with the final section offsets, retaining their AST.
    for sym in module.symbols.values():
        if sym.expression is not None:
            try:
                value=Resolver(module.symbols).symbol(sym.name).representable()
                if value.absolute:sym.value=value.addend
                elif len(value.terms)==1:
                    (domain,section_name),_=next(iter(value.terms.items()))
                    if domain=='section':sym.section=section_name;sym.offset=value.addend
            except ValueError as exc:raise error(exc,sym) from exc
    sizes={n:s.location_counter for n,s in module.sections.items()}
    for sec in module.sections.values():sec.location_counter=0
    current=module.sections[DEFAULT_SECTION];frame=None;frame_origin=None
    def pad(target,pl):
        if current.kind=='bss':
            if target<current.location_counter:raise ValueError('cannot move BSS location counter backward')
            current.zero_fill_size+=target-current.location_counter;current.location_counter=target
        else:assembler._pad_to(current,target,pl)
    def absolute(text):
        # Metadata describes this object's definition even when runtime references
        # to the same weak symbol must remain interposable until final linking.
        value=Resolver(module.symbols,Value(current.location_counter,{('section',current.name):1}),defined_weak=True).expression(text)
        if not value.absolute:raise ValueError(f'metadata requires absolute expression: {text}')
        return value.addend
    def metadata(pl):
        nonlocal frame,frame_origin
        args=split_arguments(pl.directive_operand or '');name=pl.directive.value
        if name=='.comdat':
            if current.group and current.group!=args[0]:raise ValueError('conflicting COMDAT group')
            current.group=args[0];group=module.groups.setdefault(args[0],{'selection':'any','sections':[]})
            if current.name not in group['sections']:group['sections'].append(current.name)
        elif name in ('.type','.size','.hidden'):
            names=args if name=='.hidden' else args[:1]
            for symbol in names:
                if symbol not in module.symbols:raise ValueError(f'metadata symbol {symbol} must be defined or declared extern')
                sym=module.symbols[symbol]
                if name=='.type':sym.kind=args[1]
                elif name=='.hidden':sym.visibility='hidden'
                else:
                    size=absolute(args[1])
                    if not 0<=size<=65536:raise ValueError('symbol size must be 0..65536')
                    sym.size=size
        elif name=='.file':
            import json
            number=int(args[0],0);filename=json.loads(args[1])
            if number in module.source_files and module.source_files[number]!=filename:raise ValueError('conflicting source file id')
            module.source_files[number]=filename
        elif name=='.loc':
            number=int(args[0],0)
            if number not in module.source_files:raise ValueError('unknown source file id')
            module.source_map.append(dict(section=current.name,offset=current.location_counter,file_id=number,line=int(args[1],0),column=int(args[2],0) if len(args)==3 else 0))
        elif name=='.cfi_startproc':
            if frame is not None:raise ValueError('nested .cfi_startproc')
            frame=dict(section=current.name,start=current.location_counter,operations=[]);frame_origin=pl
        elif name=='.cfi_endproc':
            if frame is None or frame['section']!=current.name:raise ValueError('unbalanced CFI frame')
            frame['end']=current.location_counter;module.unwind.append(frame);frame=None
        elif name.startswith('.cfi_'):
            if frame is None or frame['section']!=current.name:raise ValueError('CFI operation outside its frame')
            values=[absolute(value) for value in args]
            if not 0<=values[0]<=255 or len(values)>1 and not -65536<=values[1]<=65536:raise ValueError('CFI register/offset out of range')
            frame['operations'].append(dict(offset=current.location_counter,operation=name,values=values))
    group_symbols={n for n,s in module.symbols.items() if s.binding!='local' and s.section in module.sections and module.sections[s.section].group}
    for index,pl in enumerate(lines):
        try:
            if pl.directive is D.SECTION:current=module.sections[pl.directive_operand]
            elif pl.directive is D.ORG:pad(integer(pl.directive_operand,pl),pl)
            elif pl.directive is D.ALIGN:pad(assembler._align_up(current.location_counter,integer(pl.directive_operand,pl),pl),pl)
            elif pl.directive is D.SPACE:
                size=integer(pl.directive_operand,pl)
                if current.kind=='bss':current.zero_fill_size+=size
                else:current.data.extend(bytes(size))
                current.location_counter+=size
            elif pl.directive and pl.directive.value in WIDTHS:
                width=WIDTHS[pl.directive.value]
                for text in split_arguments(pl.directive_operand):
                    value=Resolver(module.symbols,Value(current.location_counter,{('section',current.name):1})).expression(text)
                    value=preserve_group_reference(value,text,module.symbols,group_symbols)
                    special={'.faraddr':RelocKind.FAR32,'.bankaddr':RelocKind.BANK16,'.funcaddr':RelocKind.FUNC16,'.unwindaddr':RelocKind.EH16}.get(pl.directive.value)
                    if special and value.absolute:raise ValueError(f'{pl.directive.value} requires a relocatable symbol or section address')
                    if value.absolute:
                        if not -(1<<(width*8-1))<=value.addend<(1<<(width*8)):raise ValueError(f'data expression {text} exceeds {width*8}-bit field')
                        current.data.extend((value.addend&((1<<(width*8))-1)).to_bytes(width,'little'))
                    else:
                        kind=special or {1:RelocKind.ABS8,2:RelocKind.ABS16,4:RelocKind.ABS32,8:RelocKind.ABS64}[width]
                        module.relocations.append(Relocation(current.name,current.location_counter,kind,'',expression=value,bit_width=width*8,minimum=0 if special else -(1<<(width*8-1)),maximum=(1<<(width*8))-1,file=pl.file,line=pl.line,include_stack=pl.include_stack,macro_stack=pl.macro_stack,address_space={RelocKind.FAR32:'far-data',RelocKind.BANK16:'bank-selector',RelocKind.FUNC16:'callable-code',RelocKind.EH16:'unwind-code'}.get(kind)))
                        current.data.extend(bytes(width))
                    current.location_counter+=width
            elif pl.directive in (D.ASCII,D.ASCIZ):
                data=string_bytes(pl.directive_operand,pl.directive is D.ASCIZ);current.data.extend(data);current.location_counter+=len(data)
            elif pl.directive and pl.directive.value in METADATA:metadata(pl)
            elif pl.mnemonic:
                expected=locations[index]
                if expected!=(current.name,current.location_counter):raise ValueError('instruction layout changed between passes; use explicit indexed :8/:16 width')
                result=encode_authored(assembler,pl.mnemonic,pl.operands,module.symbols,current.location_counter,pl.file,pl.line,current.name,group_symbols=group_symbols)
                for fix in result.fixups:module.relocations.append(replace(fix,offset=current.location_counter+fix.offset,include_stack=pl.include_stack,macro_stack=pl.macro_stack))
                current.data.extend(result.data);current.location_counter+=len(result.data)
        except ValueError as exc:raise error(exc,pl) from exc
    for name,size in sizes.items():
        if len(module.sections[name].data)+module.sections[name].zero_fill_size!=size:raise AssemblerError(f'section {name} layout changed; use explicit widths')
    if frame is not None:raise error(ValueError('unclosed .cfi_startproc'),frame_origin)
