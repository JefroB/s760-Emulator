/* S-760 ABI-v1 integer helpers. Word algorithms avoid recursive wide libcalls.
 * Unsigned operations are modulo 2^N. Signed division truncates toward zero;
 * division by zero is a terminal runtime failure. MIN/-1 returns MIN bits.
 */
#include <stdint.h>
typedef uint16_t W;
typedef union { uint64_t u; int64_t s; W w[4]; } U64;
typedef union { uint32_t u; int32_t s; W w[2]; } U32;
_Noreturn void __s760_runtime_fail(unsigned);
/* Explicit calls prevent optimization narrowing byte arithmetic into itself. */
int16_t __divhi3(int16_t,int16_t);
uint16_t __udivhi3(uint16_t,uint16_t);
int16_t __modhi3(int16_t,int16_t);
uint16_t __umodhi3(uint16_t,uint16_t);
int8_t __divqi3(int8_t a,int8_t b){return __divhi3(a,b);}
uint8_t __udivqi3(uint8_t a,uint8_t b){return __udivhi3(a,b);}
int8_t __modqi3(int8_t a,int8_t b){return __modhi3(a,b);}
uint8_t __umodqi3(uint8_t a,uint8_t b){return __umodhi3(a,b);}
static void zero(W *a,unsigned n){while(n) a[--n]=0;}
static void copy(W *d,const W *s,unsigned n){while(n){--n;d[n]=s[n];}}
static void neg(W *a,unsigned n){unsigned i;W c=1;for(i=0;i<n;++i){W v=(W)~a[i];a[i]=v+c;c=a[i]<v;}}
static void add(W *a,const W *b,unsigned n){unsigned i;W c=0;for(i=0;i<n;++i){W v=a[i]+b[i],t=v+c;c=(v<a[i])|(t<v);a[i]=t;}}
static W shl(W *a,unsigned n,W bit){unsigned i;for(i=0;i<n;++i){W v=a[i];a[i]=(v<<1)|bit;bit=v>>15;}return bit;}
static void shr(W *a,unsigned n,W bit){while(n){W v=a[--n];a[n]=(v>>1)|(bit<<15);bit=v&1;}}
static int ge(const W *a,const W *b,unsigned n){while(n){--n;if(a[n]!=b[n])return a[n]>b[n];}return 1;}
static void sub(W *a,const W *b,unsigned n){unsigned i;W c=0;for(i=0;i<n;++i){W v=a[i]-b[i],t=v-c;c=(a[i]<b[i])|(v<c);a[i]=t;}}
static void product(W *r,const W *a,const W *b,unsigned n){W x[4];unsigned i;copy(x,a,n);zero(r,n);for(i=0;i<(n<<4);++i){if((b[i>>4]>>(i&15))&1)add(r,x,n);shl(x,n,0);}}
static void divide(W *q,W *r,const W *a,const W *b,unsigned n){W d[5],any=0;unsigned i;zero(q,n);zero(r,n+1);copy(d,b,n);d[n]=0;for(i=0;i<n;++i)any|=b[i];if(!any)__s760_runtime_fail(1);i=n<<4;while(i){--i;shl(r,n+1,(a[i>>4]>>(i&15))&1);if(ge(r,d,n+1)){sub(r,d,n+1);q[i>>4]|=(W)1<<(i&15);}}}
static void signed_divide(W *out,const W *a,const W *b,unsigned n,unsigned rem){W x[4],y[4],q[4],r[5];unsigned sa=a[n-1]>>15,sb=b[n-1]>>15;copy(x,a,n);copy(y,b,n);if(sa)neg(x,n);if(sb)neg(y,n);divide(q,r,x,y,n);copy(out,rem?r:q,n);if(rem?sa:(sa^sb))neg(out,n);}
uint16_t __udivhi3(uint16_t av,uint16_t bv){W a=av;W b=bv;W o;W q[4],r[5];divide(q,r,&a,&b,1);copy(&o,q,1);return o;}
uint16_t __umodhi3(uint16_t av,uint16_t bv){W a=av;W b=bv;W o;W q[4],r[5];divide(q,r,&a,&b,1);copy(&o,r,1);return o;}
int16_t __divhi3(int16_t av,int16_t bv){W a=av;W b=bv;W o;signed_divide(&o,&a,&b,1,0);return o;}
int16_t __modhi3(int16_t av,int16_t bv){W a=av;W b=bv;W o;signed_divide(&o,&a,&b,1,1);return o;}
int __clzhi2(uint16_t av){W a=av;unsigned i,count=0;for(i=0;i<16;++i){unsigned k=15-i;if(((&a)[k>>4]>>(k&15))&1)break;++count;}return count;}
int __ctzhi2(uint16_t av){W a=av;unsigned i,count=0;for(i=0;i<16;++i){unsigned k=i;if(((&a)[k>>4]>>(k&15))&1)break;++count;}return count;}
int __popcounthi2(uint16_t av){W a=av;unsigned i,count=0;for(i=0;i<16;++i)count+=((&a)[i>>4]>>(i&15))&1;return count;}
int __parityhi2(uint16_t av){W a=av;unsigned i,count=0;for(i=0;i<16;++i)count+=((&a)[i>>4]>>(i&15))&1;return count&1;}
uint32_t __udivsi3(uint32_t av,uint32_t bv){U32 a={.u=av};U32 b={.u=bv};U32 o;W q[4],r[5];divide(q,r,a.w,b.w,2);copy(o.w,q,2);return o.u;}
uint32_t __umodsi3(uint32_t av,uint32_t bv){U32 a={.u=av};U32 b={.u=bv};U32 o;W q[4],r[5];divide(q,r,a.w,b.w,2);copy(o.w,r,2);return o.u;}
int32_t __divsi3(int32_t av,int32_t bv){U32 a={.u=av};U32 b={.u=bv};U32 o;signed_divide(o.w,a.w,b.w,2,0);return o.s;}
int32_t __modsi3(int32_t av,int32_t bv){U32 a={.u=av};U32 b={.u=bv};U32 o;signed_divide(o.w,a.w,b.w,2,1);return o.s;}
uint32_t __mulsi3(uint32_t av,uint32_t bv){U32 a={.u=av};U32 b={.u=bv};U32 o;product(o.w,a.w,b.w,2);return o.u;}
uint32_t __ashlsi3(uint32_t av,int count){U32 a={.u=av};unsigned i;W sign=0;for(i=0;i<(unsigned)count;++i)shl(a.w,2,0);return a.u;}
uint32_t __lshrsi3(uint32_t av,int count){U32 a={.u=av};unsigned i;W sign=0;for(i=0;i<(unsigned)count;++i)shr(a.w,2,sign);return a.u;}
uint32_t __ashrsi3(uint32_t av,int count){U32 a={.u=av};unsigned i;W sign=a.w[1]>>15;for(i=0;i<(unsigned)count;++i)shr(a.w,2,sign);return a.u;}
int __clzsi2(uint32_t av){U32 a={.u=av};unsigned i,count=0;for(i=0;i<32;++i){unsigned k=31-i;if((a.w[k>>4]>>(k&15))&1)break;++count;}return count;}
int __ctzsi2(uint32_t av){U32 a={.u=av};unsigned i,count=0;for(i=0;i<32;++i){unsigned k=i;if((a.w[k>>4]>>(k&15))&1)break;++count;}return count;}
int __popcountsi2(uint32_t av){U32 a={.u=av};unsigned i,count=0;for(i=0;i<32;++i)count+=(a.w[i>>4]>>(i&15))&1;return count;}
int __paritysi2(uint32_t av){U32 a={.u=av};unsigned i,count=0;for(i=0;i<32;++i)count+=(a.w[i>>4]>>(i&15))&1;return count&1;}
uint64_t __udivdi3(uint64_t av,uint64_t bv){U64 a={.u=av};U64 b={.u=bv};U64 o;W q[4],r[5];divide(q,r,a.w,b.w,4);copy(o.w,q,4);return o.u;}
uint64_t __umoddi3(uint64_t av,uint64_t bv){U64 a={.u=av};U64 b={.u=bv};U64 o;W q[4],r[5];divide(q,r,a.w,b.w,4);copy(o.w,r,4);return o.u;}
int64_t __divdi3(int64_t av,int64_t bv){U64 a={.u=av};U64 b={.u=bv};U64 o;signed_divide(o.w,a.w,b.w,4,0);return o.s;}
int64_t __moddi3(int64_t av,int64_t bv){U64 a={.u=av};U64 b={.u=bv};U64 o;signed_divide(o.w,a.w,b.w,4,1);return o.s;}
uint64_t __muldi3(uint64_t av,uint64_t bv){U64 a={.u=av};U64 b={.u=bv};U64 o;product(o.w,a.w,b.w,4);return o.u;}
uint64_t __ashldi3(uint64_t av,int count){U64 a={.u=av};unsigned i;W sign=0;for(i=0;i<(unsigned)count;++i)shl(a.w,4,0);return a.u;}
uint64_t __lshrdi3(uint64_t av,int count){U64 a={.u=av};unsigned i;W sign=0;for(i=0;i<(unsigned)count;++i)shr(a.w,4,sign);return a.u;}
uint64_t __ashrdi3(uint64_t av,int count){U64 a={.u=av};unsigned i;W sign=a.w[3]>>15;for(i=0;i<(unsigned)count;++i)shr(a.w,4,sign);return a.u;}
int __clzdi2(uint64_t av){U64 a={.u=av};unsigned i,count=0;for(i=0;i<64;++i){unsigned k=63-i;if((a.w[k>>4]>>(k&15))&1)break;++count;}return count;}
int __ctzdi2(uint64_t av){U64 a={.u=av};unsigned i,count=0;for(i=0;i<64;++i){unsigned k=i;if((a.w[k>>4]>>(k&15))&1)break;++count;}return count;}
int __popcountdi2(uint64_t av){U64 a={.u=av};unsigned i,count=0;for(i=0;i<64;++i)count+=(a.w[i>>4]>>(i&15))&1;return count;}
int __paritydi2(uint64_t av){U64 a={.u=av};unsigned i,count=0;for(i=0;i<64;++i)count+=(a.w[i>>4]>>(i&15))&1;return count&1;}
