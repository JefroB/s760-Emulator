#ifndef S760_CXX_ABI_ASSERT
#define S760_CXX_ABI_ASSERT
#include <s760/runtime.h>
#define assert(condition) ((condition)?(void)0:__s760_runtime_fail(13))
#define _LIBCXXABI_ASSERT(condition,message) assert(condition)
#endif
