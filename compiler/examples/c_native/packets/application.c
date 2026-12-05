/* Authored language/packet-processing application; no implementation headers. */
#include "packet.h"
#include <stdalign.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <iso646.h>
#include <stdlib.h>
#include <string.h>
#define CAT_(a,b) a##b
#define CAT(a,b) CAT_(a,b)
#define TEXT_(x) #x
#define TEXT(x) TEXT_(x)
#if __STDC_VERSION__ != 201112L || __STDC_HOSTED__
#error requires the freestanding C11 profile
#endif
_Static_assert(sizeof(int)==2 && sizeof(long)==4 && sizeof(long long)==8,"integer ABI");
_Static_assert(sizeof(Packet)==8 && offsetof(Packet,count)==4,"packet layout");
_Static_assert(alignof(uint64_t)==2 && sizeof(void *)==2,"near ABI");
volatile uint64_t app_results[64];
volatile uint16_t app_count,app_stage;
_Alignas(2) volatile uint8_t tx_byte;
volatile uint16_t tx_word;
static _Atomic(uint32_t) total;
static atomic_flag flag=ATOMIC_FLAG_INIT;
static volatile uint64_t numerator=0xfedcba9876543210ULL,denominator=0x1234567ULL;
static void emit(uint64_t value){app_results[app_count++]=value;}
static void restricted_copy(uint8_t *restrict d,const uint8_t *restrict s,size_t n){while(n--)*d++=*s++;}
void app_run(void){
    app_count=0;
    Packet original={.tag=9,.delta=-17,.channel=23,.count=0x89abcdefUL};
    Packet next=advance(original);
    emit(sizeof(Packet));emit(offsetof(Packet,count));
    emit(next.tag);emit((uint16_t)next.delta);emit(next.channel);emit(next.count);
    emit(original.tag);emit((uint16_t)original.delta);emit(original.count);
    union { uint32_t word;uint8_t bytes[4]; } u={.word=0x76543210UL};
    emit(u.bytes[0]+((uint16_t)u.bytes[3]<<8));
    int sparse[7]={[1]=3,[5]=19};unsigned sum=0;for(unsigned i=0;i<7;++i)sum+=sparse[i];emit(sum);
    emit(((Packet){.tag=7,.delta=-2,.count=31}).count);
    int side_effect=0;emit(_Generic(side_effect++,int:13,default:99));emit(side_effect);
    emit(choose(12,5));emit(summarize(3,(char)-3,17,255,0x12345678UL,(float)7.5));
    uint16_t (*transform)(uint16_t)=curve_entry;emit(transform(37));
    emit(assembly_mix(0x1234,0xa55a));emit(assembly_callback(51));
    emit(((uintptr_t)packet_scratch&15)==0);emit(alignof(max_align_t));
    Payload *p=malloc(sizeof(Payload)+9);p->size=9;
    uint8_t source[]={1,3,5,7,9,11,13,15,17};restricted_copy(p->bytes,source,9);
    sum=0;for(unsigned i=0;i<p->size;++i)sum+=p->bytes[i];emit(sum);free(p);
    emit(packet_token);emit(token_advance());emit(packet_token);emit(token_address()==&packet_token);
    emit(local_token());emit(local_token());emit(zero_token());emit(zero_token());
    emit(inline_bias(15));
    emit(numerator/denominator);emit(numerator%denominator);
    emit((uint16_t)((int16_t)-300>>3));
    bool truth=(original.tag==9) and not (original.delta==0);emit(truth);
    emit(TEXT(CAT(value,17))[5]=='1');
    int counter=0;for(unsigned i=0;i<9;++i){if(i==2)continue;if(i==7)break;counter+=i;}
    switch(counter){case 19:counter=83;break;default:counter=99;}emit(counter);
    unsigned index=3;do{--index;}while(index);if(!index)goto finished;emit(0xdead);
finished:
    atomic_init(&total,10);emit(atomic_fetch_add_explicit(&total,7,memory_order_acq_rel));
    uint32_t expected=17;emit(atomic_compare_exchange_strong(&total,&expected,31));
    emit(atomic_load(&total));emit(atomic_flag_test_and_set(&flag));emit(atomic_flag_test_and_set(&flag));atomic_flag_clear(&flag);
    app_stage=1;
    tx_byte=0x11;tx_word=0x3456;uint8_t a=tx_byte;tx_byte=(uint8_t)(a+0x22);uint16_t b=tx_word;tx_word=(uint16_t)(b^0xffff);
    app_stage=2;emit(tx_byte);emit(tx_word);
}
