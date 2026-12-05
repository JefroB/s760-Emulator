#include <s760/media.h>
extern "C" int wave_cpp_transfer(s760_media h,unsigned write,uint32_t address,void *p,unsigned bytes,unsigned ticks) noexcept {
 return s760_wave_transfer(h,write,address,p,bytes,ticks);
}
