"""Compile and execute the task9 language/assembly startup feasibility fixture."""
import argparse
import json
from pathlib import Path
import shutil

from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object
from compiler.s760_compile import compile_source, DEFAULT_TOOLS
from compiler.s760_os_build import build_os
from compiler.s760_assembly_probe import (
    ROOT, PROJECT, OBSERVER, RUN_CONTEXT, observe, assert_execution,
)

SOURCES=ROOT/'compiler/examples/language_spike'


def build_fixture(work:Path,tools=DEFAULT_TOOLS,*,wrong_result=False,skip_constructors=False,exception_path=False,corrupt_lsda=False,omit_throw=False,aligned_exception=False,optimization="O0"):
    work=Path(work).resolve();work.mkdir(parents=True)
    project=work/'project';shutil.copytree(PROJECT,project)
    shutil.copyfile(ROOT/'compiler/rt/abi-v1.asm',project/'src/runtime-abi.asm')
    authored=work/'authored';shutil.copytree(SOURCES,authored)
    if wrong_result:
        c=authored/'compute.c';c.write_text(c.read_text(encoding='utf-8').replace('left + right','left + right + 1'),encoding='utf-8')
    if optimization!='O0':
        source=authored/'compute.c';source.write_text(source.read_text(encoding='utf-8').replace('unsigned c_compute(', '__attribute__((noinline)) unsigned c_compute('),encoding='utf-8')
        source=authored/'objects.cpp';source.write_text(source.read_text(encoding='utf-8').replace('Item() noexcept', '__attribute__((noinline)) Item() noexcept'),encoding='utf-8')
    c=compile_source(authored/'compute.c',work/'c',tools,optimization=optimization)
    cpp=compile_source(authored/'objects.cpp',work/'cpp',tools,optimization=optimization)
    write_object(project/'src/c.s76o',c.module);write_object(project/'src/cpp.s76o',cpp.module)
    shutil.copyfile(authored/'bridge.asm',project/'src/bridge.asm')
    modules=[c.module,cpp.module]
    if exception_path:
        if omit_throw:
            source=authored/'exceptions.cpp'
            source.write_text(source.read_text(encoding='utf-8').replace('throw unsigned(0x2468);','return;'),encoding='utf-8')
        if aligned_exception:
            source=authored/'exceptions.cpp';text=source.read_text(encoding='utf-8')
            text=text.replace('throw unsigned(0x2468);','alignas(32) volatile unsigned payload=0x2468; throw unsigned(payload);')
            text=text.replace('try { spike_throw();','alignas(16) volatile unsigned guard=0; try { spike_throw();')
            text=text.replace('return 0xe901;','return 0xe901+guard;')
            source.write_text(text,encoding='utf-8')
        eh=compile_source(authored/'exceptions.cpp',work/'exceptions',tools,optimization=optimization)
        if corrupt_lsda:
            from compiler.mcs96_objects import dumps,loads
            eh.module=loads(dumps(eh.module))
            table=eh.module.sections['.data.sjlj.caught_value']
            table.data[0]=0
        write_object(project/'src/exceptions.s76o',eh.module)
        shutil.copyfile(authored/'exception-runtime.asm',project/'src/exception-runtime.asm')
        modules.extend([eh.module,Assembler().assemble(project/'src/exception-runtime.asm')])
    base=project/'src/main.asm' 
    base.write_text(base.read_text(encoding='utf-8').replace('main:\n','main:\n    LCALL spike_run\n',1),encoding='utf-8')
    original=Assembler().assemble(base,[ROOT/'include'])
    layout=json.loads((project/'project.json').read_text(encoding='utf-8'))
    declarations={s['name']:s for s in layout['sections']}
    code=0xc400+original.sections['.text'].location_counter
    data=0x3000+original.sections['.data'].location_counter
    bss=[];constructors=None
    bridge=Assembler().assemble(project/'src/bridge.asm')
    for module in [*modules,bridge]:
        for name,section in module.sections.items():
            if name in declarations:continue
            size=section.location_counter;alignment=max(2,section.alignment)
            if section.kind=='code':
                code=(code+alignment-1)&-alignment
                declaration=dict(name=name,runtime_addr=code,bank_context='run',callable_entry=True)
                code+=size
            else:
                data=(data+alignment-1)&-alignment
                declaration=dict(name=name,runtime_addr=data,bank_context='run',kind='data')
                if section.kind=='bss' and size:bss.append((data,size))
                if name=='.init_array':constructors=(data,size//2)
                data+=size
            layout['sections'].append(declaration);declarations[name]=declaration
    assert constructors and constructors[1]>0,'compiled C++ constructor array missing'
    declarations['.compiled_results']=dict(name='.compiled_results',runtime_addr=0x210,bank_context='run',kind='data')
    layout['sections'].append(declarations['.compiled_results'])
    if exception_path:
        layout['sections'].append(dict(name='.exception_results',runtime_addr=0x220,bank_context='run',kind='data'))
        bss.append((0x220,20))
    seed='' 
    for i,(address,size) in enumerate(bss+[(0x210,16)]):
        for phase,value in [('seed',0xc7),('clear',0)]:
            seed+=f'LD #{address},0x42\nLD #{size},0x44\nLDB #{value},0x40\nspike_{phase}{i}: STB 0x40,[0x42]+\nDEC 0x44\nJNE spike_{phase}{i}\n'
    ctor=f'''LD #{constructors[0]},0x52
LD #{constructors[1]},0x50
spike_ctor_loop:
    LD [0x52]+,0x54
    PUSH 0x50
    PUSH 0x52
    LCALL spike_ctor_dispatch
    LJMP spike_ctor_return
spike_ctor_dispatch:
    BR [0x54]
spike_ctor_return:
    POP 0x52
    POP 0x50
    DEC 0x50
    JNE spike_ctor_loop
'''
    if skip_constructors:ctor=''
    exception_code=''
    if exception_path:
        exception_code="""
    LCALL caught_value
    ST 0x20,0x220[0]
    LD eh_object[0],0x40
    ST 0x40,0x222[0]
    LD #eh_registered,0x42
    LD #0x224,0x44
    LD #7,0x46
spike_eh_copy:
    LD [0x42]+,0x40
    ST 0x40,[0x44]+
    DEC 0x46
    JNE spike_eh_copy
    LD 0x18,0x40
    ST 0x40,0x232[0]
spike_eh_seen:
"""
    stub=f''' .extern c_compute,cpp_result,init_count,seed_value,item
.section .text.spike
spike_run:
    LD #0xbeef,0x6e
{seed}
    LD 0x18,0x46
    ST 0x46,0x218[0]
    PUSH #0x0102
    PUSH #0x1234
    LCALL c_compute
    ADD #4,0x18
    ST 0x20,0x210[0]
{ctor}
    LCALL cpp_result
    ST 0x20,0x212[0]
    LCALL init_count
    ST 0x20,0x214[0]
    ST 0x6e,0x216[0]
    LD 0x18,0x46
    ST 0x46,0x21a[0]
    LD seed_value[0],0x40
    ST 0x40,0x21c[0]
    LD item+2[0],0x40
    ST 0x40,0x21e[0]
spike_compiled_seen:
{exception_code}
spike_seen:
    RET
.section .compiled_results,kind=bss
.zero 16
'''
    if exception_path:stub+='''
.section .exception_results,kind=bss
.zero 20
'''
    (project/'src/spike.asm').write_text(stub,encoding='utf-8')
    code=(code+1)&-2
    layout['sections'].append(dict(name='.text.spike',runtime_addr=code,bank_context='run'))
    (project/'project.json').write_text(json.dumps(layout,indent=2)+'\n',encoding='utf-8')
    result=build_os(project,'os_disk',work/'generated.img')
    manifest=json.loads(result.build_manifest_path.read_text(encoding='utf-8'))
    symbols={s['name']:s['logical'] for s in manifest['symbols']}
    (work/'fixture.json').write_text(json.dumps(dict(bss=bss,constructors=constructors,
        compiled_records=[str(c.record),str(cpp.record)]+([str(eh.record)] if exception_path else []),map=str(result.build_manifest_path)),indent=2)+'\n',encoding='utf-8')
    return result.output,symbols


def run_fixture(image,symbols,work:Path):
    work=Path(work).resolve()
    witness=dict(c_entered=symbols['c_compute.entered'],cpp_entered=symbols['cpp_result.entered'],
        ctor_entered=symbols['_ZN4ItemC2Ev.entered'],template_entered=symbols['_Z5twiceIjET_S0_.entered'],
        spike_seen=symbols['spike_compiled_seen'])
    if 'spike_eh_seen' in symbols:
        witness.update(eh_begun=symbols['eh_begun'],eh_invalid=symbols['eh_invalid'],
            eh_catch_seen=symbols['eh_catch_seen'],eh_invalid_seen=symbols['eh_invalid_seen'],
            eh_extension=symbols['eh_banks'],eh_entered=symbols['caught_value.entered'],throw_entered=symbols['spike_throw.entered'])
    observer=work.with_name(work.name+'-observer.lua')
    text=OBSERVER.read_text(encoding='utf-8')
    extra='''local c_hits,cpp_hits,ctor_hits,template_hits=0,0,0,0
local source_trace={}
local function trace_pc(pc)
 local fetch=selectors();local row={pc,fetch[1],fetch[2],fetch[3],fetch[4]}
 if #source_trace<128 then source_trace[#source_trace+1]=array(row) end
end
local compiled_banks=true;local spike_seen=false
_G.compiled_stack_tap=p:install_write_tap(0x1000,0x1fff,'compiled-entry',function(a,d,mask)
 local pc=cpu.state['PC'].value;local matched=false
 if pc==symbols.c_entered then c_hits=c_hits+1;matched=true end
 if pc==symbols.cpp_entered then cpp_hits=cpp_hits+1;matched=true end
 if pc==symbols.ctor_entered then ctor_hits=ctor_hits+1;matched=true end
 if pc==symbols.template_entered then template_hits=template_hits+1;matched=true end
 if matched then
  trace_pc(pc)
  local expected={0,16,32,0,0,16,32,1024};local actual=selectors()
  for i=1,8 do if actual[i]~=expected[i] then compiled_banks=false end end
 end
end)
_G.compiled_result_tap=p:install_write_tap(0x21e,0x21f,'compiled-complete',function(a,d,mask)
 if cpu.state['PC'].value==symbols.spike_seen then spike_seen=true end
end)
'''
    text=text.replace('emu.register_frame_done(function()',extra+'emu.register_frame_done(function()',1)
    if 'spike_eh_seen' in symbols:
        eh_observer="""local eh_caught,eh_invalid_seen=false,false;local eh_banks={};local eh_hits,throw_hits=0,0
_G.eh_stack_tap=p:install_write_tap(0x1000,0x1fff,'exception-entry',function(a,d,mask)
 local pc=cpu.state['PC'].value
 if pc==symbols.eh_entered then eh_hits=eh_hits+1;trace_pc(pc) end
 if pc==symbols.throw_entered then throw_hits=throw_hits+1;trace_pc(pc) end
end)
_G.eh_catch_tap=p:install_write_tap(symbols.eh_begun,symbols.eh_begun+1,'exception-caught',function(a,d,mask)
 if cpu.state['PC'].value==symbols.eh_catch_seen then eh_caught=true;eh_banks=selectors() end
end)
_G.eh_invalid_tap=p:install_write_tap(symbols.eh_invalid,symbols.eh_invalid+1,'exception-invalid',function(a,d,mask)
 if cpu.state['PC'].value==symbols.eh_invalid_seen and d==0xbad then eh_invalid_seen=true end
end)
"""
        text=text.replace('emu.register_frame_done(function()',eh_observer+'emu.register_frame_done(function()',1)
        text=text.replace('if ready<3 and frames<1200 then return end','if ready<3 and frames<1200 and not eh_invalid_seen then return end')
        text=text.replace("f:write('\"result\":'","f:write('\"eh_caught\":'..tostring(eh_caught)..',\"eh_invalid\":'..tostring(eh_invalid_seen)..',\"eh_banks\":'..array(eh_banks)..',\"eh_entries\":['..eh_hits..','..throw_hits..'],');f:write('\"result\":'",1)
        text=text.replace("f:write('\"result\":'","local extension={};for a=0,22,2 do extension[#extension+1]=p:read_u16(symbols.eh_extension+a) end;f:write('\"eh_extension\":'..array(extension)..',');f:write('\"result\":'",1)
        text=text.replace("f:write('\"result\":'","local eh={};for a=0x220,0x232,2 do eh[#eh+1]=p:read_u16(a) end;f:write('\"exception\":'..array(eh)..',');f:write('\"result\":'",1)
    text=text.replace("f:write('\"result\":'",'''local compiled={};for a=0x210,0x21e,2 do compiled[#compiled+1]=p:read_u16(a) end
 f:write('"compiled":'..array(compiled)..',"compiled_banks":'..tostring(compiled_banks)..',"spike_seen":'..tostring(spike_seen)..',"compiled_entries":['..c_hits..','..cpp_hits..','..ctor_hits..','..template_hits..'],')
 f:write('"result":' ''',1)
    text=text.replace("f:write('\"result\":'", "f:write('\"source_trace\":['..table.concat(source_trace,',')..'],');f:write('\"result\":'",1)
    observer.write_text(text,encoding='utf-8')
    return observe(image,symbols,work,observer=observer,extra_symbols=witness)


def assert_compiled(observation,image,work):
    assert_execution(observation,image,work)
    result=observation['compiled']
    assert observation['spike_seen'],'linked compiled completion witness missing'
    assert result[0]==0x5017,'C computation/assembly bridge result mismatch'
    assert result[2]==1,'C++ dynamic initialization did not run exactly once'
    assert result[1]==0xa02e,'C++ class/template result or static zero initialization mismatch'
    assert result[3:]==[0xbeef,0x17fe,0x17fe,0x1234,0],'compiled stack/frame/data state mismatch'
    assert observation['compiled_entries']==[2,1,1,1],'compiled function entry witnesses missing'
    assert observation['compiled_banks'],'compiled bank context mismatch'


def assert_exception(observation,image,work):
    assert not observation['eh_invalid'],'SJLJ runtime rejected invalid exception table'
    assert_compiled(observation,image,work)
    assert observation['exception']==[0xe901,0x2468,1,1,1,1,1,1,0,0x17fe], 'SJLJ throw/catch or context lifecycle mismatch'
    assert observation['eh_extension']==[1,24,*RUN_CONTEXT,0,0], 'SJLJ extension revision/bank/IRQ/registration state mismatch'
    assert observation['eh_caught'], 'linked catch completion witness missing'
    assert observation['eh_entries']==[1,1], 'compiled try/throw entry witnesses missing'
    assert observation['eh_banks']==RUN_CONTEXT, 'SJLJ catch bank context mismatch'


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',required=True,type=Path)
    parser.add_argument('--tools',type=Path,default=DEFAULT_TOOLS)
    parser.add_argument('--exceptions',action='store_true',help='include the singleton throw/catch feasibility runtime')
    parser.add_argument('-O',choices=['0','1','2','s'],default='0')
    args=parser.parse_args(argv)
    image,symbols=build_fixture(args.work,args.tools,exception_path=args.exceptions,optimization="O"+args.O)
    run=args.work.resolve()/'native'
    observation=run_fixture(image,symbols,run)
    (assert_exception if args.exceptions else assert_compiled)(observation,image,run)
    print(json.dumps(dict(result='passed',observation=str(run/'diagnostic.json'),compiled=observation['compiled']),indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
