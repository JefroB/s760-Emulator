"""Exact generated disk/ROM startup and asynchronous IRQ qualification.

Read-only native observation. RAM preconditioning and repeated entry are authored
guest operations; neither Lua nor the host changes registers, PC, RAM or timers.
"""
import json, shutil, os, subprocess
from pathlib import Path
from compiler.s760_compile import ROOT, compile_source, digest
from compiler.s760_runtime_build import read_runtime
from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object
from compiler.mcs96_archives import exports, unresolved
from compiler.s760_os_build import build_os
from compiler.s760_startup import startup_source, irq_source, initialization_sections, coalesce_rows, is_rodata, CALLER_WORDS
from compiler.s760_assembly_probe import MAME, ROM, ORIGINAL, RUN_CONTEXT, HANDOFF_CONTEXT


def program(mode):
    action = {'normal':'return 37;', 'quick':'s760_quick_exit(-7);',
              'immediate':'s760_immediate_exit(19);', 'abort':'abort();',
              'fault':'__s760_runtime_fail(6);', 'irq-exit':'s760_exit(2);'}.get(mode, 'return 37;')
    # No C++ lifetime claim: explicit C hooks test the lifecycle seam only.
    result = '''#include <stdint.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <s760/runtime.h>
#include <s760/startup.h>
volatile uint16_t initialized[5]={0x1234,0xabcd,7,0,0xffff};
volatile uint16_t zeroed[17];
volatile uint16_t *initialized_pointer=initialized+1;
volatile uint16_t checks[24];
volatile _Atomic(uint32_t) shared;
volatile uint16_t high_count,low_count,nested_seen,helper_count;
volatile uint64_t dividend=0xfedcba9876543210ULL,divisor=0x1234567ULL;
void s760_restart(void);
void s760_test_foreground(void);
void s760_timer_arm(void);
void __s760_probe_begin(void){checks[22]=0xc171;}
void application_init(void){s760_init_hook=__s760_probe_begin;s760_runtime_init();}
void __s760_probe_finish(void){checks[20]=0xf171;}
void __s760_probe_quick(void){checks[21]=0x9171;}
void high_irq(void){
    ++high_count;if(s760_irq_depth==2)nested_seen=1;
    atomic_fetch_add(&shared,3);checks[18]=(uint16_t)(dividend/divisor);
}
void low_irq(void){
    ++low_count;checks[17]=s760_irq_depth;
    /* Reassert a higher source while this fully saved lower source is active. */
    *(volatile unsigned char *)9 |= 0x20;
    for(volatile unsigned i=0;i<30;++i){}
}
int s760_main(void){
    unsigned sum=0;for(unsigned i=0;i<17;++i)sum|=zeroed[i];
    checks[0]=sum;checks[1]=initialized[0];checks[2]=*initialized_pointer;
    checks[3]=initialized[4];checks[4]=(uintptr_t)initialized_pointer==(uintptr_t)(initialized+1);
    checks[5]=s760_irq_depth;checks[6]=(uintptr_t)malloc(16)!=0;checks[7]=__s760_stack_pointer();
    if(*(volatile uint16_t *)0x120==1){
        initialized[0]=0;zeroed[7]=0xdead;shared=0xabcdefUL;s760_restart();
    }
    s760_fini_hook=__s760_probe_finish;s760_quick_hook=__s760_probe_quick;
    ''' + ('''
    s760_test_foreground();
    for(unsigned i=0;i<80;++i){
        uint64_t q=dividend/divisor;
        if(q==0xe0000069e0ULL)++helper_count;
        atomic_fetch_add(&shared,1);
        /* Change an unused window, keeping stack and fixed near pointers valid. */
        *(volatile uint16_t *)0x104=0x40;
        *(volatile unsigned char *)9 |= 0x20;
        *(volatile uint16_t *)0x10c=0x40;
        *(volatile unsigned char *)9 |= 0x20;
        s760_timer_arm();
        *(volatile uint16_t *)0x104=0x20;
        *(volatile unsigned char *)9 |= 0x20;
        *(volatile uint16_t *)0x10c=0x20;
        s760_timer_arm();
    }
    __s760_irq_save();checks[8]=low_count;checks[9]=high_count;checks[10]=nested_seen;
    checks[11]=helper_count;checks[12]=(uint16_t)atomic_load(&shared);
    checks[13]=s760_irq_depth;
    ''' if mode in ['irq','irq-exit'] else '') + action + '\n}\n'
    if mode=='irq-exit':result=result.replace('++high_count;', 's760_exit(2);++high_count;')
    if mode in ['irq-budget','irq-depth','irq-unhandled']:
        trigger={'irq-budget':'s760_test_low_stack();',
                 'irq-depth':'s760_irq_depth=2;s760_test_foreground();',
                 'irq-unhandled':'s760_test_unhandled();'}[mode]
        result=result.replace('int s760_main(void)', 'void s760_test_low_stack(void);void s760_test_unhandled(void);\nint s760_main(void)')
        result=result.replace('s760_fini_hook=__s760_probe_finish;',trigger+'s760_fini_hook=__s760_probe_finish;')
    return result


