#include <stdint.h>
#include <s760/bank.h>
uint16_t page_a(uint16_t,uint32_t),page_b(uint16_t,uint32_t);
volatile uint16_t bank_results[32];
volatile uint16_t bank_stage;
volatile uint16_t bank_timer_mode;
unsigned char input[32],output[32];
s760_bank_jmp_buf jump_environment;
typedef uint16_t (*Function)(uint16_t,uint32_t);
uint16_t bank_sentinel(void);
void bank_irq_begin(void),bank_irq_end(void),bank_timer_arm(unsigned);
extern volatile uint16_t high_count;
Function const functions[2]={page_a,page_b};
extern Function const pointer_from_a;
void bank_app_irq(void){bank_results[16]+=page_a(0,0);}
void app_run(void){
    bank_stage=1;
    bank_results[0]=page_a(3,0x12345678UL);
    bank_results[1]=functions[1](2,0xabcdefffUL);
    bank_results[2]=functions[0]==page_a;
    bank_results[3]=(uintptr_t)page_a!=(uintptr_t)page_b;
    bank_results[4]=*(volatile uint16_t *)0x104;
    for(unsigned i=0;i<32;++i)input[i]=(unsigned char)(i*7+3);
    s760_far_write(0x3fff0UL,input,32);
    s760_far_read(output,0x3fff0UL,32);
    unsigned hash=0;for(unsigned i=0;i<32;++i)hash=hash*33+output[i];
    bank_results[5]=hash;
    bank_results[6]=*(volatile uint16_t *)0x10c;
    int jump=s760_bank_setjmp(jump_environment);
    if(!jump){page_a(99,0);bank_results[7]=0xffff;}
    else bank_results[7]=jump;
    bank_results[8]=page_a(1,0x87654321UL);
    bank_results[9]=bank_sentinel();
    bank_results[12]=high_count;
    bank_results[15]=page_a(77,0);
    bank_results[17]=pointer_from_a==page_a;
    bank_timer_mode=1;bank_irq_begin();
    for(unsigned i=1;i<=32;++i){bank_timer_arm(i*6);bank_results[13]=page_a(1,0x12345678UL);}
    for(unsigned i=1;i<=8;++i){
        bank_timer_arm(i*6);s760_far_write(0x3fff0UL,input,32);
        bank_timer_arm(i*6);s760_far_read(output,0x3fff0UL,32);
    }
    bank_irq_end();
    bank_results[14]=high_count;
    bank_stage=2;
}
