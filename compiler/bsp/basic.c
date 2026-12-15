#include <s760/bsp.h>
#include <s760/runtime.h>
#include <s760/startup.h>
unsigned __s760_bsp_read(unsigned);
unsigned __s760_boot_controller(void);
void __s760_bsp_write(unsigned,unsigned);
void __s760_bsp_arm(unsigned);
int __s760_bsp_crt_zero128(unsigned);
static uint16_t handles[7],serial,capabilities,controller,configured;
static volatile uint8_t busy[7],ready[7],armed;
static unsigned read8(unsigned a){return __s760_bsp_read(a);}
static void write8(unsigned a,unsigned v){__s760_bsp_write(a,v);}
static int buffer(const void *p,unsigned n){unsigned a=(unsigned)(uintptr_t)p;return a>=0x200 && a<0xc000 && n<=0xc000-a;}
static int enter(s760_device h,unsigned kind,unsigned irq_ok){
 uint32_t irq=__s760_irq_save();int result=S760_OK;
 if(!h || (h&7)!=kind || handles[kind]!=h)result=S760_BAD_HANDLE;
 else if(busy[kind])result=S760_BUSY;
 else if(s760_irq_depth && !irq_ok)result=S760_CONTEXT;
 else busy[kind]=1;
 __s760_irq_restore(irq);return result;
}
static int leave(unsigned kind,int result){
 uint32_t irq=__s760_irq_save();busy[kind]=0;__s760_irq_restore(irq);return result;
}
static int wait_ready(unsigned port,unsigned mask,unsigned ticks){
 unsigned start=s760_timer_now(),budget=0xffff;
 do {if((read8(port)&mask)==mask)return S760_OK;
  if(!ticks)return S760_AGAIN;
 }while(--budget && (unsigned)(s760_timer_now()-start)<ticks);
 return S760_TIMEOUT;
}
int s760_bsp_configure(unsigned mode){
 if(s760_irq_depth)return S760_CONTEXT;
 if(mode>S760_AUTO)return S760_INVALID;
 if(mode==S760_AUTO){mode=__s760_boot_controller();if(mode==65535)return S760_NOT_READY;}
 if(mode==S760_RC100)return S760_UNSUPPORTED;
 uint32_t irq=__s760_irq_save();
 for(unsigned k=1;k<=6;++k)if(handles[k]){__s760_irq_restore(irq);return S760_BUSY;}
 write8(0xf00a,0);unsigned straps=read8(0xf00a)&0xc0;write8(0xf00a,0);
 capabilities=S760_CAP(S760_LCD)|S760_CAP(S760_PANEL)|S760_CAP(S760_MIDI)|S760_CAP(S760_TIMER);
 if(!straps){capabilities|=S760_CAP(S760_CRT);if(mode!=S760_PANEL_ONLY)capabilities|=S760_CAP(S760_POINTER);}
 controller=mode;configured=1;armed=0;__s760_irq_restore(irq);return S760_OK;
}
unsigned s760_bsp_controller(void){return configured?controller:S760_AUTO;}
unsigned s760_bsp_capabilities(void){return capabilities;}
int s760_bsp_selectors(uint16_t *out){
 if(!buffer(out,16) || ((uintptr_t)out&1))return S760_INVALID;
 uint32_t irq=__s760_irq_save();
 for(unsigned i=0;i<8;++i)out[i]=((volatile uint16_t *)0x100)[i];
 __s760_irq_restore(irq);return S760_OK;
}
int s760_bsp_open(unsigned kind,s760_device *out){
 if(!buffer(out,sizeof(*out)) || ((uintptr_t)out&1) || kind<1 || kind>6)return S760_INVALID;
 if(s760_irq_depth)return S760_CONTEXT;
 if(!configured)return S760_NOT_READY;
 if(!(capabilities&S760_CAP(kind)))return S760_UNSUPPORTED;
 uint32_t irq=__s760_irq_save();
 if(handles[kind]){__s760_irq_restore(irq);return S760_BUSY;}
 if(serial==8191){__s760_irq_restore(irq);return S760_CAPACITY;}
 *out=handles[kind]=(++serial<<3)|kind;ready[kind]=0;busy[kind]=0;
 __s760_irq_restore(irq);return S760_OK;
}
int s760_bsp_close(s760_device h){
 unsigned k=h&7;if(k<1 || k>6)return S760_BAD_HANDLE;
 int e=enter(h,k,0);if(e)return e;
 if(k==S760_TIMER && armed)return leave(k,S760_BUSY);
 uint32_t irq=__s760_irq_save();handles[k]=0;ready[k]=0;busy[k]=0;__s760_irq_restore(irq);return S760_OK;
}
static int lcd_command(unsigned command,unsigned ticks){int e=wait_ready(0xf800,0x90,ticks);if(!e)write8(0xf802,command);return e;}
static int lcd_data(unsigned value,unsigned ticks){int e=wait_ready(0xf800,0x10,ticks);if(!e)write8(0xf800,value);return e;}
static int lcd_parameters(unsigned command,const uint8_t *p,unsigned n,unsigned ticks){int e=lcd_command(command,ticks);for(unsigned i=0;!e && i<n;++i)e=lcd_data(p[i],ticks);return e;}
static int lcd_address(unsigned offset,unsigned ticks){uint8_t p[2]={(uint8_t)offset,(uint8_t)(offset>>8)};return lcd_parameters(0x46,p,2,ticks);}
static int crt_word(unsigned value,unsigned ticks){int e=wait_ready(0xe808,2,ticks);if(!e){write8(0xe802,value>>8);write8(0xe800,value);}return e;}
int s760_display_init(s760_device h,unsigned ticks){
 unsigned k=h&7;if(k!=S760_LCD && k!=S760_CRT)return S760_BAD_HANDLE;
 if(ticks>32767)return S760_INVALID;int e=enter(h,k,0);if(e)return e;ready[k]=0;
 if(k==S760_LCD){
  const uint8_t system[8]={0x20,7,7,19,23,63,20,0},scroll[10]={0,0,63,0,8,63,0,0,0,0};
  const uint8_t overlay[1]={4},off[1]={0},on[1]={4},hdot[1]={0};
  e=lcd_parameters(0x40,system,8,ticks);
  if(!e)e=lcd_parameters(0x58,off,1,ticks);
  if(!e)e=lcd_parameters(0x44,scroll,10,ticks);
  if(!e)e=lcd_parameters(0x5b,overlay,1,ticks);
  if(!e)e=lcd_parameters(0x5a,hdot,1,ticks);
  if(!e)e=lcd_command(0x4c,ticks);
  if(!e)e=lcd_address(0,ticks);
  if(!e)e=lcd_command(0x42,ticks);
  for(unsigned i=0;!e && i<1280;++i)e=lcd_data(0,ticks);
  if(!e)e=lcd_parameters(0x59,on,1,ticks);
 }else{
  write8(0xe804,0);write8(0xe806,0);write8(0xe808,8);
  for(unsigned i=0;!e && i<512;++i)e=__s760_bsp_crt_zero128(ticks);
  if(!e){write8(0xe812,0x10);write8(0xe814,0);write8(0xe816,0x30);write8(0xe80c,0);write8(0xe80e,0);write8(0xe810,2);}
 }
 ready[k]=!e;return leave(k,e);
}
int s760_lcd_write(s760_device h,unsigned offset,const uint8_t *p,unsigned n,unsigned ticks){
 if(!n || n>128 || offset>=1280 || n>1280-offset || ticks>32767 || !buffer(p,n))return S760_INVALID;
 int e=enter(h,S760_LCD,0);if(e)return e;if(!ready[S760_LCD])return leave(S760_LCD,S760_NOT_READY);
 e=lcd_address(offset,ticks);if(!e)e=lcd_command(0x42,ticks);
 for(unsigned i=0;!e && i<n;++i)e=lcd_data(p[i],ticks);
 if(e)ready[S760_LCD]=0;return leave(S760_LCD,e);
}
int s760_crt_write(s760_device h,unsigned offset,const uint16_t *p,unsigned n,unsigned ticks){
 if(!n || n>128 || (uint32_t)offset+n>65536UL || ticks>32767 || !buffer(p,n*2) || ((uintptr_t)p&1))return S760_INVALID;
 int e=enter(h,S760_CRT,0);if(e)return e;if(!ready[S760_CRT])return leave(S760_CRT,S760_NOT_READY);
 write8(0xe804,offset);write8(0xe806,offset>>8);write8(0xe808,8);
 for(unsigned i=0;!e && i<n;++i)e=crt_word(p[i],ticks);
 if(e)ready[S760_CRT]=0;return leave(S760_CRT,e);
}
int s760_panel_read(s760_device h,s760_panel_state *out){
 if(!buffer(out,sizeof(*out)) || ((uintptr_t)out&1))return S760_INVALID;int e=enter(h,S760_PANEL,1);if(e)return e;
 write8(0xf00a,0);for(unsigned i=0;i<4;++i)out->rows[i]=(~read8(0xf00a))&0x3f;
 unsigned v=read8(0xf012);out->value=(v&2)?((v&1)?-1:1):0;if(v&2)write8(0xf012,0);
 return leave(S760_PANEL,S760_OK);
}
static void gb6_settle(void){
 unsigned t=s760_timer_now();
 while((unsigned)(s760_timer_now()-t)<48U){}
}
int s760_pointer_read(s760_device h,s760_pointer_state *out){
 if(!buffer(out,sizeof(*out)) || ((uintptr_t)out&1))return S760_INVALID;int e=enter(h,S760_POINTER,0);if(e)return e;
 /* Four-nibble packet must finish within the MU-1-compatible timeout. */
 /* MU-1's four-nibble packet is timing-bounded, so it runs with IRQs masked. GB-6
  * settles are only minimum delays: keep IRQs live so the MIDI RX timer ISR can
  * drain the 1-byte UART during the ~100-tick settle window (overrun otherwise). */
 uint32_t irq=0;unsigned a,b,c,d;
 if(controller!=S760_GB6)irq=__s760_irq_save();
 if(controller==S760_GB6){
  /* Hardware-proven Sony GB-6 protocol (patches/gb6/build_gb6_combo.py):
   * Pin 8 LOW (0xBF) = X axis + buttons; settle; read X;
   * Pin 8 HIGH (0x40) = Y axis (resets X); settle; read Y;
   * Pin 8 LOW (0xBF) (resets Y). */
  write8(0xf008,0xbf);gb6_settle();
  out->buttons=((~read8(0xf008))>>4)&3;
  a=read8(0xf008);
  write8(0xf008,0x40);gb6_settle();
  b=read8(0xf008);
  write8(0xf008,0xbf);
  out->x=(int16_t)((a&15)-8);
  out->y=(int16_t)((b&15)-8);
 }else {
  write8(0xf008,0x40);a=read8(0xf008);write8(0xf008,0);b=read8(0xf008);write8(0xf008,0x40);c=read8(0xf008);write8(0xf008,0);d=read8(0xf008);
  out->x=-(int8_t)(((a&15)<<4)|(b&15));out->y=-(int8_t)(((c&15)<<4)|(d&15));
  out->buttons=((~read8(0xf008))>>4)&3;
 }
 if(controller!=S760_GB6)__s760_irq_restore(irq);return leave(S760_POINTER,S760_OK);
}
int s760_midi_read(s760_device h,uint8_t *out,unsigned ticks){
 if(ticks>32767 || !buffer(out,1))return S760_INVALID;
 int e=enter(h,S760_MIDI,!ticks);if(e)return e;
 e=wait_ready(0x114,1,ticks);if(!e)*out=(uint8_t)read8(0x116);return leave(S760_MIDI,e);
}
int s760_midi_write(s760_device h,uint8_t value,unsigned ticks){
 if(ticks>32767)return S760_INVALID;int e=enter(h,S760_MIDI,!ticks);if(e)return e;
 e=wait_ready(0x114,2,ticks);if(!e)write8(0x116,value);return leave(S760_MIDI,e);
}
int s760_bsp_timer_arm(s760_device h,unsigned ticks){
 if(ticks<32 || ticks>32767)return S760_INVALID;int e=enter(h,S760_TIMER,1);if(e)return e;
 uint32_t irq=__s760_irq_save();
 if(armed)e=S760_BUSY;else{armed=1;__s760_bsp_arm(ticks);}
 busy[S760_TIMER]=0;__s760_irq_restore(irq);return e;
}
int s760_timer_service(s760_device h){
 if(!s760_irq_depth)return S760_CONTEXT;int e=enter(h,S760_TIMER,1);if(e)return e;
 if(!armed)e=S760_AGAIN;else armed=0;return leave(S760_TIMER,e);
}
int s760_timer_pending(s760_device h){
 int e=enter(h,S760_TIMER,1);if(e)return -e;unsigned value=armed;leave(S760_TIMER,0);return value;
}
