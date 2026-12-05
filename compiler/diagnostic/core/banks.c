#include <stdint.h>
extern volatile unsigned core_bank_visit,core_bank_counts[2];
unsigned core_bank_a(unsigned,uint32_t),core_bank_b(unsigned,uint32_t);
__attribute__((section(".text.core_bank_a"),noinline))
unsigned core_bank_a(unsigned n,uint32_t v){
 core_bank_visit=1;++core_bank_counts[0];
 if(n)return core_bank_b(n-1,v+0x10001UL)+3;
 return (unsigned)(v^(v>>16))+11;
}
__attribute__((section(".text.core_bank_b"),noinline))
unsigned core_bank_b(unsigned n,uint32_t v){
 core_bank_visit=2;++core_bank_counts[1];
 if(n)return core_bank_a(n-1,v+0x20003UL)+7;
 return (unsigned)(v^(v>>16))+19;
}
