"""Independent assembly <-> C/C++ ABI probes through the real IC15 loader."""
import argparse,json,shutil
from pathlib import Path
from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object
from compiler.s760_compile import compile_source,DEFAULT_TOOLS
from compiler.s760_os_build import build_os
from compiler.s760_assembly_probe import ROOT,PROJECT,OBSERVER,observe,assert_execution

SOURCES=ROOT/'compiler/examples/abi'
ENTRIES={'var_sum':1,'pair_sum':1,'pair_return':1,'recurse':5,'aligned_local':1,
 'identity32':1,'identity64':1,'cpp_member':1,'cpp_virtual':1,'cpp_member_pointer':2,
 'abi_foreign':1,'var_mixed':1,'call_assembly_varargs':1,'call_assembly_pair':1,'call_assembly_mixed':1,'identity_float':1,'identity_double':1,'aligned_byval':1,'call_assembly_aligned':1,'cpp_adjusted':1,'var_pair':1,'call_assembly_var_pair':1,'signed_echo':1,'byte_echo':1,'bool_echo':2}
EXPECTED=[0]*44
for index,value in {0:0xab10,1:0x2224,2:0x69ae,3:0x1234,4:0x5678,5:19,6:0xccdc,
 7:0x7be2,8:0x1234,9:0x5678,10:0x1234,11:0x1122,12:0x3344,13:0x5566,14:0x7788,
 15:0x5017,16:0x1336,17:0x5017,18:0x1336,19:0x1336,20:0x17fe,21:0xbeef,22:0xcafe,
 24:0x167f,25:0x167f,27:0x3fc0,31:0xc004,32:0x1336,33:0x256a,34:0x5017,35:0xbf27,36:0xd15b,37:0xff80,38:0xcd,40:1,43:0xa55a}.items():EXPECTED[index]=value


def build_fixture(work,tools=DEFAULT_TOOLS,*,wrong_result=False,omit_bank_restore=False):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    project=work/'project';shutil.copytree(PROJECT,project)
    shutil.copyfile(ROOT/'compiler/rt/abi-v1.asm',project/'src/runtime-abi.asm')
    authored=work/'authored';shutil.copytree(SOURCES,authored)
    if wrong_result:
        p=authored/'calls.c';p.write_text(p.read_text(encoding='utf-8').replace('return count+a+','return count+1+a+'),encoding='utf-8')
    modules=[];records=[]
    for stem in ['calls.c','calls.cpp','foreign.c']:
        compiled=compile_source(authored/stem,work/stem.replace('.','-'),tools)
        records.append(str(compiled.record));modules.append(compiled.module)
        write_object(project/'src'/f'{stem}.s76o',compiled.module)
    for name in ['bridges.asm','driver.asm']:
        text=(authored/name).read_text(encoding='utf-8')
        if omit_bank_restore and name=='bridges.asm':text=text.replace(' ST 0x42,0x100[0]\nabi_bank_restored:', ' LJMP abi_bank_restored\nabi_bank_restored:\n LJMP abi_bank_restored')
        (project/'src'/name).write_text(text,encoding='utf-8');modules.append(Assembler().assemble(project/'src'/name))
    base=project/'src/main.asm';base.write_text(base.read_text(encoding='utf-8').replace('main:\n','main:\n    LCALL abi_run\n'),encoding='utf-8')
    original=Assembler().assemble(base,[ROOT/'include'])
    layout=json.loads((project/'project.json').read_text(encoding='utf-8'))
    layout['contexts']['foreign']={'fetch':[64,16,32,0],'data':[0,16,32,1024]}
    declarations={s['name']:s for s in layout['sections']};code=0xc400+original.sections['.text'].location_counter;data=0x3000+original.sections['.data'].location_counter
    for module in modules:
        for name,section in module.sections.items():
            if not section.location_counter:continue
            if name in declarations:raise ValueError('ABI input section names must be unique: '+name)
            special={'.text.abi_foreign':(0x0800,'foreign'),'.text.abi_veneer':(0xef00,'foreign'),'.bss.abi_results':(0x240,'run')}
            if name in special:address,context=special[name]
            elif section.kind=='code':
                code=(code+section.alignment-1)&-section.alignment
                # Fetch selector3 maps these logical spans to RAM. Keep stack,
                # vectors, resident veneer and data physically disjoint.
                if code<0xe200 and code+section.location_counter>0xd000:code=0xe200
                if code+section.location_counter>0xef00:raise ValueError('ABI fixture exceeds its declared code budget')
                address=code;context='run';code+=section.location_counter
            else:data=(data+section.alignment-1)&-section.alignment;address=data;context='run';data+=section.location_counter
            declaration=dict(name=name,runtime_addr=address,bank_context=context,kind='code' if section.kind=='code' else 'data')
            if section.kind=='code' and name!='.text.abi_foreign':declaration['callable_entry']=True
            layout['sections'].append(declaration);declarations[name]=declaration
    (project/'project.json').write_text(json.dumps(layout,indent=2)+'\n',encoding='utf-8')
    built=build_os(project,'os_disk',work/'generated.img')
    manifest=json.loads(built.build_manifest_path.read_text(encoding='utf-8'));symbols={s['name']:s['logical'] for s in manifest['symbols']}
    (work/'fixture.json').write_text(json.dumps(dict(compilations=records,symbols=symbols,map=str(built.build_manifest_path),expected=EXPECTED),indent=2)+'\n',encoding='utf-8')
    return built.output,symbols


