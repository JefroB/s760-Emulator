/* Final combined qualification. All writes are to declared disposable regions. */
#include <s760/console.h>
#include <s760/media.h>
#include <string.h>
#include "journal.h"
#include "crt.h"
#include "crt_timing.h"
#include "overlay_bytes.h"
void screen(const char *),line(unsigned,const char *),start(unsigned,unsigned);
unsigned observe(const char *);
void save(unsigned,unsigned,const unsigned char *,unsigned);
void final_capture(s760_media);
extern volatile unsigned suite_phase,suite_test,suite_failures,suite_skips;
volatile unsigned final_stage,final_visual_stage,final_play_stage,final_calls,final_exec_stage;
struct executable {unsigned short before,code[32],after;};
__attribute__((section(".bss.final_exec"))) struct executable final_exec;
/* Systems, these checks and capture run sequentially; every result is saved
 * before its scratch lease ends. No asynchronous client retains this pool. */
unsigned short final_scratch[2112];
__attribute__((section(".bss.final_crt_packet"))) unsigned short final_crt_packet[128];
#define original (*(unsigned short (*)[128])(final_scratch))
#define pattern (*(unsigned short (*)[128])(final_scratch+128))
#define readback (*(unsigned short (*)[128])(final_scratch+256))
#define payload (*(unsigned short (*)[224])(final_scratch+384))
static const int16_t sine[32]={0,799,1567,2276,2896,3406,3784,4017,4096,4017,3784,3406,2896,2276,1567,799,0,-799,-1567,-2276,-2896,-3406,-3784,-4017,-4096,-4017,-3784,-3406,-2896,-2276,-1567,-799};
static unsigned attempt;
static void begin(unsigned test,const char *name){memset(payload,0,sizeof(payload));payload[0]=1;start(test,++attempt);screen(name);}
static unsigned delay(unsigned long ticks){
 unsigned prior=s760_timer_now();unsigned long elapsed=0;
 for(unsigned long budget=0;budget<4000000UL;++budget){unsigned now=s760_timer_now();elapsed+=(unsigned)(now-prior);prior=now;if(elapsed>=ticks)return 0;}
 return S760_TIMEOUT;
}
static void playback(s760_media h){
 for(unsigned side=0;side<2;++side){
  attempt=0;
again:
  begin(190+side,side?"RIGHT OUTPUT ONLY":"LEFT OUTPUT ONLY");
  line(1,"LISTEN ON HEADPHONES");line(2,"TONE PLAYS THREE SECONDS");
  int e=s760_wave_transfer(h,0,0x12000UL,original,256,30000);unsigned saved=!e,restored=0;
  memset(pattern,0,256);for(unsigned i=0;i<64;++i)pattern[side*64+i]=sine[i&31];
  if(!e)e=s760_wave_transfer(h,1,0x12000UL,pattern,256,30000);
  final_play_stage=side+1;
  if(!e)e=s760_audio_play(h,0x12000UL,0x12040UL,64);
  if(!e)e=delay(3000000UL);
  int cleanup=s760_audio_stop(h);if(!e)e=cleanup;final_play_stage=0;
  if(saved){cleanup=s760_wave_transfer(h,1,0x12000UL,original,256,30000);if(!cleanup)cleanup=s760_wave_transfer(h,0,0x12000UL,readback,256,30000);restored=!cleanup&&!memcmp(original,readback,256);if(!e)e=cleanup;}
  payload[1]=e;payload[2]=restored;payload[3]=side;payload[4]=64;
  unsigned answer=observe(side?"HEARD RIGHT ONLY":"HEARD LEFT ONLY");
  save(e||!restored?DIAG_FAIL:DIAG_PASS,answer,(unsigned char *)payload,10);
  if(answer==DIAG_RETRY)goto again;
 }
}
static void crt(void){
 static const char *prompts[]={"TEXT AND BORDER GOOD","COLOUR ORDER CORRECT","CROSS AND BORDER GOOD","FINE GRID LOOKS RIGHT"};
 for(unsigned index=0;index<4;++index){
  attempt=0;
again:
  begin(210+index,"CRT DRAW AND READBACK");
  int e=diag_crt_pattern(index+1);final_visual_stage=index+1;
  payload[1]=e;payload[2]=crt_bad_address;payload[3]=crt_expected;payload[4]=crt_actual;
  unsigned answer=observe(prompts[index]);save(e?DIAG_FAIL:DIAG_PASS,answer,(unsigned char *)payload,10);
  if(answer==DIAG_RETRY)goto again;
  final_visual_stage=0;
 }
 attempt=0;begin(214,"CRT BATCH TIMING CHECK");int e=0;unsigned long ticks[2],checks[2];
 for(unsigned i=0;i<128;++i)pattern[i]=(i&1)?0xff55:0x5555;
 for(unsigned fast=0;fast<2;++fast){
  memcpy(final_crt_packet,pattern,256);
  diag_crt_set_batch(fast);diag_crt_clock_start();
  for(unsigned n=0;n<8&&!e;++n)e=diag_crt_upload(0xc00,final_crt_packet,128);
  ticks[fast]=diag_crt_clock_stop();diag_crt_set_batch(1);diag_crt_clock_start();
  if(!e)e=diag_crt_download(0xc00,final_crt_packet,128);
  checks[fast]=diag_crt_clock_stop();if(!e&&memcmp(pattern,final_crt_packet,256))e=S760_IO;
 }
 payload[1]=e;for(unsigned i=0;i<2;++i){payload[2+i*4]=ticks[i];payload[3+i*4]=ticks[i]>>16;payload[4+i*4]=checks[i];payload[5+i*4]=checks[i]>>16;}
 payload[10]=128;payload[11]=8;save(e?DIAG_FAIL:DIAG_PASS,DIAG_NONE,(unsigned char *)payload,24);
 diag_crt_pattern(1);
}
static void wave(s760_media h,unsigned dma){
 attempt=0;
again:
 begin(dma?221:220,dma?"EXPERIMENTAL WAVE DMA":"WAVE COPY BACK EXECUTION");
 if(dma){line(2,"OWNED SCRATCH ONLY");unsigned answer=observe("PASS TO RUN DMA CHECK");if(answer!=DIAG_PASS){save(DIAG_NOT_TESTED,answer,(unsigned char *)payload,2);if(answer==DIAG_RETRY)goto again;return;}}
 unsigned long address=dma?0x19000UL:0x18000UL;
 int e=s760_wave_transfer(h,0,address,original,128,30000);unsigned saved=!e,restored=0;
 memcpy(pattern,original,128);
 if(dma){for(unsigned i=0;i<64;++i)pattern[i]=0x51a7U^(i*0x1021U);}
 else{for(unsigned i=0;i<32;++i)pattern[16+i]=0x55aa^(i*257U);memcpy(pattern+16,overlay_bytes,sizeof(overlay_bytes));}
 if(!e)e=dma?s760_wave_transfer_dma_experimental(h,1,address,pattern,128,30000):s760_wave_transfer(h,1,address,pattern,128,30000);
 if(!e)e=dma?s760_wave_transfer_dma_experimental(h,0,address,readback,128,30000):s760_wave_transfer(h,0,address,readback,128,30000);
 if(!e&&memcmp(pattern,readback,128))e=S760_IO;
 memcpy(payload+80,readback,128);
 final_calls=0;
 if(!e&&!dma){
  final_exec.before=0x1357;final_exec.after=0x2468;memcpy(final_exec.code,readback+16,64);
  unsigned (*fn)(unsigned)=(unsigned (*)(unsigned))(void *)final_exec.code;
  const unsigned inputs[]={0,0x1234,0xffff,0x7601};
  final_exec_stage=1;
  for(unsigned i=0;i<4;++i){unsigned got=fn(inputs[i]);++final_calls;payload[8+i]=got;if(got!=(unsigned)((inputs[i]^0x7601U)+0x1234U))e=S760_IO;}
  final_exec_stage=2;
  if(final_exec.before!=0x1357||final_exec.after!=0x2468)e=S760_IO;
 }
 if(saved){int cleanup=s760_wave_transfer(h,1,address,original,128,30000);if(!cleanup)cleanup=s760_wave_transfer(h,0,address,readback,128,30000);restored=!cleanup&&!memcmp(original,readback,128);if(!e)e=cleanup;}
 payload[1]=e;payload[2]=restored;payload[3]=final_calls;payload[4]=sizeof(overlay_bytes);payload[5]=dma;
 memcpy(payload+16,original,128);memcpy(payload+144,readback,128);
 save(e||!restored?DIAG_FAIL:DIAG_PASS,DIAG_NONE,(unsigned char *)payload,416);
}
void final_run(s760_media h){
 suite_phase=7;final_stage=1;playback(h);
 final_stage=2;crt();
 final_stage=3;wave(h,0);wave(h,1);
 suite_phase=8;final_stage=4;final_capture(h);
 suite_phase=7;final_stage=5;
 start(900,1);payload[0]=1;payload[1]=suite_failures;payload[2]=suite_skips;payload[3]=0x760f;
 save(suite_failures?DIAG_FAIL:suite_skips?DIAG_NOT_TESTED:DIAG_PASS,DIAG_NONE,(unsigned char *)payload,8);
 final_stage=6;
}
