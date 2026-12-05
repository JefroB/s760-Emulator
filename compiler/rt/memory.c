/* Volatile accesses also prevent optimizer loop-to-libcall recursion. */
#include <string.h>
void *memcpy(void *d,const void *s,size_t n){volatile unsigned char *a=d;const volatile unsigned char *b=s;void *r=d;while(n--)*a++=*b++;return r;}
void *memmove(void *d,const void *s,size_t n){volatile unsigned char *a=d;const volatile unsigned char *b=s;void *r=d;if((__UINTPTR_TYPE__)d<=(__UINTPTR_TYPE__)s){while(n--)*a++=*b++;}else{a+=n;b+=n;while(n--)*--a=*--b;}return r;}
void *memset(void *d,int c,size_t n){volatile unsigned char *a=d;void *r=d;while(n--)*a++=(unsigned char)c;return r;}
int memcmp(const void *a,const void *b,size_t n){const volatile unsigned char *x=a,*y=b;while(n--){unsigned char p=*x++,q=*y++;if(p!=q)return p<q?-1:1;}return 0;}
size_t strlen(const char *s){size_t n=0;while(s[n])++n;return n;}
int strcmp(const char *a,const char *b){while(*a && *a==*b){++a;++b;}unsigned x=(unsigned char)*a,y=(unsigned char)*b;return x<y?-1:x>y;}
