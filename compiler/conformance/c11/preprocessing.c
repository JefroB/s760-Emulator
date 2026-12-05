#include <stdbool.h>
#include <iso646.h>
#define STR_(x) #x
#define STR(x) STR_(x)
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#define SUM(first,...) ((first)+(__VA_ARGS__))
#define WRAPPED(value) ((value) * 2)
#if !defined(__STDC__) || __STDC_VERSION__ != 201112L || __STDC_HOSTED__ != 0
#error unexpected language profile
#endif
#if (2+3*4)!=14
#error preprocessing arithmetic
#endif
#define SELECTED 19
static const int JOIN(selected,_value)=SELECTED;
#undef SELECTED
#line 100 "c11-preprocessor-witness.c"
_Static_assert(__LINE__==100,"line control");
_Static_assert(sizeof(STR(JOIN(value,17)))==8,"expansion/stringification");
int preprocessing(void){return SUM(selected_value,WRAPPED(3)) + (true and not false);}
