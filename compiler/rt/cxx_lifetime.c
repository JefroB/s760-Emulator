/* Single execution-context Itanium ABI lifetime services. No spinning locks. */
#include <stdint.h>
#include <s760/runtime.h>
#define ENTRIES 32
extern volatile uint16_t s760_irq_depth;
typedef void (*Destructor)(void *);
typedef struct {Destructor destroy;void *object,*dso;void (*plain)(void);} Entry;
static Entry normal[ENTRIES],tls[ENTRIES];
static void (*quick[ENTRIES])(void);
static unsigned normal_count,tls_count,quick_count;
static unsigned exiting;
static void context(void){if(s760_irq_depth)__s760_runtime_fail(9);}
void __s760_cxx_lifetime_init(void){
    normal_count=tls_count=quick_count=exiting=0;
}
static int append(Entry *entries,unsigned *count,Destructor f,void *p,void *dso){
    context();uint32_t irq=__s760_irq_save();
    if(*count==ENTRIES){__s760_irq_restore(irq);return -1;}
    entries[*count]=(Entry){f,p,dso,0};++*count;__s760_irq_restore(irq);return 0;
}
int __cxa_atexit(Destructor f,void *p,void *dso){return append(normal,&normal_count,f,p,dso);}
int __cxa_thread_atexit(Destructor f,void *p,void *dso){return append(tls,&tls_count,f,p,dso);}
int __cxa_thread_atexit_impl(Destructor f,void *p,void *dso){return __cxa_thread_atexit(f,p,dso);}
/* C atexit has a distinct signature: never cast and call it as Destructor. */
int atexit(void (*f)(void)){
    context();uint32_t irq=__s760_irq_save();
    if(normal_count==ENTRIES){__s760_irq_restore(irq);return -1;}
    normal[normal_count++]=(Entry){0,0,0,f};__s760_irq_restore(irq);return 0;
}
int at_quick_exit(void (*f)(void)){
    context();uint32_t irq=__s760_irq_save();
    if(quick_count==ENTRIES){__s760_irq_restore(irq);return -1;}
    quick[quick_count++]=f;__s760_irq_restore(irq);return 0;
}
static void finish(Entry *entries,unsigned *count,void *dso){
    for(;;){
        unsigned i=*count;
        while(i && dso && entries[i-1].dso!=dso)--i;
        if(!i)return;
        Entry e=entries[--i];
        for(unsigned j=i+1;j<*count;++j)entries[j-1]=entries[j];
        --*count;
        /* Remove before calling: recursive finalize is exactly-once, and new
           registrations during destruction participate in reverse order. */
        if(e.plain)e.plain();else if(e.destroy)e.destroy(e.object);
    }
}
void __cxa_finalize(void *dso){context();finish(normal,&normal_count,dso);}
void __s760_cxx_finalize(void){
    context();if(exiting)__s760_runtime_fail(10);exiting=1;
    finish(tls,&tls_count,0);__cxa_finalize(0);
}
void __s760_cxx_quick_finalize(void){
    context();if(exiting)__s760_runtime_fail(10);exiting=1;
    while(quick_count){void (*f)(void)=quick[--quick_count];f();}
}
int __cxa_guard_acquire(uint64_t *guard){
    context();uint32_t irq=__s760_irq_save();unsigned char *p=(unsigned char *)guard;
    if(p[0]){__s760_irq_restore(irq);return 0;}
    if(p[1])__s760_runtime_fail(12);
    p[1]=1;__s760_irq_restore(irq);return 1;
}
void __cxa_guard_release(uint64_t *guard){
    context();uint32_t irq=__s760_irq_save();unsigned char *p=(unsigned char *)guard;
    p[0]=1;p[1]=0;__s760_irq_restore(irq);
}
void __cxa_guard_abort(uint64_t *guard){
    context();uint32_t irq=__s760_irq_save();((unsigned char *)guard)[1]=0;__s760_irq_restore(irq);
}
void *__dso_handle=&__dso_handle;
