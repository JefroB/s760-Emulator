/* ABI-v1 bounded single-context primary exceptions and two-phase SJLJ control.
 * Context layout is LLVM's 36-byte target contract. No host unwind services. */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <s760/runtime.h>
#define FRAMES 8
#define MAGIC 0xe760
#define CLASS 0x53373630432b2b00ULL
typedef void (*Destroy)(void *);
typedef struct Exception Exception;
struct Exception {
    uint64_t klass;void (*cleanup)(int,void*);uint16_t private_words[2];
    uint16_t magic,refs;void *object,*type,*adjusted,*base;Destroy destroy;
    uint16_t *target,*cleanup_frame;Exception *primary;
};
typedef struct {uint16_t *owner;uint16_t ext[12],cursor;uint32_t irq;} Frame;
typedef struct {Exception *exception;} Catch;
static Frame frames[FRAMES];
static Catch caught[FRAMES];
static Exception dependent[FRAMES];
static unsigned catches,uncaught;
static uint16_t *top;
_Alignas(128) static unsigned char reserve[2][256];
static unsigned char reserve_busy[2];
extern volatile uint16_t s760_irq_depth;
extern uint16_t __s760_bank_cursor __attribute__((weak));
extern int __s760_type_can_catch(const void *,const void *,void **);
extern _Noreturn void __s760_sjlj_transfer(uint16_t *,uint32_t,unsigned);
extern _Noreturn void terminate_now(void) __asm__("_ZSt9terminatev");
extern void __s760_destroy_exception(Destroy,void*);
void *__cxa_begin_catch(Exception *);
static _Noreturn void invalid(void){__s760_runtime_fail(10);}
_Noreturn void __s760_sjlj_invalid(void){invalid();}
static Exception *header(void *object){
    if(!object)invalid();Exception *e=((Exception **)object)[-1];
    if(e->magic!=MAGIC || e->object!=object)invalid();return e;
}
void *__cxa_allocate_exception(size_t n){
    if(s760_irq_depth)invalid();
    unsigned alignment=2;while(alignment<n && alignment<0x8000)alignment<<=1;
    unsigned offset=(sizeof(Exception)+2+alignment-1)&-alignment;
    void *base=0;
    if(n<=0xffffU-offset && n+offset<=0xffffU-(alignment-1))
        base=aligned_alloc(alignment,(n+offset+alignment-1)&-alignment);
    if(!base){
        if(n>128)terminate_now();
        unsigned slot=0;while(slot<2 && reserve_busy[slot])++slot;
        if(slot==2)terminate_now();reserve_busy[slot]=1;base=reserve[slot];offset=128;
    }
    Exception *e=base;memset(e,0,sizeof(*e));e->magic=MAGIC;e->base=base;
    e->object=(unsigned char*)base+offset;((Exception **)e->object)[-1]=e;
    return e->object;
}
void __cxa_free_exception(void *object){
    Exception *e=header(object);e->magic=0;
    for(unsigned i=0;i<2;++i)if(e->base==reserve[i]){reserve_busy[i]=0;return;}
    free(e->base);
}
void *__cxa_init_primary_exception(void *object,void *type,Destroy destroy){
    Exception *e=header(object);e->klass=CLASS;e->type=type;e->destroy=destroy;e->adjusted=object;return e;
}
void __cxa_increment_exception_refcount(void *object){if(object){Exception *e=header(object);if(e->refs==0xffff)invalid();++e->refs;}}
void __cxa_decrement_exception_refcount(void *object){
    if(!object)return;Exception *e=header(object);if(!e->refs)invalid();
    if(!--e->refs){if(e->destroy)__s760_destroy_exception(e->destroy,object);__cxa_free_exception(object);}
}
static void release(Exception *e){
    if(e->primary){
        if(!e->refs)invalid();
        if(!--e->refs){void *object=e->primary->object;e->magic=0;__cxa_decrement_exception_refcount(object);}
    }else __cxa_decrement_exception_refcount(e->object);
}
static Frame *frame(uint16_t *ctx){for(unsigned i=0;i<FRAMES;++i)if(frames[i].owner==ctx)return &frames[i];invalid();}
void _Unwind_SjLj_Register(uint16_t *ctx){
    if(s760_irq_depth || ((uintptr_t)ctx&1) || (uintptr_t)ctx<0x1108 || (uintptr_t)ctx>0x2000-36)invalid();
    uint32_t irq=__s760_irq_save();unsigned i=0;
    while(i<FRAMES && frames[i].owner){if(frames[i].owner==ctx)invalid();++i;}
    if(i==FRAMES)invalid();Frame *f=&frames[i];f->owner=ctx;f->ext[0]=1;f->ext[1]=24;
    for(unsigned j=0;j<8;++j)f->ext[j+2]=((volatile uint16_t*)0x100)[j];
    f->ext[10]=s760_irq_depth;f->ext[11]=1;f->irq=irq;
    f->cursor=(uintptr_t)&__s760_bank_cursor?__s760_bank_cursor:0;
    ctx[0]=(uintptr_t)top;ctx[17]=(uintptr_t)f->ext;top=ctx;__s760_irq_restore(irq);
}
void _Unwind_SjLj_Unregister(uint16_t *ctx){
    if(top!=ctx)invalid();Frame *f=frame(ctx);top=(uint16_t*)(uintptr_t)ctx[0];f->owner=0;f->ext[11]=0;
}
/* The target LSDA records site IDs, ordered action IDs and a type pointer table. */
static unsigned match(uint16_t *ctx,Exception *e,unsigned *cleanup){
    *cleanup=0;if(ctx[2] || !ctx[1] || ctx[1]==0xffff)return 0;
    uint16_t *lsda=(uint16_t*)(uintptr_t)ctx[12];
    if(!lsda || ((uintptr_t)lsda&1) || lsda[0]!=0x9601 || lsda[1]!=1 || lsda[2]!=36 || lsda[3]>128 || lsda[4]>128)invalid();
    uint16_t *p=lsda+5,*selected=0;unsigned actions=0;
    for(unsigned i=0;i<lsda[3];++i){
        unsigned count=p[2];if(count>128)invalid();
        if(p[0]==ctx[1] && !p[1]){selected=p+3;actions=count;}
        p+=3+count;
    }
    if(!selected)return 0;
    if(!actions)*cleanup=1;
    /* LLVM stores TypeIds in reverse clause order for action chaining. */
    for(unsigned i=actions;i;--i){
        unsigned id=selected[i-1];if(!id){*cleanup=1;continue;}
        if(id>lsda[4])invalid();void *type=(void*)(uintptr_t)p[id-1];void *adjusted=e->object;
        if(!type || __s760_type_can_catch(type,e->type,&adjusted)){e->adjusted=adjusted;return id;}
    }
    return 0;
}
int __gxx_personality_sj0(int version,int actions,uint64_t klass,Exception *e,uint16_t *ctx){
    if(version!=1 || klass!=CLASS || e->magic!=MAGIC)return 3;
    unsigned cleanup=0,id=match(ctx,e,&cleanup);
    if(actions&1)return id?6:8;
    if((actions&4)?id:cleanup){ctx[3]=(uintptr_t)e;ctx[4]=0;ctx[5]=(actions&4)?id:0;ctx[6]=0;return 7;}
    return 8;
}
static _Noreturn void phase_two(Exception *e){
    while(top){
        uint16_t *ctx=top;int handler=ctx==e->target;
        if(__gxx_personality_sj0(1,2|(handler?4:0),CLASS,e,ctx)==7){
            Frame *f=frame(ctx);
            if(ctx[17]!=(uintptr_t)f->ext || f->ext[0]!=1 || f->ext[1]!=24 || f->ext[11]!=1 || f->ext[10]!=s760_irq_depth || (ctx[15]&1) || ctx[15]<0x1108 || ctx[15]>0x2000 || (ctx[13]&1) || ctx[13]<ctx[15] || ctx[13]>0x2000 || !ctx[14] || (ctx[14]&1))invalid();
            e->cleanup_frame=handler?0:ctx;
            __s760_sjlj_transfer(ctx,f->irq,f->cursor);
        }
        if(handler)invalid();_Unwind_SjLj_Unregister(ctx);
    }
    terminate_now();
}
static _Noreturn void raise_exception(Exception *e){
    if(s760_irq_depth)invalid();++uncaught;e->target=0;e->cleanup_frame=0;
    unsigned seen=0;
    for(uint16_t *ctx=top;ctx;ctx=(uint16_t*)(uintptr_t)ctx[0]){
        Frame *f=frame(ctx);unsigned bit=1U<<(unsigned)(f-frames);if(seen&bit)invalid();seen|=bit;
        int result=__gxx_personality_sj0(1,1,CLASS,e,ctx);
        if(result==6){e->target=ctx;break;}
        if(result!=8)invalid();
    }
    if(!e->target){__cxa_begin_catch(e);terminate_now();}phase_two(e);
}
_Noreturn void __cxa_throw(void *object,void *type,Destroy destroy){
    Exception *e=__cxa_init_primary_exception(object,type,destroy);__cxa_increment_exception_refcount(object);raise_exception(e);
}
void *__cxa_begin_catch(Exception *e){
    if(!e || e->magic!=MAGIC || catches==FRAMES || !uncaught)invalid();
    --uncaught;caught[catches++]=(Catch){e};return e->adjusted;
}
void *__cxa_get_exception_ptr(Exception *e){if(!e || e->magic!=MAGIC)invalid();return e->adjusted;}
void __cxa_end_catch(void){
    if(!catches)invalid();Catch c=caught[--catches];release(c.exception);
}
void *__cxa_current_primary_exception(void){
    if(!catches)return 0;void *p=caught[catches-1].exception->object;__cxa_increment_exception_refcount(p);return p;
}
void *__cxa_current_exception_type(void){return catches?caught[catches-1].exception->type:0;}
unsigned __cxa_uncaught_exceptions(void){return uncaught;}
_Noreturn void __cxa_rethrow_primary_exception(void *object);
_Noreturn void __cxa_rethrow(void){if(!catches)terminate_now();__cxa_rethrow_primary_exception(caught[catches-1].exception->object);}
_Noreturn void __cxa_rethrow_primary_exception(void *object){
    if(!object)terminate_now();Exception *p=header(object);unsigned i=0;
    while(i<FRAMES && dependent[i].magic)++i;if(i==FRAMES)terminate_now();
    Exception *e=&dependent[i];memset(e,0,sizeof(*e));e->magic=MAGIC;e->klass=CLASS;
    e->object=object;e->type=p->type;e->adjusted=object;e->primary=p;e->refs=1;
    __cxa_increment_exception_refcount(object);raise_exception(e);
}
_Noreturn void __cxa_call_terminate(Exception *e){__cxa_begin_catch(e);terminate_now();}
_Noreturn void _Unwind_Resume(Exception *e){
    if(!e || e->magic!=MAGIC || !e->cleanup_frame)invalid();
    if(top==e->cleanup_frame)_Unwind_SjLj_Unregister(top);e->cleanup_frame=0;phase_two(e);
}
