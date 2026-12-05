"""Cold-ROM native runtime qualification with independent bit-level references."""
import argparse,json,shutil,random
from fractions import Fraction
from pathlib import Path
from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object,read_object
from compiler.mcs96_archives import exports,unresolved
from compiler.s760_compile import compile_source,DEFAULT_TOOLS
from compiler.s760_os_build import build_os
from compiler.s760_assembly_probe import ROOT,PROJECT,OBSERVER,observe,assert_execution
from compiler.s760_backend_probe import audit_bytes

MASK=(1<<64)-1

def decoded(bits,width):
    """Exact real value, sign and class of a binary32/binary64 encoding."""
    f,e=(23,8) if width==32 else (52,11)
    sign=bits>>(width-1);exponent=(bits>>f)&((1<<e)-1);fraction=bits&((1<<f)-1)
    if exponent==(1<<e)-1:return None,sign,'nan' if fraction else 'inf'
    if not exponent and not fraction:return Fraction(0),sign,'zero'
    power=(exponent or 1)-((1<<(e-1))-1)-f
    value=Fraction(fraction+((1<<f) if exponent else 0))
    value=value*(1<<power) if power>=0 else value/Fraction(1<<-power)
    return -value if sign else value,sign,'finite'

def encoded(value,width,zero_sign=0):
    """Round an exact rational to nearest, ties even, including gradual underflow."""
    f,e=(23,8) if width==32 else (52,11);bias=(1<<(e-1))-1
    sign=int(value<0);value=abs(value)
    if not value:return zero_sign<<(width-1)
    power=value.numerator.bit_length()-value.denominator.bit_length()
    if value < (Fraction(1<<power) if power>=0 else Fraction(1,1<<-power)):power-=1
    unit=max(power,-bias+1)-f
    scaled=value/(1<<unit) if unit>=0 else value*(1<<-unit)
    integer,remainder=divmod(scaled.numerator,scaled.denominator)
    if remainder*2>scaled.denominator or remainder*2==scaled.denominator and integer&1:integer+=1
    if integer>=1<<(f+1):integer>>=1;power+=1
    if power>bias:return (sign<<(width-1))|(((1<<e)-1)<<f)
    exponent=0 if integer<1<<f else max(power,-bias+1)+bias
    return (sign<<(width-1))|(exponent<<f)|(integer&((1<<f)-1))

def floating_reference(a,b,width,operation):
    av,sa,ac=decoded(a,width);bv,sb,bc=decoded(b,width)
    f,e=(23,8) if width==32 else (52,11);inf=((1<<e)-1)<<f
    if operation in ['lt','le','eq','ne','gt','ge','unord']:
        if ac=='nan' or bc=='nan':return int(operation in ['ne','unord'])
        if operation=='unord':return 0
        # Infinity comparison uses its order rather than a floating host value.
        aa=(-1 if sa else 1,0) if ac=='inf' else (0,av)
        bb=(-1 if sb else 1,0) if bc=='inf' else (0,bv)
        return int({'lt':aa<bb,'le':aa<=bb,'eq':aa==bb,'ne':aa!=bb,'gt':aa>bb,'ge':aa>=bb}[operation])
    if ac=='nan' or bc=='nan':return None
    if operation=='sub':sb^=1;bv=-bv if bv is not None else None;operation='add'
    if operation=='add':
        if ac==bc=='inf' and sa!=sb:return None
        if ac=='inf':return inf|(sa<<(width-1))
        if bc=='inf':return inf|(sb<<(width-1))
        return encoded(av+bv,width,sa if ac==bc=='zero' and sa==sb else 0)
    if operation=='mul':
        if ac=='inf' and bc=='zero' or bc=='inf' and ac=='zero':return None
        if ac=='inf' or bc=='inf':return inf|((sa^sb)<<(width-1))
        return encoded(av*bv,width,sa^sb)
    if ac==bc=='inf' or ac==bc=='zero':return None
    if ac=='inf' or bc=='zero':return inf|((sa^sb)<<(width-1))
    if bc=='inf':return (sa^sb)<<(width-1)
    return encoded(av/bv,width,sa^sb)

