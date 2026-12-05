#ifndef S760_STARTUP_H
#define S760_STARTUP_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define S760_STOP [[noreturn]]
#else
#define S760_STOP _Noreturn
#endif
/* Resident fixed-near context. Handlers are nonthrowing; nesting bound is two. */
extern volatile uint16_t s760_irq_depth;
extern volatile uint16_t s760_exit_record[4];
extern void (*s760_init_hook)(void),(*s760_fini_hook)(void),(*s760_quick_hook)(void);
void s760_runtime_init(void);
S760_STOP void s760_exit(int);
S760_STOP void s760_quick_exit(int);
S760_STOP void s760_immediate_exit(int);
#ifdef __cplusplus
}
#endif
#undef S760_STOP
#endif
