#include <new>
#include <cstdlib>
__attribute__((weak)) void operator delete(void *p) noexcept {std::free(p);}
__attribute__((weak)) void operator delete[](void *p) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete(void *p,std::size_t) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete[](void *p,std::size_t) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete(void *p,const std::nothrow_t&) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete[](void *p,const std::nothrow_t&) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete(void *p,std::align_val_t) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete[](void *p,std::align_val_t) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete(void *p,std::size_t,std::align_val_t) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete[](void *p,std::size_t,std::align_val_t) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete(void *p,std::align_val_t,const std::nothrow_t&) noexcept {::operator delete(p);}
__attribute__((weak)) void operator delete[](void *p,std::align_val_t,const std::nothrow_t&) noexcept {::operator delete(p);}
