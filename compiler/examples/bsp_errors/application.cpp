#include <s760/bsp.h>
#include <s760/runtime.h>
extern "C" {
volatile unsigned bsp_results[128],bsp_count,bsp_stage;
void bsp_irq(void) noexcept {}
}
static void record(unsigned n) noexcept {bsp_results[bsp_count++]=n;}
extern "C" void app_run() noexcept {
 s760_device lcd=0,other=0;uint8_t byte=0x55;uint16_t selectors[8];
 record(s760_bsp_configure(S760_RC100));record(s760_bsp_capabilities());
 record(s760_bsp_configure(S760_PANEL_ONLY));record(s760_bsp_capabilities());
 record(s760_bsp_open(S760_POINTER,&other));
 record(s760_bsp_open(7,&other));record(s760_bsp_open(S760_LCD,nullptr));
 record(s760_bsp_open(S760_LCD,(s760_device *)0x301));
 record(s760_bsp_open(S760_LCD,&lcd));
 record(s760_bsp_close(0));record(s760_bsp_close(lcd+8));
 record(s760_lcd_write(lcd,0,(const uint8_t *)0xbfff,2,0));
 record(s760_lcd_write(lcd,0,&byte,129,0));
 record(s760_display_init(lcd,32768));
 record(s760_midi_read(lcd,&byte,0));record(byte);
 record(s760_bsp_selectors(selectors));record(selectors[7]);
 record(s760_bsp_selectors((uint16_t *)0xbff2));
 record(s760_bsp_close(lcd));record(s760_bsp_configure(S760_MOUSE));
 record(s760_bsp_capabilities());record(s760_bsp_open(S760_CRT,&other));
}
