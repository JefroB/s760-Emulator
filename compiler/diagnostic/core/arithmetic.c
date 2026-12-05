#include <stdint.h>
void core_record(unsigned);
static volatile uint16_t left16[]={0xffff,0x8001,0x1234,0};
static volatile uint16_t right16[]={7,255,31,1};
static volatile uint32_t left32[]={0xfedcba98UL,0x80000001UL,0x12345678UL,0};
static volatile uint32_t right32[]={0x12345UL,255,31,1};
static void wide(uint32_t n){core_record(n);core_record(n>>16);}
void core_arithmetic(void){
 for(unsigned i=0;i<4;++i){uint16_t a=left16[i],b=right16[i];
  core_record(a+b);core_record(a*b);core_record(a/b);core_record(a%b);core_record(a>>3);core_record((uint16_t)(a<<5));
 }
 for(unsigned i=0;i<4;++i){uint32_t a=left32[i],b=right32[i];
  wide(a*b);wide(a/b);wide(a%b);wide((a>>13)^(a<<7));
 }
 volatile int16_t a=-12345,b=37;core_record(a/b);core_record(a%b);
 volatile int32_t c=-123456789L,d=12345;wide(c/d);wide(c%d);
}
