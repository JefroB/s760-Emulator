#include <s760/console.h>
#include "browser.h"
volatile unsigned collection_ui_error;
void app_run(void){
 s760_media h=0;int e=s760_console_open();if(e){collection_ui_error=e;return;}
 e=s760_media_open(18,0x1000000UL,&h);if(!e)e=collection_ui_open(h);
 while(!e){s760_panel_state p;s760_pointer_state q;e=s760_console_input(&p,&q);if(e)break;
  unsigned buttons=q.buttons;if(p.rows[2]&1)buttons|=1;if(p.rows[3]&1)buttons|=2;
  int move=p.value?p.value:q.y; e=collection_ui_step(move,buttons);
 }
 collection_ui_error=e;s760_media_close(h);s760_console_close();
}
