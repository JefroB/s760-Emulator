/* Task25 extension. Only the authored floppy scratch area and the operator's
 * disposable SCSI ID5 are written. Each sector is restored and checked. */
#include <s760/console.h>
#include <s760/media.h>
#include <string.h>
#include "journal.h"
void line(unsigned,const char *),screen(const char *),input(s760_panel_state *,s760_pointer_state *);
unsigned observe(const char *);
void start(unsigned,unsigned),save(unsigned,unsigned,const unsigned char *,unsigned);
extern volatile unsigned suite_step,suite_ui;
volatile unsigned systems_stage,systems_progress;
static unsigned short result_words[224],original[256],data_words[1024],check_words[256];
static unsigned short inquiry[18],capacity[4];
static unsigned short wave_saved[26];
#define R result_words
#define B ((unsigned char *)data_words)
#define C ((unsigned char *)check_words)
int __s760_floppy_block_wait(s760_media,unsigned,unsigned,void *,unsigned,unsigned);
static void begin(unsigned test,const char *title){
 memset(R,0,sizeof(result_words));R[0]=1;start(test,1);screen(title);systems_progress=0;
}
static void end(unsigned bytes){save(R[2]?DIAG_FAIL:DIAG_PASS,DIAG_NONE,(unsigned char *)R,bytes);}
static uint32_t crc(const void *p,unsigned n){
 uint32_t v=0xffffffffUL;const unsigned char *b=p;
 for(unsigned i=0;i<n;++i){v^=b[i];for(unsigned j=0;j<8;++j)v=(v>>1)^((v&1)?0xedb88320UL:0);}
 return v^0xffffffffUL;
}
static void record32(unsigned i,uint32_t n){R[i]=(unsigned)n;R[i+1]=(unsigned)(n>>16);}
static uint32_t be32(const unsigned char *b){return ((uint32_t)b[0]<<24)|((uint32_t)b[1]<<16)|((uint32_t)b[2]<<8)|b[3];}
static void pattern(unsigned seed,unsigned n){for(unsigned i=0;i<n;++i)B[i]=(unsigned char)(i*37U+(i>>8)*19U+seed);}
static int same(unsigned n){return memcmp(B,C,n)?S760_IO:0;}
static void panel(void){
 static const char *names[16]={"PRESS COMMAND","PRESS S1 DECREMENT","PRESS S2 INCREMENT","PRESS RIGHT","PRESS VALUE KNOB",
  "PRESS MODE","PRESS EXIT","PRESS UP","PRESS F1","PRESS F3","PRESS LEFT","PRESS F2","PRESS SHIFT","PRESS DOWN",
  "TURN VALUE CLOCKWISE","TURN VALUE ANTICLOCKWISE"};
 static const unsigned char rows[14]={0,0,0,0,0,1,1,1,2,2,2,3,3,3},bits[14]={1,2,4,8,16,1,2,4,1,2,4,1,2,4};
 begin(150,"PANEL AND VALUE TEST");line(6,"GB6 TWO SKIPS THIS TEST");
 for(unsigned k=0;k<16;++k){
  suite_step=k+1;line(1,names[k]);unsigned armed=0;int total=0;
  for(;;){s760_panel_state p;s760_pointer_state q;input(&p,&q);unsigned keys=p.rows[0]|p.rows[1]|p.rows[2]|p.rows[3];
   if(q.buttons&2){save(DIAG_NOT_TESTED,DIAG_NOT_TESTED,(unsigned char *)R,80);return;}
   if(!keys&&!q.buttons)armed=1;if(!armed)continue;
   if(k<14){if(!(p.rows[rows[k]]&bits[k]))continue;
    unsigned wrong=0;for(unsigned j=0;j<4;++j)if(p.rows[j]!=(j==rows[k]?bits[k]:0))wrong=1;
    if(wrong){R[2]=S760_IO;end(80);return;}
    R[8+k]=(rows[k]<<8)|p.rows[rows[k]];
    do{input(&p,&q);keys=p.rows[0]|p.rows[1]|p.rows[2]|p.rows[3];}while(keys||q.buttons);
    break;
   }else{int d=k==14?p.value:-p.value;if(d>0)total+=d;else if(d<0)total=0;
    if(total>=3){R[8+k]=total;break;}
   }
  }
  R[4]=k+1;
 }
 R[1]=1;end(80);
}
static int floppy(s760_media h,unsigned write,unsigned lba,void *p){
 if(lba<2848||lba>=2880)return S760_INVALID;
 return __s760_floppy_block_wait(h,write,lba,p,30000,64);
}
static void floppy_scratch(s760_media h){
 begin(151,"FLOPPY SCRATCH TEST");line(2,"32 SECTORS TWO PATTERNS");line(3,"WAIT KEEP DISK SELECTED");
 for(unsigned lba=2848;lba<2880;++lba){
  systems_progress=lba;R[1]=1;R[5]=lba;
  int e=floppy(h,0,lba,original);if(e){R[2]=e;break;}
  for(unsigned pass=0;pass<2;++pass){
   pattern(lba+pass*113U,512);R[1]=2;
   e=floppy(h,1,lba,B);if(e)break;++R[6];
   R[1]=3;e=floppy(h,0,lba,C);if(e)break;
   if((e=same(512)))break;++R[7];
   if(pass==1)record32(16+(lba-2848)*2,crc(C,512));
  }
  /* Even a failed pattern write is restored from the saved sector. */
  R[2]=e;R[1]=4;int restore=floppy(h,1,lba,original);
  if(!restore)restore=floppy(h,0,lba,C);
  if(!restore&&memcmp(original,C,512))restore=S760_IO;
  if(restore){R[3]=restore;if(!R[2])R[2]=restore;break;}
  ++R[4];if(R[2])break;
 }
 if(!R[2])R[1]=5;end(160);
}
static uint32_t address(unsigned i){return i==0?0:i==25?0xffffffUL:1UL<<(i-1);}
static void wave(s760_media h){
 begin(152,"32MB RAM ADDRESS TEST");line(2,"26 ADDRESS LINE PROBES");line(3,"SAVE WRITE CHECK RESTORE");
 unsigned count=0;int e=0;R[1]=1;
 for(unsigned i=0;i<26;++i){e=s760_wave_transfer(h,0,address(i),wave_saved+i,2,30000);if(e)break;++count;}
 R[4]=count;if(e){R[2]=e;end(184);return;}
 R[1]=2;
 for(unsigned i=0;i<26;++i){data_words[0]=0x51a7U^(i*0x1021U);e=s760_wave_transfer(h,1,address(i),data_words,2,30000);if(e)break;++R[5];}
 R[2]=e;R[1]=3;
 if(!e)for(unsigned i=0;i<26;++i){e=s760_wave_transfer(h,0,address(i),check_words,2,30000);if(e){R[2]=e;break;}
  R[12+i]=check_words[0];if(check_words[0]!=(unsigned)(0x51a7U^(i*0x1021U))){if(!R[2])R[6]=i;R[2]=S760_IO;}
  ++R[7];
 }
 /* Restore every location even if a previous operation failed. Read all again:
  * an aliased restore is not accepted simply because its final write returned. */
 R[1]=4;for(unsigned i=0;i<26;++i){e=s760_wave_transfer(h,1,address(i),wave_saved+i,2,30000);if(e&&!R[3])R[3]=e;}
 for(unsigned i=0;i<26;++i){e=s760_wave_transfer(h,0,address(i),check_words,2,30000);
  if(!e&&check_words[0]!=wave_saved[i])e=S760_IO;
  if(e&&!R[3])R[3]=e;else if(!e)++R[8];R[40+i]=wave_saved[i];R[66+i]=check_words[0];
 }
 if(R[3]&&!R[2])R[2]=R[3];if(!R[2])R[1]=5;end(184);
}
extern volatile unsigned __s760_scsi_stage,__s760_scsi_bytes,__s760_scsi_status,__s760_scsi_message;
extern volatile unsigned __s760_scsi_psns,__s760_scsi_ssts,__s760_scsi_ints,__s760_scsi_serr;
extern volatile unsigned __s760_scsi_tch,__s760_scsi_tcm,__s760_scsi_tcl;
static void scsi_snapshot(void){
 R[104]=__s760_scsi_stage;R[105]=__s760_scsi_bytes;R[106]=__s760_scsi_status;R[107]=__s760_scsi_message;
 R[108]=__s760_scsi_psns;R[109]=__s760_scsi_ssts;R[110]=__s760_scsi_ints;R[111]=__s760_scsi_serr;
 R[112]=__s760_scsi_tch;R[113]=__s760_scsi_tcm;R[114]=__s760_scsi_tcl;
}
static void scsi(s760_media h,unsigned id){
 unsigned attempt=0;
again:
 memset(R,0,sizeof(result_words));R[0]=2;start(153+id,++attempt);
 screen("SCSI DISCOVERY AND READ");R[4]=id;systems_progress=id;
 memset(inquiry,0,36);memset(capacity,0,8);
 int e=s760_scsi_info(h,id,inquiry,capacity,30000);R[1]=1;R[5]=e;
 memcpy(R+16,inquiry,36);memcpy(R+34,capacity,8);
 if(e){scsi_snapshot();R[2]=e==S760_NO_DEVICE?0:e;
  if(e==S760_NO_DEVICE&&id==5)save(DIAG_NOT_TESTED,DIAG_NONE,(unsigned char *)R,232);else end(232);return;}
 unsigned type=((unsigned char *)inquiry)[0]&31;uint32_t last=be32((unsigned char *)capacity),size=be32((unsigned char *)capacity+4);
 R[6]=type;record32(8,last);record32(10,size);
 if((type!=0&&type!=5)||(size!=512&&size!=2048)){save(DIAG_NOT_TESTED,DIAG_NONE,(unsigned char *)R,232);return;}
 R[1]=2;e=s760_scsi_block(h,0,id,0,B,(unsigned)size,30000);
 uint32_t first_crc=crc(B,(unsigned)size);memcpy(R+40,B,64);
 if(!e)e=s760_scsi_block(h,0,id,0,B,(unsigned)size,30000);
 if(!e&&(first_crc!=crc(B,(unsigned)size)||memcmp(R+40,B,64)))e=S760_IO;
 if(e){scsi_snapshot();R[2]=e;end(232);return;}
 R[7]=1;record32(12,crc(B,(unsigned)size));
 if(id!=5){R[1]=5;end(232);return;}
 screen("SCSI ID5 SCRATCH WRITE");line(2,"ONLY ID5 WILL BE WRITTEN");
 unsigned answer=observe("PASS IF ID5 IS DISPOSABLE");suite_ui=0;
 if(answer!=DIAG_PASS){save(DIAG_NOT_TESTED,answer,(unsigned char *)R,232);if(answer==DIAG_RETRY)goto again;return;}
 if(type!=0||size!=512||last<64){R[2]=S760_INVALID;end(232);return;}
 for(unsigned i=0;i<4;++i){uint32_t lba=i==0?8:i==1?31:i==2?32:last;
  R[1]=3;record32(14,lba);e=s760_scsi_block(h,0,5,lba,original,512,30000);if(e){scsi_snapshot();R[2]=e;break;}
  record32(72+i*8,crc(original,512));pattern(29+i*53,512);
  e=s760_scsi_block(h,1,5,lba,B,512,30000);
  if(!e)e=s760_scsi_block(h,0,5,lba,C,512,30000);
  if(!e)e=same(512);
  record32(74+i*8,crc(C,512));R[76+i*8]=e;R[2]=e;if(e)scsi_snapshot();
  int restore=s760_scsi_block(h,1,5,lba,original,512,30000);
  if(!restore)restore=s760_scsi_block(h,0,5,lba,C,512,30000);
  if(!restore&&memcmp(C,original,512))restore=S760_IO;
  R[77+i*8]=restore;record32(78+i*8,crc(C,512));
  if(restore){if(!e)scsi_snapshot();R[3]=restore;if(!R[2])R[2]=restore;break;}
  ++R[38];if(e)break;++R[39];
 }
 if(!R[2]){R[1]=5;scsi_snapshot();}end(232);
}
void systems_run(s760_media h){
 systems_stage=1;panel();systems_stage=2;floppy_scratch(h);
 systems_stage=3;wave(h);systems_stage=4;
 for(unsigned id=0;id<7;++id)scsi(h,id);
 systems_stage=5;
}
