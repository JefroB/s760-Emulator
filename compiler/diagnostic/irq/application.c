/* Bounded IRQ/timer checks, each preceded by a persisted start record. */
#include <stdint.h>
#include <s760/console.h>
#include <s760/media.h>
#include "journal.h"
#include "build_id.h"
#include "expected.h"
volatile unsigned irq_phase,irq_case,irq_count,irq_error,irq_bad;
volatile unsigned irq_results[80];
volatile unsigned irq_bank_visit,irq_bank_counts[2];
void irq_execute(void);
static unsigned before[8],after[8];
static unsigned char payload[208];
static s760_media media;
static const char *names[]={"NESTED IRQ STATE","ONE SHOT TIMERS","MASKED TIMER DELIVERY"};
void irq_record(unsigned v){if(irq_count<80)irq_results[irq_count++]=v;else irq_error=1;}
static void line(unsigned r,const char *s){s760_console_line(r,s);}
static void hexline(unsigned r,const char *label,unsigned n){
 char b[27];unsigned i=0;while(label[i]){b[i]=label[i];++i;}
 for(unsigned j=0;j<4;++j){unsigned v=(n>>(12-j*4))&15;b[i++]=(char)(v<10?'0'+v:'A'+v-10);}
 b[i]=0;line(r,b);
}
static void stop(int e){irq_error=e;irq_phase=99;line(0,"STOPPED SAVE UNCONFIRMED");hexline(2,"IO ERROR ",e);hexline(3,"TEST ",irq_case+140);line(6,"PHOTO SCREEN RETURN IMAGE");for(;;){}}
static void put(unsigned offset,unsigned value){payload[offset]=value;payload[offset+1]=value>>8;}
#ifdef S760_INTEGRATED
/* The integrated sequencer owns the console, media handle and open journal. */
void irq_run_cases(void){
 int e;irq_bad=0xffff;
#else
void app_run(void){
 int e;irq_phase=10;irq_bad=0xffff;
 if((e=s760_console_open())){s760_console_open_ex(S760_PANEL_ONLY,S760_CONSOLE_BATCH);stop(e);}
 line(0,"S760 IRQ TEST");line(2,"F1 OR GB6 ONE STARTS");line(3,"F2 CANCELS WITHOUT WRITES");
 line(5,"NO AUDIO OR MIDI NEEDED");irq_phase=1;
 unsigned armed=0;
 for(;;){s760_panel_state p;s760_pointer_state q;if((e=s760_console_input(&p,&q)))stop(e);
  if(!(p.rows[2]&1)&&!q.buttons)armed=1;
  if((p.rows[3]&1)||(q.buttons&2)){line(0,"CANCELLED NO LOG WRITTEN");irq_phase=98;for(;;){}}
  if(armed&&((p.rows[2]&1)||(q.buttons&1)))break;
 }
 line(0,"CHECKING SAVED RESULTS");line(2,"");line(3,"KEEP SAME IMAGE SELECTED");
 line(5,"");irq_phase=2;
 if((e=s760_media_open(18,0x1000000UL,&media)))stop(e);
 if((e=diag_open(media,diagnostic_build_id)))stop(e);
#endif
 for(irq_case=0;irq_case<3;++irq_case){
  irq_phase=3;line(0,names[irq_case]);line(2,"SAVING START RECORD");
  if((e=diag_start(140+irq_case,1)))stop(e);
  irq_count=0;for(unsigned i=0;i<80;++i)irq_results[i]=0;
  s760_bsp_selectors(before);irq_phase=4;
  irq_execute();
  s760_bsp_selectors(after);irq_phase=5;
  unsigned bad=0xffff;
  for(unsigned i=0;i<irq_count;++i)if((i>=expected_count[irq_case] || irq_results[i]<expected_low[irq_case][i] || irq_results[i]>expected_high[irq_case][i])&&bad==0xffff)bad=i;
  if(irq_count!=expected_count[irq_case]||irq_error)bad=0xfffe;
  for(unsigned i=0;i<8;++i)if(before[i]!=after[i])bad=0xfffd;
  for(unsigned i=0;i<sizeof(payload);++i)payload[i]=0;
  put(0,1);put(2,irq_count);put(4,bad);
  for(unsigned i=0;i<8;++i){put(8+i*2,before[i]);put(24+i*2,after[i]);}
  for(unsigned i=0;i<irq_count;++i)put(40+i*2,irq_results[i]);
  line(2,"SAVING RAW TEST RESULTS");
  if((e=diag_complete(bad==0xffff?DIAG_PASS:DIAG_FAIL,DIAG_NONE,payload,40+2*irq_count)))stop(e);
  if(bad!=0xffff){irq_bad=bad;break;}
 }
#ifndef S760_INTEGRATED
 if((e=s760_media_close(media)))stop(e);
 for(unsigned i=0;i<8;++i)line(i,"");
 line(0,irq_bad==0xffff?"IRQ PASSED LOG SAVED":"IRQ FAILED LOG SAVED");
 hexline(2,"TEST HEX ",irq_case==3?142:140+irq_case);hexline(3,"BAD INDEX ",irq_bad);
 line(5,"POWER OFF AFTER GOTEK STOP");line(6,"RETURN USED IMAGE FOR LOG");irq_phase=6;
 for(;;){}
#endif
}
