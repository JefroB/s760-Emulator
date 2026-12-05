/* CPU-owned fixed near RAM only; every order is serialized. No spinlocks.
 * Multi-byte accesses are bytewise and therefore accept ABI alignment two.
 */
#include "atomic_private.h"
_Bool s760_atomic_is_lock_free(size_t n,const void *p) __asm__("__atomic_is_lock_free");
_Bool s760_atomic_is_lock_free(size_t n,const void *p){(void)n;(void)p;return 0;}
void s760_atomic_load(size_t n,const void *p,void *out,int order) __asm__("__atomic_load");
void s760_atomic_load(size_t n,const void *p,void *out,int order){(void)order;valid(p,n);valid(out,n);uint32_t irq=__s760_irq_save();memcpy(out,p,n);__s760_irq_restore(irq);}
void s760_atomic_store(size_t n,void *p,const void *value,int order) __asm__("__atomic_store");
void s760_atomic_store(size_t n,void *p,const void *value,int order){(void)order;valid(p,n);valid(value,n);uint32_t irq=__s760_irq_save();memcpy(p,value,n);__s760_irq_restore(irq);}
void s760_atomic_exchange(size_t n,void *p,const void *value,void *out,int order) __asm__("__atomic_exchange");
void s760_atomic_exchange(size_t n,void *p,const void *value,void *out,int order){(void)order;valid(p,n);valid(value,n);valid(out,n);uint32_t irq=__s760_irq_save();memcpy(out,p,n);memcpy(p,value,n);__s760_irq_restore(irq);}
_Bool s760_atomic_compare_exchange(size_t n,void *p,void *expected,const void *desired,int success,int failure) __asm__("__atomic_compare_exchange");
_Bool s760_atomic_compare_exchange(size_t n,void *p,void *expected,const void *desired,int success,int failure){(void)success;(void)failure;valid(p,n);valid(expected,n);valid(desired,n);uint32_t irq=__s760_irq_save();_Bool ok=memcmp(p,expected,n)==0;if(ok)memcpy(p,desired,n);else memcpy(expected,p,n);__s760_irq_restore(irq);return ok;}
