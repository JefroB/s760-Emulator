"""Prototype target C11/C++17 -> LLVM IR -> MCS96 assembly -> S76O.

The identified target backend remains distinct from the full freestanding
language/runtime profile and installed SDK driver. No host headers,
libraries, data-layout substitution or MSP430 code-generation fallback.
"""
from dataclasses import dataclass
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import dumps, write_object

ROOT=Path(__file__).resolve().parents[1]
TOOL_CONFIG=ROOT/'compiler/llvm/prototype-tools.json'
DEFAULT_TOOLS=Path(json.loads(TOOL_CONFIG.read_text(encoding='utf-8'))['directory']) if TOOL_CONFIG.is_file() else ROOT/'compiler/llvm/bin'
if not DEFAULT_TOOLS.is_absolute():
    DEFAULT_TOOLS = ROOT / DEFAULT_TOOLS
SYSROOT=ROOT/'compiler/sysroot'


class CompileError(ValueError):
    pass


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


_IR_GLOBAL=re.compile(r'^@([-a-zA-Z$._][-a-zA-Z$._0-9]*) = ([^=]*?)\b(global|constant)\b')
_DATA_SECTION=re.compile(r'^(\s*\.section )\.data\.([^,\s]+)(,kind=data,.*)$')


def read_only_symbols(ir_text):
    """Assembly names of defined IR globals that the frontend marks ``constant``.

    The backend prints every initialized global as ``.data.<name>``. Constness
    is only kept in the IR, so it is read here. The names follow
    MCS96ObjectFile::getNameWithPrefix: a private global gets ELF's ``.L``
    prefix, and a local name that starts with ``.`` becomes
    ``MC96_private_global_<rest>``. Quoted IR names are skipped, so their
    sections stay writable ``.data`` (the safe default).
    """
    names=set()
    for line in ir_text.splitlines():
        match=_IR_GLOBAL.match(line)
        if not match or match.group(3)!='constant':continue
        attrs=match.group(2).split()
        if 'external' in attrs or 'extern_weak' in attrs or 'thread_local' in attrs:continue
        name=match.group(1)
        if 'private' in attrs:name='.L'+name
        if ('private' in attrs or 'internal' in attrs) and name.startswith('.'):
            name='MC96_private_global_'+name[1:]
        names.add(name)
    return names


def mark_read_only_sections(assembly_text, ir_text):
    """Rename ``.data.<sym>`` to ``.rodata.<sym>`` for IR ``constant`` globals.

    Only the section name changes; kind, alignment, group and bytes stay the
    same. Compiler-owned ``.data.sjlj.*`` and ``.data.funcptr.*`` are never
    renamed. Returns the new text and the renamed symbols.
    """
    constants=read_only_symbols(ir_text);renamed=[];lines=[]
    for line in assembly_text.split('\n'):
        match=_DATA_SECTION.match(line)
        if match and match.group(2) in constants and not match.group(2).startswith(('sjlj.','funcptr.')):
            line=f'{match.group(1)}.rodata.{match.group(2)}{match.group(3)}';renamed.append(match.group(2))
        lines.append(line)
    return '\n'.join(lines),renamed


def validate_sysroot(root=SYSROOT):
    """Reject mixed target/ABI headers before creating diagnostic/output files."""
    root=Path(root).resolve()
    try:
        manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
        if manifest['target']!='mcs96-unknown-none' or manifest['abi_id']!='s760-abi-v1':
            raise ValueError('target/ABI mismatch')
        for key,name in [('abi_contract_sha256','abi-v1.json'),('abi_layout_sha256','layout-v1.json')]:
            if manifest[key]!=digest(ROOT/'compiler/targets/s760/abi'/name):raise ValueError('stale ABI identity')
        actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p!=root/'manifest.json'}
        if actual!=set(manifest['files']):raise ValueError('sysroot file inventory mismatch')
        for name,expected in manifest['files'].items():
            path=(root/name).resolve()
            if not path.is_relative_to(root) or digest(path)!=expected:raise ValueError('sysroot file identity mismatch: '+name)
    except (OSError,KeyError,ValueError) as error:
        raise CompileError('invalid S-760 sysroot: '+str(error)) from error
    return manifest


@dataclass
class Compilation:
    module: object
    ir: Path
    assembly: Path
    record: Path


