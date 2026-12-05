#include <stdalign.h>
#include <stdnoreturn.h>
#include <stddef.h>
#include <stdint.h>
typedef struct { union { int value;unsigned bits; }; struct {char marker;}; } Anonymous;
_Static_assert(offsetof(Anonymous,marker)==2 && sizeof(Anonymous)==4,"anonymous layout");
_Alignas(32) unsigned char aligned_storage[32];
enum Kind { OFF=-3,ON=700 };
_Static_assert(sizeof(enum Kind)==2,"enum ABI");
static unsigned fixed[4]={1,2,3,4};
int *compound_pointer=(int[]){7,8,9};
inline int inline_identity(int x){return x;}
static inline int local_identity(int x){return x;}
void qualified(unsigned n,int output[restrict static 4],const int input[restrict static 4]){
    for(unsigned i=0;i<n && i<4;++i)output[i]=input[i];
}
noreturn void never_returns(void){for(;;){}}
int declarations(void){Anonymous a={.bits=9,.marker='x'};return local_identity(a.value)+compound_pointer[2]+fixed[0];}
