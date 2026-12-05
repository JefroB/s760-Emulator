"""Bounded source expansion with lazy includes and origin/call provenance."""
from dataclasses import replace
from pathlib import Path
import re
from compiler.mcs96_expressions import Resolver,parse_expression


def parse_expanded(lines):
    from compiler.mcs96_assembler import parse_line,AssemblerError
    result=[];expander=Expander()
    for line in lines:
        try:result.append(parse_line(line))
        except AssemblerError as exc:
            if line.macro_stack:raise expander.error(line,str(exc)) from exc
            raise
    return result


def split_arguments(text):
    parts=[];start=0;depth=0;quote=None;escape=False
    for i,ch in enumerate(text):
        if quote:
            if escape:escape=False
            elif ch=='\\':escape=True
            elif ch==quote:quote=None
        elif ch in ('"',"'"):quote=ch
        elif ch in '([':depth+=1
        elif ch in ')]':
            depth-=1
            if depth<0:raise ValueError('unbalanced argument delimiters')
        elif ch==',' and depth==0:parts.append(text[start:i].strip());start=i+1
    if quote or depth:raise ValueError('unclosed string or argument delimiters')
    if text.strip():parts.append(text[start:].strip())
    if any(not p for p in parts):raise ValueError('empty argument')
    return parts


