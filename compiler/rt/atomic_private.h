#ifndef S760_ATOMIC_PRIVATE_H
#define S760_ATOMIC_PRIVATE_H
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <s760/runtime.h>
static void valid(const void *p,size_t n){uintptr_t a=(uintptr_t)p;if(a<0x200 || a>0xbfff || n>0xc000U-a)__s760_runtime_fail(8);}
_Bool s760_atomic_compare_exchange(size_t,void *,void *,const void *,int,int) __asm__("__atomic_compare_exchange");
#endif
