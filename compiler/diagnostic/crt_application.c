#include "crt.h"
#include "display.h"
#include "dialog.h"
#include "journal.h"
#include "build_id.h"
volatile unsigned crt_test_active,crt_case,crt_ui_phase,crt_ui_selection,crt_error;
static s760_device panel,pointer;static unsigned has_pointer,healthy;
static void title(const char *s){for(unsigned i=0;i<8;++i)diag_line(i,"");diag_line(0,s);}
static void field(unsigned row,const char *s,unsigned v){char b[27];unsigned n=0;while(*s)b[n++]=*s++;const char *d="0123456789ABCDEF";for(unsigned i=0;i<4;++i)b[n++]=d[(v>>(12-4*i))&15];b[n]=0;diag_line(row,b);}
static void stop(int e){crt_error=e;title("CRT TEST STOPPED");field(1,"ERROR ",e);field(2,"VDP STAGE ",crt_stage);field(3,"ADDRESS ",crt_bad_address);field(4,"EXPECTED ",crt_expected);field(5,"ACTUAL ",crt_actual);diag_line(7,"PHOTOGRAPH AND RETURN DISK");crt_ui_phase=9;for(;;){}}
static s760_pointer_state input(void){s760_pointer_state v={0,0,0};s760_panel_state p;int e;if(has_pointer&&(e=s760_pointer_read(pointer,&v)))stop(e);if((e=s760_panel_read(panel,&p)))stop(e);if(p.value)v.y=p.value>0?8:-8;if(p.rows[2]&1)v.buttons|=1;if(p.rows[3]&1)v.buttons|=2;return v;}
static unsigned observe(const char *expected){
 diag_dialog d;diag_dialog_open(&d);unsigned last_phase=99,last_choice=99;
 for(;;){
  if(d.phase!=last_phase||d.selection!=last_choice){
   crt_ui_phase=0; /* A page is actionable only after both displays finish. */
   last_phase=d.phase;last_choice=d.selection;
   const char *heading=d.phase==DIALOG_CONFIRM?"CONFIRM YOUR ANSWER":"SELECT OBSERVATION";
   const char *choice=d.phase==DIALOG_CONFIRM?(d.selection?"CONFIRM":"CANCEL"):(d.selection==0?"PASS":d.selection==1?"FAIL":d.selection==2?"RETRY":"NOT TESTED");
   diag_line(2,heading);diag_line(3,choice);diag_line(4,"BALL OR VALUE CHANGES ITEM");diag_line(5,"F1 SELECT F2 CANCEL");
   if(healthy){int e=diag_crt_dialog(heading,expected,choice,"F1 SELECT F2 CANCEL");if(e){healthy=0;crt_error=e;}}
   crt_ui_selection=d.selection;crt_ui_phase=d.phase==DIALOG_CONFIRM?3:2;
  }
  s760_pointer_state p=input();unsigned answer=diag_dialog_input(&d,&p);if(answer)return answer;
 }
}
void app_run(void){
 int e=s760_bsp_configure(S760_GB6);if(e||diag_display_open())for(;;){}
 if((e=s760_bsp_open(S760_PANEL,&panel)))stop(e);has_pointer=s760_bsp_open(S760_POINTER,&pointer)==0;
 title("CRT TEST JOURNAL SCAN");diag_line(1,"WAIT FOR GOTEK READS");s760_media media;
 if((e=s760_media_open(18,0x1000000UL,&media)))stop(e);if((e=diag_open(media,diagnostic_build_id)))stop(e);
 crt_test_active=1;
 const char *expected[4]={"WHITE TEXT AND FULL BORDER","EIGHT VERTICAL COLOUR BARS","WHITE CHECKER BORDER CROSS","FINE LINES AND GRID VISIBLE"};
 for(unsigned which=1;which<=4;++which){unsigned attempt=0,answer;
  do{
   crt_case=which;if((e=diag_start(89+which,++attempt)))stop(e);
   title(expected[which-1]);crt_error=diag_crt_pattern(which);healthy=crt_error==0;
   diag_line(1,healthy?"CHECK CRT AND PHOTOGRAPH":"CRT TRANSFER CHECK FAILED");
   field(6,"VDP ERROR ",crt_error);diag_line(7,"F1 ANSWER F2 NOT TESTED");crt_ui_phase=1;
   unsigned released=0;for(;;){s760_pointer_state p=input();if(!p.buttons)released=1;if(released&&p.buttons==1){answer=observe(expected[which-1]);break;}if(released&&p.buttons==2){answer=DIAG_NOT_TESTED;break;}}
   unsigned char payload[12];unsigned values[6]={which,crt_error,crt_stage,crt_bad_address,crt_expected,crt_actual};for(unsigned i=0;i<6;++i){payload[i*2]=values[i];payload[i*2+1]=values[i]>>8;}
   if((e=diag_complete(crt_error?DIAG_FAIL:DIAG_PASS,answer,payload,12)))stop(e);
  }while(answer==DIAG_RETRY);
 }
 crt_case=5;title("OPTIONAL 640X200 TEST");diag_line(1,"EXPERIMENTAL MODE SWITCH");diag_line(2,"F1 TRY F2 SKIP");diag_line(3,"LCD STAYS AVAILABLE");diag_line(4,"F2 RETURNS TO NORMAL MODE");crt_ui_phase=6;
 unsigned try_hires=0,released=0;for(;;){s760_pointer_state p=input();if(!p.buttons)released=1;if(released&&p.buttons==1){try_hires=1;break;}if(released&&p.buttons==2)break;}
 if((e=diag_start(94,1)))stop(e);
 unsigned hires_error=0,hires_answer=DIAG_NOT_TESTED;
 if(try_hires){
  crt_ui_phase=0;title("640X200 EXPERIMENT");diag_line(1,"WAIT WHILE PATTERN DRAWS");hires_error=diag_crt_hires(1);
  if(!hires_error){
   title("640X200 EXPERIMENT");diag_line(1,"PHOTOGRAPH CRT NOW");diag_line(2,"LEFT ONE DOT RIGHT TWO");diag_line(3,"TOP LINES BOTTOM GRID");diag_line(4,"F2 RETURN AND ANSWER");crt_ui_phase=7;
   released=0;for(;;){s760_pointer_state p=input();if(!p.buttons)released=1;if(released&&p.buttons==2)break;}
  }
  diag_crt_hires(0);crt_ui_phase=0;crt_error=diag_crt_pattern(1);healthy=crt_error==0;
  if(!hires_error&&crt_error)hires_error=crt_error;
  title("640X200 OBSERVATION");hires_answer=observe("640 GRID CLEAR AND STABLE");
 }
 unsigned char hires_payload[8];unsigned hires_values[4]={try_hires,hires_error,crt_normal_mode,crt_experimental_mode};for(unsigned i=0;i<4;++i){hires_payload[i*2]=hires_values[i];hires_payload[i*2+1]=hires_values[i]>>8;}
 /* No automatic visual/resolution pass: native renderer lacks this mode. */
 if((e=diag_complete(hires_error?DIAG_FAIL:DIAG_NONE,hires_answer,hires_payload,8)))stop(e);
 if((e=s760_media_close(media)))stop(e);
 title("CRT TESTS SAVED");diag_line(1,"POWER OFF COPY IMAGE TO PC");diag_line(2,"LOG DECIDES PASS OR FAIL");
 if(healthy)diag_crt_dialog("CRT TESTS SAVED","POWER OFF COPY IMAGE TO PC","REVIEW EXTRACTED LOG","OTHER HARDWARE TESTS PENDING");crt_ui_phase=5;for(;;){}
}
