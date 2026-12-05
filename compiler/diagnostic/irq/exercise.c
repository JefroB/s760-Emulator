#include <stdint.h>
#include <stdatomic.h>
#include <s760/bsp.h>
#include <s760/runtime.h>
#include <s760/startup.h>
extern volatile unsigned irq_case;
extern volatile uint16_t low_count,high_count,nested_seen,checks[24],s760_irq_witness[24];
extern volatile _Atomic(uint32_t) shared;
void irq_record(unsigned);
void s760_test_foreground(void);
static s760_device timer;
volatile unsigned irq_hits,irq_callback_depth,irq_service_result,irq_stamp,irq_active;

/* The generated ABI IRQ5 wrapper invokes this from the banked high callback.
 * No display, disk, allocation or blocking operations are permitted here. */
void irq_callback(void){
 irq_stamp=s760_timer_now();irq_callback_depth=s760_irq_depth;
 if(irq_active)irq_service_result=s760_timer_service(timer);
 ++irq_hits;
}
static unsigned wait_hit(void){
 unsigned start=s760_timer_now(),budget=65535;
 while(!irq_hits && --budget && (unsigned)(s760_timer_now()-start)<50000){}
 return irq_hits?0:S760_TIMEOUT;
}
static unsigned wait_ticks(unsigned ticks){
 unsigned start=s760_timer_now(),budget=65535;
 while(--budget && (unsigned)(s760_timer_now()-start)<ticks){}
 return budget?0:S760_TIMEOUT;
}
static void reset(void){irq_hits=0;irq_callback_depth=0;irq_service_result=65535;irq_stamp=0;}
void irq_body(void){
 if(irq_case==0){
  irq_active=0;reset();low_count=0;high_count=0;nested_seen=0;atomic_store(&shared,0);
  s760_test_foreground();
  irq_record(low_count);irq_record(high_count);irq_record(nested_seen);
  irq_record(checks[17]);irq_record(s760_irq_depth);irq_record(irq_hits);
  irq_record(irq_callback_depth);uint32_t v=atomic_load(&shared);
  irq_record(v);irq_record(v>>16);
  for(unsigned i=0;i<24;++i)irq_record(s760_irq_witness[i]);
 }else{
  irq_record(s760_bsp_open(S760_TIMER,&timer));irq_active=1;
  if(irq_case==1){
   for(unsigned i=0;i<3;++i){
    unsigned ticks=8000+i*8000;reset();unsigned before=s760_timer_now();
    int arm=s760_bsp_timer_arm(timer,ticks),wait=wait_hit();
    unsigned stamp=irq_stamp,hits=irq_hits;
    irq_record(ticks);irq_record(arm);irq_record(wait);irq_record(hits);
    irq_record(irq_service_result);irq_record(irq_callback_depth);
    irq_record(s760_timer_pending(timer));irq_record(before);irq_record(stamp);
    irq_record((unsigned)(stamp-before));
    wait_ticks(2000);irq_record(irq_hits);
    if(arm||wait)break;
   }
  }else{
   reset();uint32_t flags=__s760_irq_save();
   unsigned before=s760_timer_now();int arm=s760_bsp_timer_arm(timer,8000);
   unsigned wait=wait_ticks(16000),held=irq_hits,pending=s760_timer_pending(timer);
   __s760_irq_restore(flags);unsigned completed=wait_hit();
   irq_record(arm);irq_record(wait);irq_record(held);irq_record(pending);
   irq_record(completed);irq_record(irq_hits);irq_record(irq_service_result);
   irq_record(irq_callback_depth);irq_record(s760_timer_pending(timer));
   irq_record((unsigned)(irq_stamp-before));
  }
  irq_record(s760_bsp_close(timer));irq_active=0;
 }
}
