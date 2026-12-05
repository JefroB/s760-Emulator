#include <s760/console.h>
#include <s760/startup.h>
#include <string.h>
/* Qualified physical LCD convention: six-pixel cells, 32-byte rows. */
unsigned __s760_bsp_read(unsigned);
void __s760_bsp_write(unsigned,unsigned);
static unsigned char line_bytes[32];
static int lcd_send(unsigned port,unsigned value){
 unsigned budget=65535;
 do {if(!(__s760_bsp_read(0xf800)&0x40)){__s760_bsp_write(port,value);return 0;}}while(--budget);
 return S760_TIMEOUT;
}
static int command(unsigned c){return lcd_send(0xf802,c);}
static int data(unsigned v){return lcd_send(0xf800,v);}
static int parameters(unsigned c,const unsigned char *p,unsigned n){
 int e=command(c);for(unsigned i=0;!e&&i<n;++i)e=data(p[i]);return e;
}
static int address(unsigned a){unsigned char p[2]={(unsigned char)a,(unsigned char)(a>>8)};return parameters(0x46,p,2);}
static int fill(unsigned a,unsigned n,unsigned v){
 int e=address(a);if(!e)e=command(0x42);for(unsigned i=0;!e&&i<n;++i)e=data(v);return e;
}
/* Authored five-pixel uppercase glyphs, seven rows each. */
static const unsigned char glyphs[][7]={
 {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},
 {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
 {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
 {7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
 {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
 {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
 {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
 {17,17,17,17,17,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
 {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
 {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
 {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},
 {14,16,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},
 {14,17,17,15,1,1,14}
};
static int lcd_open(void){
 const unsigned char system[]={0x31,0x85,7,0x1a,0x40,0x3f,0x20,0};
 const unsigned char scroll[]={0,0x18,0x3f,0,0,0x3f,0,8,0,0};
 const unsigned char zero[]={0},overlay[]={9},display[]={0x54},cgram[]={0,0xf0};
 int e=parameters(0x40,system,8);
 if(!e)e=parameters(0x44,scroll,10);
 if(!e)e=parameters(0x5a,zero,1);
 if(!e)e=parameters(0x5b,overlay,1);
 if(!e)e=parameters(0x58,display,1);
 if(!e)e=command(0x4c);
 if(!e)e=parameters(0x5c,cgram,2);
 if(!e)e=fill(0x1800,256,32);
 if(!e)e=fill(0,4096,0);
 if(!e)e=parameters(0x59,display,1);
 return e;
}
static int lcd_line(unsigned row,const char *text){
 unsigned char *b=line_bytes;int e;
 if(row>=8||!text)return S760_INVALID;
 for(unsigned y=0;y<8;++y){
  memset(b,0,32);
  for(unsigned c=0;c<26&&text[c];++c){
   unsigned ch=(unsigned char)text[c],g=36;
   if(ch>='A'&&ch<='Z')g=ch-'A';else if(ch>='0'&&ch<='9')g=26+ch-'0';
   unsigned bits=g<36&&y<7?glyphs[g][y]:0;
   b[c]=(unsigned char)(bits<<3);
  }
  e=address((row*8+y)*32);if(!e)e=command(0x42);
  for(unsigned i=0;!e&&i<32;++i)e=data(b[i]);if(e)return e;
 }
 return 0;
}

int __s760_console_batch(unsigned,unsigned,const uint16_t *,unsigned);
static s760_device devices[5];
static unsigned active,healthy,policy;
static uint16_t packet[128];
static int near_buffer(const void *p,unsigned n){unsigned a=(unsigned)(uintptr_t)p;return a>=0x200 && a<0xc000 && n<=0xc000-a;}
static int crt_ready(void){
 unsigned start=s760_timer_now(),budget=65535;
 do{if(__s760_bsp_read(0xe808)&2)return 0;
 }while(--budget && (unsigned)(s760_timer_now()-start)<30000);
 return S760_TIMEOUT;
}
static int upload(unsigned a,const uint16_t *p,unsigned n){
 if(policy==S760_CONSOLE_BATCH)return __s760_console_batch(8,a,p,n);
 int e=crt_ready();if(e)return e;
 __s760_bsp_write(0xe808,8);__s760_bsp_write(0xe806,a>>8);__s760_bsp_write(0xe804,a);
 for(unsigned i=0;i<n;++i){e=crt_ready();if(e)return e;__s760_bsp_write(0xe802,p[i]>>8);__s760_bsp_write(0xe800,p[i]);}
 return 0;
}
static int crt_open(void){
 /* Leave inherited font0000..07ff and write-only timing control untouched.
  * Clear both owned planes BEFORE publishing any text over the boot screen. */
 int e;
 for(unsigned i=0;i<128;++i)packet[i]=(i&1)?0xff00:0;
 for(unsigned a=0xc00;a<0x4a80;a+=128)if((e=upload(a,packet,128)))return e;
 for(unsigned i=0;i<128;++i)packet[i]=0xf020;
 for(unsigned a=0x800;a<0xc00;a+=128)if((e=upload(a,packet,128)))return e;
 __s760_bsp_write(0xe812,8);__s760_bsp_write(0xe816,0x0c);__s760_bsp_write(0xe814,0);
 __s760_bsp_write(0xe810,2);__s760_bsp_write(0xe80c,0);__s760_bsp_write(0xe80e,0);
 for(unsigned row=0;row<25;++row){
  for(unsigned x=0;x<40;++x)packet[x]=0xf000|((row==0||row==24)?'-':(x==0||x==39)?'|':' ');
  if((e=upload(0x800+row*40,packet,40)))return e;
 }
 return 0;
}
int s760_console_close(void){
 if(s760_irq_depth)return S760_CONTEXT;
 if(!active)return S760_NOT_READY;
 int error=0;
 for(unsigned k=1;k<=4;++k)if(devices[k]){int e=s760_bsp_close(devices[k]);if(e){if(!error)error=e;}else devices[k]=0;}
 healthy=0;if(!error)active=0;return error;
}
int s760_console_open_ex(unsigned mode,unsigned selected_policy){
 if(s760_irq_depth)return S760_CONTEXT;
 if(selected_policy>S760_CONSOLE_CHECKED||mode>S760_AUTO)return S760_INVALID;
 if(active)return S760_BUSY;
 int e=s760_bsp_configure(mode);if(e)return e;
 policy=selected_policy;active=1;healthy=0;
 if((e=s760_bsp_open(S760_LCD,&devices[S760_LCD])))goto fail;
 if((e=s760_bsp_open(S760_PANEL,&devices[S760_PANEL])))goto fail;
 if(s760_bsp_controller()!=S760_PANEL_ONLY && (s760_bsp_capabilities()&S760_CAP(S760_CRT))){
  if((e=s760_bsp_open(S760_CRT,&devices[S760_CRT])))goto fail;
  if((e=s760_bsp_open(S760_POINTER,&devices[S760_POINTER])))goto fail;
 }
 if((e=lcd_open()))goto fail;
 if(devices[S760_CRT] && (e=crt_open()))goto fail;
 healthy=1;return 0;
fail:
 s760_console_close();return e;
}
int s760_console_open(void){return s760_console_open_ex(S760_AUTO,S760_CONSOLE_BATCH);}
unsigned s760_console_has_crt(void){return active&&healthy&&devices[S760_CRT]!=0;}
int s760_console_line(unsigned row,const char *text){
 if(s760_irq_depth)return S760_CONTEXT;
 if(row>=8 || !near_buffer(text,1))return S760_INVALID;
 unsigned n=0;for(;n<=26;++n){
  if(!near_buffer(text,n+1))return S760_INVALID;
  unsigned ch=(unsigned char)text[n];if(!ch)break;
  if(ch!=' ' && !(ch>='A'&&ch<='Z') && !(ch>='0'&&ch<='9'))return S760_INVALID;
 }
 if(n>26)return S760_INVALID;
 if(!active||!healthy)return S760_NOT_READY;
 int e=lcd_line(row,text);
 if(!e && devices[S760_CRT]){
  for(unsigned i=0;i<26;++i)packet[i]=0xf000|(i<n?(unsigned char)text[i]:' ');
  e=upload(0x800+(3+row*2)*40+7,packet,26);
 }
 if(e)healthy=0;return e;
}
int s760_console_input(s760_panel_state *panel,s760_pointer_state *pointer){
 if(s760_irq_depth)return S760_CONTEXT;
 if(!near_buffer(panel,sizeof(*panel))||!near_buffer(pointer,sizeof(*pointer))||((uintptr_t)panel&1)||((uintptr_t)pointer&1))return S760_INVALID;
 if(!active||!healthy)return S760_NOT_READY;
 int e=s760_panel_read(devices[S760_PANEL],panel);if(e)return e;
 pointer->x=pointer->y=0;pointer->buttons=0;
 return devices[S760_POINTER]?s760_pointer_read(devices[S760_POINTER],pointer):0;
}
