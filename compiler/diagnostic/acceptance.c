/* Native bring-up only. Not the interactive hardware test application. */
#include "journal.h"
#include "dialog.h"
volatile unsigned diag_results[48],diag_count,diag_stage;
static const unsigned char build_id[16]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
static void save(unsigned v){diag_results[diag_count++]=v;}
static void pause(void){unsigned start=s760_timer_now();while((unsigned)(s760_timer_now()-start)<30000){}}
static unsigned dialog_guards(void){
 unsigned errors=0;diag_dialog d;s760_pointer_state p={0,0,0};diag_dialog_open(&d);
 diag_dialog_input(&d,&p);p.buttons=3;errors|=diag_dialog_input(&d,&p)!=0;
 p.buttons=1;errors|=(diag_dialog_input(&d,&p)!=0||d.phase!=0)<<1;
 p.buttons=0;diag_dialog_input(&d,&p);p.buttons=1;diag_dialog_input(&d,&p);
 errors|=(d.phase!=1||d.selection!=0)<<2;
 p.buttons=0;diag_dialog_input(&d,&p);p.buttons=2;diag_dialog_input(&d,&p);
 errors|=(d.phase!=0||d.selection!=3)<<3;
 p.buttons=1;diag_dialog_input(&d,&p);errors|=(d.phase!=0)<<4;
 p.buttons=0;p.y=1;for(unsigned i=0;i<7;++i)errors|=diag_dialog_input(&d,&p)!=0;
 errors|=(d.selection!=3)<<5;diag_dialog_input(&d,&p);errors|=(d.selection!=0)<<6;
 p.y=0;p.buttons=1;diag_dialog_input(&d,&p);p.buttons=0;diag_dialog_input(&d,&p);
 p.buttons=1;errors|=diag_dialog_input(&d,&p)!=0;errors|=(d.phase!=0)<<7;
 return errors;
}
void app_run(void){
 s760_media h;diag_dialog d;s760_pointer_state p={0,0,1};
 diag_dialog_open(&d);save(diag_dialog_input(&d,&p));save(d.phase);
 p.buttons=0;save(diag_dialog_input(&d,&p));p.buttons=1;save(diag_dialog_input(&d,&p));save(d.phase);
 save(diag_dialog_input(&d,&p));save(d.phase);
 p.buttons=0;p.y=8;save(diag_dialog_input(&d,&p));p.buttons=1;p.y=0;save(diag_dialog_input(&d,&p));
 save(diag_dialog_input(&d,&p));
 save(dialog_guards());
 save(s760_media_open(18,0x1000000UL,&h));diag_stage=1;pause();pause();
 save(diag_open(h,build_id));save((unsigned)diag_run());
 save(diag_complete(1,1,0,0));save(diag_start(7,1));save(diag_start(8,1));
 save(diag_complete(DIAG_FAIL,DIAG_PASS,(const unsigned char *)"actual mismatch",15));
 save(diag_start(8,1)); /* Deliberate interruption, retained as unfinished. */
 save(s760_media_close(h));diag_stage=2;pause();pause();
}
