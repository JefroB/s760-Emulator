#include "atomic_private.h"
uint16_t s760_load_2(const uint16_t *p,int order) __asm__("__atomic_load_2");
uint16_t s760_load_2(const uint16_t *p,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t r;memcpy(&r,p,2);__s760_irq_restore(irq);return r;}
void s760_store_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_store_2");
void s760_store_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();memcpy(p,&value,2);__s760_irq_restore(irq);}
uint16_t s760_exchange_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_exchange_2");
uint16_t s760_exchange_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t r;memcpy(&r,p,2);memcpy(p,&value,2);__s760_irq_restore(irq);return r;}
_Bool s760_cas_2(uint16_t *p,uint16_t *expected,uint16_t desired,int success,int failure) __asm__("__atomic_compare_exchange_2");
_Bool s760_cas_2(uint16_t *p,uint16_t *expected,uint16_t desired,int success,int failure){return s760_atomic_compare_exchange(2,p,expected,&desired,success,failure);}
uint16_t s760_fetch_add_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_fetch_add_2");
uint16_t s760_fetch_add_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old + value;memcpy(p,&next,2);r=old;__s760_irq_restore(irq);return r;}
uint16_t s760_add_fetch_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_add_fetch_2");
uint16_t s760_add_fetch_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old + value;memcpy(p,&next,2);r=next;__s760_irq_restore(irq);return r;}
uint16_t s760_fetch_sub_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_fetch_sub_2");
uint16_t s760_fetch_sub_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old - value;memcpy(p,&next,2);r=old;__s760_irq_restore(irq);return r;}
uint16_t s760_sub_fetch_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_sub_fetch_2");
uint16_t s760_sub_fetch_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old - value;memcpy(p,&next,2);r=next;__s760_irq_restore(irq);return r;}
uint16_t s760_fetch_and_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_fetch_and_2");
uint16_t s760_fetch_and_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old & value;memcpy(p,&next,2);r=old;__s760_irq_restore(irq);return r;}
uint16_t s760_and_fetch_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_and_fetch_2");
uint16_t s760_and_fetch_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old & value;memcpy(p,&next,2);r=next;__s760_irq_restore(irq);return r;}
uint16_t s760_fetch_or_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_fetch_or_2");
uint16_t s760_fetch_or_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old | value;memcpy(p,&next,2);r=old;__s760_irq_restore(irq);return r;}
uint16_t s760_or_fetch_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_or_fetch_2");
uint16_t s760_or_fetch_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old | value;memcpy(p,&next,2);r=next;__s760_irq_restore(irq);return r;}
uint16_t s760_fetch_xor_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_fetch_xor_2");
uint16_t s760_fetch_xor_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old ^ value;memcpy(p,&next,2);r=old;__s760_irq_restore(irq);return r;}
uint16_t s760_xor_fetch_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_xor_fetch_2");
uint16_t s760_xor_fetch_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=old ^ value;memcpy(p,&next,2);r=next;__s760_irq_restore(irq);return r;}
uint16_t s760_fetch_nand_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_fetch_nand_2");
uint16_t s760_fetch_nand_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=~(old & value);memcpy(p,&next,2);r=old;__s760_irq_restore(irq);return r;}
uint16_t s760_nand_fetch_2(uint16_t *p,uint16_t value,int order) __asm__("__atomic_nand_fetch_2");
uint16_t s760_nand_fetch_2(uint16_t *p,uint16_t value,int order){(void)order;valid(p,2);uint32_t irq=__s760_irq_save();uint16_t old,next,r;memcpy(&old,p,2);next=~(old & value);memcpy(p,&next,2);r=next;__s760_irq_restore(irq);return r;}
