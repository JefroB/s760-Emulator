#include <s760/media.h>
extern "C" {
volatile unsigned media_results[128],media_count,media_stage;
volatile unsigned media_irq_count,media_irq_result,media_irq_midi;
s760_media media_handle;
s760_device media_timer,media_midi;
void bsp_irq_enable() noexcept;void bsp_irq_disable() noexcept;
alignas(2) unsigned char media_buffer[2048];
}
extern "C" void media_irq() noexcept {++media_irq_count;s760_timer_service(media_timer);media_irq_result=s760_media_reset(media_handle);uint8_t byte=0;int e=s760_midi_read(media_midi,&byte,0);media_irq_midi=e?0x100+e:byte;}
static void record(unsigned value) noexcept {media_results[media_count++]=value;}
static void fill(unsigned seed,unsigned n) noexcept {for(unsigned i=0;i<n;++i)media_buffer[i]=(i*37+seed)&255;}
static unsigned check(unsigned seed,unsigned n) noexcept {unsigned errors=0;for(unsigned i=0;i<n;++i)errors+=media_buffer[i]!=((i*37+seed)&255);return errors;}
static void delay() noexcept {for(unsigned i=0;i<4;++i){unsigned start=s760_timer_now();while((unsigned)(s760_timer_now()-start)<30000){}}}
extern "C" void app_run(void) noexcept {
 media_count=0;media_stage=0;media_irq_count=0;s760_media h=0,other=0;
 record(s760_media_open(18,0x1000000UL,&h));record(s760_media_open(18,0x1000000UL,&other));
 media_stage=1;delay();
 fill(17,512);record(s760_wave_transfer_dma_experimental(h,1,0xffff,media_buffer,512,1000));fill(0,512);
 record(s760_wave_transfer_dma_experimental(h,0,0xffff,media_buffer,512,1000));record(check(17,512));
 record(s760_wave_transfer_dma_experimental(h,1,0xffffff,media_buffer,4,1000));
 record(s760_floppy_block(h,1,2000,media_buffer,1000));fill(0,512);
 record(s760_floppy_block(h,0,2000,media_buffer,1000));record(check(17,512));
 fill(29,512);record(s760_scsi_block(h,1,0,3,media_buffer,512,1000));fill(0,512);
 record(s760_scsi_block(h,0,0,3,media_buffer,512,1000));record(check(29,512));
 record(s760_scsi_block(h,0,1,2,media_buffer,2048,1000));record(check(41,2048));
 record(s760_scsi_block(h,0,5,0,media_buffer,512,1000));
 record(s760_scsi_block(h,0,0,999,media_buffer,512,1000));
 record(s760_media_reset(h));record(s760_scsi_block(h,0,0,3,media_buffer,512,1000));record(check(29,512));
 record(s760_floppy_block(h,0,2880,media_buffer,1000));
 record(s760_wave_transfer_dma_experimental(h,0,0,media_buffer+1,512,1000));
 media_stage=2;
 for(unsigned i=0;i<32;++i)((int16_t *)media_buffer)[i]=((int)i-16)*512;
 record(s760_wave_transfer_dma_experimental(h,1,0x20000,media_buffer,64,1000));
 for(unsigned i=0;i<32;++i)((int16_t *)media_buffer)[i]=(15-(int)i)*256;
 record(s760_wave_transfer_dma_experimental(h,1,0x21000,media_buffer,64,1000));
 record(s760_audio_play(h,0x20000,0x21000,32));media_stage=3;
 record(s760_wave_transfer_dma_experimental(h,1,0x20000,media_buffer,64,1000));delay();record(s760_audio_stop(h));
 record(s760_bsp_configure(S760_PANEL_ONLY));record(s760_bsp_open(S760_TIMER,&media_timer));record(s760_bsp_open(S760_MIDI,&media_midi));media_handle=h;
 media_stage=4;record(s760_audio_capture(h,0x23ff1,0x25ff1,256));unsigned captured=0;
 bsp_irq_enable();record(s760_bsp_timer_arm(media_timer,2000));
 record(s760_audio_wait(h,30000,&captured));record(captured);
 record(s760_wave_transfer_dma_experimental(h,0,0x23ff1,media_buffer,512,1000));unsigned errors=0;for(unsigned i=0;i<256;++i)errors+=((int16_t *)media_buffer)[i]!=1234;record(errors);
 record(s760_wave_transfer_dma_experimental(h,0,0x25ff1,media_buffer,512,1000));errors=0;for(unsigned i=0;i<256;++i)errors+=((int16_t *)media_buffer)[i]!=-2345;record(errors);
 bsp_irq_disable();record(media_irq_count);record(media_irq_result);record(media_irq_midi);record(s760_bsp_close(media_timer));record(s760_bsp_close(media_midi));
 record(s760_media_close(h));record(s760_media_reset(h));media_stage=5;
}
