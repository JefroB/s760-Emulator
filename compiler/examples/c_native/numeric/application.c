#include "numeric.h"
volatile uint64_t app_results[64];
volatile uint16_t app_count;
static volatile float a_values[]={-4,-3,-2,-1,0,1,2,3};
static volatile double twice_a_values[]={-8,-6,-4,-2,0,2,4,6};
static volatile double b_values[]={0.875,0.75,0.625,0.5,0.375,0.25,0.125,0};
void app_run(void){
    app_count=0;
    for(unsigned i=0;i<8;++i){
        Metrics a={a_values[i],twice_a_values[i],0x1122334455667788ULL+i};
        Metrics b={(float)b_values[i],b_values[i],0};Metrics r=combine(a,b);
        union{float f;uint32_t u;} f={r.single};union{double f;uint64_t u;} d={r.pair};
        app_results[app_count++]=f.u;app_results[app_count++]=d.u;
        app_results[app_count++]=r.weight;app_results[app_count++]=(uint16_t)(int16_t)r.single;
    }
}
