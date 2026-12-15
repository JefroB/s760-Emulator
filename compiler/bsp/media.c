#include <s760/media.h>
#include <s760/runtime.h>
#include <s760/startup.h>
#if __has_include("collections_profile.h")
#include "collections_profile.h"
#endif
#ifndef S760_STOCK_COLLECTIONS
#define S760_STOCK_COLLECTIONS 0
#endif
/* Explicit board profiles override the packaged, project-authored default.
 * The default is self-contained and reads no original firmware resources. */
#if __has_include("audio_board_profile.h")
#include "audio_board_profile.h"
#define S760_BOARD_PROFILE 1
#elif __has_include("audio_default.inc")
#include "audio_default.inc"
#define S760_BOARD_PROFILE 1
#endif
unsigned __s760_bsp_read(unsigned);
unsigned __s760_bsp_read16(unsigned);
void __s760_bsp_write(unsigned,unsigned);
void __s760_bsp_write16(unsigned,unsigned);
void __s760_fdc_settle(void);
int __s760_fdc_wait_tc(unsigned,unsigned);
static s760_media owner,serial;
static volatile unsigned busy;
static int memory(const void *,unsigned);
/* Collection browser policy; actual ImgDir must be configured separately. */
const s760_scsi_collection s760_scsi_default_collections[6]={
#if S760_STOCK_COLLECTIONS
 {1,0,"CD1"},{2,5,"CD2"},{3,5,"CD3"},{4,5,"CD4"},{5,5,"CD5"},{6,5,"CD6"}
#else
 {1,0,"HD10"},{2,5,"CD20"},{3,5,"CD30"},{4,5,"CD40"},{5,5,"CD50"},{6,5,"CD60"}
#endif
};
int s760_scsi_collections_map_validate(const s760_scsi_collection *map,unsigned count){
 if(!count || count>7 || !memory(map,count*sizeof(*map)))return S760_INVALID;
 unsigned seen=0;
 for(unsigned i=0;i<count;++i){
  unsigned target=map[i].target,kind=map[i].kind;const char *p=map[i].directory;
  if(target>6 || (kind!=0 && kind!=5) || (seen&(1U<<target)))return S760_INVALID;
#if S760_STOCK_COLLECTIONS
  if(p[0]!='C' || p[1]!='D' || p[2]!='0'+target || p[3])return S760_INVALID;
#else
  if(p[0]!=(kind==0?'H':'C') || p[1]!='D' || p[2]!='0'+target || p[3]!='0' || p[4])return S760_INVALID;
#endif
  seen|=1U<<target;
 }
 return S760_OK;
}
/* Collection mount state: tokens never wrap or survive reset/close. */
static struct {s760_scsi_mount token;unsigned bytes,kind;uint32_t last;} mounts[7];
static s760_scsi_mount mount_serial;
static uint32_t browser_epoch=1;
static void mounts_invalidate(void){if(browser_epoch!=0xffffffffUL)++browser_epoch;for(unsigned i=0;i<7;++i)mounts[i].token=0;}
static unsigned spt,saved_mask,fdc_ready;
static unsigned wave_ready;
static unsigned audio_profile_ready;
/* Private observer telemetry, not application configuration. */
volatile unsigned __s760_wave_init_done,__s760_wave_word_active;
volatile unsigned __s760_wave_stage,__s760_wave_status;
volatile unsigned __s760_wave_gate_before,__s760_wave_gate_during,__s760_wave_gate_after;
int __s760_wave_init(void);
void __s760_wave_gate_begin(void);
void __s760_wave_gate_end(void);
int __s760_wave_word(unsigned,uint32_t,unsigned short *,unsigned);
int __s760_wave_words(unsigned,uint32_t,unsigned short *,unsigned,unsigned);
int __s760_scsi_data_pio(unsigned,unsigned char *,unsigned,unsigned);
int __s760_wave_dma(unsigned,uint32_t,unsigned,unsigned,unsigned,unsigned);
/* Read-only diagnostic telemetry; captured before failure cleanup resets FDC. */
volatile unsigned __s760_fdc_stage,__s760_fdc_msr,__s760_fdc_dma,__s760_fdc_status,__s760_fdc_initial_count,__s760_fdc_seek,__s760_fdc_recal;
volatile unsigned __s760_fdc_results[7],__s760_fdc_result_count;
volatile unsigned __s760_fdc_ic4,__s760_fdc_tc;
static uint32_t wave_limit;
static unsigned audio_active,capture_frames;
static uint32_t capture_left,capture_right;
static unsigned duplex_clock,duplex_clock_owned;
static unsigned recording_owned,playback_owned;
static unsigned audio_board_owned;
/* Private diagnostic snapshots: PORT1, PORT2, IC20 PA before/during/after.
 * Ownership is limited to P1.4/5, P2.0 and PA2/3. Other bits survive cleanup. */
