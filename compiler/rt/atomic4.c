#include "atomic_private.h"
uint32_t s760_load_4(const uint32_t *p,int order) __asm__("__atomic_load_4");
uint32_t s760_load_4(const uint32_t *p,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t r;memcpy(&r,p,4);__s760_irq_restore(irq);return r;}
void s760_store_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_store_4");
void s760_store_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();memcpy(p,&value,4);__s760_irq_restore(irq);}
uint32_t s760_exchange_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_exchange_4");
uint32_t s760_exchange_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t r;memcpy(&r,p,4);memcpy(p,&value,4);__s760_irq_restore(irq);return r;}
_Bool s760_cas_4(uint32_t *p,uint32_t *expected,uint32_t desired,int success,int failure) __asm__("__atomic_compare_exchange_4");
_Bool s760_cas_4(uint32_t *p,uint32_t *expected,uint32_t desired,int success,int failure){return s760_atomic_compare_exchange(4,p,expected,&desired,success,failure);}
uint32_t s760_fetch_add_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_fetch_add_4");
uint32_t s760_fetch_add_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old + value;memcpy(p,&next,4);r=old;__s760_irq_restore(irq);return r;}
uint32_t s760_add_fetch_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_add_fetch_4");
uint32_t s760_add_fetch_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old + value;memcpy(p,&next,4);r=next;__s760_irq_restore(irq);return r;}
uint32_t s760_fetch_sub_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_fetch_sub_4");
uint32_t s760_fetch_sub_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old - value;memcpy(p,&next,4);r=old;__s760_irq_restore(irq);return r;}
uint32_t s760_sub_fetch_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_sub_fetch_4");
uint32_t s760_sub_fetch_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old - value;memcpy(p,&next,4);r=next;__s760_irq_restore(irq);return r;}
uint32_t s760_fetch_and_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_fetch_and_4");
uint32_t s760_fetch_and_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old & value;memcpy(p,&next,4);r=old;__s760_irq_restore(irq);return r;}
uint32_t s760_and_fetch_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_and_fetch_4");
uint32_t s760_and_fetch_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old & value;memcpy(p,&next,4);r=next;__s760_irq_restore(irq);return r;}
uint32_t s760_fetch_or_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_fetch_or_4");
uint32_t s760_fetch_or_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old | value;memcpy(p,&next,4);r=old;__s760_irq_restore(irq);return r;}
uint32_t s760_or_fetch_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_or_fetch_4");
uint32_t s760_or_fetch_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old | value;memcpy(p,&next,4);r=next;__s760_irq_restore(irq);return r;}
uint32_t s760_fetch_xor_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_fetch_xor_4");
uint32_t s760_fetch_xor_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old ^ value;memcpy(p,&next,4);r=old;__s760_irq_restore(irq);return r;}
uint32_t s760_xor_fetch_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_xor_fetch_4");
uint32_t s760_xor_fetch_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=old ^ value;memcpy(p,&next,4);r=next;__s760_irq_restore(irq);return r;}
uint32_t s760_fetch_nand_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_fetch_nand_4");
uint32_t s760_fetch_nand_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=~(old & value);memcpy(p,&next,4);r=old;__s760_irq_restore(irq);return r;}
uint32_t s760_nand_fetch_4(uint32_t *p,uint32_t value,int order) __asm__("__atomic_nand_fetch_4");
uint32_t s760_nand_fetch_4(uint32_t *p,uint32_t value,int order){(void)order;valid(p,4);uint32_t irq=__s760_irq_save();uint32_t old,next,r;memcpy(&old,p,4);next=~(old & value);memcpy(p,&next,4);r=next;__s760_irq_restore(irq);return r;}
