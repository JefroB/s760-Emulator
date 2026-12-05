#ifndef S760_SETJMP_H
#define S760_SETJMP_H
#include <stdint.h>
typedef uint16_t jmp_buf[13];
#ifdef __cplusplus
extern "C" {
#endif
int setjmp(jmp_buf) __attribute__((returns_twice));
void longjmp(jmp_buf,int) __attribute__((noreturn));
#ifdef __cplusplus
}
#endif
#endif
