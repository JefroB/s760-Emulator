#ifndef S760_STRING_H
#define S760_STRING_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#define S760_C_NOTHROW noexcept
#else
#define S760_C_NOTHROW
#endif
void *memcpy(void *, const void *, size_t) S760_C_NOTHROW;
void *memmove(void *, const void *, size_t) S760_C_NOTHROW;
void *memset(void *, int, size_t) S760_C_NOTHROW;
int memcmp(const void *, const void *, size_t) S760_C_NOTHROW;
size_t strlen(const char *) S760_C_NOTHROW;
int strcmp(const char *, const char *) S760_C_NOTHROW;
#ifdef __cplusplus
}
#endif
#undef S760_C_NOTHROW
#endif
