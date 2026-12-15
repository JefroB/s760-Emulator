#ifndef S760_UNWIND_ABI_H
#define S760_UNWIND_ABI_H
struct s760_unwind_exception;
typedef void (*s760_exception_cleanup)(int,struct s760_unwind_exception*);
struct s760_unwind_exception {
    unsigned long long exception_class;
    s760_exception_cleanup cleanup;
    __UINTPTR_TYPE__ private_1,private_2;
};
#endif
