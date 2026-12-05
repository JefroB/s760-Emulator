#include "atomic_private.h"
uint64_t s760_load_8(const uint64_t *p,int order) __asm__("__atomic_load_8");
uint64_t s760_load_8(const uint64_t *p,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t r;memcpy(&r,p,8);__s760_irq_restore(irq);return r;}
void s760_store_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_store_8");
void s760_store_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();memcpy(p,&value,8);__s760_irq_restore(irq);}
uint64_t s760_exchange_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_exchange_8");
uint64_t s760_exchange_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t r;memcpy(&r,p,8);memcpy(p,&value,8);__s760_irq_restore(irq);return r;}
_Bool s760_cas_8(uint64_t *p,uint64_t *expected,uint64_t desired,int success,int failure) __asm__("__atomic_compare_exchange_8");
_Bool s760_cas_8(uint64_t *p,uint64_t *expected,uint64_t desired,int success,int failure){return s760_atomic_compare_exchange(8,p,expected,&desired,success,failure);}
uint64_t s760_fetch_add_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_fetch_add_8");
uint64_t s760_fetch_add_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old + value;memcpy(p,&next,8);r=old;__s760_irq_restore(irq);return r;}
uint64_t s760_add_fetch_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_add_fetch_8");
uint64_t s760_add_fetch_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old + value;memcpy(p,&next,8);r=next;__s760_irq_restore(irq);return r;}
uint64_t s760_fetch_sub_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_fetch_sub_8");
uint64_t s760_fetch_sub_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old - value;memcpy(p,&next,8);r=old;__s760_irq_restore(irq);return r;}
uint64_t s760_sub_fetch_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_sub_fetch_8");
uint64_t s760_sub_fetch_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old - value;memcpy(p,&next,8);r=next;__s760_irq_restore(irq);return r;}
uint64_t s760_fetch_and_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_fetch_and_8");
uint64_t s760_fetch_and_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old & value;memcpy(p,&next,8);r=old;__s760_irq_restore(irq);return r;}
uint64_t s760_and_fetch_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_and_fetch_8");
uint64_t s760_and_fetch_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old & value;memcpy(p,&next,8);r=next;__s760_irq_restore(irq);return r;}
uint64_t s760_fetch_or_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_fetch_or_8");
uint64_t s760_fetch_or_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old | value;memcpy(p,&next,8);r=old;__s760_irq_restore(irq);return r;}
uint64_t s760_or_fetch_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_or_fetch_8");
uint64_t s760_or_fetch_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old | value;memcpy(p,&next,8);r=next;__s760_irq_restore(irq);return r;}
uint64_t s760_fetch_xor_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_fetch_xor_8");
uint64_t s760_fetch_xor_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old ^ value;memcpy(p,&next,8);r=old;__s760_irq_restore(irq);return r;}
uint64_t s760_xor_fetch_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_xor_fetch_8");
uint64_t s760_xor_fetch_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=old ^ value;memcpy(p,&next,8);r=next;__s760_irq_restore(irq);return r;}
uint64_t s760_fetch_nand_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_fetch_nand_8");
uint64_t s760_fetch_nand_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=~(old & value);memcpy(p,&next,8);r=old;__s760_irq_restore(irq);return r;}
uint64_t s760_nand_fetch_8(uint64_t *p,uint64_t value,int order) __asm__("__atomic_nand_fetch_8");
uint64_t s760_nand_fetch_8(uint64_t *p,uint64_t value,int order){(void)order;valid(p,8);uint32_t irq=__s760_irq_save();uint64_t old,next,r;memcpy(&old,p,8);next=~(old & value);memcpy(p,&next,8);r=next;__s760_irq_restore(irq);return r;}