def compile_source(source,work,tools=DEFAULT_TOOLS,language=None,optimization="O0",*,includes=(),defines=(),preprocess=False):
    if optimization not in ['O0','O1','O2','Os']:raise CompileError('optimization must be O0, O1, O2 or Os')
    source=Path(source).resolve();work=Path(work).resolve();tools=Path(tools).resolve()
    if language is None:language='c++' if source.suffix.lower() in ['.cpp','.cc','.cxx'] else 'c'
    if language not in ['c','c++']:raise CompileError('prototype language must be c or c++')
    clang=tools/'mcs96-clang.exe';llc=tools/'mcs96-llc.exe'
    for binary in [clang,llc]:
        if not binary.is_file():raise CompileError(f'missing prototype tool: {binary}')
    build_record=tools.parent/'port-build.json'
    if not build_record.is_file():raise CompileError('identified prototype build record required')
    identity=json.loads(build_record.read_text(encoding='utf-8'))
    from compiler.mcs96_objects import identity as object_identity
    if identity.get('abi_id')!=object_identity()[1]:raise CompileError('compiler build does not declare the current ABI; rebuild the target')
    for key,name in [('abi_contract_sha256','abi-v1.json'),('abi_layout_sha256','layout-v1.json')]:
        if identity.get(key)!=digest(ROOT/'compiler/targets/s760/abi'/name):raise CompileError('stale compiler ABI contract; rebuild the target')
    for name,binary in [('clang',clang),('llc',llc)]:
        if digest(binary)!=identity['binaries'][name]['sha256']:
            raise CompileError(f'prototype binary identity mismatch: {name}')
    for name,expected in identity['api']['sources'].items():
        if digest(ROOT/name)!=expected:raise CompileError(f'stale prototype build: {name}')
    sysroot=validate_sysroot()
    work.mkdir(parents=True,exist_ok=False)
    ir=work/'module.ll';assembly=work/'module.asm'
    abi_header=work/'abi-check.h'
    abi_header.write_text('#if !defined(__S760_ABI_VERSION__) || __S760_ABI_VERSION__ != 1\n#error compiler target ABI revision mismatch\n#endif\n',encoding='utf-8')
    commands=[]
    common=[str(clang),'-cc1','-triple','mcs96-unknown-none','-target-cpu','s80c196kb',
        '-x',language,'-std='+('c++17' if language=='c++' else 'c11'),'-ffreestanding',
        '-'+optimization,'-nostdsysteminc','-nobuiltininc','-isystem',str(SYSROOT/'include'),
        '-include',str(SYSROOT/'include/s760/profile.h'),'-include',str(abi_header),'-debug-info-kind=limited','-dwarf-version=4',
        '-dependency-file',str(work/'module.d'),'-MT','module','-sys-header-deps']
    if language=='c++':
        include=common.index('-isystem')
        common[include:include]=['-isystem',str(SYSROOT/'cxx/include')]
        common+=['-fexceptions','-fcxx-exceptions','-exception-model=sjlj']
    for directory in includes:
        common += ['-I', str(Path(directory).resolve())]
    for definition in defines:
        if not isinstance(definition,str) or not definition or '\0' in definition or '\n' in definition:
            raise CompileError('invalid preprocessor definition')
        common += ['-D', definition]
    if preprocess:
        destination=work/'module.i'
        command=common+['-E',str(source),'-o',str(destination)]
        result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
        (work/'command-0.json').write_text(json.dumps(dict(command=command,exit_code=result.returncode),indent=2)+'\n',encoding='utf-8')
        (work/'command-0.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        if result.returncode:raise CompileError(result.stderr)
        return destination
    commands.append(common+['-emit-llvm',str(source),'-o',str(ir)])
    commands.append([str(llc),'-march=mcs96','-verify-machineinstrs','-O'+('2' if optimization=='Os' else optimization[1]),str(ir),'-o',str(assembly)])
    for i,command in enumerate(commands):
        result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
        (work/f'command-{i}.json').write_text(json.dumps(dict(command=command,exit_code=result.returncode),indent=2)+'\n',encoding='utf-8')
        (work/f'command-{i}.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        if result.returncode:
            summary=result.stderr
            raise CompileError(f'prototype compiler stage{i} failed: {summary}\nFull diagnostic: {work/f"command-{i}.log"}')
    text=ir.read_text(encoding='utf-8')
    layout='e-m:e-p:16:16-i16:16-i32:16-i64:16-f32:16-f64:16-a:8-n8:16-S16'
    if f'target triple = "mcs96-unknown-none"' not in text or f'target datalayout = "{layout}"' not in text:
        raise CompileError('frontend target/data-layout identity mismatch')
    # Carry the frontend's storage class into the startup layout via .rodata.
    marked,read_only=mark_read_only_sections(assembly.read_text(encoding='utf-8'),text)
    assembly.write_text(marked+'\n.section .s760.abi.'+digest(source)[:16]+',kind=data,align=2\n.word __s760_runtime_abi_v1\n',encoding='utf-8')
    try:module=Assembler().assemble(assembly)
    except ValueError as error:raise CompileError(f'generated source-first assembly rejected: {error}') from error
    module.producer_id='s760-clang-20.1.8-mcs96/abi1'
    dumps(module) # Validate the complete canonical object before publication.
    record=work/'compilation.json'
    record.write_text(json.dumps(dict(abi_id=module.abi_id,abi_revision=1,abi_contract_sha256=identity['abi_contract_sha256'],abi_layout_sha256=identity['abi_layout_sha256'],abi_header_sha256=digest(abi_header),language=language,standard='C++17' if language=='c++' else 'C11',
        optimization=optimization,scope='target backend; full language/runtime profile pending',source=str(source),source_sha256=digest(source),
        commands=commands,tools={str(p):digest(p) for p in [clang,llc]},ir_sha256=digest(ir),
        assembly_sha256=digest(assembly),object_sha256=hashlib.sha256(dumps(module)).hexdigest(),
        exception_model='sjlj' if language=='c++' else None,host_include_paths=False,
        sysroot=str(SYSROOT),sysroot_manifest_sha256=digest(SYSROOT/'manifest.json'),sysroot_files=sysroot['files'],
        source_locations=len(module.source_map),unwind_frames=len(module.unwind),groups=module.groups,read_only_sections=len(read_only)),indent=2)+'\n',encoding='utf-8')
    return Compilation(module,ir,assembly,record)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('-o','--output',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True,help='fresh diagnostic staging directory')
    parser.add_argument('--tools',type=Path,default=DEFAULT_TOOLS)
    parser.add_argument('-O',choices=['0','1','2','s'],default='0',dest='optimization')
    args=parser.parse_args(argv)
    if args.output.suffix.lower()!='.s76o':parser.error('output must use .s76o')
    compiled=compile_source(args.source,args.work,args.tools,optimization="O"+args.optimization)
    write_object(args.output,compiled.module)
    print(json.dumps(dict(output=str(args.output.resolve()),record=str(compiled.record)),indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
