/* Dedicated data window2 aperture. Ordinary near objects stay in windows0/1.
 * Interrupts may run between chunks and see the original complete mapping. */
#include <s760/bank.h>
#include <s760/runtime.h>
static void transfer(void *near,s760_far_address far,size_t n,int write){
    uintptr_t a=(uintptr_t)near;
    if(a<0x200 || a>=0x8000 || n>0x8000U-a || far<0x200UL ||
       far>0xfc000UL || (uint32_t)n>0xfc000UL-far)__s760_runtime_fail(9);
    /* The public contract requires identity-mapped fixed near windows0/1.
     * Reject a changed mapping and overlapping physical intervals up front. */
    if(*(volatile uint16_t *)0x108!=0 || *(volatile uint16_t *)0x10a!=16 ||
       (n && far<(uint32_t)a+n && (uint32_t)a<far+n))__s760_runtime_fail(9);
    volatile uint16_t *selector=(volatile uint16_t *)0x10c;
    unsigned char *p=near;
    while(n){
        size_t offset=(size_t)(far&0x3fffUL),chunk=0x4000U-offset;
        if(chunk>n)chunk=n;
        uint32_t irq=__s760_irq_save();uint16_t previous=*selector;
        *selector=(uint16_t)((far&~0x3fffUL)>>10);
        volatile unsigned char *aperture=(volatile unsigned char *)(0x8000U+offset);
        for(size_t i=0;i<chunk;++i){if(write)aperture[i]=p[i];else p[i]=aperture[i];}
        *selector=previous;__s760_irq_restore(irq);
        far+=chunk;p+=chunk;n-=chunk;
    }
}
void s760_far_read(void *p,s760_far_address a,size_t n){transfer(p,a,n,0);}
void s760_far_write(s760_far_address a,const void *p,size_t n){transfer((void *)p,a,n,1);}
