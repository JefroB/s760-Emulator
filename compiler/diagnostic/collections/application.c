#include <s760/console.h>
#include <s760/media.h>
#include <string.h>
#include "journal.h"
#include "build_id.h"
static unsigned short data[1024],saved[256],rows[40],inq[18],cap[4];
static s760_scsi_browser browser;
static s760_scsi_image_entry entry;
static s760_media media;
volatile unsigned collection_phase,collection_stage,collection_error,collection_log_error;
volatile unsigned collection_results[32];

static unsigned long be32(const unsigned char *p){return ((unsigned long)p[0]<<24)|((unsigned long)p[1]<<16)|((unsigned long)p[2]<<8)|p[3];}
static int pattern(unsigned target,unsigned index,unsigned bytes){
 unsigned char *p=(unsigned char *)data;
 for(unsigned i=0;i<bytes;++i)if(p[i]!=(unsigned char)(target*19+index*71+(i%512)))return 40;
 return 0;
}
static int run(void){
 int e; s760_scsi_mount a=0,b=0;
 /* Read-only preflight across every target and both full transport blocks. */
 for(unsigned t=1;t<=6;++t){
  collection_stage=t;unsigned n=0,bytes=t==1?512:2048,kind=t==1?0:5;
  if((e=s760_scsi_collections_list(media,t,rows,2,&n,30000)))return e;
  if(n!=2)return 41;
  for(unsigned j=0;j<2;++j){
   if((e=s760_scsi_collection_entry(rows,n,j,&entry)))return e;
   if(entry.index!=j||entry.size_high||entry.size_low!=1048576UL||strcmp(entry.name,j?"B.img":"A.img"))return 42;
   if((e=s760_scsi_collections_select(media,t,j,kind,&b,30000)))return e;
   if(j&&s760_scsi_mounted_block(media,a,0,0,data,bytes,30000)!=S760_BAD_HANDLE)return 43;
   a=b;
   if((e=s760_scsi_info(media,t,inq,cap,30000)))return e;
   if((((unsigned char *)inq)[0]&31)!=kind||be32((unsigned char *)cap+4)!=bytes||be32((unsigned char *)cap)!=(1048576UL/bytes)-1)return 44;
   if((e=s760_scsi_mounted_block(media,b,0,0,data,bytes,30000)))return e;
   if((e=pattern(t,j,bytes)))return e;
   ++collection_results[0];
  }
  if(t!=1&&s760_scsi_mounted_block(media,b,1,0,data,bytes,30000)!=S760_READ_ONLY)return 45;
  /* Index 99 is absent in the verified two-entry snapshot. */
  if(!s760_scsi_collections_select(media,t,99,kind,&a,30000)||a)return 46;
  if(s760_scsi_mounted_block(media,b,0,0,data,bytes,30000)!=S760_BAD_HANDLE)return 47;
  if((e=s760_scsi_collections_select(media,t,0,kind,&a,30000)))return e;
  if((e=s760_scsi_mounted_block(media,a,0,0,data,bytes,30000)))return e;
  if((e=pattern(t,0,bytes)))return e;
  ++collection_results[1];
 }
 collection_stage=7;
 if((e=s760_scsi_collections_select(media,1,0,0,&a,30000)))return e;
 if((e=s760_scsi_mounted_block(media,a,0,3,data,512,30000)))return e;
 if((e=pattern(1,0,512)))return e;
 memcpy(saved,data,512);
 for(unsigned i=0;i<256;++i)data[i]^=0xffff;
 /* From here every exit attempts exact restoration, even after uncertain IO. */
 e=s760_scsi_mounted_block(media,a,1,3,data,512,30000);
 if(!e)e=s760_scsi_collections_select(media,1,0,0,&b,30000);
 if(!e)e=s760_scsi_mounted_block(media,b,0,3,data,512,30000);
 if(!e)for(unsigned i=0;i<256;++i)if(data[i]!=(unsigned short)(saved[i]^0xffff)){e=48;break;}
 collection_results[2]=e;
 {int cleanup=s760_scsi_collections_select(media,1,0,0,&b,30000);
 if(!cleanup)cleanup=s760_scsi_mounted_block(media,b,1,3,saved,512,30000);
 if(!cleanup)cleanup=s760_scsi_mounted_block(media,b,0,3,data,512,30000);
 if(!cleanup&&memcmp(data,saved,512))cleanup=49;
 collection_results[3]=cleanup;collection_results[4]=!cleanup;
 if(cleanup)return cleanup;if(e)return e;}
 collection_stage=8;
 if((e=s760_scsi_browser_refresh(&browser,media,&s760_scsi_default_collections[0],rows,2,30000)))return e;
 if((e=s760_scsi_browser_select(&browser,0,30000)))return e;
 if((e=s760_media_reset(media)))return e;
 if(s760_scsi_browser_entry(&browser,0,&entry)!=S760_BAD_HANDLE)return 50;
 if((e=s760_scsi_browser_refresh(&browser,media,&s760_scsi_default_collections[0],rows,2,30000)))return e;
 if((e=s760_scsi_browser_select(&browser,0,30000)))return e;
 if((e=s760_scsi_browser_block(&browser,0,3,data,512,30000)))return e;
 if((e=pattern(1,0,512)))return e;
 if((e=s760_media_close(media)))return e;
 if(s760_scsi_browser_entry(&browser,0,&entry)!=S760_BAD_HANDLE)return 51;
 if((e=s760_media_open(18,0x1000000UL,&media)))return e;
 collection_results[5]=1;return 0;
}
static void number(unsigned row,const char *label,unsigned value){
 char line[27];unsigned n=0;while(label[n]&&n<21){line[n]=label[n];++n;}
 for(unsigned i=0;i<4;++i){unsigned x=(value>>(12-i*4))&15;line[n++]=x<10?'0'+x:'A'+x-10;}
 line[n]=0;s760_console_line(row,line);
}
void app_run(void){
 int e=s760_console_open();if(e){collection_error=e;return;}
 s760_console_line(0,"S760 COLLECTION TEST");s760_console_line(1,"ISOLATED TEST CARD ONLY");
 s760_console_line(2,"HD10 AND CD20 TO CD60");s760_console_line(3,"F1 START F2 CANCEL");
 collection_phase=1;unsigned released=0;
 for(;;){s760_panel_state p;s760_pointer_state q;e=s760_console_input(&p,&q);if(e)goto early;
 unsigned buttons=q.buttons|((p.rows[2]&1)?1:0)|((p.rows[3]&1)?2:0);
 if(!buttons)released=1;
 if(released&&(buttons&2)){s760_console_line(4,"CANCELLED NO WRITES");collection_phase=6;return;}
 if(released&&(buttons&1))break;}
 collection_phase=2;s760_console_line(3,"CHECKING AND RESTORING");
 if((e=s760_media_open(18,0x1000000UL,&media)))goto early;
 if((e=diag_open(media,diagnostic_build_id)))goto early;
 collection_error=run();
 /* Reset shared media state before floppy logging, as qualified in Task25. */
 if((e=s760_media_reset(media)))goto early;
 {unsigned char payload[24];memcpy(payload,"S76COL1",8);
 for(unsigned i=0;i<8;++i){unsigned v=i==0?collection_error:i==1?collection_stage:collection_results[i-2];payload[8+i*2]=v;payload[9+i*2]=v>>8;}
 if((e=diag_open(media,diagnostic_build_id)))goto early;
 if((e=diag_start(260,1)))goto early;
 e=diag_complete(collection_error?DIAG_FAIL:DIAG_PASS,DIAG_NONE,payload,sizeof(payload));if(e)goto early;}
 s760_console_line(3,collection_error?"FAILED LOG SAVED":"PASSED LOG SAVED");
 number(4,"ERROR ",collection_error);number(5,"STAGE ",collection_stage);
 s760_console_line(6,"POWER OFF AFTER GOTEK STOP");s760_console_line(7,"RETURN IMAGE FOR LOG");
 collection_phase=5;return;
early:collection_log_error=e;s760_console_line(3,"STOPPED SAVE UNCONFIRMED");number(4,"IO ",e);number(5,"TEST ",collection_error);number(6,"STAGE ",collection_stage);collection_phase=9;
}