volatile unsigned __s760_audio_board[9];
/* AUD5 evidence only: per side first/last/min/max u32, backward count; polls. */
volatile uint32_t __s760_audio_progress[10];
volatile unsigned __s760_audio_polls;
void __s760_audio_cal_delay(void);
void __s760_audio_parameter(unsigned,unsigned);
void __s760_audio_voice_start(unsigned);
void __s760_audio_position_set(unsigned,uint32_t);
uint32_t __s760_audio_position_get(unsigned);
void __s760_audio_clock(unsigned);
static unsigned rd(unsigned a){return __s760_bsp_read(a);}
static void wr(unsigned a,unsigned v){__s760_bsp_write(a,v);}
static void word(unsigned a,unsigned v){__s760_bsp_write16(a,v);}
static void board_snapshot(unsigned at){
 __s760_audio_board[at]=rd(15);__s760_audio_board[at+1]=rd(16);__s760_audio_board[at+2]=rd(0xf000);
}
static void board_begin(void){
 uint32_t irq=__s760_irq_save();board_snapshot(0);audio_board_owned=1;
 /* OS0166:A3DD/A411 and OS003B:6F90: mute, internal VCO, RAS access. */
 wr(15,rd(15)&~0x30);wr(0xf000,rd(0xf000)&~0x0c);__s760_irq_restore(irq);
}
static void adc_cal(unsigned high){
 uint32_t irq=__s760_irq_save();wr(16,(rd(16)&~1)|high);__s760_irq_restore(irq);
}
static void board_enable(void){
 uint32_t irq=__s760_irq_save();
 wr(15,rd(15)|0x10);wr(0xf000,rd(0xf000)|4);board_snapshot(3);__s760_irq_restore(irq);
}
static void board_end(void){
 uint32_t irq=__s760_irq_save();
 wr(15,(rd(15)&~0x30)|(__s760_audio_board[0]&0x30));
 wr(16,(rd(16)&~1)|(__s760_audio_board[1]&1));
 wr(0xf000,(rd(0xf000)&~0x0c)|(__s760_audio_board[2]&0x0c));
 board_snapshot(6);audio_board_owned=0;__s760_irq_restore(irq);
}
static int memory(const void *p,unsigned n){unsigned a=(unsigned)(uintptr_t)p;return a>=0x200 && a<0xc000 && !(a&1) && n<=0x4000-(a&0x3fff) && n<=0xc000-a;}
static int enter(s760_media h){
 uint32_t irq=__s760_irq_save();int e=0;
 if(!h || h!=owner)e=S760_BAD_HANDLE;else if(busy)e=S760_BUSY;else if(s760_irq_depth)e=S760_CONTEXT;else busy=1;
 __s760_irq_restore(irq);return e;
}
static int leave(int e){uint32_t irq=__s760_irq_save();busy=0;__s760_irq_restore(irq);return e;}
static void reset(void){fdc_ready=0;wr(0x11d,0);__s760_bsp_write16(0x118,0);wr(0xe000,0x36);wr(0xe402,0x40);wr(0xe402,0);wr(0xe400,7);wr(0xe408,0xff);}
static void stop(void){word(0xc002,0);word(0xc000,0);audio_active=0;
 if(playback_owned || recording_owned){word(0xd012,0);word(0xd010,0);playback_owned=0;}
 if(recording_owned){word(0xc004,0);
  word(0xc01c,0xdc09);word(0xc01e,0x70);recording_owned=0;
  /* Capture release disables global audio state. Reusing a media handle must
   * reacquire the wave engine and board profile just like a fresh session.
   * The journal/media handle remain open; no disk scan is needed here. */
  wave_ready=0;audio_profile_ready=0;}
 if(duplex_clock_owned){__s760_audio_clock(duplex_clock);duplex_clock_owned=0;}
 if(audio_board_owned)board_end();}
static void audio_profile(unsigned record){
 board_begin();
 duplex_clock=rd(0x0f)&0xc0;duplex_clock_owned=1;__s760_audio_clock(0);
 /* OS0166:A42C: low/delay/high/delay/low. Delays retain caller IRQ state. */
 if(record){adc_cal(0);__s760_audio_cal_delay();adc_cal(1);__s760_audio_cal_delay();adc_cal(0);}
 if(record){recording_owned=1;word(0xc004,3);word(0xc01c,0xe008);word(0xc01e,0x70);}
}
static int wait(unsigned address,unsigned mask,unsigned value,unsigned ticks){
 if((rd(address)&mask)==value)return 0;
 unsigned start=s760_timer_now(),budget=65535;
 do{if((rd(address)&mask)==value)return 0;}while(--budget && (unsigned)(s760_timer_now()-start)<ticks);
 return S760_TIMEOUT;
}
static void dma(void *p,unsigned n){
 unsigned a=(unsigned)(uintptr_t)p;uint32_t physical=((uint32_t)((volatile uint16_t *)0x108)[a>>14]<<10)+(a&0x3fff);
 __s760_bsp_write16(0x118,n);__s760_bsp_write16(0x11a,(unsigned)physical);wr(0x11c,physical>>16);
}
static int finished(unsigned ticks){
 unsigned start=s760_timer_now(),budget=65535;
 do{if(!__s760_bsp_read16(0x118))return 0;}while(--budget && (unsigned)(s760_timer_now()-start)<ticks);
 return S760_TIMEOUT;
}
int s760_media_open(unsigned sectors,uint32_t words,s760_media *out){
 if((sectors!=9 && sectors!=18) || !words || words>0x1000000UL || !memory(out,2))return S760_INVALID;
 if(s760_irq_depth)return S760_CONTEXT;if(owner)return S760_BUSY;if(serial==0x7fff)return S760_CAPACITY;
 uint32_t irq=__s760_irq_save();owner=0x8000|++serial;busy=1;spt=sectors;wave_limit=words;saved_mask=rd(0x115)&0x11;wr(0x115,rd(0x115)&~0x11);__s760_irq_restore(irq);
 wave_ready=0;audio_profile_ready=0;mounts_invalidate();reset();stop();*out=owner;return leave(0);
}
int s760_media_close(s760_media h){
 int e=enter(h);if(e)return e;mounts_invalidate();stop();reset();
 /* IC15 cleanup4CD6: stop motors and consume the auxiliary response. */
 wr(0xe000,0x0e);e=wait(0xe000,0xc0,0xc0,30000);
 if(!e){rd(0xe002);e=wait(0xe000,0xd0,0x80,30000);}
 uint32_t irq=__s760_irq_save();wr(0x115,(rd(0x115)&~0x11)|saved_mask);owner=0;busy=0;__s760_irq_restore(irq);return e;
}
int s760_media_reset(s760_media h){int e=enter(h);if(e)return e;mounts_invalidate();stop();reset();return leave(0);}
static int fifo(unsigned value,unsigned ticks){int e=wait(0xe000,0xc0,0x80,ticks);if(!e)wr(0xe002,value);return e;}
static int result(unsigned *value,unsigned ticks){int e=wait(0xe000,0xc0,0xc0,ticks);if(!e)*value=rd(0xe002);return e;}
/* Floppy seek/rotation can outlast one 16-bit timer interval. Accumulate
 * successive deltas; retain a finite poll cap if the hardware timer stalls.
 * This extended budget is local to floppy mechanics, not wave/audio DMA. */
