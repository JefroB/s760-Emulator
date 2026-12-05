#ifndef PACKET_H
#define PACKET_H
#include <stdint.h>
#include <stddef.h>
typedef struct { uint8_t tag; signed int delta:7; unsigned int channel:5; uint32_t count; } Packet;
typedef struct { uint16_t size; uint8_t bytes[]; } Payload;
inline uint16_t inline_bias(uint16_t value){return value+5;}
extern _Thread_local uint16_t packet_token;
extern volatile uint64_t app_results[64];
extern volatile uint16_t app_count,app_stage;
extern volatile uint8_t tx_byte;
extern volatile uint16_t tx_word;
extern _Alignas(16) uint8_t packet_scratch[16];
Packet advance(Packet);
uint32_t choose(unsigned,unsigned);
uint64_t summarize(unsigned,...);
uint16_t curve_linear(uint16_t);
uint16_t curve_entry(uint16_t);
uint16_t assembly_mix(uint16_t,uint16_t);
uint16_t assembly_callback(uint16_t);
uint16_t token_advance(void);
uint16_t *token_address(void);
uint16_t local_token(void);
uint16_t zero_token(void);
#endif
