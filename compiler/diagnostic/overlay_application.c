#include "crt.h"
#include "display.h"
#include "journal.h"
#include "build_id.h"
#include "overlay_bytes.h"
#include <string.h>
#include <s760/runtime.h>
volatile unsigned overlay_results[4],overlay_failed_stage,overlay_io_error,overlay_crt_ready;
volatile unsigned overlay_mismatch_count,overlay_mismatch_index,overlay_mismatch_want,overlay_mismatch_got,overlay_snapshot_valid;
volatile unsigned overlay_phase,overlay_stage,overlay_error,overlay_calls,overlay_restored;
static s760_media overlay_media;
volatile unsigned overlay_init_done,overlay_init_state_error;
volatile unsigned overlay_gate_before,overlay_gate_during,overlay_gate_after,overlay_gate_state_error;
void overlay_gate_begin(void);void overlay_gate_end(void);
int overlay_wave_init(void);
struct executable {unsigned short before,code[32],after;};
_Alignas(2) struct executable overlay_exec;
static unsigned short selectors[8];
extern volatile unsigned diag_log_stage,diag_log_lba;
extern volatile unsigned __s760_fdc_stage,__s760_fdc_dma,__s760_fdc_status,__s760_fdc_results[7];
static void line(unsigned row,const char *s){diag_line(row,s);if(overlay_crt_ready==2)diag_crt_label(row+3,s);}
static void screen(const char *s){for(unsigned i=0;i<8;++i){diag_line(i,"");if(overlay_crt_ready==2)diag_crt_label(i+3,"                                     ");}line(0,s);}
static void numbers(unsigned row,const char *s,unsigned v){char b[27];unsigned n=0;while(*s)b[n++]=*s++;for(unsigned i=0;i<4;++i)b[n++]="0123456789ABCDEF"[(v>>(12-i*4))&15];b[n]=0;line(row,b);}
static void pair(unsigned row,const char *a,unsigned x,const char *b,unsigned y){char out[27];unsigned n=0;while(*a)out[n++]=*a++;for(unsigned i=0;i<4;++i)out[n++]="0123456789ABCDEF"[(x>>(12-i*4))&15];out[n++]=' ';while(*b)out[n++]=*b++;for(unsigned i=0;i<4;++i)out[n++]="0123456789ABCDEF"[(y>>(12-i*4))&15];out[n]=0;line(row,out);}
int overlay_wave_transfer(unsigned,unsigned short *);
#ifdef OVERLAY_SDK
extern int wave_c_transfer(s760_media,unsigned,uint32_t,void *,unsigned,unsigned);
extern int wave_cpp_transfer(s760_media,unsigned,uint32_t,void *,unsigned,unsigned);
extern volatile unsigned __s760_wave_gate_before,__s760_wave_gate_during,__s760_wave_gate_after;
extern volatile unsigned __s760_wave_init_done;
volatile unsigned wave_sdk_calls[2],wave_sdk_rejected,wave_sdk_state_error,wave_sdk_validating;
static int transfer(unsigned write,unsigned short *p){
 unsigned short before[8],after[8];s760_bsp_selectors(before);unsigned sp=__s760_stack_pointer();uint32_t flags=__s760_irq_save();__s760_irq_restore(flags);
 unsigned cpp=(wave_sdk_calls[0]+wave_sdk_calls[1])&1;int e;
 if(cpp)e=wave_cpp_transfer(overlay_media,write,0xff0,p,128,30000);
 else e=wave_c_transfer(overlay_media,write,0xff0,p,128,30000);
 ++wave_sdk_calls[cpp];
 uint32_t final=__s760_irq_save();__s760_irq_restore(final);unsigned final_sp=__s760_stack_pointer();s760_bsp_selectors(after);
 if(memcmp(before,after,16)||sp!=final_sp||((flags^final)&0x02ffffffUL))wave_sdk_state_error=1;
 overlay_gate_before=__s760_wave_gate_before;overlay_gate_during=__s760_wave_gate_during;overlay_gate_after=__s760_wave_gate_after;
 if(overlay_gate_before!=overlay_gate_after || overlay_gate_during!=(overlay_gate_before&0xf7))overlay_gate_state_error=1;
 if(wave_sdk_state_error&&!e)e=48;
 return e;
}
static int rejected_requests(unsigned short *p){
 /* Ordinary callers: invalid handle/direction/extent/size/alignment/budget.
  * The observer also verifies zero hardware access before the first valid call. */
 wave_sdk_validating=1;
 for(unsigned cpp=0;cpp<2;++cpp){
  int (*fn)(s760_media,unsigned,uint32_t,void *,unsigned,unsigned)=cpp?wave_cpp_transfer:wave_c_transfer;
  if(fn(0,0,0xff0,p,128,30000)!=S760_BAD_HANDLE)return 49;
  if(fn(overlay_media,2,0xff0,p,128,30000)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0x1000000UL,p,2,30000)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0xffffffUL,p,4,30000)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0xff0,p,0,30000)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0xff0,p,3,30000)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0xff0,p,2050,30000)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0xff0,(char *)p+1,128,30000)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0xff0,p,128,0)!=S760_INVALID)return 49;
  if(fn(overlay_media,0,0xff0,p,128,32768U)!=S760_INVALID)return 49;
  wave_sdk_rejected+=10;
 }
 wave_sdk_validating=0;return __s760_wave_init_done?49:0;
}
#else
static int transfer(unsigned write,unsigned short *p){return overlay_wave_transfer(write,p);}
#endif
static unsigned sum(const unsigned short *p,unsigned n){unsigned s=0;for(unsigned i=0;i<n;++i)s=(s<<1)|(s>>15),s^=p[i];return s;}
static void put(unsigned char *p,unsigned v){p[0]=v;p[1]=v>>8;}
static void gate(unsigned end){
#ifndef OVERLAY_SDK
 unsigned short before[8],after[8];s760_bsp_selectors(before);unsigned sp=__s760_stack_pointer();uint32_t flags=__s760_irq_save();__s760_irq_restore(flags);
 if(end)overlay_gate_end();else overlay_gate_begin();
 uint32_t final=__s760_irq_save();__s760_irq_restore(final);unsigned final_sp=__s760_stack_pointer();s760_bsp_selectors(after);
 if(memcmp(before,after,16)||sp!=final_sp||((flags^final)&0x02ffffffUL))overlay_gate_state_error=1;
#else
 (void)end; /* Public transfer API owns its gate, including failure cleanup. */
#endif
}
void app_run(void){
 overlay_crt_ready=3; /* LCD-only startup; inherited CRT is not owned yet. */
 unsigned short saved[64],work[64],verify[64],observed[64];
 overlay_mismatch_index=0xffff;
 for(unsigned i=0;i<64;++i){saved[i]=0;work[i]=0;verify[i]=0;observed[i]=0;}
 int e=s760_bsp_configure(S760_PANEL_ONLY);if(e||diag_display_open())for(;;){}
 screen("WAVE OVERLAY JOURNAL SCAN");if((e=s760_media_open(18,0x1000000UL,&overlay_media)))goto early;overlay_stage=10;
#if !defined(OVERLAY_SKIP_INIT) && !defined(OVERLAY_SDK)
 unsigned short init_before[8],init_after[8];s760_bsp_selectors(init_before);unsigned init_sp=__s760_stack_pointer();uint32_t init_flags=__s760_irq_save();__s760_irq_restore(init_flags);
 if((e=overlay_wave_init()))goto early;
 uint32_t final_flags=__s760_irq_save();__s760_irq_restore(final_flags);unsigned final_sp=__s760_stack_pointer();s760_bsp_selectors(init_after);
 if(memcmp(init_before,init_after,16)||init_sp!=final_sp||((init_flags^final_flags)&0x02ffffffUL)){overlay_init_state_error=1;e=46;goto early;}
#endif
#ifdef OVERLAY_SDK
 if((e=rejected_requests(work)))goto early;
#endif
 if((e=diag_open(overlay_media,diagnostic_build_id)))goto early;
 overlay_crt_ready=1;if((e=diag_crt_pattern(1))){overlay_crt_ready=0;goto early;}overlay_crt_ready=2;diag_crt_label(1,"    S760 WAVE OVERLAY TEST           ");
 diag_crt_label(22,"F1 START SMALL OVERLAY TEST       ");diag_crt_label(23,"NO AUDIO OR MIDI CABLE NEEDED     ");screen("SMALL WAVE PROGRAM STORE");line(1,"F1 START - NO AUDIO NEEDED");line(2,"RESTORES SCRATCH AFTER TEST");line(3,"NOT DIRECT WAVE EXECUTION");
 s760_device panel;if((e=s760_bsp_open(S760_PANEL,&panel)))goto early;overlay_phase=1;
 unsigned released=0;for(;;){s760_panel_state p;if((e=s760_panel_read(panel,&p)))goto early;if(!(p.rows[2]&1))released=1;if(released&&(p.rows[2]&1))break;}
 overlay_phase=2;screen("WAVE OVERLAY TEST RUNNING");if((e=diag_start(110,1)))goto early;
 gate(0);
 overlay_stage=1;if((e=transfer(0,saved)))goto complete;
 memcpy(work,saved,sizeof(saved));for(unsigned i=0;i<32;++i)work[16+i]=0x55aa^(i*257U);
 memcpy(work+16,overlay_bytes,sizeof(overlay_bytes));
 overlay_stage=2;e=transfer(1,work);if(e)goto restore;
 overlay_stage=3;e=transfer(0,verify);memcpy(observed,verify,sizeof(observed));overlay_snapshot_valid=!e;if(e)goto restore;
 for(unsigned i=0;i<64;++i){if(work[i]!=verify[i]){if(!overlay_mismatch_count){overlay_mismatch_index=i;overlay_mismatch_want=work[i];overlay_mismatch_got=verify[i];}++overlay_mismatch_count;}}
 if(overlay_mismatch_count){e=40;goto restore;}
 overlay_stage=4;overlay_exec.before=0x1357;overlay_exec.after=0x2468;memcpy(overlay_exec.code,verify+16,64);
#ifdef OVERLAY_CORRUPT
 ((unsigned char *)overlay_exec.code)[0]^=1;
#endif
 if(memcmp(overlay_exec.code,work+16,64)){e=41;goto restore;}
 s760_bsp_selectors(selectors);if(selectors[0]!=0||selectors[4]!=0||(unsigned)overlay_exec.code<0x1200||(unsigned)overlay_exec.code+64>0x4000){e=42;goto restore;}
 overlay_stage=5;
 {unsigned (*fn)(unsigned)=(unsigned (*)(unsigned))(void *)overlay_exec.code;const unsigned inputs[4]={0,0x1234,0xffff,0x7601};for(unsigned i=0;i<4;++i){unsigned want=(inputs[i]^0x7601U)+0x1234U;
#ifdef OVERLAY_BAD_RESULT
 want^=1;
#endif
 unsigned got=fn(inputs[i]);overlay_results[i]=got;++overlay_calls;if(got!=want){e=43;break;}}}
 if(overlay_exec.before!=0x1357||overlay_exec.after!=0x2468)e=44;
restore:
 if(e)overlay_failed_stage=overlay_stage;overlay_stage=6;{int cleanup=transfer(1,saved);if(!cleanup)cleanup=transfer(0,verify);if(!cleanup&&memcmp(verify,saved,sizeof(saved)))cleanup=45;if(!cleanup)overlay_restored=1;else if(!e)e=cleanup;}
complete:
 gate(1);
 if(overlay_gate_before!=overlay_gate_after || ((overlay_gate_before^overlay_gate_during)&0xf7))overlay_gate_state_error=1;
 if(overlay_gate_state_error&&!e)e=47;
 if(e&&!overlay_failed_stage)overlay_failed_stage=overlay_stage;overlay_error=e;overlay_stage=8;{int reset_error=s760_media_reset(overlay_media);if(reset_error){e=reset_error;goto early;}}overlay_stage=7;
 {unsigned char payload[444];memcpy(payload,"S76OVL1",8);put(payload+8,e);put(payload+10,overlay_calls);put(payload+12,overlay_restored);put(payload+14,sizeof(overlay_bytes));put(payload+16,(unsigned)overlay_exec.code);put(payload+18,sum(saved,64));put(payload+20,sum(verify,64));put(payload+22,0x1000);for(unsigned i=0;i<4;++i)put(payload+24+i*2,overlay_results[i]);put(payload+32,overlay_failed_stage);put(payload+34,overlay_mismatch_count);put(payload+36,overlay_mismatch_index);put(payload+38,overlay_mismatch_want);put(payload+40,overlay_mismatch_got);put(payload+42,overlay_snapshot_valid);memcpy(payload+44,saved,128);memcpy(payload+172,work,128);memcpy(payload+300,observed,128);put(payload+428,overlay_gate_before);put(payload+430,overlay_gate_during);put(payload+432,overlay_gate_after);put(payload+434,overlay_gate_state_error);
#ifdef OVERLAY_SDK
 put(payload+436,wave_sdk_calls[0]);put(payload+438,wave_sdk_calls[1]);put(payload+440,wave_sdk_rejected);put(payload+442,wave_sdk_state_error);
#endif
#ifdef OVERLAY_LOG_FAIL
 int log=S760_IO;
#else
 int log=diag_complete(e?DIAG_FAIL:DIAG_PASS,DIAG_NONE,payload,
#ifdef OVERLAY_SDK
 444
#else
 436
#endif
 );
#endif
if(log){e=log;goto early;}}
 overlay_stage=9;if((e=s760_media_close(overlay_media)))goto early;
#ifdef OVERLAY_CLOSE_FAIL
 e=S760_IO;goto early;
#endif
 screen(overlay_error?"OVERLAY FAILED LOG SAVED":"OVERLAY PASSED LOG SAVED");numbers(1,"ERROR HEX ",overlay_error);numbers(2,"CALLS HEX ",overlay_calls);numbers(3,"RESTORED HEX ",overlay_restored);numbers(4,"FAILED STAGE HEX ",overlay_failed_stage);line(5,"POWER OFF AFTER GOTEK STOPS");pair(6,"IDX ",overlay_mismatch_index,"N ",overlay_mismatch_count);pair(7,"EXP ",overlay_mismatch_want,"GOT ",overlay_mismatch_got);diag_crt_label(22,"POWER OFF AFTER GOTEK STOPS       ");diag_crt_label(23,"COPY USED IMAGE TO PC FOR LOG      ");overlay_phase=5;for(;;){}
early:
 overlay_io_error=e;screen("STOPPED SAVE UNCONFIRMED");pair(1,"IO ",e,"TEST ",overlay_error);pair(2,"PH ",overlay_stage,"BAD ",overlay_failed_stage);pair(3,"CALL ",overlay_calls,"REST ",overlay_restored);pair(4,"LOG ",diag_log_stage,"FDC ",__s760_fdc_stage);pair(5,"ST ",__s760_fdc_status,"DMA ",__s760_fdc_dma);pair(6,"R0 ",__s760_fdc_results[0],"R1 ",__s760_fdc_results[1]);pair(7,"R2 ",__s760_fdc_results[2],"LBA ",diag_log_lba);if(overlay_crt_ready==2){diag_crt_label(22,"PHOTOGRAPH BOTH SCREENS           ");diag_crt_label(23,"RETURN USED IMAGE FOR LOG          ");}overlay_phase=9;for(;;){}
}
