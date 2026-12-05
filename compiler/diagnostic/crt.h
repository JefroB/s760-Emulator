#ifndef DIAG_CRT_H
#define DIAG_CRT_H
#include <s760/media.h>
int diag_crt_pattern(unsigned);
int diag_crt_dialog(const char *,const char *,const char *,const char *);
int diag_crt_label(unsigned,const char *);
int diag_crt_hires(unsigned);
extern volatile unsigned crt_normal_mode,crt_experimental_mode;
extern volatile unsigned crt_stage,crt_bad_address,crt_expected,crt_actual;
#endif
