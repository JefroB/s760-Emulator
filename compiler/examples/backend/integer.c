#include "../../include/s760/mmio.h"
/* Defined-behavior target-width cases; observed expectations are authored in Python. */
typedef unsigned long u32;
typedef unsigned long long u64;
union Result { unsigned short words[4]; u32 narrow; u64 wide; };
volatile union Result backend_results[40];
volatile unsigned backend_input=7;
unsigned backend_atomic=0x1234;
volatile u32 backend_left=0xfffffff1UL,backend_right=0x12345678UL;
volatile u64 backend_wide=0x8123456789abcdefULL;
struct __attribute__((packed)) Packed { unsigned char byte;u32 value; };
volatile struct Packed backend_packed={0x5a,0x89abcdefUL};
struct Bits { unsigned a:3,b:5,c:8; };
volatile struct Bits backend_bits={5,19,0xa7};
extern unsigned backend_opaque(unsigned);
__attribute__((noinline)) u32 add32(u32 a,u32 b){return a+b;}
__attribute__((noinline)) u64 sub64(u64 a,u64 b){return a-b;}
__attribute__((noinline)) unsigned compare32(long a,long b){return a<b;}
__attribute__((noinline)) unsigned shift16(unsigned a,unsigned b){return a<<b;}
__attribute__((noinline)) u32 shift32(u32 a,unsigned b){return a>>b;}
__attribute__((noinline)) u64 shift64(u64 a,unsigned b){return a>>b;}
__attribute__((noinline)) u64 left64(u64 a,unsigned b){return a<<b;}
__attribute__((noinline)) long signedshift32(long a,unsigned b){return a>>b;}
__attribute__((noinline)) unsigned rotate16(unsigned x,unsigned n){n&=15;return (x<<n)|(x>>((16-n)&15));}
__attribute__((noinline)) unsigned char byte_product(unsigned char a,unsigned char b){return a*b;}
__attribute__((noinline)) unsigned word_product(unsigned a,unsigned b){return a*b;}
__attribute__((noinline)) unsigned select16(unsigned a,unsigned b){return a>b?a:b;}
__attribute__((noinline)) unsigned switch16(unsigned x){switch(x){case 1:return 12;case 3:return 55;case 6:return 9;case 10:return 100;default:return x+1;}}
__attribute__((noinline)) unsigned dynamic_frame(unsigned n){volatile unsigned x[n];for(unsigned i=0;i<n;++i)x[i]=backend_opaque(i+3);return x[n-1];}
__attribute__((noinline)) unsigned aligned_frame(unsigned x){__attribute__((aligned(32))) volatile unsigned a[24];a[23]=backend_opaque(x);return a[23]+1;}
__attribute__((noinline)) unsigned large_frame(unsigned x){volatile unsigned a[300];a[0]=backend_opaque(x);a[299]=backend_opaque(x+1);return a[0]+a[299];}
__attribute__((noinline)) unsigned mmio_effects(void){
 s760_mmio_write8(0x380,0x11);
 s760_mmio_write16(0x382,0x3456);
 s760_compiler_barrier();
 unsigned first=s760_mmio_read8(0x380);
 s760_mmio_write8(0x381,0x22);
 s760_memory_barrier();
 return first+s760_mmio_read16(0x382);
}
volatile unsigned backend_pressure_in[30]={128,385,642,899,1156,1413,1670,1927,2184,2441,2698,2955,3212,3469,3726,3983,4240,4497,4754,5011,5268,5525,5782,6039,6296,6553,6810,7067,7324,7581};
volatile unsigned backend_pressure_out[30];
__attribute__((noinline)) unsigned pressure(unsigned n){
 unsigned v0=backend_pressure_in[0];
 unsigned v1=backend_pressure_in[1];
 unsigned v2=backend_pressure_in[2];
 unsigned v3=backend_pressure_in[3];
 unsigned v4=backend_pressure_in[4];
 unsigned v5=backend_pressure_in[5];
 unsigned v6=backend_pressure_in[6];
 unsigned v7=backend_pressure_in[7];
 unsigned v8=backend_pressure_in[8];
 unsigned v9=backend_pressure_in[9];
 unsigned v10=backend_pressure_in[10];
 unsigned v11=backend_pressure_in[11];
 unsigned v12=backend_pressure_in[12];
 unsigned v13=backend_pressure_in[13];
 unsigned v14=backend_pressure_in[14];
 unsigned v15=backend_pressure_in[15];
 unsigned v16=backend_pressure_in[16];
 unsigned v17=backend_pressure_in[17];
 unsigned v18=backend_pressure_in[18];
 unsigned v19=backend_pressure_in[19];
 unsigned v20=backend_pressure_in[20];
 unsigned v21=backend_pressure_in[21];
 unsigned v22=backend_pressure_in[22];
 unsigned v23=backend_pressure_in[23];
 unsigned v24=backend_pressure_in[24];
 unsigned v25=backend_pressure_in[25];
 unsigned v26=backend_pressure_in[26];
 unsigned v27=backend_pressure_in[27];
 unsigned v28=backend_pressure_in[28];
 unsigned v29=backend_pressure_in[29];
 unsigned r=backend_opaque(n);
 backend_pressure_out[0]=v0^(r<<0);
 backend_pressure_out[1]=v1^(r<<1);
 backend_pressure_out[2]=v2^(r<<2);
 backend_pressure_out[3]=v3^(r<<3);
 backend_pressure_out[4]=v4^(r<<0);
 backend_pressure_out[5]=v5^(r<<1);
 backend_pressure_out[6]=v6^(r<<2);
 backend_pressure_out[7]=v7^(r<<3);
 backend_pressure_out[8]=v8^(r<<0);
 backend_pressure_out[9]=v9^(r<<1);
 backend_pressure_out[10]=v10^(r<<2);
 backend_pressure_out[11]=v11^(r<<3);
 backend_pressure_out[12]=v12^(r<<0);
 backend_pressure_out[13]=v13^(r<<1);
 backend_pressure_out[14]=v14^(r<<2);
 backend_pressure_out[15]=v15^(r<<3);
 backend_pressure_out[16]=v16^(r<<0);
 backend_pressure_out[17]=v17^(r<<1);
 backend_pressure_out[18]=v18^(r<<2);
 backend_pressure_out[19]=v19^(r<<3);
 backend_pressure_out[20]=v20^(r<<0);
 backend_pressure_out[21]=v21^(r<<1);
 backend_pressure_out[22]=v22^(r<<2);
 backend_pressure_out[23]=v23^(r<<3);
 backend_pressure_out[24]=v24^(r<<0);
 backend_pressure_out[25]=v25^(r<<1);
 backend_pressure_out[26]=v26^(r<<2);
 backend_pressure_out[27]=v27^(r<<3);
 backend_pressure_out[28]=v28^(r<<0);
 backend_pressure_out[29]=v29^(r<<1);
 unsigned sum=0;for(unsigned i=0;i<30;++i)sum^=backend_pressure_out[i];return sum;
}
__attribute__((noinline)) unsigned distant_branch(unsigned n){if(n&1){
backend_pressure_out[0]=n+0;
backend_pressure_out[0]=n+1;
backend_pressure_out[0]=n+2;
backend_pressure_out[0]=n+3;
backend_pressure_out[0]=n+4;
backend_pressure_out[0]=n+5;
backend_pressure_out[0]=n+6;
backend_pressure_out[0]=n+7;
backend_pressure_out[0]=n+8;
backend_pressure_out[0]=n+9;
backend_pressure_out[0]=n+10;
backend_pressure_out[0]=n+11;
backend_pressure_out[0]=n+12;
backend_pressure_out[0]=n+13;
backend_pressure_out[0]=n+14;
backend_pressure_out[0]=n+15;
backend_pressure_out[0]=n+16;
backend_pressure_out[0]=n+17;
backend_pressure_out[0]=n+18;
backend_pressure_out[0]=n+19;
backend_pressure_out[0]=n+20;
backend_pressure_out[0]=n+21;
backend_pressure_out[0]=n+22;
backend_pressure_out[0]=n+23;
backend_pressure_out[0]=n+24;
backend_pressure_out[0]=n+25;
backend_pressure_out[0]=n+26;
backend_pressure_out[0]=n+27;
backend_pressure_out[0]=n+28;
backend_pressure_out[0]=n+29;
backend_pressure_out[0]=n+30;
backend_pressure_out[0]=n+31;
backend_pressure_out[0]=n+32;
backend_pressure_out[0]=n+33;
backend_pressure_out[0]=n+34;
backend_pressure_out[0]=n+35;
backend_pressure_out[0]=n+36;
backend_pressure_out[0]=n+37;
backend_pressure_out[0]=n+38;
backend_pressure_out[0]=n+39;
return n+0x55;}else{return n+0xaa;}}
void backend_run(void){
 for(unsigned i=0;i<40;++i)backend_results[i].wide=0;
 unsigned n=backend_input;u32 a=backend_left,b=backend_right;u64 w=backend_wide;
 backend_results[0].narrow=add32(a,b);
 backend_results[1].wide=sub64(w,0x123456789abcdef0ULL);
 backend_results[2].narrow=compare32((long)a,(long)b);
 backend_results[3].narrow=shift16(0x1234,n);
 backend_results[4].narrow=shift32(a,n);
 backend_results[5].wide=shift64(w,n+16);
 backend_results[6].narrow=select16(0x8000,n);
 backend_results[7].narrow=switch16(n-1);
 backend_results[8].narrow=backend_packed.value;
 backend_bits.b=n;
 backend_results[9].narrow=backend_bits.a+backend_bits.b+backend_bits.c;
 backend_results[10].narrow=dynamic_frame(n);
 backend_results[11].narrow=aligned_frame(n);
 backend_results[12].narrow=large_frame(n);
 backend_results[13].narrow=(unsigned)(signed char)(n+0x80);
 backend_results[14].narrow=(unsigned char)(n+0xf8);
 backend_results[18].narrow=mmio_effects();
 backend_results[20].narrow=pressure(n);
 backend_results[21].narrow=distant_branch(n);
 backend_results[23].narrow=shift32(a,16);
 backend_results[24].narrow=shift32(a,31);
 backend_results[25].wide=shift64(w,0);
 backend_results[26].wide=shift64(w,32);
 backend_results[27].wide=shift64(w,63);
 backend_results[28].narrow=(u32)signedshift32((long)a,31);
 backend_results[29].wide=left64(w,33);
 backend_results[30].wide=left64(w,63);
 backend_results[22].narrow=__atomic_fetch_add(&backend_atomic,n,__ATOMIC_SEQ_CST);
 unsigned expected=0x9999;
 backend_results[32].narrow=__atomic_compare_exchange_n(&backend_atomic,&expected,0,0,__ATOMIC_SEQ_CST,__ATOMIC_ACQUIRE);
 backend_results[33].narrow=expected;
 backend_results[34].narrow=__atomic_compare_exchange_n(&backend_atomic,&expected,n+0x8000,0,__ATOMIC_SEQ_CST,__ATOMIC_ACQUIRE);
 backend_results[35].narrow=backend_atomic;
 backend_results[36].narrow=rotate16(0x8931,n);
 backend_results[37].narrow=byte_product(n+200,3);
 backend_results[38].narrow=word_product(n,n+0x321);
 backend_results[39].narrow=0xa55a;
}
