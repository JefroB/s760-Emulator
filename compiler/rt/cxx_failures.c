/* Nonreturning termination policy and single-context handler selection. */
#include <s760/runtime.h>
typedef void (*Handler)(void);
static Handler terminate_handler,new_handler;
static _Noreturn void default_terminate(void){__s760_runtime_fail(10);}
extern volatile uint16_t s760_irq_depth;
Handler s760_set_terminate(Handler) __asm__("_ZSt13set_terminatePFvvE");
Handler s760_get_terminate(void) __asm__("_ZSt13get_terminatev");
Handler s760_set_new_handler(Handler) __asm__("_ZSt15set_new_handlerPFvvE");
Handler s760_get_new_handler(void) __asm__("_ZSt15get_new_handlerv");
_Noreturn void s760_terminate(void) __asm__("_ZSt9terminatev");
Handler s760_set_terminate(Handler f){uint32_t irq=__s760_irq_save();Handler old=terminate_handler?terminate_handler:default_terminate;terminate_handler=f;__s760_irq_restore(irq);return old;}
Handler s760_get_terminate(void){return terminate_handler?terminate_handler:default_terminate;}
Handler s760_set_new_handler(Handler f){uint32_t irq=__s760_irq_save();Handler old=new_handler;new_handler=f;__s760_irq_restore(irq);return old;}
Handler s760_get_new_handler(void){return new_handler;}
_Noreturn void s760_terminate(void){
    __s760_irq_save();
    /* Installed terminate handlers must not throw or return (C++17). */
    if(terminate_handler && !s760_irq_depth)terminate_handler();
    __s760_runtime_fail(10);
}
_Noreturn void __cxa_pure_virtual(void){__s760_runtime_fail(11);}
_Noreturn void __cxa_deleted_virtual(void){__s760_runtime_fail(11);}
