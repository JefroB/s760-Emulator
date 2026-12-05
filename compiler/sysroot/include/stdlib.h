#ifndef S760_STDLIB_H
#define S760_STDLIB_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#define S760_NORETURN [[noreturn]]
#define S760_NOTHROW noexcept
#else
#define S760_NORETURN _Noreturn
#define S760_NOTHROW
#endif
void *malloc(size_t) S760_NOTHROW;
void *calloc(size_t,size_t) S760_NOTHROW;
void *realloc(void *,size_t) S760_NOTHROW;
void *aligned_alloc(size_t,size_t) S760_NOTHROW;
void free(void *) S760_NOTHROW;
S760_NORETURN void abort(void) S760_NOTHROW;
int atexit(void (*)(void)) S760_NOTHROW;
int at_quick_exit(void (*)(void)) S760_NOTHROW;
S760_NORETURN void exit(int) S760_NOTHROW;
S760_NORETURN void quick_exit(int) S760_NOTHROW;
S760_NORETURN void _Exit(int) S760_NOTHROW;
#ifdef __cplusplus
}
#endif
#undef S760_NORETURN
#undef S760_NOTHROW
#endif