static int floppy_wait(unsigned ticks,unsigned windows){
 int outcome=__s760_fdc_wait_tc(ticks,windows);
 return outcome==1?0:outcome; /* Early results still undergo strict checking. */
}
/* Only a matching drive0 completion can establish head position. */
static int seek_result(unsigned cylinder,unsigned ticks,unsigned windows,unsigned recal){
 unsigned previous=s760_timer_now(),status,pcn;uint32_t elapsed=0;int e;
 for(unsigned attempts=0;attempts<4096 && elapsed<(uint32_t)ticks*windows;++attempts){
  __s760_fdc_stage=recal?18:4;
  if((e=fifo(8,ticks)) || (e=result(&status,ticks)))return e;
  pcn=0;if(status!=0x80 && (e=result(&pcn,ticks)))return e;
  __s760_fdc_seek=status|(pcn<<8);if(recal)__s760_fdc_recal=__s760_fdc_seek;
  __s760_fdc_stage=recal?19:10;
  if((status&0xfb)==0x20 && pcn==cylinder)return 0;
  if((status&3)==0 && (status&0xc0)==0x40)return S760_IO;
  unsigned now=s760_timer_now();elapsed+=(unsigned)(now-previous);previous=now;
 }
 __s760_fdc_stage=recal?20:11;return S760_TIMEOUT;
}
int __s760_floppy_block_wait(s760_media h,unsigned write,unsigned lba,void *p,unsigned ticks,unsigned windows){
 __s760_fdc_stage=0;__s760_fdc_msr=0;__s760_fdc_dma=0;__s760_fdc_status=0;
 __s760_fdc_initial_count=0;__s760_fdc_seek=0;__s760_fdc_result_count=0;__s760_fdc_ic4=0;__s760_fdc_tc=0;
 for(unsigned i=0;i<7;++i)__s760_fdc_results[i]=0;
 if(write>1 || !ticks || ticks>32767 || !windows || windows>64 || !memory(p,512))return S760_INVALID;
 int e=enter(h);if(e)return e;if(lba>=160*spt)return leave(S760_INVALID);
 unsigned discard;
 if(!fdc_ready){
  __s760_fdc_stage=1;reset();__s760_fdc_recal=0;
  __s760_fdc_stage=13;
  if((e=fifo(3,ticks)) || (e=fifo(0xbf,ticks)) || (e=fifo(2,ticks)))goto fail;
  __s760_fdc_stage=1;wr(0xe000,spt==18?0x4b:0x0b);if((e=result(&discard,ticks)))goto fail;
  __s760_fdc_stage=14;wr(0xe000,0x4f);if((e=result(&discard,ticks)))goto fail;
 }
 __s760_fdc_stage=2;
 if((e=fifo(4,ticks)) || (e=fifo(0,ticks)) || (e=result(&discard,ticks)))goto fail;
 __s760_fdc_status=discard;
 if(!(discard&0x20)){e=S760_NO_DEVICE;goto fail;}if(write && (discard&0x40)){e=S760_READ_ONLY;goto fail;}
 if(!fdc_ready){
  __s760_fdc_stage=15;wr(0xe000,0x1e);if((e=result(&discard,ticks)))goto fail;
  if((e=wait(0xe000,0xd0,0x80,ticks)))goto fail;
  __s760_fdc_stage=16;__s760_fdc_settle();
  /* IC15 4A35 calls4C21: establish physical track0 before a target seek. */
  __s760_fdc_stage=17;if((e=fifo(7,ticks)) || (e=fifo(0,ticks)))goto fail;
  if((e=seek_result(0,ticks,windows,1)))goto fail;
  __s760_fdc_settle();fdc_ready=1;
 }
 unsigned track=lba/spt,cylinder=track/2,head=track&1,sector=lba%spt+1;
 __s760_fdc_stage=3;
 if((e=fifo(0x0f,ticks)) || (e=fifo(head<<2,ticks)) || (e=fifo(cylinder,ticks)))goto fail;
 if((e=seek_result(cylinder,ticks,windows,0)))goto fail;
 __s760_fdc_stage=5;dma(p,512);__s760_fdc_initial_count=__s760_bsp_read16(0x118);wr(0x11d,write?0xfa:0xd7);
 /* IC15 ROM4F1D..4F2E: read EOT is physical track limit, GPL54/DTL00.
  * DMA count still owns exactly512 bytes. Keep writes sector-bounded. */
 unsigned command[9]={write?0x45:0x46,head<<2,cylinder,head,sector,2,write?sector:spt,write?0x1b:0x54,write?0xff:0};
 for(unsigned i=0;i<9;++i)if((e=fifo(command[i],ticks)))goto fail;
 __s760_fdc_stage=6;if((e=floppy_wait(ticks,windows)))goto fail;
 __s760_fdc_stage=7;unsigned value;
 if((e=result(&value,ticks)))goto fail;
 __s760_fdc_results[0]=value;__s760_fdc_result_count=1;
 if(value==0x80){__s760_fdc_status=value;__s760_fdc_stage=12;e=S760_IO;goto fail;}
 for(unsigned i=1;i<7;++i){if((e=result(&value,ticks)))goto fail;__s760_fdc_results[i]=value;__s760_fdc_result_count=i+1;}
 __s760_fdc_status=__s760_fdc_results[0]|(__s760_fdc_results[1]<<8);__s760_fdc_stage=8;
 if((__s760_fdc_results[0]&0xc0) || __s760_fdc_results[1] || __s760_fdc_results[2])e=S760_IO;
 else if(__s760_bsp_read16(0x118))e=S760_SHORT;
fail:
 __s760_fdc_msr=rd(0xe000);__s760_fdc_dma=__s760_bsp_read16(0x118);__s760_fdc_ic4=rd(0x11d)|(rd(0x115)<<8);
 /* Reset invalidates calibration. Successful reads preserve controller state. */
 if(e)reset();else wr(0x11d,0);
 return leave(e);
}
int s760_floppy_block(s760_media h,unsigned write,unsigned lba,void *p,unsigned ticks){
 return __s760_floppy_block_wait(h,write,lba,p,ticks,1);
}
/* SPC protocol core: also compiled unchanged by the delayed-MMIO regression.
 * Uses manual TEMP (0xE416) + SET_ACK/RST_ACK (0xE4/0xC4) handshakes across
 * CDB, DATA, STATUS and MESSAGE_IN, matching the hardware-proven GB-6/SCSI
 * transport and avoiding autonomous 0x84 FIFO/CMD_COMPLETE phase-transition
 * stalls (BUG-313). */
