#ifndef DIAG_CRT_TIMING_H
#define DIAG_CRT_TIMING_H
#include <s760/runtime.h>
void diag_crt_set_batch(unsigned);
void diag_crt_clock_start(void);
uint32_t diag_crt_clock_stop(void);
void diag_crt_clock_poll(void);
extern volatile uint32_t crt_elapsed_ticks;
extern volatile unsigned crt_timer_gap;
int diag_crt_upload(unsigned,const unsigned short *,unsigned);
int diag_crt_download(unsigned,unsigned short *,unsigned);
#endif