def _startup_units(tables,*,fetch,data,seed,heap,application,startup_self_test=True):
    """Assemble crt0 and the entry shim for one copy/zero table pair."""
    copies,zeros=tables
    vectors={3:'s760_irq_3',5:'s760_irq_5'} if startup_self_test else {}
    startup=startup_source(fetch=fetch,data=data,copies=copies,zeros=zeros,runtime_init='application_init',vectors=vectors)
    crt0=Assembler().assemble_text(startup,source_name='crt0.asm')
    if not startup_self_test:
        entry=['.section .entry,align=2','.global entry,s760_restart','entry: DI',
               'LJMP s760_restart','.section .text.s760_boot_map,align=2',
               's760_restart: DI']
        for i,value in enumerate(data):
            entry += [f'LD #{value},0x40',f'ST 0x40,{0x108+2*i}[0]']
        entry += ['LJMP s760_start']
        return crt0,Assembler().assemble_text('\n'.join(entry)+'\n',source_name='entry.asm')
    entry=['.section .entry,align=2','.global entry,s760_restart','entry: DI']
    # Fetch3 is already resident for ROM; disk loader has mapped it to physical0.
    entry+=['LJMP s760_boot_map','.section .text.s760_boot_map,align=2','s760_boot_map:']
    for i,value in enumerate(data):entry += [f'LD #{value},0x40',f'ST 0x40,{0x108+2*i}[0]']
    entry += ['ST 0,0x120[0]','s760_restart: DI','LDB #0,8','LDB #0,0x13',
              'LD 0x120[0],0x40','INC 0x40','ST 0x40,0x120[0]',
              f'LD #{seed},0x40','LD #0x800,0x42','LD #0x800,0x44',
              's760_poison_results: XOR #0xa6e1,0x40','ADD #0x761,0x40','STB 0x40,[0x42]+','DEC 0x44','JNE s760_poison_results',
              'LD #0x1000,0x42','LD #0x4000,0x44',
              's760_poison_ram: XOR #0x1d87,0x40','ADD #0x317,0x40','STB 0x40,[0x42]+','DEC 0x44','JNE s760_poison_ram',
              'LJMP s760_start']
    if application is not None:
        # Application load bytes occupy0800..0fff; these are immutable inputs.
        start=entry.index('LD #0x800,0x42');end=entry.index('LD #0x1000,0x42')
        del entry[start:end]
    entry[entry.index('LD #0x4000,0x44')]='LD #0x1000,0x44'
    # Only declared writable memory is preconditioned. Immutable RTTI, LSDA
    # and function-address pools must retain the actual loader's bytes in C
    # fixtures as well as C++ fixtures. Include vectors and the bounded heap.
    for address,count,label in [(0x2000,0x80,'vectors')]+([(0x4000,0x1000,'heap')] if heap else []):
        entry[-1:-1]=[f'LD #{address},0x42',f'LD #{count},0x44',f's760_poison_{label}:',
            'XOR #0x1d87,0x40','ADD #0x317,0x40','STB 0x40,[0x42]+','DEC 0x44',f'JNE s760_poison_{label}']
    for table,count,stride in [('copy',len(copies),3),('zero',len(zeros),2)]:
        if not count:continue
        prefix=f's760_writable_poison_{table}'
        entry[-1:-1]=[f'LD #s760_{table}_table,0x42',f'LD #{count},0x48',prefix+':']
        if stride==3:entry[-1:-1]=['LD [0x42]+,0x44']
        entry[-1:-1]=['LD [0x42]+,0x44','LD [0x42]+,0x46',prefix+'_byte:',
            'XOR #0x317,0x40','STB 0x40,[0x44]+','DEC 0x46',f'JNE {prefix}_byte','DEC 0x48',f'JNE {prefix}']
    # Keep the initial mapping shim below the reserved control words0120..01ff.
    # Bulk guest preconditioning runs in fetch window1 after mapping it safely
    # from the resident shim; this also works for the ROM profile's EPROM window.
    split=entry.index('LD 0x120[0],0x40')
    entry[split:split]=[f'LD #{fetch[1]},0x40','ST 0x40,0x102[0]',
        'LJMP s760_precondition','.section .text.s760_precondition,align=2','s760_precondition:']
    return crt0,Assembler().assemble_text('\n'.join(entry)+'\n',source_name='entry.asm')


VENEER_POOL_PHYSICAL=0x2080 # derived C++ banking puts resident entries at fetch3 0xE080


def check_data_regions(regions,*,bank_code_capacity=None,allow_low_data=False):
    """Validate the near-data windows before allocating sections.

    The normal floor is the declared veneer pool end, or 0x3000 without it.
    Production disk startup can also allocate in low RAM below the stack.
    The linker checks each actual placement for physical overlap.
    """
    floor=0x3000 if bank_code_capacity is None else VENEER_POOL_PHYSICAL+bank_code_capacity
    if not regions:
        raise ValueError('invalid C++ data regions')
    for start,end in regions:
        if allow_low_data and 0x800<=start<end<=0x1000:
            continue
        if not floor<=start<end<=0xc000 or start//0x4000!=(end-1)//0x4000:
            raise ValueError('invalid C++ data regions')


