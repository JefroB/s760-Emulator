#include "layout.h"
struct Record abi_record={'A',0x12345678UL,'Z'};
struct Packed abi_packed={'A',0x12345678UL,'Z'};
struct Bits abi_bits={5,19,0xa7};
struct SplitBits abi_split={0x5a,5,0x1234};
struct FarAddress abi_far={0x12345678UL};
float abi_float=1.0f;
double abi_double=-2.5;
long double abi_long_double=-0.0L;
void *abi_null_data=0;
void (*abi_null_function)(void)=0;
int abi_negative_conversion=(int)65535u;
int abi_negative_shift=(-3 >> 1);
