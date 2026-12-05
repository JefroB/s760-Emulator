/* Nominal1MHz Timer1; raw ticks always retained. Not display scan refresh. */
#include "crt.h"
#include "crt_timing.h"
#include "display.h"
#include "journal.h"
#include "build_id.h"
#include <string.h>
volatile unsigned perf_phase,perf_case,perf_error,perf_mark,perf_state_errors;
volatile unsigned crt_test_active;
static s760_media media;
static struct {unsigned short before,words[128],after;} box;
static uint32_t times[6],verify_times[6],rates[6];
static unsigned gaps[6];
static void title(const char *s){for(unsigned i=0;i<8;++i)diag_line(i,"");diag_line(0,s);}
static void number(unsigned row,const char *s,uint32_t v){char b[27];unsigned n=0;while(*s)b[n++]=*s++;const char *d="0123456789ABCDEF";for(unsigned i=0;i<8;++i)b[n++]=d[(unsigned)(v>>(28-4*i))&15];b[n]=0;diag_line(row,b);}
static void result_line(unsigned row,const char *s,uint32_t v,unsigned fraction){char b[27],digits[11];unsigned n=0,k=0;while(*s)b[n++]=*s++;if(fraction){uint32_t whole=v/100;do{digits[k++]='0'+whole%10;whole/=10;}while(whole);while(k)b[n++]=digits[--k];b[n++]='.';b[n++]='0'+(v/10)%10;b[n++]='0'+v%10;}else{do{digits[k++]='0'+v%10;v/=10;}while(v);while(k)b[n++]=digits[--k];}b[n]=0;diag_line(row,b);diag_crt_label(row+4,b);}
static void stop(int e){perf_error=e;title("CRT BENCHMARK STOPPED");number(1,"ERROR HEX ",e);number(2,"CASE HEX ",perf_case);number(3,"STATE HEX ",perf_state_errors);diag_line(7,"PHOTO AND RETURN DISK");perf_phase=9;for(;;){}}
static unsigned short pattern(unsigned i){return (i&1)?0xff55:0x5555;}
int diag_crt_state_test(unsigned short *);
static void guard(void){if(box.before!=0x1357||box.after!=0x2468)perf_state_errors|=1;}
static void state_tests(void){
 int direct=diag_crt_state_test(box.words);if(direct)stop(direct);
 unsigned short before[8],after[8];
 unsigned original=((volatile unsigned short *)0x100)[7];((volatile unsigned short *)0x100)[7]=0x20;
 uint32_t f=__s760_irq_save();__s760_irq_restore(f);unsigned sp=__s760_stack_pointer();s760_bsp_selectors(before);
 int e=diag_crt_upload(0xc00,box.words,128);
 s760_bsp_selectors(after);unsigned end=__s760_stack_pointer();uint32_t g=__s760_irq_save();__s760_irq_restore(g);
 ((volatile unsigned short *)0x100)[7]=original;
 if(e)stop(e);if(memcmp(before,after,16))perf_state_errors|=2;if(sp!=end)perf_state_errors|=4;if((f^g)&0x02ffffffUL)perf_state_errors|=8;
 /* Invalid calls must not issue VDP transactions or touch memory. */
 perf_mark=10;
 if(diag_crt_upload(0xc00,box.words,0)!=S760_INVALID||diag_crt_upload(0xc00,box.words,129)!=S760_INVALID||diag_crt_upload(0xc00,(const unsigned short *)0x11fe,1)!=S760_INVALID||diag_crt_upload(0xc00,(const unsigned short *)0x3fff,1)!=S760_INVALID||diag_crt_upload(0x7ff,box.words,1)!=S760_INVALID||diag_crt_upload(0x88ff,box.words,2)!=S760_INVALID)perf_state_errors|=16;
 perf_mark=11;
 guard();if(perf_state_errors)stop(31);
}
static unsigned partial(unsigned frame){
 for(unsigned x=0;x<16;++x){unsigned v=x==(frame%16)?255:0;box.words[x*2]=v|(v<<8);box.words[x*2+1]=0xff00|v;}
 for(unsigned y=80;y<112;++y){int e=diag_crt_upload(0xc00+y*80+24,box.words,32);if(e)return e;}
 return 0;
}
static void put16(unsigned char *p,unsigned v){p[0]=v;p[1]=v>>8;}
static void put32(unsigned char *p,uint32_t v){put16(p,(unsigned)v);put16(p+2,(unsigned)(v>>16));}
void app_run(void){
 int e=s760_bsp_configure(S760_PANEL_ONLY);if(e||diag_display_open())for(;;){}
 title("CRT SPEED TEST JOURNAL");diag_line(1,"WAIT FOR GOTEK SCAN");
 if((e=s760_media_open(18,0x1000000UL,&media)))stop(e);if((e=diag_open(media,diagnostic_build_id)))stop(e);
 crt_test_active=1;diag_crt_set_batch(1);if((e=diag_crt_pattern(1)))stop(e);
 box.before=0x1357;box.after=0x2468;for(unsigned i=0;i<128;++i)box.words[i]=pattern(i);state_tests();
 s760_device panel;if((e=s760_bsp_open(S760_PANEL,&panel)))stop(e);
 title("CRT DRAW AND UPDATE RATE");diag_line(1,"F1 START TIMED TESTS");diag_line(2,"NO MIDI CABLE NEEDED");diag_line(3,"NOMINAL TIMER 1MHZ");diag_line(4,"UPDATE RATE NOT REFRESH");diag_crt_label(3,"SPEED TEST - F1 START");diag_crt_label(22,"NO MIDI CABLE NEEDED             ");diag_crt_label(23,"UPDATE RATE IS NOT REFRESH       ");perf_phase=1;
 unsigned released=0;for(;;){s760_panel_state p;if((e=s760_panel_read(panel,&p)))stop(e);if(!(p.rows[2]&1))released=1;if(released&&(p.rows[2]&1))break;}
 const unsigned words[6]={128,128,16000,32000,1024,1024},frames[6]={8,8,4,2,32,90};
 const char *labels[6]={"SCALAR CONTROL","BATCHED SAME DATA","320 BUFFER UPLOAD","640 TRANSFER SIZE ONLY","PARTIAL MAX UPDATE","PARTIAL TARGET 30HZ"};
 for(unsigned which=0;which<6;++which){
  perf_case=100+which;perf_phase=2;title(labels[which]);diag_line(1,"TIMING UPLOAD THEN CHECK");if((e=diag_crt_label(3,labels[which])))stop(e);
  if((e=diag_start(perf_case,1)))stop(e);
  for(unsigned i=0;i<128;++i)box.words[i]=pattern(i);
  diag_crt_set_batch(which!=0);perf_mark=1;diag_crt_clock_start();
  for(unsigned f=0;f<frames[which];++f){
   uint32_t frame_start=crt_elapsed_ticks;
   if(which<4){for(unsigned offset=0;offset<words[which];offset+=128)if((e=diag_crt_upload(0xc00+offset,box.words,128)))break;}
   else e=partial(f);
   if(e)break;
   if(which==5){unsigned budget=65535;while((uint32_t)(crt_elapsed_ticks-frame_start)<33333UL){diag_crt_clock_poll();if(!--budget){e=S760_TIMEOUT;break;}}if(e)break;}
  }
  times[which]=diag_crt_clock_stop();gaps[which]=crt_timer_gap;perf_mark=2;if(e)stop(e);
  diag_crt_set_batch(1);diag_crt_clock_start();
  if(which<4){for(unsigned offset=0;offset<words[which];offset+=128){if((e=diag_crt_download(0xc00+offset,box.words,128)))break;for(unsigned i=0;i<128;++i)if(box.words[i]!=pattern(i)){e=32;break;}diag_crt_clock_poll();if(e)break;}}
  else{for(unsigned y=80;y<112;++y){if((e=diag_crt_download(0xc00+y*80+24,box.words,32)))break;for(unsigned x=0;x<16;++x){unsigned v=x==((frames[which]-1)%16)?255:0;if(box.words[x*2]!=(v|(v<<8))||box.words[x*2+1]!=(0xff00|v)){e=32;break;}}diag_crt_clock_poll();if(e)break;}}
  verify_times[which]=diag_crt_clock_stop();if(e)stop(e);guard();if(perf_state_errors)stop(31);
  if(!times[which]||!verify_times[which])stop(33);
  rates[which]=which>=2?(uint32_t)(((uint64_t)frames[which]*100000000ULL)/times[which]):0;
  unsigned char payload[40];memcpy(payload,"S76CRT1",8);put16(payload+8,1);put16(payload+10,perf_case);put16(payload+12,which!=0);put16(payload+14,words[which]);put16(payload+16,frames[which]);put16(payload+18,perf_state_errors);put32(payload+20,times[which]);put32(payload+24,verify_times[which]);put32(payload+28,rates[which]);put16(payload+32,gaps[which]);put32(payload+34,1000000UL);put16(payload+38,0);
  if((e=diag_complete(DIAG_PASS,DIAG_NONE,payload,40)))stop(e);
 }
 if((e=s760_media_close(media)))stop(e);perf_phase=3;
 if((e=diag_crt_pattern(1)))stop(e);if((e=diag_crt_label(3,"FRAMEBUFFER UPDATE THROUGHPUT")))stop(e);
 title("CRT SPEED RESULTS SAVED");result_line(1,"SLOW MS ",(times[0]+500)/1000,0);result_line(2,"FAST MS ",(times[1]+500)/1000,0);result_line(3,"320 UPDATES S ",rates[2],1);result_line(4,"640 BUFFER S ",rates[3],1);result_line(5,"PARTIAL MAX S ",rates[4],1);result_line(6,"PACED UPDATES S ",rates[5],1);diag_line(7,"POWER OFF COPY IMAGE TO PC");diag_crt_label(20,"NOT MONITOR REFRESH RATE");diag_crt_label(22,"POWER OFF AFTER GOTEK STOPS       ");diag_crt_label(23,"COPY USED IMAGE TO PC FOR LOG      ");perf_phase=5;for(;;){}
}
