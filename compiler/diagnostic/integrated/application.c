/* One cold boot, one journal and the public boot-selected console.
 * This candidate combines bounded tests; it is not the complete hardware matrix. */
#include <s760/console.h>
#include <s760/media.h>
#include "journal.h"
#include "dialog.h"
#include "build_id.h"
void core_run_cases(void),irq_run_cases(void);
extern volatile unsigned core_bad,irq_bad;
volatile unsigned suite_phase,suite_test,suite_error,suite_step,suite_ui,suite_selection;
volatile unsigned suite_failures,suite_skips;
static s760_media media;
static s760_device midi;
static unsigned pointer_confirmed;
static unsigned char controller_evidence[6],midi_evidence[10];
static void stop(int e){suite_error=e;suite_phase=99;
 s760_console_line(0,"STOPPED SAVE UNCONFIRMED");
 s760_console_line(5,"PHOTO BOTH SCREENS");s760_console_line(6,"RETURN USED IMAGE FOR LOG");for(;;){}
}
void line(unsigned r,const char *s){int e=s760_console_line(r,s);if(e)stop(e);}
void screen(const char *s){for(unsigned i=0;i<8;++i)line(i,"");line(0,s);}
void input(s760_panel_state *p,s760_pointer_state *q){int e=s760_console_input(p,q);if(e)stop(e);}
unsigned observe(const char *text){
 diag_dialog d;diag_dialog_open(&d);unsigned old_phase=99,old_selection=99;
 line(1,text);line(6,"VALUE OR BALL CHANGES ITEM");line(7,"F1 SELECT F2 BACK");
 for(;;){
  if(d.phase!=old_phase||d.selection!=old_selection){
   old_phase=d.phase;old_selection=d.selection;
   line(2,d.phase==DIALOG_CONFIRM?"CONFIRM YOUR ANSWER":"SELECT OBSERVATION");
   line(3,d.phase==DIALOG_CONFIRM?(d.selection?"CONFIRM":"CANCEL"):
    d.selection==0?"PASS":d.selection==1?"FAIL":d.selection==2?"RETRY":"NOT TESTED");
   line(4,d.phase!=DIALOG_CONFIRM?"":d.choice==DIAG_PASS?"ANSWER PASS":d.choice==DIAG_FAIL?"ANSWER FAIL":d.choice==DIAG_RETRY?"ANSWER RETRY":"ANSWER NOT TESTED");
   suite_selection=d.selection;suite_ui=d.phase+1;
  }
  s760_panel_state p;s760_pointer_state q;input(&p,&q);
  if(!pointer_confirmed){q.x=q.y=0;q.buttons=0;}
  if(p.value)q.y=p.value>0?8:-8;
  if(p.rows[2]&1)q.buttons|=1;if(p.rows[3]&1)q.buttons|=2;
  unsigned answer=diag_dialog_input(&d,&q);
  if(answer){suite_ui=3;return answer;}
 }
}
/* Equipment readiness is an action, not an observation defaulting to Not tested.
 * Ignore encoder/ball motion. Require release and a second fresh F2 to skip. */