def build_fixture(work, runtime, *, profile='disk', mode='normal', seed=0x760, optimization='O2', bad_copy=False, bad_restore=False, application=None,cxx_runtime=None,cxx_lifecycle=False,cxx_banked=False,cxx_layout=None,cxx_irq_callback=None,bad_eh_restore=None,unit_optimizations=None,heap=(0x4000,0x1000),compact_startup=False,rodata_in_place=False,startup_self_test=True):
    # rodata_in_place=True: const tables and string literals (.rodata.*) get no
    # crt0 copy. They are placed in the load window and read there (task #450).
    # compact_startup=True: group the crt0 copy/zero ranges in placement, link
    # once with empty tables, then relink with coalesced rows (task #449).
    # heap=None builds a no-heap profile: the runtime owns no heap RAM, malloc
    # returns NULL (checked by the self-test) and 0x4000..0x5000 is free for data.
    if heap not in ((0x4000,0x1000),None):raise ValueError('heap must be the default (0x4000,0x1000) or None')
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    project=work/'project';src=project/'src';src.mkdir(parents=True)
    if not startup_self_test and (application is None or profile!='disk' or mode!='normal' or heap is not None or cxx_lifecycle or cxx_irq_callback):
        raise ValueError('production startup requires a disk application, normal mode, and no heap or probe callbacks')
    source=work/'program.c';adapter=program(mode) if startup_self_test else (
        '#include <stddef.h>\n#include <s760/runtime.h>\n'
        'void app_run(void);\nvoid s760_runtime_init_heap(void *,size_t);\n'
        'void application_init(void){s760_runtime_init_heap(0,0);}\n'
        'int s760_main(void){app_run();return 0;}\n')
    if heap is None and startup_self_test:
        adapter=adapter.replace('void application_init(void)','void s760_runtime_init_heap(void *,size_t);\nvoid application_init(void)')
        adapter=adapter.replace('s760_runtime_init();}','s760_runtime_init_heap(0,0);}')
        adapter=adapter.replace('checks[6]=(uintptr_t)malloc(16)!=0;','checks[6]=(uintptr_t)malloc(16)==0;')
    if cxx_irq_callback:
        from compiler.s760_startup import symbol
        callback=symbol(cxx_irq_callback)
        adapter=f'void {callback}(void);\n'+adapter.replace('++high_count;',f'++high_count;{callback}();')
    if cxx_layout is not None and not cxx_banked:raise ValueError('C++ layout requires banked C++ fixture')
    if application is not None and startup_self_test:
        if profile!='disk' or mode!='normal':raise ValueError('application adapter requires the qualified disk/normal profile')
        adapter='void app_run(void);\n'+adapter.replace('return 37;','app_run();return 37;')
        config_path=Path(application)/'banking.json'
        if config_path.is_file():
            callback=json.loads(config_path.read_text(encoding='utf-8')).get('irq_callback')
            if callback is not None:
                from compiler.s760_startup import symbol
                callback=symbol(callback)
                adapter=f'void {callback}(void);\n'+adapter.replace('++high_count;',f'++high_count;{callback}();')
    source.write_text(adapter)
    built=compile_source(source,work/'compile',optimization=optimization)
    candidates,_=read_runtime(runtime);selected={'program':built.module}
    if cxx_runtime is not None:
        from compiler.s760_cxx_runtime_build import read_cxx_runtime
        cpp,cpp_manifest=read_cxx_runtime(cxx_runtime)
        if cpp_manifest['c_runtime_sha256']!=digest(Path(runtime)/'runtime.json'):
            raise ValueError('C++ runtime was built against a different C runtime')
        candidates.update({'cxx-'+n:m for n,m in cpp.items()})
        if bad_eh_restore is not None:
            mutations={'bp':('LD 32[0x40],0x6c','LD #0,0x6c'), 'selector':('LD 4[0x44],0x46','LD #1,0x46'), 'irq':(' POPA\n BR [0x42]',' ADD #4,0x18\n BR [0x42]')}
            if bad_eh_restore not in mutations:raise ValueError('unknown unwind negative control')
            old,new=mutations[bad_eh_restore]
            altered=work/'negative-transfer.asm'
            text=(ROOT/'compiler/rt/cxx/transfer.asm').read_text();assert old in text
            altered.write_text(text.replace(old,new))
            candidates['cxx-transfer']=Assembler().assemble(altered)
    application_inputs={};cpp_names=set();unit_opts=dict(unit_optimizations or {})
    if application is not None:
        app=Path(application).resolve();destination=work/'application';shutil.copytree(app,destination)
        for path in sorted(destination.rglob('*')):
            if not path.is_file():continue
            application_inputs[str(path)]=digest(path)
            if path.suffix.lower() in ('.c','.cpp','.cc','.cxx','.asm'):
                # Include the relative filename: C/C++ units commonly share a
                # stem, and nested projects may contain several application.cpp.
                peers=[p for p in destination.rglob('*') if p.is_file() and
                       p.suffix.lower() in ('.c','.cpp','.cc','.cxx','.asm') and p.stem.casefold()==path.stem.casefold()]
                key='app-'+(path.stem if len(peers)==1 else path.relative_to(destination).as_posix().encode().hex())
                if key in selected:raise ValueError('application unit identity collision: '+str(path))
                if path.suffix.lower()=='.asm':selected[key]=Assembler().assemble(path)
                else:selected[key]=compile_source(path,work/('compile-'+key[4:]),optimization=unit_opts.pop(path.relative_to(destination).as_posix(),optimization)).module
                if path.suffix.lower() in ('.cpp','.cc','.cxx'):cpp_names.add(key)
    if unit_opts:raise ValueError('unknown optimization units: '+','.join(sorted(unit_opts)))
    # Assembly is a real guest caller and timer producer, never observer injection.
    asm='''.section .text.startup_test,align=2
.global s760_test_foreground,s760_timer_arm
.global s760_test_low_stack,s760_test_unhandled
s760_test_low_stack:
 LD #0x1150,0x18
 LDB #8,8
 EI
 NOP
 LDB #8,9
 NOP
 RET
s760_test_unhandled:
 LDB #2,8
 EI
 NOP
 LDB #8,2
unhandled_wait: SJMP unhandled_wait
s760_timer_arm:
 PUSHA
 LDB #0,0x14
 LD 0x0a,0x40
 ADD #160,0x40
 LDB #0x18,6
 ST 0x40,4
 POPA
 RET
s760_test_foreground:
 LDB #0,0x14
 LDB #0,0x13
 LDB #0x28,8
 EI
 NOP
 LD #0xbeef,0x6e
 LD #0xcafe,0x6c
 LDB #8,9
 NOP
 NOP
 RET
'''
    # FP/BP must be restored to the C caller's incoming values, not test constants.
    asm=asm.replace(' LDB #0,0x14\n LDB #0,0x13\n', ' PUSH 0x6e\n PUSH 0x6c\n LDB #0,0x14\n LDB #0,0x13\n')
    seeds='\n'.join(f' LD #{0x7600+i},0x{r:x}' for i,r in enumerate(CALLER_WORDS[:-2]))
    stores='\n'.join(f' ST 0x{r:x},s760_irq_witness+{i*2}[0]' for i,r in enumerate(CALLER_WORDS))
    asm=asm.replace(' LDB #0,0x13\n', ' LDB #0x80,0x13\n LDB #0x10,0x14\n')
    asm=asm.replace(' LDB #8,9', seeds+'\n CLRVT\n CMP #0,0\n LDB #8,9')
    asm=asm.replace(' NOP\n NOP\n RET', ' NOP\n NOP\n'+stores+'''
 PUSHA
 POP 0x40
 POP 0x42
 ST 0x40,s760_irq_witness+44[0]
 ST 0x42,s760_irq_witness+46[0]
 PUSH 0x42
 PUSH 0x40
 POPA
 POP 0x6c
 POP 0x6e
 RET
.section .bss.s760_irq_witness,kind=bss,align=2
.global s760_irq_witness
s760_irq_witness: .zero 48
''')
    rom=profile=='rom';fetch=[0,0x780 if rom else 16,32,0x7b0 if rom else 0];data=[0,16,32,0x7b0 if rom else 0x400]
    asm+=irq_source(3,'low_irq',nested_mask=0x20,fetch=fetch,data=data)+irq_source(5,'high_irq',fetch=fetch,data=data)
    if bad_restore:
        head,tail=asm.split('.section .text.s760_irq_3',1)
        asm=head+'.section .text.s760_irq_3'+tail.replace('POP 0x20','POP 0x40')
    if startup_self_test:
        selected['irq']=Assembler().assemble_text(asm,source_name='startup-test.asm')
    if cxx_lifecycle:
        if application is None or profile!='disk':raise ValueError('C++ lifetime fixture requires disk application')
        init=[];fini=[];decl=[]
        for i,module in enumerate(selected.values()):
            for name,section in module.sections.items():
                family=name.split('.',2)[1] if name.startswith('.') else ''
                if family not in ('init_array','fini_array'):continue
                priority=int(name.rsplit('.',1)[1]) if name.count('.')==2 else 65535
                if section.location_counter%2:raise ValueError('unaligned C++ lifecycle array')
                from compiler.mcs96_assembler import SymbolDef
                anchor=f'__s760_cxx_array_{i}_{family}_{priority}'
                module.symbols[anchor]=SymbolDef(anchor,name)
                count=section.location_counter//2
                decl.append(f'extern void (*{anchor}[])(void);')
                (init if family=='init_array' else fini).append((priority,i,anchor,count))
        body='\n'.join(decl)+'\nvoid __s760_probe_finish(void);\n'
        body+='void __s760_cxx_run_init(void){'+''.join(f'for(unsigned i=0;i<{n};++i){a}[i]();' for _,_,a,n in sorted(init))+'}\n'
        body+='void __s760_cxx_run_fini(void){'+''.join(f'for(unsigned i={n};i;){a}[--i]();' for _,_,a,n in reversed(sorted(fini)))+'__s760_probe_finish();}\n'
        path=work/'cxx-arrays.c';path.write_text(body)
        selected['cxx-arrays']=compile_source(path,work/'compile-cxx-arrays',optimization=optimization).module
        for init in ('s760_runtime_init();}','s760_runtime_init_heap(0,0);}'):
            adapter=adapter.replace(init,init[:-1]+'__s760_cxx_run_init();}')
        adapter='void __s760_cxx_run_init(void);void __s760_cxx_run_fini(void);\n'+adapter
        adapter=adapter.replace('s760_fini_hook=__s760_probe_finish;','s760_fini_hook=__s760_cxx_run_fini;')
        source.write_text(adapter);selected['program']=compile_source(source,work/'compile-cxx-program',optimization=optimization).module
    # crt0 needs these even when user code does not reference all lifecycle APIs.
    selected['lifecycle']=candidates['lifecycle'];selected['lifecycle-asm']=candidates['lifecycle-asm']
    while True:
        needed=unresolved(list(selected.values()));found=False
        for name,module in candidates.items():
            if name not in selected and needed.intersection(exports(module)):
                selected[name]=module;found=True
        # s760_restart is supplied by the entry shim below.
        if not found:break
    missing=unresolved(list(selected.values()))-{'s760_restart'}
    if application is not None and (Path(application)/'banking.json').is_file():
        missing-= {'s760_bank_setjmp','s760_bank_longjmp'}
    if missing:raise ValueError('missing startup runtime: '+','.join(missing))
    placement={}
    copies,zeros=initialization_sections(list(selected.values()),placement,rodata_in_place=rodata_in_place)
    table_copies=list(copies)
    if bad_copy:
        section=selected['program'].symbols['initialized'].section
        bad=next(i for i,row in enumerate(copies) if selected['program'].symbols.get(row[1]) and selected['program'].symbols[row[1]].section==section)
        table_copies[bad]=(*copies[bad][:2],copies[bad][2]-1)
    # compact_startup: pass 1 links with empty tables to learn the final
    # addresses; pass 2 emits coalesced rows (see coalesce_rows) and relinks.
    startup_units=lambda tables:_startup_units(tables,fetch=fetch,data=data,seed=seed,heap=heap,application=application,startup_self_test=startup_self_test)
    selected['crt0'],selected['entry']=startup_units(([],[]) if compact_startup else (table_copies,zeros))
    boot=dict(fetch=[0x780,0x790,0x7a0,0x7b0 if rom else 0],data=[0x780,0x790,0x7a0,0x7b0] if rom else [0x780,0x3f0,0x798,0x400])
    layout=dict(profile='ic15-rom' if rom else 'ic15-loaded-disk',target='ic15_rom' if rom else 'os_disk',entry='entry',entry_context='boot',contexts=dict(boot=boot,run=dict(fetch=fetch,data=data)),reservations=[dict(name=n,kind=n,physical=p,size=s) for n,p,s in [('stack',0x1000,0x1000),('heap',0x4000,heap[1] if heap else 0),('control',0x120,0xe0),('dma',0xfc000,0x4000)]],sections=[])
    bank_config=None
    if application is not None and (Path(application)/'banking.json').is_file():
        if rom:raise ValueError('banked startup fixture requires disk-loader RAM')
        bank_config=json.loads((Path(application)/'banking.json').read_text(encoding='utf-8'))
        layout['contexts'].update(bank_config['contexts'])
        layout['banking']=bank_config['banking']
    groups={}
    # Typed function pointers must be usable even while the loader/other code
    # contexts are selected. Reserve a bounded resident area for their bodies.
    from compiler.mcs96_assembler import RelocKind
    callable_sections=set()
    definitions={n:s for m in selected.values() for n,s in m.symbols.items() if s.section is not None and s.kind=='function'}
    for module in selected.values():
        for reloc in module.relocations:
            if reloc.kind!=RelocKind.FUNC16:continue
            value=reloc.expression
            if value is None:continue
            for (domain,name),coefficient in value.terms.items():
                if domain=='section':callable_sections.add(name)
                elif name in definitions:callable_sections.add(definitions[name].section)
    for module in selected.values():
        for name,section in module.sections.items():
            item=groups.setdefault(name,[section.kind,section.alignment,0]);item[1]=max(item[1],section.alignment)
            item[2]=(item[2]+section.alignment-1)&-section.alignment;item[2]+=section.location_counter
    order=list(groups.items())
    if compact_startup:
        # First-fit places copy destinations, then zero-filled sections, each
        # class contiguous and widest alignment first (no padding gaps). Load
        # images follow their destinations' order, so both sides are
        # contiguous and coalesce_rows merges them. The table goes last.
        position={n:i for i,n in enumerate(groups)}
        def ranked(names):
            return {n:i for i,n in enumerate(sorted(set(names),key=lambda n:(-groups[n][1],position[n])))}
        copy_rank=ranked(placement[run][0] for _,run,_ in copies)
        zero_rank=ranked(placement[run][0] for run,_ in zeros if placement[run][0] not in copy_rank)
        load_row={placement[run][1]:(placement[run][0],i) for i,(_,run,_) in enumerate(copies)}
        def startup_order(item):
            n=item[0]
            if n in copy_rank:return (1,copy_rank[n])
            if n in zero_rank:return (2,zero_rank[n])
            if n in load_row or n=='.rodata.s760_startup':return (3,)
            return (0,position[n])
        order.sort(key=startup_order)
        # First-fit may spill a destination to a later region, so order the
        # load images by the run address each destination actually received.
        split=next((i for i,item in enumerate(order) if startup_order(item)==(3,)),len(order))
        def placement_order(head=order[:split],tail=order[split:]):
            yield from head
            key=lambda item:(placed_at[load_row[item[0]][0]],load_row[item[0]][1]) if item[0] in load_row else (1<<32,0)
            yield from sorted(tail,key=key)
        order=placement_order()
    placed_at={}
    if cxx_banked:
        if bank_config is not None:raise ValueError('C++ derived bank fixture cannot override authored banking')
        cpp_sections={n for key,m in selected.items() if key in cpp_names or key.startswith('cxx-') for n,s in m.sections.items() if s.kind=='code' and s.location_counter}
        # Keep the boot observer program, terminal lifecycle and IRQ control
        # primitives in the fixed ordinary window; bank ordinary runtime code.
        fixed_units={'program','irq','entry','crt0','lifecycle','lifecycle-asm','control','failure'}
        cpp_sections.update(n for key,m in selected.items() if key not in fixed_units for n,s in m.sections.items() if s.kind=='code' and s.location_counter)
        cpp_sections.discard('.text._Unwind_SjLj_Register')
        cpp_sections.discard('.text.s760_eh_transfer')
        fixed={'.text.__s760_probe_begin','.text.__s760_probe_finish','.text.__s760_probe_quick','.text.s760_irq_3','.text.s760_irq_5','.text.s760_lifecycle','.text.c_bridges'}
        cpp_sections.difference_update(fixed)
        cpp_sections.update(n for n in callable_sections if n not in fixed and groups[n][0]=='code')
        bank_config=dict(contexts={},banking=dict(resident_context='run',contexts=[],code_start=0xe080,code_capacity=0xf80,state_start=0xd00,max_depth=16),sections={})
        # Larger composed fixtures may reserve more of fetch3 for veneers.
        # The linker still checks physical overlap with data and reservations.
        if cxx_layout and 'bank_code_capacity' in cxx_layout:
            capacity=cxx_layout['bank_code_capacity']
            if type(capacity) is not int or not 0<capacity<=0x1f80:
                raise ValueError('invalid bank veneer capacity')
            bank_config['banking']['code_capacity']=capacity
        overrides=(cxx_layout or {}).get('sections',{})
        bank_config['contexts'].update((cxx_layout or {}).get('contexts',{}))
        bank_config['banking']['contexts'].extend(bank_config['contexts'])
        page=0;address=0x8000
        for n in sorted(cpp_sections):
            if n in overrides:
                bank_config['sections'][n]=overrides[n];continue
            kind,align,size=groups[n];address=(address+align-1)&-align
            if address+size>0xc000:page+=1;address=0x8000
            if size>0x4000:raise ValueError('C++ function exceeds a bank window')
            context=f'cpp_page_{page}'
            if context not in bank_config['contexts']:
                bank_config['contexts'][context]=dict(fetch=[0,16,64+16*page,0],data=[0,16,32,1024])
                bank_config['banking']['contexts'].append(context)
            bank_config['sections'][n]=dict(runtime_addr=address,bank_context=context);address+=size
        layout['contexts'].update(bank_config['contexts']);layout['banking']=bank_config['banking']
        (work/'derived-cxx-banking.json').write_text(json.dumps(bank_config,indent=2)+'\n')
    regions=(cxx_layout or {}).get('data_regions',[(0x3000,0x4000)])
    check_data_regions(regions,
        bank_code_capacity=bank_config['banking']['code_capacity'] if cxx_banked else None,
        allow_low_data=cxx_banked and not startup_self_test)
    region=0;code=0x5100;resident=0xe080 if cxx_lifecycle else 0xce00;ram_cursors=[r[0] for r in regions];load=0x800 if application is not None else (0xf000 if rom else 0xa000)
    load=(cxx_layout or {}).get('load_start',load)
    load_limit=(cxx_layout or {}).get('load_limit',0x1000 if application is not None else (0x10000 if rom else 0xc000))
    if not 0x200<=load<load_limit<=0x10000:raise ValueError('invalid startup load region')
    for name,(kind,align,size) in order:
        context='run'
        if bank_config is not None and name in bank_config['sections']:
            placed=bank_config['sections'][name];address=placed['runtime_addr'];context=placed['bank_context']
        elif cxx_layout and name in cxx_layout.get('sections',{}):
            # Explicit data placement is needed for CPU-RAM copy-back code.
            # The linker checks its physical ranges against all reservations.
            placed=cxx_layout['sections'][name];address=placed['runtime_addr'];context=placed['bank_context']
        elif name=='.entry':address=0x2080 if rom else 0xc000;context='boot'
        elif name=='.text.c_bridges':address=0xc010
        elif name=='.text.s760_boot_map':address=0xc080
        elif name=='.text.s760_precondition':
            address=0x5000
            if size>0x100:raise ValueError('guest preconditioning code capacity exceeded')
        elif name=='.text.s760_crt0':address=0xc200
        elif name=='.text.s760_irq_3':address=0xc400
        elif name=='.text.s760_irq_5':address=0xc580
        elif name=='.text.__s760_probe_begin':address=0xc6c0
        elif name=='.text.__s760_probe_finish':address=0xc700
        elif name=='.text.__s760_probe_quick':address=0xc740
        elif name=='.text.s760_lifecycle':address=0xc780
        elif cxx_banked and name=='.text.s760_eh_transfer':address=0xcf00
        elif cxx_banked and name=='.bss.dependent':
            address=0x6000
            if size>0x200:raise ValueError('C++ dependent exception state capacity exceeded')
        elif application is not None and name in callable_sections:
            resident=(resident+align-1)&-align;address=resident;resident+=size
            if resident>(0xf000 if cxx_lifecycle else 0xd000):raise ValueError('startup resident callable capacity exceeded')
        elif kind=='code':
            code=(code+align-1)&-align
            if rom and code<0x6200 and code+size>0x6000:code=0x6200
            if application is not None and code>=0x5000 and code+size>0xc000:
                if cxx_lifecycle:raise ValueError('C++ startup ordinary code capacity exceeded; declare banking')
                code=0x2080
            if code<0x8000 and code+size>0x8000:code=0xc800 if rom else 0x8000
            address=code;code+=size
            if cxx_layout and code>cxx_layout.get('code_limit',0x6000):raise ValueError('C++ fixed code capacity exceeded')
            if application is not None and address<0x3000 and code>0x3000:raise ValueError('startup lower-code capacity exceeded')
            if code>(0xf000 if rom else (0xc000 if application is not None else 0xa000)):raise ValueError('startup code capacity exceeded')
        elif name.startswith('.load.') or name=='.rodata.s760_startup' or (rodata_in_place and is_rodata(name, kind)):
            load=(load+align-1)&-align;address=load;load+=size
            if load>load_limit:raise ValueError('startup load capacity exceeded')
        else:
            address=None
            for ri,(_,r1) in enumerate(regions):
                cand=(ram_cursors[ri]+align-1)&-align
                if cand+size<=r1:
                    address=cand;ram_cursors[ri]=cand+size;break
            if address is None:raise ValueError(f'startup near-data capacity exceeded for {name} ({size}B), cursors={[hex(c) for c in ram_cursors]}')
        placed_at[name]=address
        decl=dict(name=name,runtime_addr=address,bank_context=context,kind='code' if kind=='code' else 'data')
        if name in ['.text.__s760_probe_begin','.text.__s760_probe_finish','.text.__s760_probe_quick','.text.s760_irq_3','.text.s760_irq_5','.text.s760_lifecycle','.text.c_bridges'] or (application is not None and name in callable_sections and context=='run'):decl['callable_entry']=True
        layout['sections'].append(decl)
    for name,module in selected.items():write_object(src/(name+'.s76o'),module)
    (project/'project.json').write_text(json.dumps(layout,indent=2)+'\n')
    image=build_os(project,layout['target'],work/('generated.bin' if rom else 'generated.img'))
    manifest=json.loads(image.build_manifest_path.read_text());symbols={s['name']:s['logical'] for s in manifest['symbols'] if s['logical'] is not None}
    if compact_startup:
        table_copies,zeros_emitted=coalesce_rows(table_copies,zeros,symbols)
        startup_symbols=lambda:{n for key in ('crt0','entry') for n in selected[key].symbols}
        before=startup_symbols()
        selected['crt0'],selected['entry']=startup_units((table_copies,zeros_emitted))
        sizes={n:s.location_counter for key in ('crt0','entry') for n,s in selected[key].sections.items()}
        table_addr=next(d['runtime_addr'] for d in layout['sections'] if d['name']=='.rodata.s760_startup')
        if table_addr+sizes['.rodata.s760_startup']>load_limit:raise ValueError('startup load capacity exceeded')
        if '.text.s760_precondition' in sizes and sizes['.text.s760_precondition']>0x100:
            raise ValueError('guest preconditioning code capacity exceeded')
        for key in ('crt0','entry'):write_object(src/(key+'.s76o'),selected[key])
        image=build_os(project,layout['target'],work/('generated.bin' if rom else 'generated.img'))
        manifest=json.loads(image.build_manifest_path.read_text())
        relinked={s['name']:s['logical'] for s in manifest['symbols'] if s['logical'] is not None}
        # Only crt0/entry's own labels may move; every row symbol and all
        # other code and data must link exactly where pass 1 put them.
        moved=sorted(n for n in set(symbols)|set(relinked) if n not in before|startup_symbols() and symbols.get(n)!=relinked.get(n))
        if moved:raise ValueError('startup relink moved symbols: '+', '.join(moved[:8]))
        symbols=relinked
    else:zeros_emitted=zeros
    import pypcode
    ctx=pypcode.Context('MCS96:LE:16:default');raw=image.output.read_bytes();decoded=[]
    for section in manifest['sections']:
        if section['kind']!='code' or not section['initialized']:continue
        blob=raw[section['file_offset']:section['file_offset']+section['initialized']]
        instructions=ctx.disassemble(blob,base_address=section['logical']).instructions
        assert sum(i.length for i in instructions)==len(blob),'incomplete independent startup decode'
        assert not any(i.mnem in ['DJNZW','XCH','XCHB','BMOVI','DPTS','EPTS'] for i in instructions)
        decoded.append(dict(section=section['name'],logical=section['logical'],bytes=len(blob),instructions=len(instructions)))
    (work/'disassembly.json').write_text(json.dumps(decoded,indent=2)+'\n')
    (work/'fixture.json').write_text(json.dumps(dict(profile=profile,mode=mode,seed=seed,optimization=optimization,bad_eh_restore=bad_eh_restore,unit_optimizations=unit_optimizations or {},heap=list(heap) if heap else None,rodata_in_place=rodata_in_place,startup_self_test=startup_self_test,code_limit=(cxx_layout or {}).get('code_limit'),data_regions=regions,copies=copies,zeros=zeros,startup_copies=table_copies,startup_zeros=zeros_emitted,members=list(selected),application=application_inputs,irq_frame=66,irq_reserved=256,stack_policy='shared guarded near stack; depth<=2; declared callback budgets are obligations, not measured maxima',inputs={str(p):digest(p) for p in [source,Path(runtime)/'runtime.json',ROOT/'compiler/s760_startup.py',ROOT/'compiler/s760_startup_probe.py',MAME,ROM]}),indent=2)+'\n')
    return image.output,symbols


