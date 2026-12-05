#include <s760/console.h>
#include <s760/media.h>
#include "journal.h"
#include "build_id.h"
/* Owned low wave range, with gaps/guards around every channel. No DMA. */
#define BASE 0x10000UL
#define WORDS 704
#define FRAMES 256
static unsigned short original[WORDS],work[WORDS],readback[WORDS];
static unsigned short captured[512],payload[160];
static const unsigned offsets[4]={2,82,162,434};
static const int16_t sine[32]={0,799,1567,2276,2896,3406,3784,4017,4096,4017,3784,3406,2896,2276,1567,799,0,-799,-1567,-2276,-2896,-3406,-3784,-4017,-4096,-4017,-3784,-3406,-2896,-2276,-1567,-799};
volatile unsigned audio_phase,audio_stage,audio_error,audio_io_error,audio_frames,audio_restored,audio_bad;
volatile unsigned audio_checks[12];
extern volatile unsigned __s760_audio_board[9],__s760_audio_polls;
extern volatile uint32_t __s760_audio_progress[10];
static s760_media media;
static void line(unsigned r,const char *s){int e=s760_console_line(r,s);if(e){audio_io_error=e;audio_phase=99;for(;;){}}}
static void screen(const char *s){for(unsigned r=0;r<8;++r)line(r,"");line(0,s);}
static void hex(unsigned row,const char *label,unsigned a,unsigned b){
 char s[27];unsigned n=0;while(label[n]&&n<16){s[n]=label[n];++n;}
 for(unsigned j=0;j<2;++j){s[n++]=' ';unsigned v=j?b:a;for(unsigned k=0;k<4;++k)s[n++]="0123456789ABCDEF"[(v>>(12-4*k))&15];}s[n]=0;line(row,s);
}
static void fail_io(int e){audio_io_error=e;audio_phase=99;screen("STOPPED SAVE UNCONFIRMED");hex(2,"IO TEST",e,audio_error);hex(3,"STAGE FRAMES",audio_stage,audio_frames);line(6,"PHOTO BOTH SCREENS");for(;;){}}
static void transfer(unsigned write,unsigned short *p){int e=s760_wave_transfer(media,write,BASE,p,WORDS*2,30000);if(e&&!audio_error)audio_error=e;}
static unsigned checksum(const unsigned short *p,unsigned n){unsigned v=0;for(unsigned i=0;i<n;++i)v=(v<<1)|(v>>15),v^=p[i];return v;}
static void stats(unsigned side,unsigned *out){
 int lo=32767,hi=-32768;unsigned clip=0,cross=0;
 for(unsigned i=0;i<FRAMES;++i){int v=(int16_t)captured[side*FRAMES+i];if(v<lo)lo=v;if(v>hi)hi=v;if(v>32000||v<-32000)++clip;}
 int middle=lo+(int)(((long)hi-lo)/2);unsigned prev=(int16_t)captured[side*FRAMES]>middle;
 for(unsigned i=1;i<FRAMES;++i){unsigned sign=(int16_t)captured[side*FRAMES+i]>middle;if(sign!=prev)++cross;prev=sign;}
 out[0]=lo;out[1]=hi;out[2]=cross;out[3]=clip;
 if((long)hi-lo<64 || clip || cross<(side?28:12) || cross>(side?36:20))audio_bad=1;
}
void app_run(void){
 int e= s760_console_open();if(e){audio_io_error=e;audio_phase=99;for(;;){}}
 screen("S760 AUD5 POSITION TEST");line(1,"OUTPUT 1 TO INPUT L");line(2,"OUTPUT 2 TO INPUT R");line(3,"REC LEVEL MID VOL LOW");line(4,"F1 READY F2 CANCEL");line(5,"MIXER ROUTING UNVERIFIED");line(6,"SAVES RAW CAPTURE TO DISK");audio_phase=1;
 unsigned armed=0;
 for(;;){s760_panel_state p;s760_pointer_state q;e=s760_console_input(&p,&q);if(e)fail_io(e);
  if(!(p.rows[2]&1)&&!q.buttons)armed=1;
  if((p.rows[3]&1)||(q.buttons&2)){screen("CANCELLED NO WRITES");audio_phase=98;for(;;){}}
  if(armed&&((p.rows[2]&1)||(q.buttons&1)))break;
 }
 screen("CHECKING SAVED RESULTS");audio_phase=2;
 if((e=s760_media_open(18,0x1000000UL,&media)))fail_io(e);
 if((e=diag_open(media,diagnostic_build_id)))fail_io(e);
 if((e=diag_start(160,1)))fail_io(e);
 screen("PLAY AND CAPTURE");line(2,"KEEP CABLES CONNECTED");audio_phase=3;
 audio_stage=1;transfer(0,original);if(audio_error)goto finish;
 for(unsigned i=0;i<WORDS;++i)work[i]=original[i];
 for(unsigned i=0;i<64;++i){work[offsets[0]+i]=sine[i&31];work[offsets[1]+i]=sine[(i*2)&31];}
 for(unsigned i=0;i<FRAMES;++i){work[offsets[2]+i]=0x5aa5;work[offsets[3]+i]=0x5aa5;}
 audio_stage=2;transfer(1,work);if(audio_error)goto restore;
 transfer(0,readback);if(audio_error)goto restore;
 for(unsigned i=0;i<WORDS;++i)if(work[i]!=readback[i]){audio_error=40;goto restore;}
 audio_stage=3;
 e=s760_audio_duplex(media,BASE+2,BASE+82,64,BASE+162,BASE+434,FRAMES);
 if(e){audio_error=e;goto restore;}
 audio_checks[0]=s760_audio_play(media,BASE+2,BASE+82,64);
 audio_checks[1]=s760_audio_capture(media,BASE+162,BASE+434,FRAMES);
 audio_checks[2]=s760_wave_transfer(media,0,BASE,readback,2,30000);
 e=s760_audio_wait(media,30000,(unsigned *)&audio_frames);if(e)audio_error=e;
 audio_stage=4;audio_checks[3]=s760_audio_stop(media);transfer(0,readback);
 for(unsigned i=0;i<WORDS;++i)if(!((i>=162&&i<418)||(i>=434&&i<690))&&work[i]!=readback[i])audio_bad=1;
 for(unsigned i=0;i<FRAMES;++i){captured[i]=readback[162+i];captured[FRAMES+i]=readback[434+i];}
 if(audio_checks[0]!=S760_BUSY||audio_checks[1]!=S760_BUSY||audio_checks[2]!=S760_BUSY||audio_checks[3])audio_bad=1;
restore:
 audio_stage=5; /* Preserve original test error while independently checking restoration. */
 audio_checks[4]=s760_audio_stop(media);
 audio_checks[5]=s760_wave_transfer(media,1,BASE,original,WORDS*2,30000);
 audio_checks[6]=s760_wave_transfer(media,0,BASE,readback,WORDS*2,30000);
 audio_restored=!audio_checks[4]&&!audio_checks[5]&&!audio_checks[6];
 for(unsigned i=0;i<WORDS;++i)if(original[i]!=readback[i])audio_restored=0;
 if(!audio_restored)audio_bad=1;
finish:
 audio_stage=6;for(unsigned i=0;i<160;++i)payload[i]=0;
 payload[0]=3;payload[1]=audio_error;payload[2]=audio_frames;payload[3]=audio_restored;
 payload[4]=44100;payload[5]=FRAMES;payload[6]=checksum(captured,512);payload[7]=audio_bad;
 stats(0,payload+8);stats(1,payload+12);payload[7]=audio_bad;
 for(unsigned i=0;i<7;++i)payload[16+i]=audio_checks[i];
 for(unsigned i=0;i<9;++i)payload[23+i]=__s760_audio_board[i];
 for(unsigned i=0;i<10;++i){payload[32+i*2]=(unsigned)__s760_audio_progress[i];payload[33+i*2]=(unsigned)(__s760_audio_progress[i]>>16);}
 payload[52]=__s760_audio_polls;
 unsigned pass=!audio_error&&!audio_bad&&audio_frames==FRAMES&&audio_restored;
 if((e=diag_complete(pass?DIAG_PASS:DIAG_FAIL,DIAG_NONE,(unsigned char *)payload,106)))fail_io(e);
 /* All captured words survive, including silence/partial captures on failure. */
 for(unsigned chunk=0;chunk<4;++chunk){
  if((e=diag_start(161+chunk,1)))fail_io(e);
  payload[0]=1;payload[1]=chunk;payload[2]=audio_frames;payload[3]=64;
  for(unsigned i=0;i<64;++i){payload[4+i*2]=captured[chunk*64+i];payload[5+i*2]=captured[256+chunk*64+i];}
  if((e=diag_complete(DIAG_NONE,DIAG_NONE,(unsigned char *)payload,264)))fail_io(e);
 }
 if((e=s760_media_close(media)))fail_io(e);
 screen(pass?"AUDIO MEASURED LOG SAVED":"AUDIO FAILED LOG SAVED");
 hex(1,"ERR FRAMES",audio_error,audio_frames);hex(2,"BAD RESTORE",audio_bad,audio_restored);
 line(4,"HOST MUST CHECK RAW PCM");line(5,"POWER OFF AFTER GOTEK STOP");line(6,"RETURN USED IMAGE FOR LOG");audio_phase=6;for(;;){}
}