def run_fixture(image,symbols,work):
    work=Path(work).resolve();extra={f'abi_fn_{i}':symbols[name+'.entered'] for i,name in enumerate(ENTRIES)}
    extra.update(abi_complete=symbols['abi_complete'],bank_set=symbols['abi_bank_set'],bank_restored=symbols['abi_bank_restored'])
    lua=OBSERVER.read_text(encoding='utf-8')
    taps='''local abi_done=false;local abi_hits={};local bank_writes={}
for i=1,25 do abi_hits[i]=0 end
_G.abi_stack_tap=p:install_write_tap(0x1000,0x1fff,'abi-compiled-entry',function(a,d,mask)
 local pc=cpu.state['PC'].value
 for i=0,24 do if pc==symbols['abi_fn_'..i] then abi_hits[i+1]=abi_hits[i+1]+1 end end
end)
_G.abi_bank_tap=p:install_write_tap(0x100,0x101,'abi-bank-context',function(a,d,mask)
 local pc=cpu.state['PC'].value
 if pc==symbols.bank_set or pc==symbols.bank_restored then bank_writes[#bank_writes+1]=d end
end)
_G.abi_done_tap=p:install_write_tap(0x296,0x297,'abi-done',function(a,d,mask)
 if cpu.state['PC'].value==symbols.abi_complete and d==0xa55a then abi_done=true end
end)
'''
    lua=lua.replace('emu.register_frame_done(function()',taps+'emu.register_frame_done(function()',1)
    lua=lua.replace("f:write('\"result\":'", "local abi={};for a=0x240,0x296,2 do abi[#abi+1]=p:read_u16(a) end;f:write('\"abi\":'..array(abi)..',\"abi_done\":'..tostring(abi_done)..',\"abi_entries\":'..array(abi_hits)..',\"abi_banks\":'..array(bank_writes)..',');f:write('\"result\":'",1)
    observer=work.with_name(work.name+'-observer.lua');observer.write_text(lua,encoding='utf-8')
    return observe(image,symbols,work,observer=observer,extra_symbols=extra)


def assert_abi(observation,image,work):
    assert observation['abi_banks']==[64,0],'ABI bank-call context was not restored'
    assert_execution(observation,image,work)
    assert observation['abi_done'],'linked ABI completion witness missing'
    assert observation['abi']==EXPECTED,f'ABI result mismatch: {observation["abi"]}'
    assert observation['abi_entries']==list(ENTRIES.values()),'ABI compiled function entry witnesses mismatch'


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--tools',type=Path,default=DEFAULT_TOOLS);a=p.parse_args(argv)
    image,symbols=build_fixture(a.work,a.tools);native=a.work/'native';o=run_fixture(image,symbols,native)
    assert_abi(o,image,native);print(json.dumps(dict(result='passed',observation=str(native/'diagnostic.json'),abi=o['abi']),indent=2))
if __name__=='__main__':main()
