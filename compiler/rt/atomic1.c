#include "atomic_private.h"
uint8_t s760_load_1(const uint8_t *p,int order) __asm__("__atomic_load_1");
uint8_t s760_load_1(const uint8_t *p,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t r;memcpy(&r,p,1);__s760_irq_restore(irq);return r;}
void s760_store_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_store_1");
void s760_store_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();memcpy(p,&value,1);__s760_irq_restore(irq);}
uint8_t s760_exchange_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_exchange_1");
uint8_t s760_exchange_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t r;memcpy(&r,p,1);memcpy(p,&value,1);__s760_irq_restore(irq);return r;}
_Bool s760_cas_1(uint8_t *p,uint8_t *expected,uint8_t desired,int success,int failure) __asm__("__atomic_compare_exchange_1");
_Bool s760_cas_1(uint8_t *p,uint8_t *expected,uint8_t desired,int success,int failure){return s760_atomic_compare_exchange(1,p,expected,&desired,success,failure);}
uint8_t s760_fetch_add_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_fetch_add_1");
uint8_t s760_fetch_add_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old + value;memcpy(p,&next,1);r=old;__s760_irq_restore(irq);return r;}
uint8_t s760_add_fetch_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_add_fetch_1");
uint8_t s760_add_fetch_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old + value;memcpy(p,&next,1);r=next;__s760_irq_restore(irq);return r;}
uint8_t s760_fetch_sub_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_fetch_sub_1");
uint8_t s760_fetch_sub_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old - value;memcpy(p,&next,1);r=old;__s760_irq_restore(irq);return r;}
uint8_t s760_sub_fetch_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_sub_fetch_1");
uint8_t s760_sub_fetch_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old - value;memcpy(p,&next,1);r=next;__s760_irq_restore(irq);return r;}
uint8_t s760_fetch_and_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_fetch_and_1");
uint8_t s760_fetch_and_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old & value;memcpy(p,&next,1);r=old;__s760_irq_restore(irq);return r;}
uint8_t s760_and_fetch_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_and_fetch_1");
uint8_t s760_and_fetch_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old & value;memcpy(p,&next,1);r=next;__s760_irq_restore(irq);return r;}
uint8_t s760_fetch_or_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_fetch_or_1");
uint8_t s760_fetch_or_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old | value;memcpy(p,&next,1);r=old;__s760_irq_restore(irq);return r;}
uint8_t s760_or_fetch_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_or_fetch_1");
uint8_t s760_or_fetch_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old | value;memcpy(p,&next,1);r=next;__s760_irq_restore(irq);return r;}
uint8_t s760_fetch_xor_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_fetch_xor_1");
uint8_t s760_fetch_xor_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old ^ value;memcpy(p,&next,1);r=old;__s760_irq_restore(irq);return r;}
uint8_t s760_xor_fetch_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_xor_fetch_1");
uint8_t s760_xor_fetch_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=old ^ value;memcpy(p,&next,1);r=next;__s760_irq_restore(irq);return r;}
uint8_t s760_fetch_nand_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_fetch_nand_1");
uint8_t s760_fetch_nand_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=~(old & value);memcpy(p,&next,1);r=old;__s760_irq_restore(irq);return r;}
uint8_t s760_nand_fetch_1(uint8_t *p,uint8_t value,int order) __asm__("__atomic_nand_fetch_1");
uint8_t s760_nand_fetch_1(uint8_t *p,uint8_t value,int order){(void)order;valid(p,1);uint32_t irq=__s760_irq_save();uint8_t old,next,r;memcpy(&old,p,1);next=~(old & value);memcpy(p,&next,1);r=next;__s760_irq_restore(irq);return r;}
