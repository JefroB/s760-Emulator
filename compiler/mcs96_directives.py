"""Compiler-facing directive grammar and metadata helpers (source-first v3)."""
import json,re
from compiler.mcs96_preprocessor import split_arguments
from compiler.mcs96_expressions import parse_expression

WIDTHS={'.byte':1,'.word':2,'.long':4,'.quad':8,'.faraddr':4,'.bankaddr':2,'.funcaddr':2,'.unwindaddr':2}
METADATA={'.type','.size','.hidden','.comdat','.file','.loc','.cfi_startproc','.cfi_endproc','.cfi_def_cfa','.cfi_offset','.cfi_restore'}


def string_bytes(text,terminated=False):
    output=bytearray()
    for part in split_arguments(text):
        try:value=json.loads(part)
        except (ValueError,TypeError) as exc:raise ValueError('string directive requires JSON-escaped double-quoted strings') from exc
        if not isinstance(value,str):raise ValueError('string directive requires quoted strings')
        try:output.extend(value.encode('utf-8'))
        except UnicodeError as exc:raise ValueError('invalid Unicode string') from exc
        if terminated:output.append(0)
    if not text.strip():raise ValueError('string directive requires a string')
    return bytes(output)


def section_spec(text):
    parts=split_arguments(text)
    if not parts or not re.fullmatch(r'[A-Za-z_.$][\w.$]*',parts[0]):raise ValueError('section requires a single section name')
    attrs={}
    for part in parts[1:]:
        key,sep,value=part.partition('=');key=key.strip();value=value.strip()
        if not sep or key in attrs or key not in ('kind','align','group','load','run','bank'):raise ValueError(f'invalid or duplicate section attribute {part}')
        if key=='align':
            try:alignment=int(value,0)
            except ValueError:raise ValueError('section alignment must be an integer literal')
            if not 1<=alignment<=65536 or alignment&(alignment-1):raise ValueError('section alignment must be a power of two in 1..65536')
            attrs['alignment']=alignment
        elif key=='kind':
            if value not in ('code','data','bss'):raise ValueError('section kind must be code, data or bss')
            attrs[key]=value
        else:
            if not re.fullmatch(r'[A-Za-z_.$][\w.$]*|0x[0-9a-fA-F]+|[0-9]+',value):raise ValueError(f'invalid {key} section attribute')
            attrs[key]=value
    return parts[0],attrs


def validate(name,operand):
    if name in ('.ascii','.asciz'):string_bytes(operand,name=='.asciz');return
    if name in ('.long','.quad','.faraddr','.bankaddr','.funcaddr','.unwindaddr'):
        items=split_arguments(operand)
        if not items:raise ValueError(f'{name} requires data')
        for item in items:parse_expression(item)
        return
    if name not in METADATA:return
    parts=split_arguments(operand)
    counts={'.type':(2,),'.size':(2,),'.hidden':None,'.comdat':(1,),'.file':(2,),'.loc':(2,3),'.cfi_startproc':(0,),'.cfi_endproc':(0,),'.cfi_def_cfa':(2,),'.cfi_offset':(2,),'.cfi_restore':(1,)}
    allowed=counts[name]
    if (allowed is not None and len(parts) not in allowed) or name=='.hidden' and not parts:raise ValueError(f'{name} has invalid argument count')
    if name in ('.type','.size','.hidden','.comdat'):
        for token in (parts if name=='.hidden' else parts[:1]):
            if not re.fullmatch(r'[A-Za-z_.$][\w.$]*',token):raise ValueError(f'{name} requires symbol names')
    if name=='.type' and parts[1] not in ('function','object','notype'):raise ValueError('symbol type must be function, object or notype')
    if name=='.size':parse_expression(parts[1])
    if name=='.file':
        string_bytes(parts[1])
        if not 1<=int(parts[0],0)<=65535:raise ValueError('source file id must be 1..65535')
    if name=='.loc':
        if not 1<=int(parts[0],0)<=65535 or not 1<=int(parts[1],0)<=0x7fffffff or len(parts)==3 and not 0<=int(parts[2],0)<=0x7fffffff:raise ValueError('invalid source location')
    if name.startswith('.cfi_'):
        for token in parts:parse_expression(token)
