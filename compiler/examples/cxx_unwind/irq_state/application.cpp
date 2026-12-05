#include "model.h"
extern "C" {
volatile unsigned app_results[48],app_count,eh_throw_enable,eh_state[28],eh_mask_bad,eh_throw_irq_state[4];
extern volatile unsigned eh_c_entered,eh_c_returned;
unsigned eh_asm_bridge(void (*)());
void eh_snapshot(volatile unsigned*) noexcept;
void app_record(unsigned n) noexcept {app_results[app_count++]=n;}
void cpp_call(){cpp_dispatch(&object);}
__attribute__((noinline)) void eh_try(){
    alignas(32) volatile unsigned guards[8];
    for(unsigned i=0;i<8;++i)guards[i]=0x7600+i;
    eh_snapshot(eh_state);
    try{Guard g(33);unsigned n=eh_asm_bridge(cpp_call);app_record(n==0x6b6b?94:999);}
    catch(const Failure& e){app_record(e.n);}
    eh_snapshot(eh_state+14);
    for(unsigned i=0;i<12;++i)app_record(eh_state[i]==eh_state[i+14]);
    eh_mask_bad|=eh_state[12]!=eh_state[26] || eh_state[13]!=eh_state[27];
    if(eh_throw_enable){eh_throw_irq_state[0]=eh_state[12];eh_throw_irq_state[1]=eh_state[13];eh_throw_irq_state[2]=eh_state[26];eh_throw_irq_state[3]=eh_state[27];}
    unsigned okay=1;for(unsigned i=0;i<8;++i)okay&=guards[i]==0x7600+i;app_record(okay);
}
extern volatile unsigned eh_irq_counts[3],eh_irq_bad;
void eh_enable_irqs() noexcept;
void app_run(){eh_enable_irqs();eh_throw_enable=1;eh_try();eh_enable_irqs();eh_throw_enable=0;eh_try();app_record(eh_c_entered);app_record(eh_c_returned);app_record(eh_irq_counts[1]>0 && eh_irq_counts[2]>0);app_record(eh_irq_bad==0);app_record(eh_mask_bad==0);}
}
