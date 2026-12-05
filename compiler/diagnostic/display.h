#ifndef S760_DIAG_DISPLAY_H
#define S760_DIAG_DISPLAY_H
#include <s760/bsp.h>
int diag_display_open(void);
int diag_line(unsigned row,const char *text);
#endif
