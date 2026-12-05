/* Focused journal persistence gate. No writes before explicit panel confirmation. */
#include "journal.h"
#include "display.h"
#include "build_id.h"
#include <string.h>
int __s760_floppy_block_wait(s760_media,unsigned,unsigned,void *,unsigned,unsigned);
extern volatile unsigned diag_log_stage,diag_log_lba;
extern volatile unsigned __s760_fdc_stage,__s760_fdc_dma,__s760_fdc_results[7],__s760_fdc_tc;
volatile unsigned persist_phase,persist_error,persist_prior,persist_neighbors;
static unsigned short buffer[256];
static const unsigned char payload[]="S760 PERSISTENCE CHECK V1";
static s760_media media;
static void hex(char *s,unsigned v){const char *d="0123456789ABCDEF";for(unsigned i=0;i<4;++i)s[i]=d[(v>>(12-i*4))&15];}
static void pair(unsigned row,const char *a,unsigned x,const char *b,unsigned y){
 char s[27];unsigned n=0;while(*a)s[n++]=*a++;hex(s+n,x);n+=4;s[n++]=' ';while(*b)s[n++]=*b++;hex(s+n,y);n+=4;s[n]=0;diag_line(row,s);
}
static void title(const char *s){for(unsigned i=0;i<8;++i)diag_line(i,"");diag_line(0,s);}
static void failure(int e){
 persist_error=e;title("PERSISTENCE CHECK FAILED");
 pair(1,"ERROR ",e,"PHASE ",persist_phase);pair(2,"LOG ",diag_log_stage,"LBA ",diag_log_lba);
 pair(3,"FDC ",__s760_fdc_stage,"DMA ",__s760_fdc_dma);pair(4,"R0 ",__s760_fdc_results[0],"R1 ",__s760_fdc_results[1]);
 pair(5,"R2 ",__s760_fdc_results[2],"TC ",__s760_fdc_tc);diag_line(6,"PHOTOGRAPH THIS SCREEN");diag_line(7,"DO NOT REPLACE THE IMAGE");persist_phase=9;for(;;){}
}
static uint32_t checksum(void){uint32_t c=0xffffffffUL;unsigned char *p=(unsigned char *)buffer;for(unsigned i=0;i<512;++i){c^=p[i];for(unsigned j=0;j<8;++j)c=(c>>1)^((c&1)?0xedb88320UL:0);}return c^0xffffffffUL;}
static uint32_t read_crc(unsigned lba){int e=__s760_floppy_block_wait(media,0,lba,buffer,30000,64);if(e)failure(e);return checksum();}
static void ready(void){title("JOURNAL VALIDATED");pair(1,"PRIOR RUNS ",persist_prior,"",0);diag_line(2,"F1 PREPARE WRITE TEST");diag_line(3,"REBOOT CHECK DOES NO WRITE");diag_line(5,"AFTER SAVE POWER OFF");diag_line(6,"BOOT SAME IMAGE AGAIN");diag_line(7,"THEN COPY IMAGE TO PC");persist_phase=2;}
void app_run(void){
 int e=s760_bsp_configure(S760_PANEL_ONLY);if(e||diag_display_open())for(;;){}
 title("CHECKING SAVED RESULTS");diag_line(1,"");persist_phase=1;
 if((e=s760_media_open(18,0x1000000UL,&media)))failure(e);
 if((e=diag_open(media,diagnostic_build_id)))failure(e);
 unsigned long run=diag_run();if(run>397)failure(DIAG_FULL);persist_prior=(unsigned)(run-1);
 if(persist_prior){
  read_crc(2054+(persist_prior-1)*2);unsigned char *b=(unsigned char *)buffer;
  if(b[20]!=2||b[21]!=DIAG_PASS||b[22]!=DIAG_NONE||b[24]!=sizeof(payload)-1||b[25]||memcmp(b+42,payload,sizeof(payload)-1))failure(DIAG_STATE);
 }
 s760_device panel;if((e=s760_bsp_open(S760_PANEL,&panel)))failure(e);ready();unsigned previous=3,confirm=0;
 for(;;){
  s760_panel_state p;if((e=s760_panel_read(panel,&p)))failure(e);
  unsigned buttons=(p.rows[2]&1)|((p.rows[3]&1)<<1);
  if(buttons==2&&!previous){confirm=0;ready();}
  if(buttons==1&&!previous){
   if(!confirm){title("CONFIRM JOURNAL WRITE");diag_line(1,"F1 CONFIRM F2 CANCEL");diag_line(2,"TWO RESERVED LOG SECTORS");diag_line(3,"ONLY THIS TEST DISK");confirm=1;persist_phase=3;}
   else{
    persist_phase=4;title("WRITING AND VERIFYING");unsigned first=2053+persist_prior*2;
    uint32_t left=read_crc(first-1),right=read_crc(first+2),descriptor=read_crc(2052);
    if((e=diag_start(250,1)))failure(e);
    if((e=diag_complete(DIAG_PASS,DIAG_NONE,payload,sizeof(payload)-1)))failure(e);
    if(left!=read_crc(first-1)||right!=read_crc(first+2)||descriptor!=read_crc(2052))failure(31);
    persist_neighbors=1;if((e=s760_media_close(media)))failure(e);
    title("SAVED AND READ BACK");pair(1,"SAVED RUN ",(unsigned)run,"",0);diag_line(2,"NEIGHBOR SECTORS UNCHANGED");
    diag_line(3,"POWER OFF THEN REBOOT");diag_line(4,"USE THIS SAME DISK IMAGE");diag_line(5,"EXPECT PRIOR RUNS PLUS ONE");diag_line(6,"DO NOT PRESS F1 ON REBOOT");diag_line(7,"COPY IMAGE TO PC FOR LOG");persist_phase=5;for(;;){}
   }
  }
  previous=buttons;
 }
}
