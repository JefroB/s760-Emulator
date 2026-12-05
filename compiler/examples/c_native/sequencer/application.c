#include "sequence.h"
#include <stdint.h>
volatile uint64_t app_results[64];
volatile uint16_t app_count;
static Engine engine;
void app_run(void){
    engine_init(&engine);app_count=0;unsigned next=0;
    for(uint32_t tick=0;tick<40;++tick){
        while(next<12 && song[next].tick==tick)engine_note(&engine,song[next++]);
        app_results[app_count++]=engine_render(&engine,tick);
    }
    app_results[app_count++]=engine.stolen;app_results[app_count++]=engine.energy;
    app_results[app_count++]=engine.hash;
    for(unsigned i=0;i<4;++i)app_results[app_count++]=engine.voices[i].note+((uint16_t)engine.voices[i].velocity<<8);
}
