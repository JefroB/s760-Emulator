/* A deterministic four-voice scheduling/energy model for an authored synth.
 * This computes event scheduling only; it does not claim a hardware audio BSP. */
#include "sequence.h"
void engine_init(Engine *e){
    for(unsigned i=0;i<4;++i)e->voices[i]=(Voice){0};
    e->stolen=0;e->energy=0;e->hash=2166136261UL;
}
void engine_note(Engine *e,Event event){
    if(!event.velocity){for(unsigned i=0;i<4;++i)if(e->voices[i].note==event.note)e->voices[i].velocity=0;return;}
    unsigned slot=4;
    for(unsigned i=0;i<4;++i)if(!e->voices[i].velocity){slot=i;break;}
    if(slot==4){slot=0;for(unsigned i=1;i<4;++i)if(e->voices[i].start<e->voices[slot].start)slot=i;++e->stolen;}
    e->voices[slot]=(Voice){event.note,event.velocity,event.tick,(uint32_t)event.tick+17};
}
uint32_t engine_render(Engine *e,uint32_t tick){
    uint32_t sum=0;
    for(unsigned i=0;i<4;++i){Voice *v=e->voices+i;
        if(v->velocity && tick>=v->end)v->velocity=0;
        if(v->velocity){uint32_t level=(uint32_t)v->velocity*(v->note+1);sum+=level;e->energy+=(uint64_t)level*level;}
    }
    e->hash=(e->hash^sum)*16777619UL;return sum;
}
