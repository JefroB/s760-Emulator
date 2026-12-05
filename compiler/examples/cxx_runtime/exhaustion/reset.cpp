#include <s760/runtime.h>
void reset_heap(void *p,unsigned n) noexcept {s760_heap_init(p,n);}
