#include "journal.h"
#include <string.h>
/* Diagnostic-only extended transfer wait; public BSP tick semantics unchanged. */
int __s760_floppy_block_wait(s760_media,unsigned,unsigned,void *,unsigned,unsigned);
static unsigned short buffer_words[256],verify_words[256];
static unsigned char identity[16];
static s760_media device;
static unsigned cursor,active_test,active_attempt,ready;
static uint32_t run_id;
volatile unsigned diag_log_stage,diag_log_lba;
volatile unsigned diag_log_reads;
#define B ((unsigned char *)buffer_words)
#define V ((unsigned char *)verify_words)
static unsigned get16(unsigned p){return B[p]|((unsigned)B[p+1]<<8);}
static uint32_t get32(unsigned p){return (uint32_t)get16(p)|((uint32_t)get16(p+2)<<16);}
static void put16(unsigned p,unsigned v){B[p]=v;B[p+1]=v>>8;}
static void put32(unsigned p,uint32_t v){put16(p,(unsigned)v);put16(p+2,(unsigned)(v>>16));}
static uint32_t crc(void){
 uint32_t c=0xffffffffUL;
 for(unsigned i=0;i<508;++i){c^=B[i];for(unsigned j=0;j<8;++j)c=(c>>1)^((c&1)?0xedb88320UL:0);}
 return c^0xffffffffUL;
}
static int read_sector(unsigned lba){diag_log_lba=lba;++diag_log_reads;return __s760_floppy_block_wait(device,0,lba,B,30000,64);}
static unsigned blank(unsigned start,unsigned end){for(unsigned i=start;i<end;++i)if(B[i])return 0;return 1;}
unsigned long diag_run(void){return run_id;}
static int open_log(s760_media media,const unsigned char *build_id,unsigned strict){
 int e;unsigned gap=0;uint32_t maximum=0;
 ready=0;active_test=0;run_id=0;device=media;diag_log_reads=0;
 if(!build_id)return S760_INVALID;
 memcpy(identity,build_id,16);
 diag_log_stage=1;
 if((e=read_sector(2052)))return e;
 diag_log_stage=2;
 if(memcmp(B,"S76DIAG1",8)||get16(8)!=1||get16(10)!=18||get16(12)!=2053||get16(14)!=2848||get16(16)!=2848||get16(18)!=2880||memcmp(B+20,identity,16)||!blank(68,508)||get32(508)!=crc())return DIAG_FORMAT;
 cursor=2848;
 for(unsigned lba=2053;lba<2848;++lba){
  diag_log_stage=3;
  if((e=read_sector(lba)))return e;
  if(blank(0,512)){if(!gap)cursor=lba;gap=1;if(!strict)break;continue;}
  diag_log_stage=4;
  if(gap||memcmp(B,"S76LOG1",8)||get32(8)!=(uint32_t)(lba-2052)||!get32(12)||!get16(16)||!get16(18)||B[20]<1||B[20]>2||B[21]>4||B[22]>4||B[23]!=1||get16(24)>466||memcmp(B+26,identity,16)||!blank(42+get16(24),508)||get32(508)!=crc())return DIAG_FORMAT;
  if(get32(12)>maximum)maximum=get32(12);
 }
 if(maximum==0xffffffffUL)return DIAG_FULL;
 run_id=maximum+1;ready=1;return 0;
}
/* The fast path validates the contiguous used prefix. Unused destinations are
 * validated immediately before use, so hidden/noncontiguous evidence is never
 * overwritten. PC extraction retains full-tail gap detection. The strict
 * reader is available for explicit whole-journal integrity diagnostics. */
int diag_open(s760_media media,const unsigned char *build_id){return open_log(media,build_id,0);}
int diag_open_checked(s760_media media,const unsigned char *build_id){return open_log(media,build_id,1);}
int diag_next_run(void){
 if(!ready||active_test)return DIAG_STATE;
 if(run_id==0xffffffffUL||cursor>2846)return DIAG_FULL;
 ++run_id;return 0;
}
static int append(unsigned phase,unsigned automatic,unsigned operator_answer,const unsigned char *payload,unsigned size){
 int e;
 if(!ready)return DIAG_STATE;
 if(cursor>=2848)return DIAG_FULL;
 if(size>466||(!payload&&size)||automatic>4||operator_answer>4)return S760_INVALID;
 /* Check the destination is still empty before writing. Never overwrite evidence. */
 diag_log_stage=5;
 if((e=read_sector(cursor))){ready=0;return e;}
 if(!blank(0,512)){ready=0;return DIAG_FORMAT;}
 memcpy(B,"S76LOG1",8);put32(8,(uint32_t)(cursor-2052));put32(12,run_id);
 put16(16,active_test);put16(18,active_attempt);B[20]=phase;B[21]=automatic;B[22]=operator_answer;B[23]=1;
 put16(24,size);memcpy(B+26,identity,16);if(size)memcpy(B+42,payload,size);put32(508,crc());
 memcpy(V,B,512);
 /* A failed/partial write poisons this session; do not retry into the same slot. */
 diag_log_stage=6;
 if((e=__s760_floppy_block_wait(device,1,cursor,B,30000,64))){ready=0;return e;}
 diag_log_stage=7;
 if((e=read_sector(cursor))){ready=0;return e;}
 diag_log_stage=8;
 if(memcmp(B,V,512)){ready=0;return S760_IO;}
 ++cursor;return 0;
}
int diag_start(unsigned test,unsigned attempt){
 int e;if(!ready||active_test)return DIAG_STATE;
 if(!test||!attempt)return S760_INVALID;
 /* Reserve room for completion before a test begins. */
 if(cursor>2846)return DIAG_FULL;
 /* Validate the completion slot too, before committing a begin record. */
 diag_log_stage=5;
 if((e=read_sector(cursor+1))){ready=0;return e;}
 if(!blank(0,512)){ready=0;return DIAG_FORMAT;}
 active_test=test;active_attempt=attempt;
 e=append(1,0,0,0,0);if(e)active_test=0;return e;
}
int diag_complete(unsigned automatic,unsigned operator_answer,const unsigned char *payload,unsigned size){
 int e;if(!active_test)return DIAG_STATE;
 e=append(2,automatic,operator_answer,payload,size);if(!e)active_test=0;return e;
}
