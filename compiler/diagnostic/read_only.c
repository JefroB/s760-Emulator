/* Controlled read-only acceptance. No journal or media-write operation. */
#include "display.h"
#include "read_vectors.h"
#include <s760/media.h>
#include <s760/runtime.h>
#include <string.h>
volatile unsigned read_probe_active,read_probe_done,read_probe_state_errors,read_probe_view;
volatile unsigned read_probe_results[READ_CASES*8],read_probe_details[READ_CASES*4];
static struct {unsigned short before,data[256],after;} box;
#define words box.data
static unsigned short before_map[8],after_map[8];
extern volatile unsigned __s760_fdc_stage,__s760_fdc_results[7],__s760_fdc_tc,__s760_fdc_recal,__s760_fdc_seek,__s760_fdc_dma,__s760_fdc_ic4;
static void hex(char *s,uint32_t v,unsigned n){const char *d="0123456789ABCDEF";for(unsigned i=0;i<n;++i)s[i]=d[(unsigned)(v>>((n-i-1)*4))&15];}
static uint32_t crc(void){uint32_t c=0xffffffffUL;unsigned char *p=(unsigned char *)words;for(unsigned i=0;i<512;++i){c^=p[i];for(unsigned j=0;j<8;++j)c=(c>>1)^((c&1)?0xedb88320UL:0);}return c^0xffffffffUL;}
static void show(unsigned row,unsigned index){
 char text[27]="0000 OK 00000000";unsigned off=index*8;hex(text,read_lbas[index],4);
 if(read_probe_results[off]){memcpy(text+5,"ERR ",4);hex(text+9,read_probe_results[off],4);text[13]=0;}
 else {uint32_t c=(uint32_t)read_probe_results[off+1]|((uint32_t)read_probe_results[off+2]<<16);hex(text+8,c,8);}
 diag_line(row,text);
}
static void pair(unsigned row,const char *a,unsigned x,const char *b,unsigned y){
 char text[27];unsigned n=0;while(*a)text[n++]=*a++;hex(text+n,x,4);n+=4;text[n++]=' ';while(*b)text[n++]=*b++;hex(text+n,y,4);n+=4;text[n]=0;diag_line(row,text);
}
static void summary(unsigned failures){
 diag_line(0,read_probe_state_errors?"STATE PRESERVATION FAILED":failures?"READ FAILURES SEE DETAILS":"ALL READS AND CRCS PASS");
 for(unsigned i=0;i<READ_CASES;++i)show(i+1,i);diag_line(7,"F1 DETAILS F2 SUMMARY");read_probe_view=0;
}
static void details(unsigned i){
 unsigned b=i*8,d=i*4;char text[27]="ERR 0000 CRC 00000000";
 pair(0,"LBA ",read_lbas[i],"CASE ",i+1);
 hex(text+4,read_probe_results[b],4);hex(text+13,(uint32_t)read_probe_results[b+1]|((uint32_t)read_probe_results[b+2]<<16),8);diag_line(1,text);
 memcpy(text,"EXPECT 00000000",16);hex(text+7,read_crcs[i],8);text[15]=0;diag_line(2,text);
 pair(3,"CAL ",read_probe_details[d],"SEEK ",read_probe_details[d+1]);
 pair(4,"DMA ",read_probe_details[d+2],"TC ",read_probe_results[b+7]);
 pair(5,"IC4 ",read_probe_details[d+3],"FDC ",read_probe_results[b+3]);
 pair(6,"R0 ",read_probe_results[b+4],"R1 ",read_probe_results[b+5]);
 pair(7,"R2 ",read_probe_results[b+6],"STATE ",read_probe_state_errors);read_probe_view=i+1;
}
void app_run(void){
 s760_media media;unsigned failures=0;int e=s760_bsp_configure(S760_PANEL_ONLY);
 if(e||diag_display_open())for(;;){}
 for(unsigned i=0;i<8;++i)diag_line(i,"");diag_line(0,"S760 READ ONLY CHECK");
 e=s760_media_open(18,0x1000000UL,&media);if(e){diag_line(1,"MEDIA OPEN FAILED");for(;;){}}
 read_probe_active=1;
 for(unsigned i=0;i<READ_CASES;++i){
  unsigned base=i*8;box.before=0x1357;box.after=0x2468;memset(words,0xa5,sizeof(words));
  unsigned incoming=((volatile unsigned short *)0x100)[7];
  ((volatile unsigned short *)0x100)[7]=READ_TEST_SELECTOR;
  uint32_t original=__s760_irq_save();__s760_irq_restore(original);
  if(i&1)__s760_irq_restore((original&0xffffUL)|0x02000000UL);
  uint32_t flags=__s760_irq_save();__s760_irq_restore(flags);
  unsigned sp=__s760_stack_pointer();s760_bsp_selectors(before_map);
  e=__s760_floppy_block_wait(media,0,read_lbas[i],words,30000,64);
  s760_bsp_selectors(after_map);unsigned end_sp=__s760_stack_pointer();
  uint32_t after=__s760_irq_save();__s760_irq_restore(after);
  if((flags^after)&0x02ffffffUL)read_probe_state_errors|=1;
  if(memcmp(before_map,after_map,16))read_probe_state_errors|=2;
  if(sp!=end_sp)read_probe_state_errors|=4;
  if(box.before!=0x1357||box.after!=0x2468)read_probe_state_errors|=8;
  __s760_irq_restore(original);((volatile unsigned short *)0x100)[7]=incoming;
  uint32_t actual=crc();if(!e&&actual!=read_crcs[i])e=30;
  read_probe_results[base]=e;read_probe_results[base+1]=(unsigned)actual;read_probe_results[base+2]=(unsigned)(actual>>16);
  read_probe_results[base+3]=__s760_fdc_stage;
  for(unsigned j=0;j<3;++j)read_probe_results[base+4+j]=__s760_fdc_results[j];
  read_probe_results[base+7]=__s760_fdc_tc;
  read_probe_details[i*4]=__s760_fdc_recal;read_probe_details[i*4+1]=__s760_fdc_seek;
  read_probe_details[i*4+2]=__s760_fdc_dma;read_probe_details[i*4+3]=__s760_fdc_ic4;
  if(e)++failures;show(i+1,i);
 }
 if(s760_media_close(media))read_probe_state_errors|=16;
 summary(failures);read_probe_done=1;
 s760_device panel;if(s760_bsp_open(S760_PANEL,&panel))for(;;){}
 unsigned previous=0,index=0,view=0;
 for(;;){s760_panel_state p;if(s760_panel_read(panel,&p))continue;
  unsigned buttons=(p.rows[2]&1)|((p.rows[3]&1)<<1);
  if(buttons==1&&!previous){if(view)index=(index+1)%READ_CASES;details(index);view=1;}
  if(buttons==2&&!previous){summary(failures);view=0;index=0;}
  previous=buttons;
 }
}
