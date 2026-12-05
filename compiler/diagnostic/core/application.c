/* Bounded CPU/language/RAM tests. No sample RAM, audio or SCSI access. */
#include <stdint.h>
#include <s760/console.h>
#include <s760/media.h>
#include "journal.h"
#include "build_id.h"
#include "expected.h"
volatile unsigned core_phase,core_case,core_count,core_error,core_bad;
volatile unsigned core_results[80];
volatile unsigned core_bank_visit,core_bank_counts[2];
unsigned core_asm_transform(unsigned),core_asm_call(unsigned);
unsigned core_bank_a(unsigned,uint32_t),core_bank_b(unsigned,uint32_t);
void core_arithmetic(void),core_cpp(void);
extern volatile unsigned core_ctor,core_asm_saved[2];
static unsigned before[8],after[8];
static unsigned char payload[208];
static s760_media media;
static volatile unsigned scratch[66];
static unsigned saved[64];
static const char *names[]={"MIXED ASM C CPP","INTEGER ARITHMETIC","OWNED RAM AND GUARDS","CPP RUNTIME","NESTED BANK CALLS"};
void core_record(unsigned v){if(core_count<80)core_results[core_count++]=v;else core_error=1;}
static void line(unsigned r,const char *s){s760_console_line(r,s);}
static void hexline(unsigned r,const char *label,unsigned n){
 char b[27];unsigned i=0;while(label[i]){b[i]=label[i];++i;}
 for(unsigned j=0;j<4;++j){unsigned v=(n>>(12-j*4))&15;b[i++]=(char)(v<10?'0'+v:'A'+v-10);}
 b[i]=0;line(r,b);
}
static void stop(int e){core_error=e;core_phase=99;line(0,"STOPPED SAVE UNCONFIRMED");hexline(2,"IO ERROR ",e);hexline(3,"TEST ",core_case+130);line(6,"PHOTO SCREEN RETURN IMAGE");for(;;){}}
static void mixed(void){
 core_record(sizeof(unsigned));core_record(sizeof(uint32_t));core_record(sizeof(void *));
 core_record(core_asm_transform(0x1234));core_record(core_asm_call(0x4567));
 core_record(core_asm_saved[0]);core_record(core_asm_saved[1]);core_record(core_ctor);
}
static void ram(void){
 unsigned errors=0;core_record(scratch[0]);core_record(scratch[65]);
 scratch[0]=0x1357;scratch[65]=0x2468;
 for(unsigned i=0;i<64;++i){saved[i]=scratch[i+1];scratch[i+1]=(i*0x317U)^0xa65bU;}
 for(unsigned i=0;i<64;++i)core_record(scratch[i+1]);
 for(unsigned i=0;i<64;++i)scratch[i+1]=saved[i];
 for(unsigned i=0;i<64;++i)if(scratch[i+1]!=saved[i])++errors;
 core_record(errors);core_record(scratch[0]);core_record(scratch[65]);
 scratch[0]=0;scratch[65]=0;
}
static void banks(void){
 unsigned (*volatile call)(unsigned,uint32_t)=core_bank_a;
 core_record(call(3,0x12345678UL));core_record(core_bank_b(2,0xabcdef01UL));
 core_record(call(0,0x76543210UL));
 core_record(core_bank_counts[0]);core_record(core_bank_counts[1]);
}
static void put(unsigned offset,unsigned value){payload[offset]=value;payload[offset+1]=value>>8;}
#ifdef S760_INTEGRATED
/* The integrated sequencer owns the console, media handle and open journal. */
void core_run_cases(void){
 int e;core_bad=0xffff;
#else
void app_run(void){
 int e;core_phase=10;core_bad=0xffff;
 if((e=s760_console_open())){s760_console_open_ex(S760_PANEL_ONLY,S760_CONSOLE_BATCH);stop(e);}
 line(0,"S760 CORE TEST");line(2,"F1 OR GB6 ONE STARTS");line(3,"F2 CANCELS WITHOUT WRITES");
 line(5,"NO AUDIO OR MIDI NEEDED");core_phase=1;
 unsigned armed=0;
 for(;;){s760_panel_state p;s760_pointer_state q;if((e=s760_console_input(&p,&q)))stop(e);
  if(!(p.rows[2]&1)&&!q.buttons)armed=1;
  if((p.rows[3]&1)||(q.buttons&2)){line(0,"CANCELLED NO LOG WRITTEN");core_phase=98;for(;;){}}
  if(armed&&((p.rows[2]&1)||(q.buttons&1)))break;
 }
 line(0,"CHECKING SAVED RESULTS");line(2,"");line(3,"KEEP SAME IMAGE SELECTED");
 line(5,"");core_phase=2;
 if((e=s760_media_open(18,0x1000000UL,&media)))stop(e);
 if((e=diag_open(media,diagnostic_build_id)))stop(e);
#endif
 for(core_case=0;core_case<5;++core_case){
  core_phase=3;line(0,names[core_case]);line(2,"SAVING START RECORD");
  if((e=diag_start(130+core_case,1)))stop(e);
  core_count=0;for(unsigned i=0;i<80;++i)core_results[i]=0;
  s760_bsp_selectors(before);core_phase=4;
  switch(core_case){case 0:mixed();break;case 1:core_arithmetic();break;case 2:ram();break;case 3:core_cpp();break;default:banks();break;}
  s760_bsp_selectors(after);core_phase=5;
  unsigned bad=0xffff;
  for(unsigned i=0;i<core_count;++i)if(core_results[i]!=expected[core_case][i]&&bad==0xffff)bad=i;
  if(core_count!=expected_count[core_case]||core_error)bad=0xfffe;
  for(unsigned i=0;i<8;++i)if(before[i]!=after[i])bad=0xfffd;
  for(unsigned i=0;i<sizeof(payload);++i)payload[i]=0;
  put(0,1);put(2,core_count);put(4,bad);
  for(unsigned i=0;i<8;++i){put(8+i*2,before[i]);put(24+i*2,after[i]);}
  for(unsigned i=0;i<core_count;++i)put(40+i*2,core_results[i]);
  line(2,"SAVING RAW TEST RESULTS");
  if((e=diag_complete(bad==0xffff?DIAG_PASS:DIAG_FAIL,DIAG_NONE,payload,40+2*core_count)))stop(e);
  if(bad!=0xffff){core_bad=bad;break;}
 }
#ifndef S760_INTEGRATED
 if((e=s760_media_close(media)))stop(e);
 for(unsigned i=0;i<8;++i)line(i,"");
 line(0,core_bad==0xffff?"CORE PASSED LOG SAVED":"CORE FAILED LOG SAVED");
 hexline(2,"TEST HEX ",core_case==5?134:130+core_case);hexline(3,"BAD INDEX ",core_bad);
 line(5,"POWER OFF AFTER GOTEK STOP");line(6,"RETURN USED IMAGE FOR LOG");core_phase=6;
 for(;;){}
#endif
}
