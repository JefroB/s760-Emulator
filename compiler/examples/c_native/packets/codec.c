#include "packet.h"
#include <stdarg.h>
extern inline uint16_t inline_bias(uint16_t);
_Thread_local uint16_t packet_token=0x760;
_Alignas(16) uint8_t packet_scratch[16];
Packet advance(Packet p){p.tag+=2;p.delta-=3;p.channel+=1;p.count+=0x10003UL;return p;}
uint32_t choose(unsigned n,unsigned k){if(!k || k==n)return 1;return choose(n-1,k-1)+choose(n-1,k);}
uint64_t summarize(unsigned n,...){
    va_list a,b;va_start(a,n);va_copy(b,a);
    uint64_t r=0;for(unsigned i=0;i<n;++i)r+=(uint16_t)va_arg(a,int);
    r+=va_arg(a,uint32_t);r+=(uint16_t)va_arg(a,double);
    r+=(uint16_t)va_arg(b,int);va_end(a);va_end(b);return r;
}
uint16_t curve_linear(uint16_t v){return v*3+7;}
uint16_t token_advance(void){return ++packet_token;}
uint16_t *token_address(void){return &packet_token;}
uint16_t local_token(void){static _Thread_local uint16_t local=9;return local++;}
uint16_t zero_token(void){static _Thread_local uint16_t zero;return zero++;}