def float_vectors(width,seed):
    f,e=(23,8) if width==32 else (52,11);inf=((1<<e)-1)<<f;one=((1<<(e-1))-1)<<f;sign=1<<(width-1)
    special=[0,sign,1,sign|1,(1<<f)-1,1<<f,one,one+1,one|sign,inf-1,inf,inf|sign,inf|(1<<(f-1))|17,inf|1]
    pairs=[(a,b) for a in special for b in [0,one,inf,sign|one]]
    pairs += [(one,one+(1<<(f-1))),(one+1,one+(1<<(f-1)))]
    rng=random.Random(seed);pairs += [(rng.getrandbits(width),rng.getrandbits(width)) for _ in range(16)]
    return pairs

def program(group,seed):
    """Generate volatile inputs so optimized compilation cannot replace results."""
    declarations='';statements=[];expected=[]
    if group in ['convert32','convert64']:
        source_width=32 if group=='convert32' else 64;target_width=96-source_width
        source_t='float' if source_width==32 else 'double';target_t='double' if source_width==32 else 'float'
        pairs=float_vectors(source_width,seed);bits=[a for a,b in pairs]
        declarations=f'typedef union{{{source_t} f;uint{source_width}_t u;}} A;typedef union{{{target_t} f;uint{target_width}_t u;}} B;volatile uint{source_width}_t inputs[]={{'+','.join(f'{a}ULL' for a in bits)+'};\n'
        statements=[f'for(unsigned i=0;i<{len(bits)};++i){{A a;B b;a.u=inputs[i];b.f=a.f;runtime_results[k++]=b.u;}}']
        for a in bits:
            v,sign,kind=decoded(a,source_width)
            expected.append(None if kind=='nan' else encoded(v,target_width,sign) if kind!='inf' else (((1<<(8 if target_width==32 else 11))-1)<<(23 if target_width==32 else 52))|(sign<<(target_width-1)))
        return_width=target_width
    elif group=='int-float':
        bits=[0,1,65535,0x8000,0xffffffff,0x80000000,1<<63,MASK,0x1fffffffffffff,0x20000000000001]
        declarations='typedef union{float f;uint32_t u;} F;typedef union{double f;uint64_t u;} D;volatile uint64_t inputs[]={'+','.join(f'{a}ULL' for a in bits)+'};\n'
        statements=[f'for(unsigned i=0;i<{len(bits)};++i){{F f;D d;uint64_t a=inputs[i];']
        for width in [16,32,64]:
            for sign in [False,True]:
                t=('int' if sign else 'uint')+str(width)+'_t';statements += [f'f.f=({t})a;runtime_results[k++]=f.u;',f'd.f=({t})a;runtime_results[k++]=d.u;']
        statements.append('}')
        for a in bits:
            for width in [16,32,64]:
                v=a&((1<<width)-1)
                for sign in [False,True]:
                    x=v-(1<<width) if sign and v&(1<<(width-1)) else v
                    expected += [encoded(Fraction(x),32),encoded(Fraction(x),64)]
    elif group in ['to-integer32','to-integer64']:
        values=[Fraction(-128003,4),Fraction(-7,4),Fraction(0),Fraction(7,4),Fraction(128003,4)]
        declarations='typedef union{float f;uint32_t u;} F;typedef union{double f;uint64_t u;} D;volatile uint64_t inputs[][2]={'+','.join('{'+f'{encoded(v,32)}ULL,{encoded(v,64)}ULL'+'}' for v in values)+'};\n'
        statements=[f'for(unsigned i=0;i<{len(values)};++i){{F f;D d;f.u=inputs[i][0];d.u=inputs[i][1];']
        for variable in (['f'] if group=='to-integer32' else ['d']):
            for width in [16,32,64]:
                statements += [f'runtime_results[k++]=(uint{width}_t)(int{width}_t){variable}.f;',f'runtime_results[k++]=(uint{width}_t)({variable}.f<0?-{variable}.f:{variable}.f);']
        statements.append('}')
        for v in values:
            for _ in range(1):
                for width in [16,32,64]:expected += [int(v)&((1<<width)-1),int(abs(v))]
    elif group.startswith('float'):
        width=32 if '32' in group else 64;t='float' if width==32 else 'double';u='uint32_t' if width==32 else 'uint64_t'
        ops=['add','sub'] if group.endswith('add') else ['mul','div'] if group.endswith('mul') else ['lt','le','eq','ne','gt','ge','unord']
        pairs=float_vectors(width,seed)
        # 0x0800..0x0fff is fixed near RAM, disjoint from resident C000 code aliases.
        if len(ops)>2:pairs=pairs[:28]
        declarations=f'typedef union{{{t} f;{u} u;}} F;\nvolatile {u} inputs[][2]={{'+','.join('{'+f'{a}ULL,{b}ULL'+'}' for a,b in pairs)+'};\n'
        statements.append(f'for(unsigned i=0;i<{len(pairs)};++i){{F a,b,r;a.u=inputs[i][0];b.u=inputs[i][1];')
        for op in ops:
            expr='__builtin_isunordered(a.f,b.f)' if op=='unord' else 'a.f'+{'add':'+','sub':'-','mul':'*','div':'/','lt':'<','le':'<=','eq':'==','ne':'!=','gt':'>','ge':'>='}[op]+'b.f'
            statements.append('r.f='+expr+';runtime_results[k++]=r.u;' if op in ['add','sub','mul','div'] else 'runtime_results[k++]='+expr+';')
        statements.append('}')
        for a,b in pairs:
            for op in ops:expected.append(floating_reference(a,b,width,op))
    elif group=='integer':
        rng=random.Random(seed);pairs=[(0,1),(1,1),(MASK,1),(1<<63,MASK-2),(1<<63,3),(MASK,MASK),(MASK,0x10000),(0x8000,0xfffd)]
        pairs += [(rng.getrandbits(64),rng.getrandbits(64)|1) for _ in range(4)]
        declarations='volatile uint64_t inputs[][2]={'+','.join('{'+f'{a}ULL,{b}ULL'+'}' for a,b in pairs)+'};\n'
        statements.append(f'for(unsigned i=0;i<{len(pairs)};++i){{uint64_t a=inputs[i][0],b=inputs[i][1];')
        for width,ut,st in [(16,'uint16_t','int16_t'),(32,'uint32_t','int32_t'),(64,'uint64_t','int64_t')]:
            for expr in [f'({ut})a*({ut})b',f'({ut})a/(({ut})b|1)',f'({ut})a%(({ut})b|1)',f'({st})a/({st})(({ut})b|1)',f'({st})a%({st})(({ut})b|1)']:
                statements.append(f'runtime_results[k++]=({ut})({expr});')
        statements.append('}')
        for a,b in pairs:
            for width in [16,32,64]:
                mask=(1<<width)-1;x=a&mask;y=(b&mask)|1
                signed=lambda v:v if v<(1<<(width-1)) else v-(1<<width)
                sx,sy=signed(x),signed(y);q=(abs(sx)//abs(sy))*(-1 if (sx<0) != (sy<0) else 1)
                expected += [(x*(b&mask))&mask,x//y,x%y,q&mask,(sx-q*sy)&mask]
        declarations+='extern int64_t __divdi3(int64_t,int64_t);extern int64_t __moddi3(int64_t,int64_t);extern int8_t __divqi3(int8_t,int8_t);extern uint8_t __udivqi3(uint8_t,uint8_t);\n'
        statements += ['runtime_results[k++]=(uint64_t)__divdi3((int64_t)0x8000000000000000ULL,-1);','runtime_results[k++]=(uint64_t)__moddi3((int64_t)0x8000000000000000ULL,-1);','runtime_results[k++]=(uint8_t)__divqi3(-128,-1);','runtime_results[k++]=__udivqi3(255,17);']
        expected += [1<<63,0,128,15]
    elif group in ['shifts32','shifts64']:
        width=32 if group=='shifts32' else 64;value=0x81234567 if width==32 else 0x8123456789abcdef
        declarations=f'volatile uint{width}_t input={value}ULL;\n'
        statements=[f'for(unsigned count=0;count<{width};++count){{uint{width}_t a=input;runtime_results[k++]=(uint{width}_t)(a<<count);runtime_results[k++]=a>>count;runtime_results[k++]=(uint{width}_t)((int{width}_t)a>>count);}}']
        for count in range(width):expected += [(value<<count)&((1<<width)-1),value>>count,((value-(1<<width))>>count)&((1<<width)-1)]
    elif group=='memory':
        declarations='unsigned char region[80];\n'
        statements=['for(unsigned i=0;i<80;++i)region[i]=(unsigned char)(i+17);','memmove(region+3,region,63);','memmove(region,region+5,67);','memcpy(region+70,region,7);','memset(region+31,0xa5,9);','for(unsigned i=0;i<80;++i)runtime_results[k++]=region[i];','runtime_results[k++]=memcmp(region+70,region,7)==0;','runtime_results[k++]=memcmp(region+31,region,1)>0;']
        memory=list(range(17,97));memory[3:66]=memory[:63];memory[:67]=memory[5:72];memory[70:77]=memory[:7];memory[31:40]=[0xa5]*9;expected=memory+[1,1]
    elif group=='heap':
        declarations='void *allocated[32];\n'
        statements=['s760_stack_init(0x1000,0x2000);s760_stack_check(32);s760_heap_init((void *)0x4000,4096);','unsigned char *a=aligned_alloc(32,64);runtime_results[k++]=a!=0 && ((uintptr_t)a&31)==0;',
            'memset(a,0x5a,64);unsigned char *b=calloc(17,3);unsigned sum=0;for(unsigned i=0;i<51;++i)sum+=b[i];runtime_results[k++]=sum;',
            'a=realloc(a,96);sum=0;for(unsigned i=0;i<64;++i)sum+=a[i];runtime_results[k++]=sum;',
            'free(a);free(b);unsigned count=0;while(count<32 && (allocated[count]=malloc(64)))++count;runtime_results[k++]=count;',
            'runtime_results[k++]=malloc(64)==0;while(count)free(allocated[--count]);',
            's760_heap_inject_failure(1);runtime_results[k++]=malloc(2)==0;a=malloc(2);runtime_results[k++]=a!=0;free(a);',
            'runtime_results[k++]=calloc(65535U,2)==0;runtime_results[k++]=aligned_alloc(3,6)==0;runtime_results[k++]=aligned_alloc(16,17)==0;',
            'a=malloc(100);memset(a,7,100);s760_heap_inject_failure(1);runtime_results[k++]=realloc(a,200)==0;runtime_results[k++]=a[99];free(a);',
            'for(unsigned alignment=2;alignment<=1024;alignment<<=1){a=aligned_alloc(alignment,alignment);runtime_results[k++]=a!=0 && ((uintptr_t)a&(alignment-1))==0;free(a);}',
            'free(0);runtime_results[k++]=malloc(0)==0;runtime_results[k++]=aligned_alloc(2048,2048)==0;s760_heap_check();runtime_results[k++]=0xa55a;']
        expected=[1,0,0x5a*64,32,1,1,1,1,1,1,1,7]+[1]*12+[0xa55a]
    elif group=='setjmp':
        declarations='jmp_buf environment;volatile unsigned calls;\nvoid deeper(unsigned depth){if(depth)deeper(depth-1);else longjmp(environment,0);}\n'
        statements=['calls=0;volatile unsigned local=0x760;int value=setjmp(environment);if(!value){calls=1;deeper(7);}runtime_results[k++]=value;runtime_results[k++]=calls;runtime_results[k++]=local;',
            'value=setjmp(environment);if(!value)longjmp(environment,-17);runtime_results[k++]=(uint16_t)value;']
        expected=[1,1,0x760,0xffef]
    elif group=='dynamic-zero':
        declarations='volatile unsigned allocation_size;\n'
        statements=['allocation_size=0;unsigned before=__s760_stack_pointer();void *p=__builtin_alloca(allocation_size);unsigned after=__s760_stack_pointer();runtime_results[k++]=before==after;runtime_results[k++]=p!=0;runtime_results[k++]=((uintptr_t)p&1)==0;']
        expected=[1,1,1]
    elif group=='varargs':
        declarations='''#include <stdarg.h>
uint64_t variadic(int count,...){va_list a,b;va_start(a,count);va_copy(b,a);uint64_t result=(uint16_t)va_arg(a,int);result+=va_arg(a,uint32_t);result+=va_arg(a,uint64_t);double f=va_arg(a,double);result+=(uint16_t)f;result+=(uint16_t)va_arg(b,int);va_end(a);va_end(b);return result;}
'''
        statements=['runtime_results[k++]=variadic(4,(char)-3,0x12345678UL,0x1122334455667788ULL,(float)17.5);']
        expected=[(0xfffd*2+0x12345678+0x1122334455667788+17)&MASK]
    elif group.startswith('fault-'):
        expected=[0xa55a]
        if group=='fault-divide':
            declarations='volatile unsigned divisor;extern unsigned __udivhi3(unsigned,unsigned);\n'
            statements=['divisor=0;runtime_results[0]=__udivhi3(17,divisor);']
        elif group in ['fault-heap','fault-heap-boundary']:
            statements=['s760_heap_init((void *)0x4000,4096);unsigned char *p=malloc(16);',
                '*(uint16_t *)(p+16)=0;' if group=='fault-heap' else '*(uint16_t *)0x4000=0;','s760_heap_check();']
        elif group in ['fault-heap-sfr','fault-heap-mmio','fault-heap-wrap']:
            statements=[{'fault-heap-sfr':'s760_heap_init((void *)0x18,32);','fault-heap-mmio':'s760_heap_init((void *)0xe800,32);','fault-heap-wrap':'s760_heap_init((void *)0xbff0,32);'}[group]]
        elif group=='fault-stack-canary':statements=['s760_stack_init(0x1000,0x2000);*(volatile uint16_t *)0x1000=0;s760_stack_check(8);']
        elif group=='fault-stack':
            declarations='void runtime_stack_escape(volatile void *);\n__attribute__((noinline)) void exhaust(unsigned depth){volatile unsigned char a[640];a[0]=depth;runtime_stack_escape(a);if(depth<32)exhaust(depth+1);a[1]=a[0];}\n'
            statements=['exhaust(1);']
        elif group in ['fault-dynamic','fault-dynamic-wrap']:
            declarations='volatile unsigned allocation_size;\n'
            statements=[f'allocation_size={"0xffff" if group=="fault-dynamic-wrap" else "0x1800"};volatile unsigned char *p=__builtin_alloca(allocation_size);p[0]=7;runtime_results[0]=p[0];']
        elif group in ['fault-jump','fault-bank-jump']:
            declarations='jmp_buf environment;\n'
            statements=['setjmp(environment);', 'environment[12]=0;' if group=='fault-jump' else '*(volatile uint16_t *)0x100=1;', 'longjmp(environment,2);']
        elif group=='fault-atomic':statements=['runtime_results[0]=__atomic_fetch_add((unsigned *)0xe800,1,__ATOMIC_SEQ_CST);']
        else:raise ValueError(group)
    elif group.startswith('atomic'):
        widths=[int(group[6:])] if group!='atomic' else [8,16,32,64]
        irq_seed=0x02000010 if seed&1 else 0x00a55a10
        statements += [f'uint32_t original_irq=__s760_irq_save();__s760_irq_restore({irq_seed}UL);']
        for width in widths:
            t=f'uint{width}_t';name=f'x{width}';mask=(1<<width)-1
            declarations+=f'_Atomic({t}) {name};\n'
            statements += [f'{t} e{width}=13;atomic_init(&{name},10);',
                f'runtime_results[k++]=atomic_load(&{name});',f'runtime_results[k++]=atomic_fetch_add_explicit(&{name},3,memory_order_relaxed);',
                f'runtime_results[k++]=atomic_load_explicit(&{name},memory_order_acquire);',
                f'runtime_results[k++]=atomic_compare_exchange_strong(&{name},&e{width},31);',
                f'runtime_results[k++]=atomic_compare_exchange_weak(&{name},&e{width},29);',
                f'runtime_results[k++]=e{width};',f'runtime_results[k++]=atomic_exchange(&{name},7);',
                f'runtime_results[k++]=atomic_fetch_sub(&{name},9);',f'runtime_results[k++]=atomic_fetch_and(&{name},15);',
                f'runtime_results[k++]=atomic_fetch_or(&{name},16);',f'runtime_results[k++]=atomic_fetch_xor(&{name},31);',
                f'runtime_results[k++]=atomic_load(&{name});',f'runtime_results[k++]=atomic_is_lock_free(&{name});']
            expected += [10,10,13,1,0,31,31,7,mask-1,14,30,1,0]
            for op,value,wanted in [('fetch_nand',3,1),('add_fetch',3,1),('sub_fetch',2,mask),('and_fetch',15,15),('or_fetch',16,31),('xor_fetch',31,0),('nand_fetch',7,mask)]:
                direct=f'direct_{op}_{width}'
                declarations+=f'{t} {direct}({t} *,{t},int) __asm__("__atomic_{op}_{width//8}");\n'
                statements+=[f'runtime_results[k++]={direct}(({t} *)&{name},{value},__ATOMIC_SEQ_CST);']
                expected+=[wanted]
            statements+=[f'atomic_store_explicit(&{name},19,memory_order_release);runtime_results[k++]=atomic_load(&{name});']
            expected+=[19]
        declarations+='typedef struct{uint16_t a,b,c;} Triple;\n'
        statements += ['atomic_flag flag=ATOMIC_FLAG_INIT;runtime_results[k++]=atomic_flag_test_and_set(&flag);runtime_results[k++]=atomic_flag_test_and_set(&flag);atomic_flag_clear(&flag);runtime_results[k++]=atomic_flag_test_and_set(&flag);',
            '_Atomic(Triple) object;Triple initial={7,8,9},result,desired={11,12,13};atomic_init(&object,initial);result=atomic_load(&object);runtime_results[k++]=result.a+result.b+result.c;',
            'runtime_results[k++]=atomic_compare_exchange_strong(&object,&initial,desired);result=atomic_load(&object);runtime_results[k++]=result.a+result.b+result.c;']
        expected += [0,1,0,24,1,36]
        statements += ['result=atomic_exchange(&object,initial);runtime_results[k++]=result.a+result.b+result.c;atomic_store(&object,desired);runtime_results[k++]=atomic_compare_exchange_strong(&object,&initial,desired);runtime_results[k++]=initial.a+initial.b+initial.c;']
        expected += [36,0,36]
        statements += ['uint32_t final_irq=__s760_irq_save();runtime_results[k++]=final_irq&0x02ffffffUL;__s760_irq_restore(original_irq);']
        expected += [irq_seed]
    else:raise ValueError('unknown runtime group '+group)
    assert len(expected)<=256
    source='#include <stdint.h>\n#include <string.h>\n#include <stdlib.h>\n#include <setjmp.h>\n#include <stdatomic.h>\n#include <s760/runtime.h>\n'+declarations+f'volatile uint64_t runtime_results[{len(expected)}] __attribute__((section(".bss.runtime_results")));\nvoid runtime_run(void){{unsigned k=0;__s760_failure_code=0;__s760_failure_magic=0;'+''.join(statements)+'}\n'
    return source,expected,return_width if group in ['convert32','convert64'] else 32 if '32' in group else 64

def build_fixture(work,runtime,group='integer',seed=0x760,optimization='O2',wrong_result=False):
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=False)
    project=work/'project';shutil.copytree(PROJECT,project)
    text,expected,width=program(group,seed)
    if wrong_result:text=text.replace('runtime_results[k++]=','runtime_results[k++]=1+',1)
    source=work/'case.c';source.write_text(text,encoding='utf-8');compiled=compile_source(source,work/'compile',optimization=optimization)
    from compiler.s760_runtime_build import read_runtime
    candidates,_=read_runtime(runtime)
    selected={'program':compiled.module};provided=set(exports(compiled.module))
    if group=='fault-stack':
        # An opaque guest call prevents SROA shrinking the deliberately large
        # recursive frame into two scalar bytes. The guest helper is an actual
        # separately assembled RET, not a host/runtime substitution.
        escape=work/'stack-escape.asm'
        escape.write_text('.section .text.runtime_stack_escape,align=2\n.global runtime_stack_escape\n.type runtime_stack_escape,function\nruntime_stack_escape: RET\n')
        selected['stack-escape']=Assembler().assemble(escape)
    while True:
        needed=unresolved(list(selected.values()));found=False
        for name,module in candidates.items():
            if name not in selected and needed.intersection(exports(module)):
                selected[name]=module;found=True
        if not found:break
    missing=unresolved(list(selected.values()))
    if missing:raise ValueError('missing target runtime helpers: '+','.join(sorted(missing)))
    for name,module in selected.items():write_object(project/'src'/(name+'.s76o'),module)
    base=project/'src/main.asm';base.write_text(base.read_text().replace('main:\n','main:\n    LCALL runtime_run\n'))
    original=Assembler().assemble(base,[ROOT/'include']);layout=json.loads((project/'project.json').read_text())
    code=0x5000;data=0x3000+original.sections['.data'].location_counter;sections={}
    # Multiple private module sections can share a name; reserve their combined size.
    for module in selected.values():
        for name,section in module.sections.items():
            if not section.location_counter:continue
            if name not in sections:sections[name]=[section.kind,section.alignment,0]
            item=sections[name];item[1]=max(item[1],section.alignment);item[2]=(item[2]+section.alignment-1)&-section.alignment;item[2]+=section.location_counter
    for name,(kind,align,size) in sections.items():
        if name=='.bss.runtime_results':address=0x800
        elif kind=='code':
            code=(code+align-1)&-align;address=code;code+=size
            if address//0x4000 != (code-1)//0x4000:
                address=(address+0x3fff)&~0x3fff;code=address+size
            if code>0xc000:raise ValueError('runtime fixture exceeds code budget')
        else:
            data=(data+align-1)&-align;address=data;data+=size
            if data>0x4000:raise ValueError('runtime fixture exceeds near-data budget')
        layout['sections'].append(dict(name=name,runtime_addr=address,bank_context='run',kind='code' if kind=='code' else 'data'))
    (project/'project.json').write_text(json.dumps(layout,indent=2)+'\n');built=build_os(project,'os_disk',work/'generated.img')
    manifest=json.loads(built.build_manifest_path.read_text());symbols={s['name']:s['logical'] for s in manifest['symbols'] if s['logical'] is not None}
    audit_bytes(built.output,manifest,work/'disassembly.json')
    (work/'fixture.json').write_text(json.dumps(dict(group=group,seed=seed,optimization=optimization,expected=expected,width=width,runtime_manifest=str(Path(runtime)/'runtime.json'),members=list(selected)),indent=2)+'\n')
    return built.output,symbols,expected,width

def run_fixture(image,symbols,work,count):
    work=Path(work).resolve();lua=OBSERVER.read_text(encoding='utf-8')
    failure_code=symbols.get('__s760_failure_code',0);failure_magic=symbols.get('__s760_failure_magic',0)
    inputs=[value for name,value in symbols.items() if name in ['x8','x16','x32','x64']]
    if inputs:
        from compiler.mcs96_objects import read_object
        module=read_object(image.parent/'project/src/program.s76o')
        size=module.sections['.text.runtime_run'].location_counter;start=symbols['runtime_run']
        taps='local atomic_events={}\n'
        for index,address in enumerate(inputs):
            taps+=f"_G.atomic_tap{index}=p:install_write_tap({address},{address+1},'atomic-{index}',function(a,d,mask) local pc=cpu.state['PC'].value;if entry and (pc<{start} or pc>={start+size}) then atomic_events[#atomic_events+1]=a;atomic_events[#atomic_events+1]=cpu.state['PSW'].value & 0x2ff;atomic_events[#atomic_events+1]=r:read_u8(0x13) end end)\n"
        lua=lua.replace('emu.register_frame_done(function()',taps+'emu.register_frame_done(function()',1)
        lua=lua.replace("f:write('\"result\":'","f:write('\"atomic_events\":'..array(atomic_events)..',');f:write('\"result\":'",1)
    lua=lua.replace("f:write('\"result\":'",f"local a={{r:read_u16(0x20),p:read_u16({failure_code}),p:read_u16({failure_magic})}};f:write('\"failure\":'..array(a)..',');local v={{}};for a=0x800,{0x800+count*8-2},2 do v[#v+1]=p:read_u16(a) end;f:write('\"runtime\":'..array(v)..',');f:write('\"result\":'",1)
    observer=work.with_name(work.name+'-observer.lua');observer.write_text(lua,encoding='utf-8')
    return observe(image,symbols,work,observer=observer)

def assert_runtime(observation,image,work,expected,width):
    assert_execution(observation,image,work)
    words=observation['runtime'];values=[sum(words[4*i+j]<<(16*j) for j in range(4)) for i in range(len(expected))]
    for index,(actual,wanted) in enumerate(zip(values,expected)):
        if wanted is None:
            f,e=(23,8) if width==32 else (52,11)
            assert (actual>>f)&((1<<e)-1)==(1<<e)-1 and actual&((1<<f)-1) and actual&(1<<(f-1)),f'runtime result {index} is not a quiet NaN: {actual:x}'
        else:assert actual==wanted,f'runtime result {index}: {actual:x} != {wanted:x}'
    if 'atomic_events' in observation:
        events=observation['atomic_events'];assert events,'atomic helper writes were not observed'
        assert all(events[i+1]==events[i+2]==0 for i in range(0,len(events),3)),'atomic write occurred without full interrupt exclusion'

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--group',default='integer');a=p.parse_args(argv)
    image,symbols,expected,width=build_fixture(a.work,a.runtime,a.group);native=a.work/'native';o=run_fixture(image,symbols,native,len(expected));assert_runtime(o,image,native,expected,width)
    print(json.dumps(dict(result='passed',group=a.group,results=len(expected),observation=str(native/'diagnostic.json')),indent=2))
if __name__=='__main__':main()
