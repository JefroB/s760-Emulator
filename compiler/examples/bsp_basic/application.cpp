#include <s760/bsp.h>
#include <s760/runtime.h>
extern "C" {
volatile unsigned bsp_results[128],bsp_count,bsp_stage,bsp_irq_count,bsp_irq_close,bsp_irq_midi,bsp_irq_service;
volatile unsigned bsp_expected_map=0x400;
s760_device bsp_lcd,bsp_crt,bsp_panel,bsp_pointer,bsp_midi,bsp_timer;
void bsp_irq_enable(void) noexcept;
void bsp_irq_disable(void) noexcept;
unsigned bsp_asm_version(void) noexcept;
void bsp_irq(void) noexcept {
 ++bsp_irq_count;
 bsp_irq_service=s760_timer_service(bsp_timer);
 bsp_irq_close=s760_bsp_close(bsp_lcd);
 uint8_t value;bsp_irq_midi=s760_midi_read(bsp_midi,&value,0);
}
}
static void record(unsigned value) noexcept {bsp_results[bsp_count++]=value;}
static void delay(unsigned ticks) noexcept {unsigned start=s760_timer_now();while((unsigned)(s760_timer_now()-start)<ticks){}}
extern "C" void app_run() noexcept {
 uint8_t bytes[4]={255,255,255,255};uint16_t words[8]={65535,255,65535,255,65535,255,65535,255};
 s760_device other=0;s760_panel_state panel{};s760_pointer_state pointer{};
 bsp_stage=1;
 record(bsp_asm_version());
 record(s760_bsp_open(S760_LCD,&other));
 record(s760_bsp_configure(S760_MOUSE));
 record(s760_bsp_capabilities());
 record(s760_bsp_open(S760_LCD,&bsp_lcd));
 record(s760_bsp_open(S760_LCD,&other));
 record(s760_bsp_open(S760_CRT,&bsp_crt));
 record(s760_bsp_open(S760_PANEL,&bsp_panel));
 record(s760_bsp_open(S760_POINTER,&bsp_pointer));
 record(s760_bsp_open(S760_MIDI,&bsp_midi));
 record(s760_bsp_open(S760_TIMER,&bsp_timer));
 record(s760_bsp_configure(S760_MOUSE));
 record(s760_lcd_write(bsp_lcd,0,bytes,4,100));
 record(s760_bsp_timer_arm(bsp_timer,0));
 record(s760_timer_service(bsp_timer));
 bsp_irq_enable();
 record(s760_bsp_timer_arm(bsp_timer,2000));
 record(s760_display_init(bsp_lcd,1000));
 bsp_irq_disable();
 record(bsp_irq_count);record(bsp_irq_service);record(bsp_irq_close);record(bsp_irq_midi);
 record(s760_timer_pending(bsp_timer));
 record(s760_display_init(bsp_crt,1000));
 for(unsigned y=0;y<8;++y)record(s760_lcd_write(bsp_lcd,y*20,bytes,4,1000));
 for(unsigned y=0;y<32;++y){int e=s760_crt_write(bsp_crt,0x3000+y*80,words,8,1000);if(e)record(e);}
 record(s760_lcd_write(bsp_lcd,1279,bytes,4,0));
 record(s760_crt_write(bsp_crt,65535,words,2,0));
 record(s760_midi_read(bsp_midi,bytes,0));
 record(s760_midi_read(bsp_midi,bytes,100));
 bsp_irq_enable();
 record(s760_bsp_timer_arm(bsp_timer,2000));
 record(s760_midi_read(bsp_midi,bytes,20000));
 bsp_irq_disable();
 record(bsp_irq_count);record(bsp_irq_service);record(bsp_irq_close);record(bsp_irq_midi);
 record(s760_timer_pending(bsp_timer));
 record(s760_midi_write(bsp_midi,0x90,1000));
 record(s760_midi_write(bsp_midi,0x3c,1000));
 record(s760_midi_write(bsp_midi,0x64,1000));
 delay(1000);
 bsp_stage=2;
 delay(30000);delay(30000);delay(30000);
 record(s760_panel_read(bsp_panel,&panel));
 for(unsigned i=0;i<4;++i)record(panel.rows[i]);record(panel.value);
 record(s760_pointer_read(bsp_pointer,&pointer));record(pointer.x);record(pointer.y);record(pointer.buttons);
 for(unsigned i=0;i<3;++i){record(s760_midi_read(bsp_midi,bytes,1000));record(bytes[0]);}
 record(s760_midi_read(bsp_midi,bytes,0));
 bsp_stage=3;
 delay(30000);delay(30000);
 record(s760_panel_read(bsp_panel,&panel));for(unsigned i=0;i<4;++i)record(panel.rows[i]);
 record(s760_pointer_read(bsp_pointer,&pointer));record(pointer.x);record(pointer.y);record(pointer.buttons);
 record(s760_bsp_close(bsp_lcd));
 record(s760_lcd_write(bsp_lcd,0,bytes,1,0));
 record(s760_bsp_open(S760_LCD,&other));record(other!=bsp_lcd);
 record(s760_lcd_write(other,0,bytes,1,0));
 record(s760_display_init(other,1000));
 /* Reinitialization really clears the display; redraw a different rectangle. */
 bytes[0]=0xf0;record(s760_lcd_write(other,21,bytes,1,1000));
 record(s760_bsp_close(other));record(s760_bsp_close(bsp_crt));record(s760_bsp_close(bsp_panel));
 record(s760_bsp_close(bsp_pointer));record(s760_bsp_close(bsp_midi));record(s760_bsp_close(bsp_timer));
 record(s760_bsp_configure(S760_RC100));
 bsp_stage=4;
}