static unsigned midi_ready(void){
 unsigned armed=0,confirm=0,old=99;
 for(;;){
  if(old!=confirm){
   old=confirm;suite_ui=confirm?5:4;suite_selection=0;
   line(1,"CONNECT MIDI OUT TO IN");
   line(2,confirm?"F2 CONFIRM SKIP F1 BACK":"F1 RUN MIDI F2 NO CABLE");
   line(3,confirm?"MIDI WILL BE NOT TESTED":"BALL AND VALUE IGNORED");
   line(4,"");line(6,"RELEASE BEFORE PRESSING");line(7,"");
  }
  s760_panel_state p;s760_pointer_state q;input(&p,&q);
  unsigned buttons=pointer_confirmed?q.buttons&3:0;
  if(p.rows[2]&1)buttons|=1;if(p.rows[3]&1)buttons|=2;
  if(!buttons){armed=1;continue;}if(!armed)continue;armed=0;
  if(buttons==1){if(confirm)confirm=0;else{suite_ui=3;return DIAG_PASS;}}
  else if(buttons==2){if(confirm){suite_ui=3;return DIAG_NOT_TESTED;}confirm=1;}
 }
}
void start(unsigned test,unsigned attempt){
 suite_ui=0;suite_test=test;int e=diag_start(test,attempt);if(e)stop(e);
}
void save(unsigned automatic,unsigned answer,const unsigned char *data,unsigned n){
 int e=diag_complete(automatic,answer,data,n);if(e)stop(e);
 /* Retried attempts remain in the journal, including automatic failures. */
 if(automatic==DIAG_FAIL||answer==DIAG_FAIL)++suite_failures;
 if(answer!=DIAG_RETRY&&(automatic==DIAG_NOT_TESTED||answer==DIAG_NOT_TESTED))++suite_skips;
}
static unsigned controller(void){
 static const char *steps[]={"MOVE LEFT","MOVE RIGHT","MOVE UP","MOVE DOWN","PRESS BUTTON ONE","PRESS BUTTON TWO"};
 for(unsigned i=0;i<6;++i)controller_evidence[i]=0;
 if(s760_bsp_controller()==S760_PANEL_ONLY||!s760_console_has_crt())return DIAG_NOT_TESTED;
 line(6,"PANEL F2 SKIPS POINTER");
 for(unsigned i=0;i<6;++i){
  int total=0;unsigned armed=0;line(1,steps[i]);suite_step=i+1;
  for(;;){s760_panel_state p;s760_pointer_state q;input(&p,&q);
   if(p.rows[3]&1)return DIAG_NOT_TESTED;
   if(!q.buttons)armed=1;
   if(i<4){int delta=i<2?q.x:q.y;if(i==0||i==2)delta=-delta;
    if(delta>0)total+=delta;else if(delta<0)total=0;
    if(total>=16){controller_evidence[i]=1;break;}
   }else if(armed&&q.buttons==(i==4?1:2)){
    do{input(&p,&q);if(p.rows[3]&1)return DIAG_NOT_TESTED;}while(q.buttons);
    controller_evidence[i]=1;break;
   }
  }
 }
 pointer_confirmed=1;return DIAG_PASS;
}
static unsigned loopback(void){
 static const unsigned char sent[6]={0x90,0x3c,0x40,0x80,0x3c,0};
 unsigned char b;int e;for(unsigned i=0;i<10;++i)midi_evidence[i]=0;
 for(unsigned i=0;i<64;++i){e=s760_midi_read(midi,&b,0);if(e==S760_AGAIN)break;
  if(e||i==63){midi_evidence[0]=1;return DIAG_FAIL;}}
 for(unsigned i=0;i<6;++i){midi_evidence[1]=i;
  if((e=s760_midi_write(midi,sent[i],30000))){midi_evidence[0]=2;midi_evidence[2]=e;return DIAG_FAIL;}
  if((e=s760_midi_read(midi,&b,30000))){midi_evidence[0]=3;midi_evidence[2]=e;return DIAG_FAIL;}
  midi_evidence[4+i]=b;if(b!=sent[i]){midi_evidence[0]=4;return DIAG_FAIL;}
 }
 e=s760_midi_read(midi,&b,30000);if(e==S760_TIMEOUT)return DIAG_PASS;
 midi_evidence[0]=5;midi_evidence[2]=e;midi_evidence[3]=b;return DIAG_FAIL;
}
void app_run(void){
 int e;suite_phase=10;
 if((e=s760_console_open())){s760_console_open_ex(S760_PANEL_ONLY,S760_CONSOLE_BATCH);stop(e);}
 screen("S760 COMBINED TESTS");line(2,"F1 OR GB6 ONE STARTS");line(3,"F2 CANCELS WITHOUT WRITES");
 line(5,"MIDI OUT TO IN FOR LOOP");line(6,"NO AUDIO CABLE NEEDED");suite_phase=1;
 unsigned armed=0;
 for(;;){s760_panel_state p;s760_pointer_state q;input(&p,&q);
  if(!(p.rows[2]&1)&&!q.buttons)armed=1;
  if((p.rows[3]&1)||(q.buttons&2)){screen("CANCELLED NO LOG WRITTEN");suite_phase=98;for(;;){}}
  if(armed&&((p.rows[2]&1)||(q.buttons&1)))break;
 }
 screen("CHECKING SAVED RESULTS");line(3,"KEEP SAME IMAGE SELECTED");suite_phase=2;
 if((e=s760_media_open(18,0x1000000UL,&media)))stop(e);
 if((e=diag_open(media,diagnostic_build_id)))stop(e);
 suite_phase=3;core_run_cases();
 if(core_bad!=65535){++suite_failures;goto finish;}
 suite_phase=4;irq_run_cases();
 if(irq_bad!=65535){++suite_failures;goto finish;}
 suite_phase=5;
 unsigned automatic,answer,attempt=0;
 do{start(1,++attempt);screen("POINTER AXES AND BUTTONS");automatic=controller();
  answer=observe("DID CONTROLS MATCH");save(automatic,answer,controller_evidence,6);
 }while(answer==DIAG_RETRY);
 attempt=0;
 do{start(2,++attempt);screen("LCD AND CRT TEXT");
  answer=observe("BOTH SCREENS CLEAR");save(DIAG_NONE,answer,0,0);
 }while(answer==DIAG_RETRY);
 if((e=s760_bsp_open(S760_MIDI,&midi)))stop(e);
 attempt=0;
 do{start(3,++attempt);screen("MIDI OUT TO MIDI IN");
  answer=midi_ready();automatic=answer==DIAG_PASS?loopback():DIAG_NOT_TESTED;
  save(automatic,answer,answer==DIAG_PASS?midi_evidence:0,answer==DIAG_PASS?10:0);
 }while(answer==DIAG_RETRY);
 if((e=s760_bsp_close(midi)))stop(e);
#ifdef S760_SYSTEMS
 void systems_run(s760_media);systems_run(media);
#endif
finish:
 if((e=s760_media_close(media)))stop(e);
 screen(suite_failures?"SUITE FAILED LOG SAVED":suite_skips?"SUITE PARTIAL LOG SAVED":"BOUNDED SUITE PASSED");
 line(2,"POWER OFF AFTER GOTEK STOP");line(3,"RETURN USED IMAGE FOR LOG");
 line(5,"FULL HARDWARE TEST PENDING");line(6,"SCSI AUDIO SAMPLING DMA");suite_phase=6;for(;;){}
}
