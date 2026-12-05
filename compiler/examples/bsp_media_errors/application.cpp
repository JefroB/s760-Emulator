#include <s760/media.h>
extern "C" {volatile unsigned media_results[128],media_count,media_stage;alignas(2) unsigned char media_buffer[2048];}
static void record(unsigned value) noexcept {media_results[media_count++]=value;}
static void settle() noexcept {for(unsigned i=0;i<4;++i){unsigned start=s760_timer_now();while((unsigned)(s760_timer_now()-start)<30000){}}}
extern "C" void app_run() noexcept {
 media_count=0;s760_media h=0,old=0;unsigned captured=0;
 record(s760_media_open(10,0x1000000UL,&h));record(s760_media_open(18,0,&h));record(s760_media_open(18,0x1000000UL,&h));old=h;
 media_stage=1;settle();record(s760_floppy_block(h,1,0,media_buffer,1000));
 media_stage=2;settle();record(s760_floppy_block(h,0,0,media_buffer,1000));
 media_stage=3;settle();record(s760_media_reset(h));record(s760_floppy_block(h,0,0,media_buffer,1000));record(media_buffer[4]=='S');
 record(s760_scsi_block(h,1,1,0,media_buffer,2048,1000));
 record(s760_scsi_block(h,0,1,0,media_buffer,512,1000));
 record(s760_media_reset(h));record(s760_scsi_block(h,0,1,0,media_buffer,2048,1000));
 record(s760_floppy_block(h,0,0,(void *)0x3f00,1000));record(s760_scsi_block(h,0,0,0,media_buffer,1024,1000));
 record(s760_wave_transfer_dma_experimental(h,0,0xffffff,media_buffer,4,1000));record(s760_wave_transfer_dma_experimental(h,0,0,media_buffer,3,1000));
 record(s760_audio_play(h,100,100,32));record(s760_audio_play(h,100,200,0));record(s760_audio_wait(h,1000,&captured));
 record(s760_audio_capture(h,0x30000,0x31000,256));record(s760_audio_wait(h,1,&captured));record(captured<256);
 record(s760_audio_stop(h));record(s760_media_reset(h));record(s760_media_close(h));record(s760_media_open(9,0x400000UL,&h));record(h!=old);record(s760_media_reset(old));record(s760_media_close(h));
 media_stage=5;
}
