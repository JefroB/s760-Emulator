/* One original-derived mapped transaction per word; bounded64-word scratch. */
#include <s760/bsp.h>
volatile unsigned overlay_wave_stage,overlay_wave_index,overlay_wave_status,overlay_word_active;
int overlay_wave_word(unsigned,unsigned,unsigned short *);
int overlay_wave_transfer(unsigned write,unsigned short *p){
 if(write>1||!p||((unsigned)p&1))return S760_INVALID;
 for(unsigned i=0;i<64;++i){overlay_wave_index=i;int e=overlay_wave_word(write,0xff0+i,p+i);if(e)return e;}
 overlay_wave_stage=7;return 0;
}