class Expander:
    def __init__(self,include_dirs=()):
        self.include_dirs=[Path(p) for p in include_dirs];self.macros={};self.constants={}
        self.ordinal=0;self.processed=0;self.emitted=0

    def error(self,line,message):
        from compiler.mcs96_assembler import AssemblerError
        calls=''.join(f'\n  expanded {name} at {file}:{number}' for file,number,name in line.macro_stack)
        return AssemblerError(message+calls,line.file,line.line)

    def file(self,path,chain=(),include_stack=(),macro_stack=()):
        from compiler.mcs96_assembler import SourceLine,IncludeError
        path=Path(path).resolve()
        if path in chain:raise IncludeError('circular .include detected: '+' -> '.join(str(p) for p in chain+(path,)))
        if len(chain)>=32:raise IncludeError('include depth exceeds 32')
        try:lines=[SourceLine(str(path),n,text,include_stack,macro_stack) for n,text in enumerate(path.read_text(encoding='utf-8').splitlines(),1)]
        except OSError as exc:raise IncludeError(f'cannot read source file {path}: {exc}') from exc
        return self.lines(lines,chain+(path,))

    def condition(self,text,line):
        try:
            value=Resolver(self.constants).expression(text)
            if not value.absolute:raise ValueError('conditional requires a previously defined absolute constant')
            return bool(value.addend)
        except ValueError as exc:raise self.error(line,str(exc)) from exc

    def arguments(self,text,line):
        try:return split_arguments(text)
        except ValueError as exc:raise self.error(line,str(exc)) from exc

    def lines(self,lines,chain=()):
        from compiler.mcs96_assembler import SourceLine,SymbolDef,strip_comment,_split_label,_is_identifier,IncludeError,MCS96_MNEMONICS
        output=[];conditions=[];i=0
        def enabled():return not conditions or conditions[-1][2]
        def emit(line):
            self.emitted+=1
            if self.emitted>100000:raise self.error(line,'expanded source exceeds 100000 lines')
            output.append(line)
        while i<len(lines):
            line=lines[i];i+=1;self.processed+=1
            if self.processed>200000:raise self.error(line,'preprocessing exceeds 200000 source steps')
            code=strip_comment(line.text).strip();label,rest=_split_label(code)
            words=rest.split(None,1);command=words[0] if words else '';operand=words[1] if len(words)>1 else '';directive=command.lower()
            if label and directive in ('.macro','.endm','.if','.elseif','.else','.endif'):
                raise self.error(line,f'{directive} does not accept a label')
            if directive=='.macro':
                body=[]
                while i<len(lines) and strip_comment(lines[i].text).strip().lower()!='.endm':body.append(lines[i]);i+=1
                if i==len(lines):raise self.error(line,'macro missing .endm')
                i+=1
                if not enabled():continue
                header=operand.split(None,1);name=header[0].upper() if header else '';parameters=self.arguments(header[1],line) if len(header)>1 else []
                if not re.fullmatch(r'[A-Z_][A-Z0-9_]*',name) or name in MCS96_MNEMONICS or name in self.macros:raise self.error(line,f'invalid or duplicate macro name {name}')
                if len(body)>4096 or len(parameters)>32 or len(set(parameters))!=len(parameters) or any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',p) for p in parameters):raise self.error(line,'invalid macro parameters or body limit')
                self.macros[name]=(parameters,body);continue
            if directive=='.if':
                if len(conditions)>=32:raise self.error(line,'conditional depth exceeds 32')
                parent=enabled();chosen=self.condition(operand,line) if parent else False
                conditions.append([parent,chosen,parent and chosen,False]);continue
            if directive in ('.elseif','.else','.endif'):
                if not conditions:raise self.error(line,f'{directive} without .if')
                parent,chosen,active,seen_else=conditions[-1]
                if directive=='.endif':
                    if operand:raise self.error(line,'.endif takes no operand')
                    conditions.pop();continue
                if seen_else:raise self.error(line,f'{directive} after .else')
                if directive=='.else':
                    if operand:raise self.error(line,'.else takes no operand')
                    conditions[-1]=[parent,True,parent and not chosen,True]
                else:
                    test=self.condition(operand,line) if parent and not chosen else False
                    conditions[-1]=[parent,chosen or test,parent and not chosen and test,False]
                continue
            if not enabled():continue
            if directive=='.endm':raise self.error(line,'.endm without .macro')
            if directive=='.include':
                from compiler.mcs96_assembler import _unquote_include_target,_resolve_include
                target=_unquote_include_target(operand)
                if not target:raise self.error(line,'empty include target')
                resolved=_resolve_include(target,Path(line.file).parent,self.include_dirs)
                if resolved is None:raise IncludeError(f"unresolved .include target '{target}'",line.file,line.line)
                if label:emit(replace(line,text=label+':'))
                output.extend(self.file(resolved,chain,line.include_stack+((line.file,line.line),),line.macro_stack));continue
            macro=self.macros.get(command.upper())
            if macro:
                if len(line.macro_stack)>=32:raise self.error(line,'macro expansion depth exceeds 32')
                args=self.arguments(operand,line);parameters,body=macro
                if len(args)!=len(parameters):raise self.error(line,f'macro {command} expects {len(parameters)} arguments, got {len(args)}')
                values=dict(zip(parameters,args));self.ordinal+=1;prefix=f'__macro_{self.ordinal}_'
                stack=line.macro_stack+((line.file,line.line,command.upper()),);expanded=[];locals=set()
                for original in body:
                    text=re.sub(r'\$\{([A-Za-z_]\w*)\}',lambda m:values[m[1]] if m[1] in values else self._unknown(m[1],replace(original,macro_stack=stack)),original.text)
                    text=re.sub(r'\\([A-Za-z_]\w*)',lambda m:values.get(m[1],m[0]),text)
                    def local(m):
                        value=prefix+m[1];locals.add(value);return value
                    text=re.sub(r'%%([A-Za-z_]\w*)',local,text)
                    expanded.append(replace(original,text=text,macro_stack=stack))
                if label:emit(replace(line,text=label+':'))
                if locals:expanded.insert(0,SourceLine(line.file,line.line,'.local '+','.join(sorted(locals)),line.include_stack,stack))
                output.extend(self.lines(expanded,chain));continue
            if directive=='.equ':
                try:
                    name,text=operand.split(',',1);name=name.strip()
                    if not _is_identifier(name):raise ValueError('invalid constant name')
                    if name in self.constants:
                        first=self.constants[name];raise ValueError(f'duplicate symbol {name} (first defined at {first.file}:{first.line})')
                    self.constants[name]=SymbolDef(name,None,expression=parse_expression(text),file=line.file,line=line.line)
                except ValueError as exc:raise self.error(line,str(exc)) from exc
            emit(line)
        if conditions:raise self.error(lines[-1] if lines else SourceLine('<input>',1,''),'unclosed .if')
        return output

    def _unknown(self,name,line):raise self.error(line,f'unknown macro parameter {name}')
