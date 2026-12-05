#ifndef SEQUENCE_H
#define SEQUENCE_H
#include <stdint.h>
typedef struct { uint16_t tick;uint8_t note,velocity; } Event;
typedef struct { uint8_t note,velocity;uint32_t start,end; } Voice;
typedef struct { Voice voices[4];uint16_t stolen;uint64_t energy;uint32_t hash; } Engine;
void engine_init(Engine *);
void engine_note(Engine *,Event);
uint32_t engine_render(Engine *,uint32_t);
extern const Event song[12];
#endif
