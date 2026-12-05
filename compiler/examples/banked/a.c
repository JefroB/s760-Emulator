#include <stdint.h>
#include <s760/bank.h>
extern s760_bank_jmp_buf jump_environment;
uint16_t page_b(uint16_t,uint32_t);
void bank_irq_pulse(void);
extern volatile uint16_t bank_timer_mode;
extern volatile uint16_t s760_irq_depth;
uint16_t page_a(uint16_t,uint32_t);
uint16_t (*const pointer_from_a)(uint16_t,uint32_t)=page_a;
__attribute__((section(".text.page_a"),noinline))
uint16_t page_a(uint16_t n,uint32_t wide){
    if(!bank_timer_mode && !s760_irq_depth)bank_irq_pulse();
    if(n==77){int x=s760_bank_setjmp(jump_environment);if(!x)page_b(99,wide);return x+123;}
    if(n==99)return page_b(99,wide);
    if(n)return page_b(n-1,wide+0x10001UL)+3;
    return (uint16_t)(wide^(wide>>16))+11;
}
