/* Local physical bring-up adapter. ROM-compatible word transactions; no font upload. */
#include "crt.h"
#include "crt_timing.h"
unsigned __s760_bsp_read(unsigned);
void __s760_bsp_write(unsigned,unsigned);
volatile unsigned crt_stage,crt_bad_address,crt_expected,crt_actual;
volatile unsigned crt_normal_mode,crt_experimental_mode;
unsigned diag_crt_boot_mode(void);
static unsigned current_pattern,dialog_open;
static unsigned short packet[128];
static unsigned batch_enabled=1,clock_enabled,clock_previous;
volatile uint32_t crt_elapsed_ticks;
volatile unsigned crt_timer_gap;
extern volatile uint32_t crt_batch_ticks;
extern volatile unsigned crt_batch_end,crt_batch_start,crt_batch_gap;
int diag_crt_batch(unsigned,unsigned,unsigned short *,unsigned);
void diag_crt_set_batch(unsigned enabled){batch_enabled=enabled;}
static void clock_poll(void){if(clock_enabled){unsigned now=s760_timer_now(),delta=now-clock_previous;crt_elapsed_ticks+=delta;if(delta>crt_timer_gap)crt_timer_gap=delta;clock_previous=now;}}
void diag_crt_clock_poll(void){clock_poll();}
void diag_crt_clock_start(void){crt_elapsed_ticks=0;crt_timer_gap=0;clock_previous=s760_timer_now();clock_enabled=1;}
uint32_t diag_crt_clock_stop(void){clock_poll();clock_enabled=0;return crt_elapsed_ticks;}
static int ready(void){
#ifdef CRT_UNPACED
 return 0;
#endif
 unsigned previous=s760_timer_now(),budget=65535;
 do{
  unsigned status=__s760_bsp_read(0xe808);
  clock_poll();
#ifdef CRT_FORCE_BUSY
  status=0;
#endif
  if(status&2)return 0;
  if((unsigned)(s760_timer_now()-previous)>=30000)return S760_TIMEOUT;
 }while(--budget);
 return S760_TIMEOUT;
}
static int address(unsigned command,unsigned a){
 int e=ready();if(e)return e;
 __s760_bsp_write(0xe808,command);
 __s760_bsp_write(0xe806,a>>8);__s760_bsp_write(0xe804,a);
 return 0;
}
static int word(unsigned v){int e=ready();if(e)return e;__s760_bsp_write(0xe802,v>>8);__s760_bsp_write(0xe800,v);return 0;}
static int transfer(unsigned command,unsigned a,unsigned short *p,unsigned n){
 if(!n||n>128)return S760_INVALID;
 if(batch_enabled){clock_poll();int e=diag_crt_batch(command,a,p,n);if(clock_enabled){unsigned entry_gap=crt_batch_start-clock_previous;crt_elapsed_ticks+=entry_gap;crt_elapsed_ticks+=crt_batch_ticks;if(entry_gap>crt_timer_gap)crt_timer_gap=entry_gap;if(crt_batch_gap>crt_timer_gap)crt_timer_gap=crt_batch_gap;clock_previous=crt_batch_end;clock_poll();}return e;}
 int e=address(command,a);if(e)return e;
 for(unsigned i=0;i<n;++i){if(command==8)e=word(p[i]);else{e=ready();if(!e){unsigned high=__s760_bsp_read(0xe802);p[i]=(high<<8)|__s760_bsp_read(0xe800);}}clock_poll();if(e)return e;}
 return 0;
}
int diag_crt_upload(unsigned a,const unsigned short *p,unsigned n){return transfer(8,a,(unsigned short *)p,n);}
int diag_crt_download(unsigned a,unsigned short *p,unsigned n){return transfer(0x0a,a,p,n);}
static int text(unsigned x,unsigned y,const char *s){
 unsigned n=0;while(*s&&x+n<40){packet[n++]=0xf000|(unsigned char)*s++;}return n?transfer(8,0x800+y*40+x,packet,n):0;
}
int diag_crt_label(unsigned y,const char *s){return y<25?text(2,y,s):S760_INVALID;}
static unsigned graphic(unsigned p,unsigned x,unsigned y,unsigned second){
 unsigned mask=0,color=7;
 if(p==2&&y>=40&&y<160){const unsigned colors[8]={7,3,6,2,5,1,4,0};color=colors[x/5];mask=255;}
 if(p==3&&y>=32&&y<168){
  if(y==32||y==100||y==167)mask=255;
  else if(x>=1&&x<=38){mask=((x/2+y/16)&1)?255:0;if(x==1||x==20)mask|=128;if(x==38)mask|=1;}
 }
 if(p==4&&y>=40&&y<160&&x>=1&&x<=38){mask=x<20?0xaa:((y&1)?255:0);if(y>=120)mask=(y&1)?0xaa:0x55;}
 unsigned r=(color&1)?mask:0,g=(color&2)?mask:0,b=(color&4)?mask:0;
 return second?(0xff00|b):(r|(g<<8));
}
static int verify(void){
 for(unsigned y=0;y<200;++y){int e=transfer(0x0a,0xc00+y*80,packet,80);if(e)return e;
  for(unsigned x=0;x<40;++x)for(unsigned half=0;half<2;++half){unsigned actual=packet[x*2+half],expected=graphic(current_pattern,x,y,half);if(actual!=expected){crt_bad_address=0xc00+2*(y*40+x)+half;crt_expected=expected;crt_actual=actual;return S760_IO;}}
 }
 return 0;
}
int diag_crt_pattern(unsigned p){
 if(p<1||p>4)return S760_INVALID;current_pattern=p;dialog_open=0;crt_stage=1;crt_bad_address=crt_expected=crt_actual=0;
 /* Retain inherited timing/control and glyph data0000..07ff. */
 __s760_bsp_write(0xe812,8);__s760_bsp_write(0xe816,0x0c);__s760_bsp_write(0xe814,0);
 __s760_bsp_write(0xe810,2);__s760_bsp_write(0xe80c,0);__s760_bsp_write(0xe80e,0);
 int e;
 for(unsigned y=0;y<25;++y){for(unsigned x=0;x<40;++x){unsigned ch=(y==0||y==24)?'-':(x==0||x==39)?'|':' ';packet[x]=0xf000|ch;}if((e=transfer(8,0x800+y*40,packet,40)))return e;}
 for(unsigned i=0;i<24;++i)packet[i]=0xf020;if((e=transfer(8,0xbe8,packet,24)))return e;
 crt_stage=2;
 for(unsigned y=0;y<200;++y){for(unsigned x=0;x<40;++x)for(unsigned half=0;half<2;++half){unsigned v=graphic(p,x,y,half);
#ifdef CRT_BAD_COLOR
  if(p==2&&!half)v&=0xff00;
#endif
  packet[x*2+half]=v;
 }if((e=transfer(8,0xc00+y*80,packet,80)))return e;}
 crt_stage=3;if((e=verify()))return e;
 if((e=text(9,1,"S760 CRT DRAW TEST")))return e;
 if((e=text(2,3,p==1?"TEXT AND BORDER":p==2?"WHITE YELLOW CYAN GREEN MAGENTA RED BLUE":p==3?"CHECKERBOARD BORDER AND CROSS":"ONE PIXEL LINES AND FINE GRID")))return e;
 if((e=text(2,22,"F1 ANSWER   F2 NOT TESTED")))return e;
 if((e=text(2,23,"PHOTOGRAPH BEFORE ANSWERING")))return e;
 crt_stage=4;return 0;
}
static int dialog_line(unsigned y,const char *s){char line[29];unsigned i=0;while(i<28&&*s)line[i++]=*s++;while(i<28)line[i++]=' ';line[28]=0;return text(6,y,line);}
int diag_crt_dialog(const char *title,const char *prompt,const char *choice,const char *footer){
 /* Opaque black graphics behind the text dialog; retain FF fourth byte. */
 int e;
 if(!dialog_open){
  for(unsigned x=0;x<64;++x)packet[x]=(x&1)?0xff00:0;
  for(unsigned y=56;y<144;++y)if((e=transfer(8,0xc00+2*(y*40+4),packet,64)))return e;
  for(unsigned y=7;y<18;++y){for(unsigned x=0;x<32;++x){unsigned ch=(y==7||y==17)?'-':(x==0||x==31)?'|':' ';packet[x]=0xf000|ch;}if((e=transfer(8,0x800+y*40+4,packet,32)))return e;}
  dialog_open=1;
 }
 if((e=dialog_line(9,title)))return e;if((e=dialog_line(11,prompt)))return e;
 if((e=dialog_line(13,choice)))return e;return dialog_line(15,footer);
}
int diag_crt_hires(unsigned enter){
 if(!enter){__s760_bsp_write(0xe80a,crt_normal_mode);return 0;}
 crt_normal_mode=diag_crt_boot_mode();
 /* Experimental MODE01 / AH10 inference from vendor mode/width ordering.
  * Retain BG/FG enables, retrace and master/slave bits; no sync-clock change. */
 crt_experimental_mode=(crt_normal_mode&0x3c)|0x42;crt_stage=5;
 int e;
 for(unsigned y=0;y<200;++y)for(unsigned part=0;part<2;++part){for(unsigned i=0;i<40;++i){unsigned x=part*40+i;
  unsigned mask=0;
  if(y==0||y==199||y==32||y==168)mask=255;
  else if(y>=24&&y<32&&x%10==0)mask=128;
  else if(y>32&&y<168){
   if(y<100)mask=x<40?0xaa:0xcc;
   else mask=x<40?((y&1)?0xaa:0x55):((y&2)?0xcc:0x33);
  }
  if(x==0)mask|=128;if(x==79)mask|=1;
  packet[i*2]=mask|(mask<<8);packet[i*2+1]=0xff00|mask;
 }if((e=transfer(8,0xc00+y*160+part*80,packet,80)))return e;}
 if((e=ready()))return e;__s760_bsp_write(0xe816,0x0c);__s760_bsp_write(0xe814,0);
 __s760_bsp_write(0xe80a,crt_experimental_mode);crt_stage=6;return 0;
}
