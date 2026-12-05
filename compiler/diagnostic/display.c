#include "display.h"
#include <string.h>
/* Physical bring-up profile: ROM-compatible six-pixel cells, 32-byte rows.
 * Keep this local until physical qualification of the general BSP is complete. */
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
int diag_display_open(void){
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
int diag_line(unsigned row,const char *text){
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