volatile unsigned __s760_scsi_stage,__s760_scsi_bytes,__s760_scsi_status,__s760_scsi_message;
volatile unsigned __s760_scsi_psns,__s760_scsi_ssts,__s760_scsi_ints,__s760_scsi_serr;
volatile unsigned __s760_scsi_tch,__s760_scsi_tcm,__s760_scsi_tcl;
static int scsi_phase_wait(unsigned expected,unsigned ticks,unsigned windows){
 unsigned sense=rd(0xe40a);
 if((sense&0x87)==expected)return 0;
 unsigned previous=s760_timer_now();uint32_t elapsed=0;
 uint32_t budget=windows==1?65535UL:1048576UL;
 uint32_t limit=(uint32_t)ticks*windows;
 do{
  if((sense&0x87)==expected)return 0;
  if(rd(0xe408)&4)return S760_NO_DEVICE;
  if((sense&0x87)==0x83 && expected!=0x83)return S760_SHORT;
  unsigned now=s760_timer_now();elapsed+=(uint16_t)(now-previous);previous=now;
  sense=rd(0xe40a);
 }while(--budget && elapsed<limit);
 return (sense&0x87)==expected?0:S760_TIMEOUT;
}
static int phase(unsigned expected,unsigned ticks){return scsi_phase_wait(expected,ticks,1);}
static int scsi_target_phase(unsigned expected,unsigned ticks){
 /* A target can process media after CDB/data completion with BSY held but no
  * REQ. SYS2's BlueSCSI log shows ~50ms CD reopen vs a ~31ms local timeout.
  * Share the bounded 32-window selection allowance, accumulating 16-bit
  * timer deltas across wraps. Byte/ACK handshakes keep their short deadline. */
 return scsi_phase_wait(expected,ticks,32);
}
static int ack_byte(unsigned ticks){
 wr(0xe404,0xe4);
 int e=wait(0xe40a,0x80,0,ticks);
 wr(0xe404,0xc4);
 if(e)return e;
 return wait(0xe40a,0x40,0,ticks);
}
static int ack(unsigned expected,unsigned ticks){
 wr(0xe410,expected);
 return ack_byte(ticks);
}
static int scsi_select(unsigned ticks){
 /* IC15 233A..2366 programs 10:00:04, clears ATN then selects.
  * Selection needs its own multi-wrap mechanical/bus deadline. */
 unsigned previous=s760_timer_now();uint32_t elapsed=0;
 uint32_t limit=(uint32_t)ticks*32;
 for(uint32_t polls=0;polls<1048576UL && elapsed<limit;++polls){
  if(rd(0xe408)&4)return S760_NO_DEVICE;
  if((rd(0xe40a)&0x87)==0x82)return 0;
  unsigned now=s760_timer_now();elapsed+=(uint16_t)(now-previous);previous=now;
 }
 return S760_TIMEOUT;
}
static int scsi_command_locked(s760_media h,unsigned write,unsigned target,const unsigned char *cdb,unsigned cdb_size,void *p,unsigned bytes,unsigned ticks){
 int e=0;unsigned completed=0,status=0xff,message=0xff;
 __s760_scsi_stage=1;__s760_scsi_bytes=0;
 __s760_scsi_status=__s760_scsi_message=0xff;
 reset();wr(0xe406,0);wr(0xe410,0);
 wr(0xe416,(1U<<target)|0x80);wr(0xe418,0x10);wr(0xe41a,0);wr(0xe41c,4);
 wr(0xe404,0x40);wr(0xe404,0x24);
 if((e=scsi_select(ticks)))goto fail;wr(0xe408,0xff);
 __s760_scsi_stage=2;
 wr(0xe410,2);
 for(unsigned i=0;i<cdb_size;++i){if((e=phase(0x82,ticks)))goto fail;
  wr(0xe416,cdb[i]);if((e=ack_byte(ticks)))goto fail;}
 __s760_scsi_stage=3;
 /* TUR and Toolbox image selection have no DATA phase. Do not wait for a
  * data phase or reinterpret their GOOD status as SHORT. */
 if(!bytes){if((e=scsi_target_phase(0x83,ticks)))goto fail;goto status_phase;}
 {
  unsigned data_phase=write?0:1,expected_phase=0x80|data_phase;
  if((e=scsi_target_phase(expected_phase,ticks))){if(e==S760_SHORT)goto status_phase;goto fail;}
  wr(0xe410,data_phase);
  __s760_scsi_stage=4;
  /* The PIO helper owns the IRQ state for each call. A whole 512/2048-byte
   * data phase starves the MIDI UART on physical hardware, so return to
   * the caller's IRQ state every eight bytes while the target holds REQ.
   * Recheck the phase before every later chunk: the helper's first byte
   * assumes REQ is already asserted. */
  unsigned delivered=0;
  while(delivered<bytes){
   if(delivered){
    e=phase(expected_phase,ticks);
    if(e){if(e==S760_SHORT)goto status_phase;goto fail;}
   }
   unsigned chunk=bytes-delivered;
   if(chunk>8U)chunk=8U;
   __s760_scsi_bytes=0;
   e=__s760_scsi_data_pio(write,(unsigned char *)p+delivered,chunk,ticks);
   unsigned got=__s760_scsi_bytes;
   delivered+=got;
   __s760_scsi_bytes=delivered;
   if(e){if(e==S760_SHORT)goto status_phase;goto fail;}
   if(got!=chunk){e=S760_SHORT;goto status_phase;}
  }
 }
 __s760_scsi_stage=5;
 if((e=scsi_target_phase(0x83,ticks)))goto fail;
status_phase:
 __s760_scsi_stage=6;
 status=rd(0xe416);__s760_scsi_status=status;
 {int a=ack(3,ticks);if(a){e=a;goto fail;}}
 __s760_scsi_stage=7;
 {int a=phase(0x87,ticks);if(a){e=a;goto fail;}}
 message=rd(0xe416);__s760_scsi_message=message;
 {int a=ack(7,ticks);if(a){e=a;goto fail;}}
 __s760_scsi_stage=8;
 {int a=wait(0xe40a,0x58,0,ticks);if(a){e=a;goto fail;}}
 completed=1;if(status || message)e=S760_IO;
fail:
 __s760_scsi_psns=rd(0xe40a);__s760_scsi_ssts=rd(0xe40c);
 __s760_scsi_ints=rd(0xe408);__s760_scsi_serr=rd(0xe40e);
 __s760_scsi_tch=rd(0xe418);__s760_scsi_tcm=rd(0xe41a);__s760_scsi_tcl=rd(0xe41c);
 /* Chip reset alone cannot release a target still holding BSY. On an
  * incomplete transaction assert bus reset for >=100 TIMER1 ticks, then
  * restore the controller. No command or partial write is retried. */
 if(e && !completed && (rd(0xe40a)&0x18)){
  mounts_invalidate();
  wr(0xe404,0x10);unsigned start=s760_timer_now();
  for(unsigned n=0;n<65535 && (unsigned)(s760_timer_now()-start)<100;++n){}
  wr(0xe404,0);wait(0xe40a,0x18,0,ticks);
 }
 reset();return e;
}
static int scsi_command(s760_media h,unsigned write,unsigned target,const unsigned char *cdb,unsigned cdb_size,void *p,unsigned bytes,unsigned ticks){
 int e=enter(h);if(e)return e;
 e=scsi_command_locked(h,write,target,cdb,cdb_size,p,bytes,ticks);return leave(e);
}
int s760_scsi_block(s760_media h,unsigned write,unsigned target,uint32_t lba,void *p,unsigned bytes,unsigned ticks){
 if(write>1 || target>6 || (bytes!=512 && bytes!=2048) || !ticks || ticks>32767 || !memory(p,bytes))return S760_INVALID;
 unsigned char cdb[10]={write?0x2a:0x28,0,(unsigned)(lba>>24),(unsigned)(lba>>16),(unsigned)(lba>>8),(unsigned)lba,0,0,1,0};
 int e=enter(h);if(e)return e;
 if(write)mounts[target].token=0; /* raw writes bypass catalog ownership */
 e=scsi_command_locked(h,write,target,cdb,10,p,bytes,ticks);
 if(e)mounts[target].token=0;return leave(e);
}
int s760_scsi_raw(s760_media h,unsigned write,unsigned target,const uint8_t *cdb,unsigned cdb_size,void *p,unsigned bytes,unsigned ticks,unsigned *actual_bytes){
 if(write>1 || target>6 || !cdb || !cdb_size || cdb_size>12 || !ticks || ticks>32767)return S760_INVALID;
 if(bytes && !memory(p,bytes))return S760_INVALID;
 int e=enter(h);if(e)return e;
 e=scsi_command_locked(h,write,target,cdb,cdb_size,p,bytes,ticks);
 if(actual_bytes)*actual_bytes=__s760_scsi_bytes;
 return leave(e);
}
int s760_scsi_info(s760_media h,unsigned target,void *inquiry,void *capacity,unsigned ticks){
 if(target>6 || !ticks || ticks>32767 || !memory(inquiry,36) || !memory(capacity,8))return S760_INVALID;
 static const unsigned char identify[6]={0x12,0,0,0,36,0},size[10]={0x25,0,0,0,0,0,0,0,0,0};
 int e=scsi_command(h,0,target,identify,6,inquiry,36,ticks);if(e)return e;
 return scsi_command(h,0,target,size,10,capacity,8,ticks);
}
/* Official API0 identification. No private capability required. Caller holds
 * media ownership throughout vendor-page and capability transactions. */
