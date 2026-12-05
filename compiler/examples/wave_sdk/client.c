#include <s760/media.h>
int wave_c_transfer(s760_media h,unsigned write,uint32_t address,void *p,unsigned bytes,unsigned ticks){
 return s760_wave_transfer(h,write,address,p,bytes,ticks);
}
