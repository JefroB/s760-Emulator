#ifndef S760_DIAGNOSTIC_DIALOG_H
#define S760_DIAGNOSTIC_DIALOG_H
#include <s760/bsp.h>
/* Pure UI state; device polling/rendering belongs to the diagnostic sequencer. */
typedef struct { unsigned phase,selection,choice,armed; int motion; } diag_dialog;
enum { DIALOG_CHOICES=0,DIALOG_CONFIRM=1,DIALOG_DONE=2 };
void diag_dialog_open(diag_dialog *d);
/* Returns journal status: 0 until confirmed, 1 pass/2 fail/4 retry/3 not tested. */
unsigned diag_dialog_input(diag_dialog *d,const s760_pointer_state *p);
#endif