def run_fixture(image,symbols,work,*,profile='disk',arrays=None,bus=None,bank_observation=False,observer_extension=None,environment=None,scsi_media=None,sample_floppy=None,max_frames=1200,debugger_trace=False,nvram_source=None):
    if type(max_frames) is not int or not 1<=max_frames<=12000:raise ValueError('native frame budget must be 1..12000')
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    rom=profile=='rom';disk=work/'roms/s760/s760224.img';disk.parent.mkdir(parents=True)
    if rom:disk.write_bytes(bytes(0x168000))
    else:shutil.copyfile(image,disk)
    selected_rom=image if rom else ROM
    immutable={str(p):digest(p) for p in [MAME,selected_rom,image]}
    if ORIGINAL.is_file():
        immutable[str(ORIGINAL)]=digest(ORIGINAL)
    if nvram_source is not None:
        source=Path(nvram_source).resolve()
        if source.stat().st_size!=128:raise ValueError('expected 128-byte persisted EEPROM')
        immutable[str(source)]=digest(source)
        target=work/'nvram/s760/serial_eeprom';target.parent.mkdir(parents=True)
        shutil.copyfile(source,target)
    sample_disk=disk
    if sample_floppy is not None:
        source=Path(sample_floppy).resolve();immutable[str(source)]=digest(source)
        sample_disk=work/'sample.img';shutil.copyfile(source,sample_disk)
    for name,source in (scsi_media or {}).items():
        if name not in {'HD0.img','CD1.iso','MO40_512.img','RM40_512.img','HD40_512.img','HD4.img','HD50_512.img','HD5.img'}:raise ValueError('unsupported isolated SCSI fixture name')
        source=Path(source).resolve();immutable[str(source)]=digest(source)
        destination=work/'roms/SCSI'/name;destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,destination)
    production='checks' not in symbols
    names=[] if production else ['checks','initialized','zeroed','s760_exit_record','s760_irq_depth','__s760_failure_magic','__s760_failure_code','s760_irq_witness','s760_irq_3_saved','s760_irq_5_saved']
    arrays=arrays or {}
    import re
    if any(not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',name) or type(count) is not int or not 1<=count<=2048 for name,count in arrays.items()):raise ValueError('invalid application observation array')
    names.extend(arrays)
    if bus is not None:names.extend([bus['stage'],*[name for name,width in bus['ports']]])
    if bank_observation:names.extend(['bank_stage','__s760_bank_cursor'])
    (work/'symbols.lua').write_text('return {'+','.join(f'{n}={symbols[n]}' for n in names)+'}\n')
    lua=r'''local m=manager.machine;local cpu=m.devices[':maincpu'];local p=cpu.spaces['program'];local r=cpu.spaces['register']
local s=dofile('symbols.lua');local frames=0;local done=0;local events={};local handoff=false;local context={};local ram
for name,index in pairs(m.devices[':'].items) do if name:match('/m_banked_ram$') then ram=emu.item(index) end end
local function array(a) return '['..table.concat(a,',')..']' end
local function words(a,n)local v={};for i=0,n-1 do v[#v+1]=p:read_u16(a+i*2) end;return v end
local function selectors()return words(0x100,8) end
_G.startup_loader=p:install_write_tap(0x106,0x107,'startup-loader',function(a,d,mask)
 if handoff or cpu.state['PC'].value~=0x4755 then return end
 handoff=true;context=selectors();local f=assert(io.open('loaded.bin','wb'))
 for start=0,0xfbfff,4096 do local b={};for i=start,start+4095 do b[#b+1]=string.char(ram:read(i)) end;f:write(table.concat(b)) end;f:close()
end)
_G.startup_depth=p:install_write_tap(s.s760_irq_depth,s.s760_irq_depth+1,'startup-depth',function(a,d,mask)
 if d>0 and d<=2 and (cpu.state['PC'].value==s.s760_irq_3_saved or cpu.state['PC'].value==s.s760_irq_5_saved) then
  local sp=r:read_u16(0x18);local v={d,cpu.state['PC'].value,sp,r:read_u8(9),cpu.state['PSW'].value,r:read_u8(0x13)}
  for _,x in ipairs(selectors()) do v[#v+1]=x end
  for _,x in ipairs(words(sp,33)) do v[#v+1]=x end
  events[#events+1]=array(v)
 end
end)
emu.register_frame_done(function()
 frames=frames+1
 if p:read_u16(s.s760_exit_record)==0x760d or p:read_u16(s.__s760_failure_magic)==0xdead then done=done+1 end
 if done<3 and frames<1200 then return end
 local f=assert(io.open('observed.json','w'))
 f:write(string.format('{"frames":%d,"handoff":%s,"pc":%d,"sp":%d,"psw":%d,"mask1":%d,"wsr":%d,"boots":%d,',frames,tostring(handoff),cpu.state['PC'].value,r:read_u16(0x18),cpu.state['PSW'].value,r:read_u8(0x13),r:read_u8(0x14),p:read_u16(0x120)))
 local vectors=words(0x2000,8);for _,x in ipairs(words(0x2030,7)) do vectors[#vectors+1]=x end
 f:write('"vectors":'..array(vectors)..',"witness":'..array(words(s.s760_irq_witness,24))..',"checks":'..array(words(s.checks,24))..',"initialized":'..array(words(s.initialized,5))..',"zeroed":'..array(words(s.zeroed,17))..',"exit":'..array(words(s.s760_exit_record,4))..',"failure":'..array(words(s.__s760_failure_code,2))..',"selectors":'..array(selectors())..',"handoff_context":'..array(context)..',"irq_events":['..table.concat(events,',')..']}')
 f:close();m:exit()
end)
'''
    if production:
        # The OS image has no diagnostic counters or IRQ witnesses. Keep the
        # loader tap and extension hooks used by the native OS journeys.
        lua=r'''local m=manager.machine;local cpu=m.devices[':maincpu'];local p=cpu.spaces['program'];local r=cpu.spaces['register']
local s=dofile('symbols.lua');local frames=0;local handoff=false;local context={};local ram
for name,index in pairs(m.devices[':'].items) do if name:match('/m_banked_ram$') then ram=emu.item(index) end end
local function array(a) return '['..table.concat(a,',')..']' end
local function words(a,n)local v={};for i=0,n-1 do v[#v+1]=p:read_u16(a+i*2) end;return v end
local function selectors()return words(0x100,8) end
_G.startup_loader=p:install_write_tap(0x106,0x107,'startup-loader',function(a,d,mask)
 if handoff or cpu.state['PC'].value~=0x4755 then return end
 handoff=true;context=selectors();local f=assert(io.open('loaded.bin','wb'))
 for start=0,0xfbfff,4096 do local b={};for i=start,start+4095 do b[#b+1]=string.char(ram:read(i)) end;f:write(table.concat(b)) end;f:close()
end)
emu.register_frame_done(function()
 frames=frames+1
 if frames<1200 then return end
 local f=assert(io.open('observed.json','w'))
 f:write(string.format('{"frames":%d,"handoff":%s,"pc":%d,"sp":%d,"psw":%d,',frames,tostring(handoff),cpu.state['PC'].value,r:read_u16(0x18),cpu.state['PSW'].value))
 local vectors=words(0x2000,8);for _,x in ipairs(words(0x2030,7)) do vectors[#vectors+1]=x end
 f:write('"vectors":'..array(vectors)..',"selectors":'..array(selectors())..',"handoff_context":'..array(context)..'}')
 f:close();m:exit()
end)
'''
    for name,count in arrays.items():
        lua=lua.replace("f:write('\"vectors\":'",f"f:write('\"{name}\":'..array(words(s.{name},{count}))..',');f:write('\"vectors\":'",1)
    if bus is not None:
        if any(not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',name) or width not in (1,2) for name,width in bus['ports']):raise ValueError('invalid bus observation port')
        taps=f'''local app_active=false;local application_bus={{}}
_G.app_stage=p:install_write_tap(s.{bus['stage']},s.{bus['stage']}+1,'app-stage',function(a,d,mask)
 local pc=cpu.state['PC'].value;if pc>={bus['start']} and pc<{bus['end']} then app_active=(d==1) end
end)
local function app_bus(kind,a,d,mask)
 if not app_active then return end
 application_bus[#application_bus+1]=kind;application_bus[#application_bus+1]=a
 application_bus[#application_bus+1]=d & mask;application_bus[#application_bus+1]=mask
end
'''
        for index,(name,width) in enumerate(bus['ports']):
            address=symbols[name]&~1
            for kind,operation in [(0,'read'),(1,'write')]:
                taps+=f"_G.app_port_{index}_{kind}=p:install_{operation}_tap({address},{address+1},'app-port-{index}-{kind}',function(a,d,mask) app_bus({kind},a,d,mask) end)\n"
        lua=lua.replace('emu.register_frame_done(function()',taps+'emu.register_frame_done(function()',1)
        lua=lua.replace("f:write('\"vectors\":'","f:write('\"application_bus\":'..array(application_bus)..',');f:write('\"vectors\":'",1)
    if bank_observation:
        taps=r'''local bank_events={}
_G.bank_selectors=p:install_write_tap(0x100,0x10f,'bank-selectors',function(a,d,mask)
 if p:read_u16(s.bank_stage)~=1 then return end
 local event={a,d & mask,mask,cpu.state['PC'].value,r:read_u16(0x18),cpu.state['PSW'].value,r:read_u8(0x13),r:read_u8(0x14),p:read_u16(s.__s760_bank_cursor)}
 for _,x in ipairs(selectors()) do event[#event+1]=x end
 bank_events[#bank_events+1]=array(event)
end)
'''
        lua=lua.replace('emu.register_frame_done(function()',taps+'emu.register_frame_done(function()',1)
        lua=lua.replace("f:write('\"vectors\":'","f:write('\"bank_events\":['..table.concat(bank_events,',')..'],');f:write('\"vectors\":'",1)
    if observer_extension is not None:
        extension=Path(observer_extension).read_text(encoding='utf-8')
        lua=lua.replace('emu.register_frame_done(function()',extension+'\nemu.register_frame_done(function()',1)
        lua=lua.replace("local f=assert(io.open('observed.json','w'))","peripheral_finish()\n local f=assert(io.open('observed.json','w'))",1)
    lua=lua.replace('frames<1200',f'frames<{max_frames}')
    observer=work/'observe.lua';observer.write_text(lua)
    env={k:v for k,v in os.environ.items() if not k.startswith('S760_')}
    env.update(S760_ROM_BOOT=str(selected_rom),S760_FLOPPY=str(disk),S760_SAMPLE_FLOPPY=str(sample_disk),S760_MEDIA_EXPORT=str(work/'floppy-export.img'),S760_SCSI_EXPORT=str(work/'scsi-export.img'))
    if environment:
        allowed={'S760_TOOLBOX_IMAGE_ROOT','S760_COLLECTIONS_TEST_PROFILE','S760_NATIVE_PROGRAM_MIXER','S760_IC4_MIDI_EXPERIMENT','S760_POINTING_DEVICE','S760_NATIVE_VALUE_ENCODER','S760_F00A','S760_NATIVE_ADC','S760_NATIVE_WAVE_MONITOR','S760_NATIVE_STEREO_MONITOR','S760_NATIVE_ENVELOPE_MONITOR','S760_NATIVE_LOOP_MONITOR'}
        if set(environment)-allowed:raise ValueError('unsupported peripheral observation environment')
        env.update(environment)
    emulated_seconds=max(60,(max_frames+59)//60+10)
    command=[str(MAME),'s760','-rompath',str(work/'roms'),'-nvram_directory',str(work/'nvram'),'-cfg_directory',str(work/'cfg'),'-video','none','-sound','none','-samplerate','44100','-skip_gameinfo','-nothrottle','-autoboot_delay','0','-autoboot_script',str(observer),'-str',str(emulated_seconds)]
    if debugger_trace:command+=['-debug','-debugger','none']
    (work/'replay.json').write_text(json.dumps(dict(command=command,cwd=str(work),environment={k:v for k,v in env.items() if k.startswith('S760_')},inputs=immutable),indent=2)+'\n')
    completed=subprocess.run(command,cwd=work,env=env,capture_output=True,text=True,timeout=max(90,emulated_seconds+30))
    (work/'console.log').write_text(completed.stdout+completed.stderr)
    assert completed.returncode==0,completed.stderr[-2000:]
    assert all(digest(p)==h for p,h in immutable.items()),'immutable startup input changed'
    o=json.loads((work/'observed.json').read_text())
    o.update(image_sha256=digest(image),native_sha256=digest(MAME),rom_sha256=digest(selected_rom),observer_sha256=digest(observer),symbols=symbols)
    (work/'diagnostic.json').write_text(json.dumps(o,indent=2)+'\n')
    return o


def assert_initialization(o,image,work,*,profile='disk'):
    """Read-only cold loader and repeated language-entry invariants, before exit policy."""
    assert o['image_sha256']==digest(image)
    if profile=='disk':
        assert o['handoff'] and o['handoff_context']==HANDOFF_CONTEXT
        assert (Path(work)/'loaded.bin').read_bytes()==Path(image).read_bytes()[0x4800:0x100800]
    assert o['boots']==2,'repeated language entry was not observed'
    assert o['checks'][:7]==[0,0x1234,0xabcd,0xffff,1,0,1],'initialized globals/BSS/runtime mismatch'
    assert o['initialized']==[0x1234,0xabcd,7,0,0xffff] and o['zeroed']==[0]*17
    assert 0x1108<=o['sp']<=0x2000 and o['psw']&0x200==0
    assert o['checks'][22]==0xc171,'initialization hook order failed'
    assert o['vectors']==[o['symbols'][{3:'s760_irq_3',5:'s760_irq_5'}.get(i,'s760_unhandled_irq')] for i in range(15)]


def assert_startup(o,image,work,*,profile='disk',mode='normal'):
    assert_initialization(o,image,work,profile=profile)
    if mode in ['abort','fault']:
        assert o['failure']==[5 if mode=='abort' else 6,0xdead]
        assert o['pc']==o['symbols']['__s760_failure_loop']
    elif mode.startswith('irq-'):
        status,depth={'irq-exit':(9,2),'irq-depth':(9,2),'irq-budget':(2,1),'irq-unhandled':(7,0)}[mode]
        assert o['exit']==[0x760d,status,4,depth]
        assert o['pc']==o['symbols']['s760_terminal_loop']
        assert o['checks'][20:22]==[0,0],'terminal IRQ fault invoked termination hooks'
    else:
        kind,status={'quick':(2,0xfff9),'immediate':(3,19)}.get(mode,(1,37))
        assert o['exit']==[0x760d,status,kind,0]
        assert o['pc']==o['symbols']['s760_terminal_loop']
        assert o['checks'][20]==(0xf171 if kind==1 else 0)
        assert o['checks'][21]==(0x9171 if kind==2 else 0)
    if mode=='irq':
        assert o['checks'][8]>0 and o['checks'][9]>o['checks'][8] and o['checks'][10]==1
        assert o['checks'][11]==80 and o['checks'][12]==80+3*o['checks'][9] and o['checks'][13]==0
        assert any(e[0]==2 for e in o['irq_events']),'no nested IRQ context'
        assert all(e[4]&0x2ff==0 and e[5]==0 for e in o['irq_events']),'context saved without exclusion'
        assert o['witness']==[0x7600+i for i in range(20)]+[0xcafe,0xbeef,0x8010,0x8a28],'IRQ register/frame/mask/WSR restoration failed'
        assert all(e[14:22]==list(reversed(e[6:14])) for e in o['irq_events']),'saved selector frame mismatch'
        first=o['irq_events'][0]
        assert first[22:44]==list(reversed(o['witness'][:22])) and first[44:46]==[0x8010,0x8a28],'saved ABI frame mismatch'
        contexts={tuple(e[6:14]) for e in o['irq_events']}
        assert any(c[2]==64 and c[6]==32 for c in contexts),'no IRQ between selector writes'
        assert any(c[2]==c[6]==64 for c in contexts),'no IRQ in alternate selector context'
        assert any(c[2]==32 and c[6]==64 for c in contexts),'no IRQ during selector restoration'
        divide=o['symbols']['divide'];assert any(e[0]==1 and divide<=e[-1]<divide+600 for e in o['irq_events']),'no timer IRQ inside integer helper'
    expected=[0,0x780 if profile=='rom' else 16,32,0x7b0 if profile=='rom' else 0,0,16,32,0x7b0 if profile=='rom' else 0x400]
    assert o['selectors']==expected,'selector restoration failed'


def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runtime',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
    p.add_argument('--profile',choices=['disk','rom'],default='disk')
    p.add_argument('--mode',choices=['normal','quick','immediate','abort','fault','irq','irq-exit','irq-depth','irq-budget','irq-unhandled'],default='normal')
    p.add_argument('-O',choices=['0','1','2','s'],default='2');a=p.parse_args(argv)
    image,symbols=build_fixture(a.work,a.runtime,profile=a.profile,mode=a.mode,optimization='O'+a.O)
    native=a.work/'native';o=run_fixture(image,symbols,native,profile=a.profile)
    assert_startup(o,image,native,profile=a.profile,mode=a.mode)
    print(json.dumps(dict(result='passed',profile=a.profile,mode=a.mode,observation=str(native/'diagnostic.json')),indent=2))


if __name__=='__main__':main()
