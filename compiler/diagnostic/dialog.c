#include "dialog.h"
void diag_dialog_open(diag_dialog *d){
 d->phase=DIALOG_CHOICES;d->selection=3;d->choice=0;d->armed=0;d->motion=0;
}
unsigned diag_dialog_input(diag_dialog *d,const s760_pointer_state *p){
 unsigned buttons=p->buttons&3;
 if(d->phase==DIALOG_DONE)return 0;
 if(!buttons)d->armed=1;
 /* Each packet is bounded; clamp before addition to avoid target-int overflow. */
 int delta=p->y;if(delta>8)delta=8;if(delta<-8)delta=-8;
 if(!buttons){
  d->motion+=delta;
  if(d->motion>=8||d->motion<=-8){
   unsigned count=d->phase==DIALOG_CONFIRM?2:4;
   d->selection=(d->selection+(d->motion>0?1:count-1))%count;d->motion=0;
  }
 }
 if(!buttons)return 0;
 if(!d->armed)return 0;
 d->armed=0;
 if(buttons==3)return 0;
 if(buttons==2){diag_dialog_open(d);return 0;}
 if(d->phase==DIALOG_CHOICES){
  d->choice=d->selection<2?d->selection+1:(d->selection==2?4:3);
  d->phase=DIALOG_CONFIRM;d->selection=0;d->motion=0;
 }else if(d->selection==1){d->phase=DIALOG_DONE;return d->choice;}
 else diag_dialog_open(d);
 return 0;
}
