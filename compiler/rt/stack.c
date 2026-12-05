/* Canary/budget API complements automatic compiler frame/allocation bounds.
 * Startup selects and initializes the fixed near stack before language entry. */
#include <s760/runtime.h>
static uint16_t bottom,top;
void s760_stack_init(uint16_t low,uint16_t high){
    if((low&1) || (high&1) || low<0x1000 || high>0x2000 || low>=high || high-low<32)__s760_runtime_fail(6);
    bottom=low;top=high;*(volatile uint16_t *)low=0x769c;
}
void s760_stack_check(size_t bytes){
    uint16_t sp=__s760_stack_pointer();
    if(!bottom || sp<bottom+264 || sp>top || bytes>sp-bottom-264 || *(volatile uint16_t *)bottom!=0x769c)__s760_runtime_fail(2);
}
