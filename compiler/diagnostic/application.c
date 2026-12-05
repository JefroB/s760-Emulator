/* Interactive bring-up disk. Each unimplemented qualification stays pending. */
#include "journal.h"
#include "dialog.h"
#include "display.h"
#include "build_id.h"
volatile unsigned diag_ui_phase,diag_ui_selection,diag_test,diag_error,diag_gb6_step;
static s760_device pointer,panel,midi;
static s760_media media;
static unsigned pointer_available;
void __s760_bsp_write(unsigned,unsigned);
static int cursor_x=160,cursor_y=100;
static void cursor(const s760_pointer_state *p){
 if(!pointer_available)return;
 cursor_x+=p->x;cursor_y+=p->y;
 if(cursor_x<0)cursor_x=0;if(cursor_x>319)cursor_x=319;
 if(cursor_y<0)cursor_y=0;if(cursor_y>199)cursor_y=199;
 /* Original OS file18D7B: high X, low X, Y. Preserve inherited CRT setup. */
 __s760_bsp_write(0xe810,(unsigned)cursor_x>>8);
 __s760_bsp_write(0xe80c,(unsigned)cursor_x);
 __s760_bsp_write(0xe80e,(unsigned)cursor_y);
}
static unsigned char gb6_evidence[6],midi_evidence[10];
volatile unsigned diag_app_stage;
extern volatile unsigned diag_log_stage,diag_log_lba;
extern volatile unsigned __s760_fdc_stage,__s760_fdc_msr,__s760_fdc_dma,__s760_fdc_status,__s760_fdc_initial_count,__s760_fdc_seek;
extern volatile unsigned __s760_fdc_results[7],__s760_fdc_result_count,__s760_fdc_recal,__s760_fdc_ic4;
static void hex4(char *s,unsigned v){
 static const char digits[]="0123456789ABCDEF";
 for(unsigned i=0;i<4;++i)s[i]=digits[(v>>(12-4*i))&15];
}
static void report(unsigned row,const char *a,unsigned x,const char *b,unsigned y){
 char text[27];unsigned n=0;
 while(*a)text[n++]=*a++;hex4(text+n,x);n+=4;text[n++]=' ';
 while(*b)text[n++]=*b++;hex4(text+n,y);n+=4;text[n]=0;diag_line(row,text);
}
static void stop(int e){
 diag_error=e;diag_line(0,"STOPPED RESULTS NOT SAVED");
 report(1,"N ",__s760_fdc_result_count,"R0 ",__s760_fdc_results[0]);
 report(2,"ERROR ",e,"APP ",diag_app_stage);
 report(3,"LOG ",diag_log_stage,"LBA ",diag_log_lba);
 report(4,"FDC ",__s760_fdc_stage,"IC4 ",__s760_fdc_ic4);
 report(5,"MSR ",__s760_fdc_msr,"DMA ",__s760_fdc_dma);
 report(6,"CAL ",__s760_fdc_recal,"SEEK ",__s760_fdc_seek);report(7,"R1 ",__s760_fdc_results[1],"R2 ",__s760_fdc_results[2]);
 diag_ui_phase=4;for(;;){}
}
static void line(unsigned row,const char *s){int e=diag_line(row,s);if(e)stop(e);}
static void title(const char *s){for(unsigned i=0;i<8;++i)line(i,"");line(0,s);}
static s760_pointer_state input(void){
 s760_pointer_state p={0,0,0};s760_panel_state panel_state;int e;
 if(pointer_available){e=s760_pointer_read(pointer,&p);if(e)stop(e);cursor(&p);}
 e=s760_panel_read(panel,&panel_state);if(e)stop(e);
 if(panel_state.value)p.y=panel_state.value>0?8:-8;
 if(panel_state.rows[2]&1)p.buttons|=1; /* Physical F1. */
 if(panel_state.rows[3]&1)p.buttons|=2; /* Physical F2. */
 return p;
}
static unsigned observe(const char *expected){
 diag_dialog d;diag_dialog_open(&d);unsigned old_phase=99,old_selection=99;
 line(1,expected);line(6,"GB6 OR VALUE AND F1 F2");line(7,"BUTTON TWO CANCELS");
 for(;;){
  if(d.phase!=old_phase||d.selection!=old_selection){
   old_phase=d.phase;old_selection=d.selection;
   line(2,d.phase==DIALOG_CONFIRM?"CONFIRM YOUR ANSWER":"SELECT OBSERVATION");
   const char *s=d.phase==DIALOG_CONFIRM?(d.selection?"CONFIRM":"CANCEL"):
    (d.selection==0?"PASS":d.selection==1?"FAIL":d.selection==2?"RETRY":"NOT TESTED");
   line(3,s);diag_ui_phase=d.phase;diag_ui_selection=d.selection;
   line(4,d.phase!=DIALOG_CONFIRM?"":d.choice==DIAG_PASS?"ANSWER PASS":d.choice==DIAG_FAIL?"ANSWER FAIL":d.choice==DIAG_RETRY?"ANSWER RETRY":"ANSWER NOT TESTED");
  }
  s760_pointer_state p=input();unsigned answer=diag_dialog_input(&d,&p);
  if(answer){diag_ui_phase=2;return answer;}
 }
}
static void start(unsigned test,unsigned attempt){diag_app_stage=5;int e=diag_start(test,attempt);if(e)stop(e);diag_test=test;}
static void save_result(unsigned automatic,unsigned manual,const unsigned char *payload,unsigned n){
 diag_app_stage=6;int e=diag_complete(automatic,manual,payload,n);if(e)stop(e);line(5,"RECORD WRITTEN AND READ");
}
static unsigned gb6(void){
 static const char *steps[]={"MOVE LEFT","MOVE RIGHT","MOVE UP","MOVE DOWN","PRESS BUTTON ONE","PRESS BUTTON TWO"};
 for(unsigned i=0;i<6;++i)gb6_evidence[i]=0;
 if(!pointer_available)return DIAG_NOT_TESTED;
 line(6,"F2 SKIPS GB6 TEST");
 for(unsigned step=0;step<6;++step){
  int total=0;unsigned armed=0;line(1,steps[step]);diag_gb6_step=step+1;
  for(;;){
   s760_pointer_state p;s760_panel_state ps;int e=s760_pointer_read(pointer,&p);if(e)stop(e);cursor(&p);
   e=s760_panel_read(panel,&ps);if(e)stop(e);if(ps.rows[3]&1)return DIAG_NOT_TESTED;
   if(!p.buttons)armed=1;
   if(step<4){int delta=step<2?p.x:p.y;if(step==0||step==2)delta=-delta;
    if(delta>0)total+=delta;else if(delta<0)total=0;if(total>=16){gb6_evidence[step]=(unsigned char)total;break;}
   }else if(armed&&p.buttons==(step==4?1:2)){
    do{
     e=s760_pointer_read(pointer,&p);if(e)stop(e);
     e=s760_panel_read(panel,&ps);if(e)stop(e);if(ps.rows[3]&1)return DIAG_NOT_TESTED;
    }while(p.buttons);
    gb6_evidence[step]=step==4?1:2;break;
   }
  }
 }
 return DIAG_PASS;
}
static unsigned midi_loop(void){
 static const unsigned char sent[6]={0x90,0x3c,0x40,0x80,0x3c,0};
 unsigned char b;int e;
 for(unsigned i=0;i<10;++i)midi_evidence[i]=0;
 for(unsigned i=0;i<64;++i){e=s760_midi_read(midi,&b,0);if(e==S760_AGAIN)break;if(e||i==63){midi_evidence[0]=1;return DIAG_FAIL;}}
 for(unsigned i=0;i<6;++i){
  midi_evidence[1]=i;
  if((e=s760_midi_write(midi,sent[i],30000))){midi_evidence[0]=2;midi_evidence[2]=e;return DIAG_FAIL;}
  if((e=s760_midi_read(midi,&b,30000))){midi_evidence[0]=3;midi_evidence[2]=e;return DIAG_FAIL;}
  midi_evidence[4+i]=b;
  if(b!=sent[i]){midi_evidence[0]=4;return DIAG_FAIL;}
 }
 e=s760_midi_read(midi,&b,30000);if(e==S760_TIMEOUT)return DIAG_PASS;
 midi_evidence[0]=5;midi_evidence[2]=e;midi_evidence[3]=b;return DIAG_FAIL;
}
void app_run(void){
 int e=s760_bsp_configure(S760_GB6);if(e)for(;;){}
 if(diag_display_open())for(;;){}
 diag_app_stage=1;
 if((e=s760_bsp_open(S760_PANEL,&panel)))stop(e);
 pointer_available=s760_bsp_open(S760_POINTER,&pointer)==0;
 diag_app_stage=2;
 if((e=s760_bsp_open(S760_MIDI,&midi)))stop(e);
 title("S760 DIAGNOSTIC BRINGUP");line(1,"SCANNING RESULT JOURNAL");
 diag_app_stage=3;
 if((e=s760_media_open(18,0x1000000UL,&media)))stop(e);
 diag_app_stage=4;
 if((e=diag_open(media,diagnostic_build_id)))stop(e);
 unsigned answer,automatic,attempt=0;
 do{start(1,++attempt);title("GB6 AXES AND BUTTONS");automatic=gb6();
  answer=observe("DID CONTROLS MATCH");save_result(automatic,answer,gb6_evidence,6);
 }while(answer==DIAG_RETRY);
 attempt=0;
 do{start(2,++attempt);title("LCD TEST");answer=observe("TEXT CLEAR AND READABLE");save_result(0,answer,0,0);}while(answer==DIAG_RETRY);
 attempt=0;
 do{start(3,++attempt);title("MIDI OUT TO MIDI IN");
  answer=observe("PASS IF CABLE CONNECTED");
  automatic=answer==DIAG_PASS?midi_loop():DIAG_NOT_TESTED;
  save_result(automatic,answer,answer==DIAG_PASS?midi_evidence:0,answer==DIAG_PASS?10:0);
 }while(answer==DIAG_RETRY);
 title("BRINGUP COMPLETE");line(1,"POWER OFF THEN COPY IMAGE");
 line(2,"EXTRACT AND REVIEW LOG");line(4,"OTHER TESTS STILL PENDING");
 line(6,"NOT HARDWARE QUALIFIED");diag_ui_phase=3;for(;;){}
}
