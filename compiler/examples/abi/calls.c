struct Pair { unsigned a,b; };
unsigned var_sum(unsigned count, ...) {
    __builtin_va_list ap;__builtin_va_start(ap,count);
    unsigned a=__builtin_va_arg(ap,unsigned);unsigned b=__builtin_va_arg(ap,unsigned);
    __builtin_va_list copy;__builtin_va_copy(copy,ap);
    unsigned c=__builtin_va_arg(copy,unsigned);
    __builtin_va_end(copy);__builtin_va_end(ap);return count+a+(b<<1)+(c<<2);
}
struct Pair pair_return(unsigned a,unsigned b){struct Pair p={a,b};return p;}
unsigned pair_sum(struct Pair p,unsigned extra){p.a+=extra;return p.a+p.b;}
unsigned recurse(unsigned n){if(n==0)return 7;return recurse(n-1)+3;}
unsigned long identity32(unsigned long x){return x;}
unsigned long long identity64(unsigned long long x){return x;}
extern unsigned assembly_local_alignment(volatile unsigned*);
unsigned aligned_local(unsigned x) {
    __attribute__((aligned(16))) volatile unsigned cell=x;
    return assembly_local_alignment(&cell);
}
extern unsigned assembly_varargs(unsigned count,...);
extern unsigned assembly_pair(struct Pair p,unsigned extra);
unsigned call_assembly_varargs(void){return assembly_varargs(3,(unsigned char)0x11,(signed char)-2,0x3333);}
unsigned call_assembly_pair(void){struct Pair p={0x1234,0x5678};unsigned r=assembly_pair(p,0x0102);return r+p.a;}

unsigned var_mixed(unsigned tag,...) {
    __builtin_va_list ap;__builtin_va_start(ap,tag);
    unsigned long wide=__builtin_va_arg(ap,unsigned long);
    union {double number;unsigned words[4];} u;
    u.number=__builtin_va_arg(ap,double);__builtin_va_end(ap);
    return tag+(unsigned)wide+u.words[0]+u.words[1]+u.words[2]+u.words[3];
}
extern unsigned assembly_mixed(unsigned,...);
unsigned call_assembly_mixed(void){return assembly_mixed(3,0x12345678UL,-2.5f);}

struct __attribute__((aligned(16))) AlignedPair {unsigned x;};
unsigned aligned_byval(struct AlignedPair p,unsigned extra){return assembly_local_alignment(&p.x)+extra;}
extern unsigned assembly_aligned(struct AlignedPair,unsigned);
unsigned call_assembly_aligned(void){struct AlignedPair p={0x1234};return assembly_aligned(p,0x0102)+p.x;}
unsigned var_pair(unsigned tag,...){__builtin_va_list ap;__builtin_va_start(ap,tag);struct Pair p=__builtin_va_arg(ap,struct Pair);__builtin_va_end(ap);return tag+p.a+(p.b<<1);}
extern unsigned assembly_var_pair(unsigned,...);
unsigned call_assembly_var_pair(void){struct Pair p={0x1234,0x5678};return assembly_var_pair(3,p)+p.a;}
float identity_float(float x){return x;}
double identity_double(double x){return x;}

signed char signed_echo(signed char x){return x;}
unsigned char byte_echo(unsigned char x){return x;}
_Bool bool_echo(_Bool x){return x;}
