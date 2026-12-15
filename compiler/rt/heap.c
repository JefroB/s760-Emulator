/* Bounded near heap, deterministic first fit with a fixed descriptor budget.
 * All metadata/data operations occur under bounded interrupt exclusion.
 * No lock is held while enabling an interrupt and no interrupted lock is spun on.
 */
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <s760/runtime.h>
#define SLOTS 32
#define CANARY 0x769cU
typedef struct {uint16_t address,size;} Block;
static Block blocks[SLOTS];
static uint16_t first,last,fail_next,disabled;
static void check(void){
    if(!first || first>=last || *(uint16_t *)(first-2)!=CANARY || *(uint16_t *)last!=CANARY)__s760_runtime_fail(3);
    for(unsigned i=0;i<SLOTS;++i)if(blocks[i].address){
        uint16_t a=blocks[i].address,n=blocks[i].size;
        if((a&1) || (n&1) || a<first+2 || a>=last || last-a<2 || n>last-a-2 || *(uint16_t *)(a-2)!=CANARY || *(uint16_t *)(a+n)!=CANARY)__s760_runtime_fail(3);
    }
}
/* s760_heap_init(NULL,0) declares a profile with no heap: no RAM is owned or
 * written, allocation returns NULL and the heap check passes. */
void s760_heap_init(void *memory,size_t bytes){
    uint32_t irq=__s760_irq_save();uintptr_t a=(uintptr_t)memory;
    if(!a && !bytes){
        first=last=fail_next=0;disabled=1;
        for(unsigned i=0;i<SLOTS;++i)blocks[i].address=blocks[i].size=0;
        __s760_irq_restore(irq);return;
    }
    if(a<0x200 || a>=0xc000 || (a&1) || (bytes&1) || bytes<10 || bytes>0xc000U-a)__s760_runtime_fail(6);
    first=a+2;last=a+bytes-2;fail_next=0;disabled=0;
    for(unsigned i=0;i<SLOTS;++i)blocks[i].address=blocks[i].size=0;
    *(uint16_t *)a=CANARY;*(uint16_t *)last=CANARY;__s760_irq_restore(irq);
}
void s760_heap_check(void){uint32_t irq=__s760_irq_save();if(!disabled)check();__s760_irq_restore(irq);}
void s760_heap_inject_failure(unsigned count){uint32_t irq=__s760_irq_save();fail_next=count;__s760_irq_restore(irq);}
static void *allocate(size_t alignment,size_t size){
    uint32_t irq=__s760_irq_save();
    if(disabled){__s760_irq_restore(irq);return 0;}
    check();void *result=0;
    if(fail_next){--fail_next;__s760_irq_restore(irq);return 0;}
    if(!size || size>0xfffcU || !alignment || (alignment&(alignment-1))){__s760_irq_restore(irq);return 0;}
    if(alignment<2)alignment=2;size=(size+1)&~1U;
    unsigned slot=0;while(slot<SLOTS && blocks[slot].address)++slot;
    if(slot<SLOTS){
        uint16_t cursor=first;
        for(unsigned pass=0;pass<=SLOTS;++pass){
            if(cursor>last-2 || alignment-1>last-cursor-2)break;
            uint16_t payload=(cursor+2+alignment-1)&-alignment;
            if(payload>last || size>last-payload || last-payload-size<2)break;
            uint16_t end=payload+size+2,next=cursor;unsigned collision=0;
            for(unsigned i=0;i<SLOTS;++i)if(blocks[i].address){
                uint16_t a=blocks[i].address-2,b=blocks[i].address+blocks[i].size+2;
                if(payload-2<b && end>a){collision=1;if(b>next)next=b;}
            }
            if(collision){cursor=next;continue;}
            blocks[slot].address=payload;blocks[slot].size=size;
            *(uint16_t *)(payload-2)=CANARY;*(uint16_t *)(payload+size)=CANARY;result=(void *)payload;break;
        }
    }
    __s760_irq_restore(irq);return result;
}
void *malloc(size_t n){return allocate(2,n);}
void *aligned_alloc(size_t alignment,size_t n){if(!alignment || (alignment&(alignment-1)) || (n&(alignment-1)))return 0;return allocate(alignment,n);}
void free(void *p){
    if(!p)return;uint32_t irq=__s760_irq_save();check();unsigned i=0;
    while(i<SLOTS && blocks[i].address!=(uintptr_t)p)++i;
    if(i==SLOTS)__s760_runtime_fail(3);blocks[i].address=blocks[i].size=0;__s760_irq_restore(irq);
}
void *calloc(size_t n,size_t size){if(size && n>SIZE_MAX/size)return 0;size_t bytes=n*size;void *p=malloc(bytes);if(p)memset(p,0,bytes);return p;}
void *realloc(void *p,size_t n){
    if(!p)return malloc(n);if(!n){free(p);return 0;}
    uint32_t irq=__s760_irq_save();check();unsigned i=0;
    while(i<SLOTS && blocks[i].address!=(uintptr_t)p)++i;
    if(i==SLOTS)__s760_runtime_fail(3);
    void *q=malloc(n);if(q){memcpy(q,p,n<blocks[i].size?n:blocks[i].size);free(p);}__s760_irq_restore(irq);return q;
}
_Noreturn void abort(void){__s760_runtime_fail(5);}
_Noreturn void __compilerrt_abort_impl(const char *file,int line,const char *function){(void)file;(void)line;(void)function;abort();}
