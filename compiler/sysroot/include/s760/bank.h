#ifndef S760_BANK_H
#define S760_BANK_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Explicit physical descriptor; never convert one to an ordinary pointer. */
typedef uint32_t s760_far_address;
/* CPU-owned RAM only; near buffer must lie in fixed data windows0/1.
 * Ranges must not overlap. Each window-sized chunk restores the aperture and
 * incoming interrupt state before the next chunk. Invalid ranges fault9. */
void s760_far_read(void *,s760_far_address,size_t);
void s760_far_write(s760_far_address,const void *,size_t);
/* Available only when linking a banking layout. No IRQ/C++ lifetime crossing. */
typedef uint16_t s760_bank_jmp_buf[17];
int s760_bank_setjmp(s760_bank_jmp_buf) __attribute__((returns_twice));
void s760_bank_longjmp(s760_bank_jmp_buf,int) __attribute__((noreturn));
#ifdef __cplusplus
}
#endif
#endif
