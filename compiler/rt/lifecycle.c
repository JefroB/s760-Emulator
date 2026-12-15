/* Explicit hooks: task17 installs the full C++ constructor/destructor policy. */
#include <s760/runtime.h>
volatile uint16_t s760_irq_depth;
volatile uint16_t s760_exit_record[4];
void (*s760_init_hook)(void),(*s760_fini_hook)(void),(*s760_quick_hook)(void);
extern _Noreturn void s760_stop(unsigned,unsigned);
extern void __s760_cxx_lifetime_init(void),__s760_cxx_finalize(void),__s760_cxx_quick_finalize(void);
/* heap/bytes of NULL/0 select the no-heap profile; 0x4000..0x5000 is then
 * not touched by the runtime and the linker may place data there. */
void s760_runtime_init_heap(void *heap,size_t bytes){
    s760_stack_init(0x1000,0x2000);
    s760_heap_init(heap,bytes);
    __s760_cxx_lifetime_init();
    if(s760_init_hook)s760_init_hook();
}
void s760_runtime_init(void){s760_runtime_init_heap((void *)0x4000,0x1000);}
_Noreturn void s760_exit(int status){
    __s760_irq_save();
    if(s760_irq_depth)s760_stop(9,4);
    __s760_cxx_finalize();
    if(s760_fini_hook)s760_fini_hook();
    s760_stop((unsigned)status,1);
}
_Noreturn void s760_quick_exit(int status){
    __s760_irq_save();
    if(s760_irq_depth)s760_stop(9,4);
    __s760_cxx_quick_finalize();
    if(s760_quick_hook)s760_quick_hook();
    s760_stop((unsigned)status,2);
}
_Noreturn void s760_immediate_exit(int status){
    __s760_irq_save();
    if(s760_irq_depth)s760_stop(9,4);
    s760_stop((unsigned)status,3);
}
_Noreturn void exit(int status){s760_exit(status);}
_Noreturn void quick_exit(int status){s760_quick_exit(status);}
_Noreturn void _Exit(int status){s760_immediate_exit(status);}
