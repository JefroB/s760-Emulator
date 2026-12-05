#include <stdint.h>
#include <s760/bank.h>
extern s760_bank_jmp_buf jump_environment;
uint16_t page_a(uint16_t,uint32_t);
void bank_irq_pulse(void);
extern volatile uint16_t bank_timer_mode;
extern volatile uint16_t s760_irq_depth;
__attribute__((section(".text.page_b"),noinline))
uint16_t page_b(uint16_t n,uint32_t wide){
    if(!bank_timer_mode && !s760_irq_depth)bank_irq_pulse();
    if(n==99)s760_bank_longjmp(jump_environment,37);
    if(n)return page_a(n-1,wide+0x20003UL)+7;
    return (uint16_t)(wide^(wide>>16))+19;
}
