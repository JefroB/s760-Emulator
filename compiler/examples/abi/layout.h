#ifndef S760_ABI_LAYOUT_ASSERTIONS_H
#define S760_ABI_LAYOUT_ASSERTIONS_H
#ifdef __cplusplus
#define CHECK(e) static_assert((e), #e)
#define ALIGN(T) alignof(T)
#else
#define CHECK(e) _Static_assert((e), #e)
#define ALIGN(T) _Alignof(T)
#endif
#define OFF(T,m) __builtin_offsetof(T,m)
CHECK(__S760_ABI_VERSION__==1);
CHECK(__CHAR_BIT__==8);
CHECK(sizeof(char)==1 && (char)255==-1);
CHECK(sizeof(short)==2 && sizeof(int)==2);
CHECK(sizeof(long)==4 && sizeof(long long)==8);
CHECK(sizeof(float)==4 && sizeof(double)==8 && sizeof(long double)==8);
CHECK(ALIGN(short)==2 && ALIGN(int)==2 && ALIGN(long)==2 && ALIGN(long long)==2);
CHECK(ALIGN(float)==2 && ALIGN(double)==2 && ALIGN(long double)==2);
CHECK(sizeof(void*)==2 && sizeof(void(*)(void))==2);
CHECK(sizeof(__SIZE_TYPE__)==2 && (__SIZE_TYPE__)-1==65535u);
CHECK(sizeof(__PTRDIFF_TYPE__)==2 && (__PTRDIFF_TYPE__)-1<0);
CHECK(sizeof(__WCHAR_TYPE__)==2 && (__WCHAR_TYPE__)-1<0);
CHECK(sizeof(__WINT_TYPE__)==2 && sizeof(__INTMAX_TYPE__)==8);
CHECK(__INT_MAX__==32767 && __LONG_MAX__==2147483647L);
CHECK(__SIZE_MAX__==65535u && __PTRDIFF_MAX__==32767);
CHECK(__FLT_RADIX__==2 && __FLT_MANT_DIG__==24 && __DBL_MANT_DIG__==53 && __LDBL_MANT_DIG__==53);
struct Record { char first; unsigned long wide; char last; };
union Overlay { char bytes[3]; double number; };
struct __attribute__((packed)) Packed { char first; unsigned long wide; char last; };
struct Bits { unsigned first:3; unsigned second:5; unsigned last:8; };
struct SplitBits { char lead; unsigned first:3; unsigned second:13; };
struct FarAddress { unsigned long physical; };
enum Small { E_ZERO, E_LAST=32767 };
enum UnsignedEnum { E_HIGH=65535u };
enum WideEnum { E_WIDE=65536L };
CHECK(sizeof(struct Record)==8 && ALIGN(struct Record)==2);
CHECK(OFF(struct Record,wide)==2 && OFF(struct Record,last)==6);
CHECK(sizeof(union Overlay)==8 && ALIGN(union Overlay)==2);
CHECK(sizeof(struct Packed)==6 && ALIGN(struct Packed)==1);
CHECK(OFF(struct Packed,wide)==1 && OFF(struct Packed,last)==5);
CHECK(sizeof(struct Bits)==2 && ALIGN(struct Bits)==2);
CHECK(sizeof(struct SplitBits)==4 && ALIGN(struct SplitBits)==2);
CHECK(sizeof(struct FarAddress)==4 && ALIGN(struct FarAddress)==2);
CHECK(sizeof(enum Small)==2 && sizeof(enum UnsignedEnum)==2 && sizeof(enum WideEnum)==4);
#ifdef __cplusplus
struct Empty {};
struct Object { char first; int value; void method(); virtual void virtual_method(); };
CHECK(sizeof(bool)==1 && ALIGN(bool)==1);
CHECK(sizeof(wchar_t)==2 && wchar_t(-1)<0);
CHECK(sizeof(char16_t)==2 && sizeof(char32_t)==4);
CHECK(sizeof(decltype(nullptr))==2);
CHECK(sizeof(Empty)==1 && ALIGN(Empty)==1);
CHECK(sizeof(Object)==6 && ALIGN(Object)==2);
CHECK(sizeof(int Object::*)==2 && sizeof(void(Object::*)())==4);
CHECK(ALIGN(int Object::*)==2 && ALIGN(void(Object::*)())==2);
#else
CHECK(sizeof(_Bool)==1 && ALIGN(_Bool)==1);
#endif
#include "../../targets/s760/abi/unwind-abi.h"
CHECK(sizeof(struct s760_unwind_exception)==14);
CHECK(ALIGN(struct s760_unwind_exception)==2);
CHECK(__builtin_offsetof(struct s760_unwind_exception,cleanup)==8);
CHECK(__builtin_offsetof(struct s760_unwind_exception,private_1)==10);
CHECK(__builtin_offsetof(struct s760_unwind_exception,private_2)==12);
#endif
