/* Ordinary public display/input clients; only journal plumbing is test support. */
#include <s760/console.h>
#include <s760/media.h>
#include "journal.h"
#include "dialog.h"
#include "build_id.h"
int console_cpp_lines(void);
volatile unsigned console_phase,console_step,console_error,console_mode,console_crt;
volatile unsigned console_checks[8];
volatile unsigned console_ui,console_selection;
static unsigned pointer_confirmed;
static unsigned char evidence[24];
static s760_media media;
static void line(unsigned row,const char *s){int e=s760_console_line(row,s);if(e){console_error=e;console_phase=99;for(;;){}}}
static void screen(const char *s){for(unsigned i=0;i<8;++i)line(i,"");line(0,s);}
static void stop(int e){console_error=e;console_phase=99;screen("SDK TEST STOPPED");line(2,"RESULTS NOT SAVED");for(;;){}}
static void input(s760_panel_state *p,s760_pointer_state *q){int e=s760_console_input(p,q);if(e)stop(e);}
static s760_pointer_state review_input(void){
 s760_panel_state p;s760_pointer_state q;input(&p,&q);
 if(!pointer_confirmed){q.x=q.y=0;q.buttons=0;}
 if(p.value)q.y=p.value>0?8:-8;
 if(p.rows[2]&1)q.buttons|=1;
 if(p.rows[3]&1)q.buttons|=2;
 return q;
}
static unsigned answer(void){
 unsigned armed=0;console_ui=0;
 for(;;){s760_pointer_state q=review_input();
  if(!q.buttons)armed=1;
  if(armed&&q.buttons==1)break;
 }
 diag_dialog d;diag_dialog_open(&d);unsigned old_phase=99,old_selection=99;
 for(;;){
  if(d.phase!=old_phase||d.selection!=old_selection){
   old_phase=d.phase;old_selection=d.selection;
   line(4,d.phase!=DIALOG_CONFIRM?"SELECT OBSERVATION":d.choice==DIAG_PASS?"CONFIRM ANSWER PASS":d.choice==DIAG_FAIL?"CONFIRM ANSWER FAIL":d.choice==DIAG_RETRY?"CONFIRM ANSWER RETRY":"CONFIRM ANSWER NOT TESTED");
   line(5,d.phase==DIALOG_CONFIRM?(d.selection?"CONFIRM":"CANCEL"):
    d.selection==0?"PASS":d.selection==1?"FAIL":d.selection==2?"RETRY":"NOT TESTED");
   line(6,pointer_confirmed?"VALUE OR BALL CHANGES ITEM":"VALUE KNOB CHANGES ITEM");line(7,"F1 SELECT F2 BACK");
   console_selection=d.selection;console_ui=d.phase+1;
  }
  s760_pointer_state q=review_input();unsigned result=diag_dialog_input(&d,&q);
  if(result){console_ui=3;return result;}
 }
}
void app_run(void){
 int e;console_phase=10;
 console_checks[0]=s760_console_open_ex(S760_AUTO,99)==S760_INVALID;
 console_checks[1]=s760_console_open_ex(S760_RC100,S760_CONSOLE_BATCH)==S760_UNSUPPORTED;
 console_checks[2]=s760_console_line(0,"A")==S760_NOT_READY;
 e=s760_console_open();
 if(e){s760_console_open_ex(S760_PANEL_ONLY,S760_CONSOLE_BATCH);stop(e);}
 console_mode=s760_bsp_controller();console_crt=s760_console_has_crt();
 console_checks[3]=s760_console_open()==S760_BUSY;
 console_checks[4]=s760_console_line(8,"A")==S760_INVALID;
 console_checks[5]=s760_console_line(0,"invalid")==S760_INVALID;
 console_checks[6]=s760_console_line(0,"ABCDEFGHIJKLMNOPQRSTUVWXYZ0")==S760_INVALID;
 console_checks[7]=s760_console_input(0,0)==S760_INVALID;
 for(unsigned i=0;i<8;++i)if(!console_checks[i])stop(S760_INVALID);
 unsigned retries=0;
 do{
 screen("S760 SDK DEFAULT DISPLAY");
 line(1,console_mode==S760_GB6?"BOOT CONTROL GB6":console_mode==S760_MOUSE?"BOOT CONTROL MOUSE":"BOOT CONTROL PANEL");
 line(2,"ABCDEFGHIJKLMNOPQRSTUVWXYZ");line(3,"0123456789");
 line(4,"STARTUP AND TEXT LOOK GOOD");line(5,"F1 ANSWER");
 console_phase=1;evidence[0]=answer();
 if(evidence[0]==DIAG_RETRY)++retries;
 }while(evidence[0]==DIAG_RETRY);
 evidence[20]=(unsigned char)retries;evidence[21]=(unsigned char)(retries>>8);
 if(console_mode!=S760_PANEL_ONLY && console_crt){
  const char *steps[]={"MOVE LEFT","MOVE RIGHT","MOVE UP","MOVE DOWN","PRESS BUTTON ONE","PRESS BUTTON TWO"};
  screen("SDK CONTROLLER TEST");line(5,"PANEL F2 SKIPS POINTER");
  for(unsigned step=0;step<6;++step){
   int total=0;unsigned armed=0;line(2,steps[step]);console_step=step;console_phase=2;
   for(;;){s760_panel_state p;s760_pointer_state q;input(&p,&q);
    if(p.rows[3]&1)goto pointer_done;
    if(!q.buttons)armed=1;
    if(step<4){int delta=step<2?q.x:q.y;if(step==0||step==2)delta=-delta;
     if(delta>0)total+=delta;else if(delta<0)total=0;
     if(total>=16){evidence[2+step]=1;break;}
    }else if(armed&&q.buttons==(step==4?1:2)){
     do{input(&p,&q);}while(q.buttons);evidence[2+step]=1;break;
    }
   }
  }
  pointer_confirmed=1;
 }
pointer_done:
 retries=0;
 do{
 console_phase=11;
 if((e=s760_console_close()))stop(e);
 if((e=s760_console_open_ex(console_mode,S760_CONSOLE_CHECKED)))stop(e);
 if((e=console_cpp_lines()))stop(e);
 line(4,"SAME TEXT CLEAN SHORT ROW");line(5,"F1 ANSWER");console_phase=3;
 evidence[1]=answer();
 if(evidence[1]==DIAG_RETRY)++retries;
 }while(evidence[1]==DIAG_RETRY);
 evidence[22]=(unsigned char)retries;evidence[23]=(unsigned char)(retries>>8);
 screen("SDK FRONT PANEL TEST");line(2,"TURN VALUE KNOB THEN F1");
 unsigned moved=0,armed=0;console_phase=4;
 for(;;){s760_panel_state p;s760_pointer_state q;input(&p,&q);
  if(p.value)moved=1;
  if(!(p.rows[2]&1))armed=1;
  if(moved&&armed&&(p.rows[2]&1))break;
 }
 evidence[8]=1;evidence[9]=console_mode;evidence[10]=console_crt;
 for(unsigned i=0;i<8;++i)evidence[11+i]=console_checks[i];
 console_phase=12;
 if((e=s760_console_close()))stop(e);
 if((e=s760_console_open()))stop(e);
 screen("SAVING SDK TEST RESULTS");line(2,"WAIT FOR GOTEK TO STOP");console_phase=5;
 if((e=s760_media_open(18,0x1000000UL,&media)))stop(e);
 if((e=diag_open(media,diagnostic_build_id)))stop(e);
 if((e=diag_start(120,1)))stop(e);
 unsigned automatic=DIAG_PASS;
 unsigned observation=(evidence[0]==DIAG_FAIL||evidence[1]==DIAG_FAIL)?DIAG_FAIL:
  (evidence[0]==DIAG_PASS&&evidence[1]==DIAG_PASS)?DIAG_PASS:DIAG_NOT_TESTED;
 for(unsigned i=2;i<8;++i)if(!evidence[i]&&console_crt&&console_mode!=S760_PANEL_ONLY)automatic=DIAG_NOT_TESTED;
 unsigned result=observation==DIAG_FAIL?DIAG_FAIL:observation==DIAG_NOT_TESTED?DIAG_NOT_TESTED:automatic;
 if((e=diag_complete(automatic,observation,evidence,sizeof(evidence))))stop(e);
 if((e=s760_media_close(media)))stop(e);
 screen(result==DIAG_PASS?"SDK TEST PASSED LOG SAVED":result==DIAG_FAIL?"SDK TEST FAILED LOG SAVED":"SDK TEST PARTIAL LOG SAVED");
 line(2,"POWER OFF AFTER GOTEK STOP");line(3,"RETURN USED IMAGE FOR LOG");console_phase=6;
 for(;;){}
}