#if S760_STOCK_COLLECTIONS
static int stock_collections_locked(s760_media h,unsigned target,unsigned ticks){
 uint16_t words[24]={0};unsigned char *p=(unsigned char *)words;
 static const unsigned char vendor[6]={0x1a,8,0x31,0,48,0};
 static const unsigned char caps[10]={0xd9,1,0,0,0,0,0,0,8,0};
 static const char signature[]="BlueSCSI is the BEST STOLEN FROM BLUESCSI";
 int e=scsi_command_locked(h,0,target,vendor,6,words,48,ticks);if(e)return e;
 if(p[0]!=47 || p[3] || p[4]!=0x31 || p[5]!=42)return S760_UNSUPPORTED;
 for(unsigned i=0;i<42;++i)if(p[6+i]!=(unsigned char)signature[i])return S760_UNSUPPORTED;
 e=scsi_command_locked(h,0,target,caps,10,words,8,ticks);if(e)return e;
 if(p[0]!=0)return S760_UNSUPPORTED;
 return S760_OK;
}
#endif
int s760_scsi_collections_probe(s760_media h,unsigned target,unsigned ticks){
 if(target>6 || !ticks || ticks>32767)return S760_INVALID;
#if S760_STOCK_COLLECTIONS
 int e=enter(h);if(e)return e;return leave(stock_collections_locked(h,target,ticks));
#else
 /* Word storage supplies the alignment required by the transport. */
 uint16_t words[4]={0,0,0,0};unsigned char *p=(unsigned char *)words;
 static const unsigned char cdb[10]={0xd9,1,0,0,0,0,0,0,8,0};
 int e=scsi_command(h,0,target,cdb,10,words,8,ticks);if(e)return e;
 if(p[0]!=0 || !(p[1]&8) || p[2]!='S' || p[3]!='7' || p[4]!='C' || p[5]!='D' || p[6]!=1 || p[7]!=0)return S760_UNSUPPORTED;
 return S760_OK;
#endif
}
int s760_scsi_collections_list(s760_media h,unsigned target,void *entries,unsigned capacity,unsigned *count,unsigned ticks){
 if(!count)return S760_INVALID;*count=0;
 if(target>6 || !ticks || ticks>32767 || !capacity || capacity>100 || !memory(entries,capacity*40))return S760_INVALID;
 int e=s760_scsi_collections_probe(h,target,ticks);if(e)return e;
 uint16_t n=0;
 static const unsigned char count_cdb[10]={0xda,0,0,0,0,0,0,0,0,0};
 static const unsigned char list_cdb[10]={0xd7,0,0,0,0,0,0,0,0,0};
 e=scsi_command(h,0,target,count_cdb,10,&n,1,ticks);if(e)return e;
 if(n>100)return S760_IO;if(n>capacity)return S760_CAPACITY;if(!n)return S760_OK;
 e=scsi_command(h,0,target,list_cdb,10,entries,n*40,ticks);if(e)return e;
 /* Reject malformed rows before publishing any usable count. Names are
  * display labels; only the byte index identifies an entry in this snapshot. */
 unsigned char *p=(unsigned char *)entries;
 for(unsigned i=0;i<n;++i,p+=40){
  if(p[0]!=i || p[1]!=1 || !p[2])return S760_IO;
  unsigned j;for(j=2;j<35 && p[j];++j){}if(j==35)return S760_IO;
 }
 *count=n;return S760_OK;
}
/* Collection selection and generation-checked block access. */
static uint32_t scsi_be32(const unsigned char *p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
int s760_scsi_collections_select(s760_media h,unsigned target,unsigned index,unsigned kind,s760_scsi_mount *out,unsigned ticks){
 if(!memory(out,2))return S760_INVALID;*out=0;
 if(target>6 || index>=100 || (kind!=0 && kind!=5) || !ticks || ticks>32767)return S760_INVALID;
 int e=enter(h);if(e)return e;
 if(mount_serial==0xffff)return leave(S760_CAPACITY);
 mounts[target].token=0;
 uint16_t words[18]={0};unsigned char *p=(unsigned char *)words;
 unsigned char cdb[10]={0xd9,1,0,0,0,0,0,0,8,0};
#if S760_STOCK_COLLECTIONS
 e=stock_collections_locked(h,target,ticks);if(e)return leave(e);
#else
 e=scsi_command_locked(h,0,target,cdb,10,words,8,ticks);if(e)return leave(e);
 if(p[0]!=0 || !(p[1]&8) || p[2]!='S' || p[3]!='7' || p[4]!='C' || p[5]!='D' || p[6]!=1 || p[7]!=0)return leave(S760_UNSUPPORTED);
#endif
 cdb[0]=0xda;cdb[1]=0;cdb[8]=0;
 e=scsi_command_locked(h,0,target,cdb,10,words,1,ticks);if(e)return leave(e);
 if(p[0]>100)return leave(S760_IO);if(index>=p[0])return leave(S760_INVALID);
 cdb[0]=0xd8;cdb[1]=index;
 e=scsi_command_locked(h,0,target,cdb,10,0,0,ticks);if(e)return leave(e);
 /* A bounded number of readiness checks handles the switcher's ejected
  * interval and UNIT ATTENTION. Never retry the selection or a write. */
 static const unsigned char tur[6]={0,0,0,0,0,0},sense[6]={3,0,0,0,18,0};
 unsigned attempt;
 for(attempt=0;attempt<8;++attempt){
  e=scsi_command_locked(h,0,target,tur,6,0,0,ticks);if(!e)break;
  if(e!=S760_IO || __s760_scsi_status!=2 || __s760_scsi_message!=0)return leave(e);
  e=scsi_command_locked(h,0,target,sense,6,words,18,ticks);if(e)return leave(e);
  if((p[0]&0x7f)!=0x70 && (p[0]&0x7f)!=0x71)return leave(S760_IO);
  if(p[7]<6 || ((p[2]&15)!=2 && (p[2]&15)!=6))return leave(S760_IO);
 }
 if(attempt==8)return leave(S760_NOT_READY);
 static const unsigned char inquiry[6]={0x12,0,0,0,36,0},capacity[10]={0x25,0,0,0,0,0,0,0,0,0};
 e=scsi_command_locked(h,0,target,inquiry,6,words,36,ticks);if(e)return leave(e);
 if(p[0]!=kind)return leave(S760_UNSUPPORTED);
 e=scsi_command_locked(h,0,target,capacity,10,words,8,ticks);if(e)return leave(e);
 uint32_t last=scsi_be32(p),bytes=scsi_be32(p+4);
 if(last==0xffffffffUL || bytes!=(kind==5?2048UL:512UL))return leave(S760_UNSUPPORTED);
 mounts[target].last=last;mounts[target].bytes=(unsigned)bytes;mounts[target].kind=kind;
 mounts[target].token=++mount_serial;*out=mount_serial;return leave(S760_OK);
}
int s760_scsi_mounted_block(s760_media h,s760_scsi_mount mount,unsigned write,uint32_t lba,void *p,unsigned bytes,unsigned ticks){
 if(write>1 || !ticks || ticks>32767 || (bytes!=512 && bytes!=2048) || !memory(p,bytes))return S760_INVALID;
 int e=enter(h);if(e)return e;unsigned target;
 for(target=0;target<7;++target)if(mount && mounts[target].token==mount)break;
 if(target==7)return leave(S760_BAD_HANDLE);
 if(write && mounts[target].kind==5)return leave(S760_READ_ONLY);
 if(bytes!=mounts[target].bytes || lba>mounts[target].last)return leave(S760_INVALID);
 unsigned char cdb[10]={write?0x2a:0x28,0,(unsigned)(lba>>24),(unsigned)(lba>>16),(unsigned)(lba>>8),(unsigned)lba,0,0,1,0};
 e=scsi_command_locked(h,write,target,cdb,10,p,bytes,ticks);
 if(e)mounts[target].token=0;return leave(e);
}
int s760_wave_transfer(s760_media h,unsigned to_wave,uint32_t address,void *p,unsigned bytes,unsigned ticks){
 if(to_wave>1 || !bytes || (bytes&1) || bytes>2048 || !ticks || ticks>32767 || !memory(p,bytes))return S760_INVALID;
 int e=enter(h);if(e)return e;if(audio_active)return leave(S760_BUSY);if(address>=wave_limit || bytes/2>wave_limit-address)return leave(S760_INVALID);
 /* First valid foreground transfer owns initialization. Invalid requests and
  * active playback/capture must never reset the voice/parameter engine. */
 if(!wave_ready){e=__s760_wave_init();if(e)return leave(e);wave_ready=1;}
 __s760_wave_gate_begin();
 e=__s760_wave_words(to_wave,address,(unsigned short *)p,bytes/2,ticks);
 /* Release PA3 on success AND timeout. Partial writes are never retried. */
 __s760_wave_gate_end();return leave(e);
}
int s760_wave_transfer_live(s760_media h,unsigned to_wave,uint32_t address,void *p,unsigned bytes,unsigned ticks){
 if(to_wave>1 || !bytes || (bytes&1) || bytes>64 || !ticks || ticks>32767 || !memory(p,bytes))return S760_INVALID;
 int e=enter(h);if(e)return e;if(!wave_ready || !audio_active)return leave(S760_NOT_READY);
 if(address>=wave_limit || bytes/2>wave_limit-address)return leave(S760_INVALID);
 e=__s760_wave_words(to_wave,address,(unsigned short *)p,bytes/2,ticks);
 return leave(e);
}
int s760_wave_transfer_dma_experimental(s760_media h,unsigned to_wave,uint32_t address,void *p,unsigned bytes,unsigned ticks){
 if(to_wave>1 || !bytes || (bytes&1) || bytes>2048 || !ticks || ticks>32767 || !memory(p,bytes))return S760_INVALID;
 int e=enter(h);if(e)return e;if(audio_active)return leave(S760_BUSY);if(address>=wave_limit || bytes/2>wave_limit-address)return leave(S760_INVALID);
 /* Experimental DMA must acquire the same initialized wave/RAS ownership as
  * PIO. Program complete address words, then release the shared DMA channel
  * before restoring RAS. Physical completion/recovery remain unqualified. */
 if(!wave_ready){e=__s760_wave_init();if(e)return leave(e);wave_ready=1;}
 unsigned a=(unsigned)(uintptr_t)p;
 uint32_t physical=((uint32_t)((volatile uint16_t *)0x108)[a>>14]<<10)+(a&0x3fff);
 __s760_wave_gate_begin();
 e=__s760_wave_dma(to_wave,address,(unsigned)physical,(unsigned)(physical>>16),bytes,ticks);
 __s760_wave_gate_end();return leave(e);
}
/* Bounded filter-Off/amplitude sequence observed in original OS note startup.
 * This does not install or qualify an IC30 mixer program. See BUG-289. */
static void playback_channel(unsigned channel){
#ifdef S760_BOARD_PROFILE
 __s760_board_audio_note(channel);return;
#endif
 word(0xd040,channel);
 word(0xd032,0);word(0xd030,0x8000);
 word(0xd00a,0);word(0xd008,0x0fff);
 word(0xd026,0);word(0xd024,0);
 word(0xd036,0);word(0xd034,0xfc7a);
 word(0xd026,0);word(0xd024,0x7c7a);
 word(0xd00a,0);word(0xd008,0x0fff);
 word(0xd032,0);word(0xd030,0xbfff);
 word(0xd036,0);word(0xd034,0x7c7a);
}
static void playback_enable(unsigned mask){
 playback_owned=1;word(0xd012,mask);word(0xd010,0);
}
static void playback_initialize(void){
#ifdef S760_BOARD_PROFILE
 if(!audio_profile_ready){__s760_board_audio_initial();audio_profile_ready=1;}
#endif
}
static void voice(unsigned slot,uint32_t start,unsigned frames,unsigned mode){
 uint32_t last=start+frames-1,end=start+frames,position=(start<<3)|((uint32_t)mode<<28);
 /* OS0074:667B/66FA/6790: record bounds are preceding lower word,
  * inclusive final word, then a compare one word before that final word.
  * Physical BND1/BND2 confirm that the former exclusive-end formula wrote
  * one word outside each requested buffer. Playback endpoints are separate. */
 uint32_t lower=mode==8?start-1:start;
 if(mode==8){--end;--last;}
 unsigned values[8]={(unsigned)last,(unsigned)(last>>16),0x4000,(unsigned)(lower<<8),(unsigned)(lower>>8),(unsigned)(end<<8),(unsigned)(end>>8),0};
 unsigned base=0xc400+slot*16;
 if(mode==8){
  static const unsigned order[7]={3,4,5,6,2,0,1};
  __s760_audio_parameter(base,0xffff);__s760_audio_parameter(base+2,0xff);
  for(unsigned i=0;i<7;++i)__s760_audio_parameter(base+order[i]*2,values[order[i]]);
 }else for(unsigned i=0;i<8;++i)__s760_audio_parameter(base+i*2,values[i]);
 __s760_audio_position_set(slot,position);
 /* OS002D:9ADD..9AED; physical PLY2 requires this auxiliary start value. */
 if(mode==4)__s760_audio_voice_start(slot);
}
static int audio(s760_media h,uint32_t left,uint32_t right,unsigned frames,unsigned mode){
 if(!frames || frames>2048 || (mode==8 && (!left || !right)))return S760_INVALID;int e=enter(h);if(e)return e;
 if(audio_active)return leave(S760_BUSY);
 if(left>=wave_limit || right>=wave_limit || frames>wave_limit-left || frames>wave_limit-right || (left<right+frames && right<left+frames))return leave(S760_INVALID);
 if(!wave_ready){e=__s760_wave_init();if(e)return leave(e);wave_ready=1;}
 stop();audio_profile(mode==8);playback_initialize();voice(4,left,frames,mode);voice(20,right,frames,mode);
 if(mode==4){playback_channel(0);playback_channel(12);}
#ifdef S760_AUTHORED_MIXER
 __s760_board_audio_gains(0,0x7ff,0);__s760_board_audio_gains(12,0,0x7ff);
#else
 word(0xdc00,0x7ff);word(0xdc06,0x225);word(0xdc00,0);word(0xdc06,0x226);
 word(0xdc00,0);word(0xdc06,0x2a3);word(0xdc00,0x7ff);word(0xdc06,0x2a4);
#endif
 capture_left=left;capture_right=right;capture_frames=frames;audio_active=mode;
 if(mode==4)playback_enable(0x1001);
 board_enable();word(0xc002,0x10);word(0xc000,0x10);return leave(0);
}
int s760_audio_play(s760_media h,uint32_t left,uint32_t right,unsigned frames){return audio(h,left,right,frames,4);}
int s760_audio_capture(s760_media h,uint32_t left,uint32_t right,unsigned frames){return audio(h,left,right,frames,8);}
int s760_audio_duplex(s760_media h,uint32_t play_left,uint32_t play_right,unsigned play_frames,uint32_t record_left,uint32_t record_right,unsigned record_frames){
 if(!play_frames || play_frames>2048 || !record_frames || record_frames>2048 || !record_left || !record_right)return S760_INVALID;
 int e=enter(h);if(e)return e;if(audio_active)return leave(S760_BUSY);
 uint32_t starts[4]={play_left,play_right,record_left,record_right};
 unsigned sizes[4]={play_frames,play_frames,record_frames,record_frames};
 for(unsigned i=0;i<4;++i){
  if(starts[i]>=wave_limit || sizes[i]>wave_limit-starts[i])return leave(S760_INVALID);
  for(unsigned j=0;j<i;++j)if(starts[i]<starts[j]+sizes[j] && starts[j]<starts[i]+sizes[i])return leave(S760_INVALID);
 }
 /* PIO initialization must precede audio arming, never reset an active engine. */
 if(!wave_ready){e=__s760_wave_init();if(e)return leave(e);wave_ready=1;}
 stop();audio_profile(1);playback_initialize();
 /* ADC keeps OS-observed slots4/20. Playback owns slots5/21, channels1/13.
  * Exact DC06 tags follow the firmware table (not a linear channel stride). */
 voice(5,play_left,play_frames,4);voice(21,play_right,play_frames,4);
 voice(4,record_left,record_frames,8);voice(20,record_right,record_frames,8);
 playback_channel(1);playback_channel(13);
#ifdef S760_AUTHORED_MIXER
 __s760_board_audio_gains(1,0x7ff,0);__s760_board_audio_gains(13,0,0x7ff);
#else
 word(0xdc00,0x7ff);word(0xdc06,0x22e);word(0xdc00,0);word(0xdc06,0x22f);
 word(0xdc00,0);word(0xdc06,0x2ac);word(0xdc00,0x7ff);word(0xdc06,0x2ad);
#endif
 capture_left=record_left;capture_right=record_right;capture_frames=record_frames;audio_active=12;
 playback_enable(0x2002);
 board_enable();word(0xc002,0x30);word(0xc000,0x30);return leave(0);
}
int s760_audio_wait(s760_media h,unsigned ticks,unsigned *frames){
 if(!memory(frames,2) || !ticks || ticks>32767)return S760_INVALID;
 int e=enter(h);if(e)return e;if(audio_active!=8 && audio_active!=12)return leave(S760_NOT_READY);
 unsigned start=s760_timer_now(),count=0,budget=65535;
 uint32_t previous[2]={capture_left,capture_right},completed[2]={0,0};
 unsigned invalid_position=0;
 __s760_audio_polls=0;
 for(unsigned i=0;i<10;++i)__s760_audio_progress[i]=0;
 do{uint32_t positions[2];positions[0]=__s760_audio_position_get(4);positions[1]=__s760_audio_position_get(20);
  for(unsigned side=0;side<2;++side){unsigned j=side*5;uint32_t v=positions[side];
   if(!__s760_audio_polls){__s760_audio_progress[j]=v;__s760_audio_progress[j+2]=v;__s760_audio_progress[j+3]=v;}
   else if(v<__s760_audio_progress[j+1])++__s760_audio_progress[j+4];
   __s760_audio_progress[j+1]=v;
   if(v<__s760_audio_progress[j+2])__s760_audio_progress[j+2]=v;
   if(v>__s760_audio_progress[j+3])__s760_audio_progress[j+3]=v;
  }
  ++__s760_audio_polls;
  /* The device can wrap before a foreground caller sees the terminal word.
   * Accumulate bounded forward distance, rather than waiting for a cursor to
   * remain beyond the buffer. Never turn an out-of-range selector value into
   * a successful wrap. Polling cannot reconstruct unobserved whole laps. */
  for(unsigned side=0;side<2;++side){
   uint32_t base=side?capture_right:capture_left,v=positions[side];
   if(v<base || v>base+capture_frames){invalid_position=1;break;}
   uint32_t step=v>=previous[side]?v-previous[side]:base+capture_frames-previous[side]+v-base;
   completed[side]+=step;if(completed[side]>capture_frames)completed[side]=capture_frames;
   previous[side]=v;
  }
  if(invalid_position)break;
  count=completed[0]<completed[1]?completed[0]:completed[1];
  if(count>=capture_frames){count=capture_frames;break;}
 }while(--budget && (unsigned)(s760_timer_now()-start)<ticks);
 *frames=count;e=invalid_position?S760_IO:count==capture_frames?0:S760_TIMEOUT;stop();return leave(e);
}
int s760_audio_stop(s760_media h){int e=enter(h);if(e)return e;stop();return leave(0);}

/* Typed collection display decoding: pure, bounded and no media ownership. */
int s760_scsi_collection_entry(const void *rows,unsigned count,unsigned position,s760_scsi_image_entry *out){
 if(!count || count>100 || position>=count || !memory(rows,count*40) || !memory(out,sizeof(*out)))return S760_INVALID;
 const unsigned char *r=(const unsigned char *)rows+position*40;
 if(r[0]!=position || r[1]!=1 || !r[2])return S760_IO;
 unsigned n=0;while(n<33 && r[2+n])++n;if(n==33)return S760_IO;
 s760_scsi_image_entry entry;
 entry.index=r[0];entry.size_high=r[35];
 entry.size_low=((uint32_t)r[36]<<24)|((uint32_t)r[37]<<16)|((uint32_t)r[38]<<8)|r[39];
 for(unsigned i=0;i<33;++i)entry.name[i]=i<n?r[2+i]:0;
 *out=entry;return S760_OK;
}

/* Browser snapshots are invalidated along with media ownership/reset. */
static int browser_valid(const s760_scsi_browser *b){
 return memory(b,sizeof(*b)) && b->ready==1 && b->media==owner && owner && b->epoch==browser_epoch && browser_epoch!=0xffffffffUL;
}
int s760_scsi_browser_refresh(s760_scsi_browser *b,s760_media h,const s760_scsi_collection *c,void *rows,unsigned capacity,unsigned ticks){
 if(!memory(b,sizeof(*b)))return S760_INVALID;
 b->ready=0;b->count=0;b->mount=0;
 int e=s760_scsi_collections_map_validate(c,1);if(e)return e;
 if(browser_epoch==0xffffffffUL)return S760_CAPACITY;
 unsigned count=0;e=s760_scsi_collections_list(h,c->target,rows,capacity,&count,ticks);if(e)return e;
 b->collection=*c;b->media=h;b->rows=rows;b->count=count;b->epoch=browser_epoch;b->ready=1;return S760_OK;
}
int s760_scsi_browser_entry(const s760_scsi_browser *b,unsigned position,s760_scsi_image_entry *out){
 if(!browser_valid(b))return S760_BAD_HANDLE;
 return s760_scsi_collection_entry(b->rows,b->count,position,out);
}
int s760_scsi_browser_select(s760_scsi_browser *b,unsigned position,unsigned ticks){
 if(!browser_valid(b))return S760_BAD_HANDLE;
 if(position>=b->count)return S760_INVALID;
 b->mount=0;
 int e=s760_scsi_collections_select(b->media,b->collection.target,position,b->collection.kind,&b->mount,ticks);
 if(e){b->ready=0;b->count=0;}return e;
}
int s760_scsi_browser_block(s760_scsi_browser *b,unsigned write,uint32_t lba,void *p,unsigned bytes,unsigned ticks){
 if(!browser_valid(b))return S760_BAD_HANDLE;
 int e=s760_scsi_mounted_block(b->media,b->mount,write,lba,p,bytes,ticks);
 if(e && e!=S760_INVALID && e!=S760_READ_ONLY){b->mount=0;b->ready=0;b->count=0;}return e;
}

/* Read one logical 512-byte sector without retaining a transport cache. */
int s760_scsi_browser_sector512(s760_scsi_browser *b,uint32_t sector,void *out,void *scratch,unsigned ticks){
 if(!browser_valid(b))return S760_BAD_HANDLE;
 if(!memory(out,512) || !memory(scratch,2048))return S760_INVALID;
 uintptr_t a=(uintptr_t)out,z=(uintptr_t)scratch;
 if(a<z+2048 && z<a+512)return S760_INVALID;
 unsigned bytes=b->collection.kind==5?2048:512;
 uint32_t lba=bytes==2048?sector/4:sector;
 unsigned offset=bytes==2048?(unsigned)(sector%4)*512:0;
 int e=s760_scsi_browser_block(b,0,lba,scratch,bytes,ticks);if(e)return e;
 unsigned char *d=(unsigned char *)out,*s=(unsigned char *)scratch;
 for(unsigned i=0;i<512;++i)d[i]=s[offset+i];
 return S760_OK;
}
