#ifndef S760_RUNTIME_H
#define S760_RUNTIME_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#define S760_C_NOTHROW noexcept
#define S760_NORETURN [[noreturn]]
#else
#define S760_C_NOTHROW
#define S760_NORETURN _Noreturn
#endif
uint32_t __s760_irq_save(void) S760_C_NOTHROW;
void __s760_irq_restore(uint32_t) S760_C_NOTHROW;
uint16_t __s760_stack_pointer(void) S760_C_NOTHROW;
S760_NORETURN void __s760_runtime_fail(unsigned) S760_C_NOTHROW;
extern volatile uint16_t __s760_failure_code,__s760_failure_magic;
void s760_stack_init(uint16_t,uint16_t) S760_C_NOTHROW;
void s760_stack_check(size_t) S760_C_NOTHROW;
void s760_heap_init(void *,size_t) S760_C_NOTHROW;
void s760_heap_check(void) S760_C_NOTHROW;
void s760_heap_inject_failure(unsigned) S760_C_NOTHROW;
#ifdef __cplusplus
}
#endif
#undef S760_C_NOTHROW
#undef S760_NORETURN
#endif
