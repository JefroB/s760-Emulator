#include <exception>
#include <typeinfo>
#include <new>
extern "C" {
void __cxa_increment_exception_refcount(void*) noexcept;
void __cxa_decrement_exception_refcount(void*);
void *__cxa_current_primary_exception() noexcept;
unsigned __cxa_uncaught_exceptions() noexcept;
[[noreturn]] void __cxa_rethrow_primary_exception(void*);
}
namespace std {
exception_ptr::exception_ptr(const exception_ptr& other) noexcept:__ptr_(other.__ptr_){__cxa_increment_exception_refcount(__ptr_);}
exception_ptr& exception_ptr::operator=(const exception_ptr& other) noexcept {
    void *old=__ptr_;__ptr_=other.__ptr_;__cxa_increment_exception_refcount(__ptr_);__cxa_decrement_exception_refcount(old);return *this;
}
exception_ptr::~exception_ptr() noexcept {__cxa_decrement_exception_refcount(__ptr_);}
exception_ptr exception_ptr::__from_native_exception_pointer(void* p) noexcept {
    exception_ptr result;result.__ptr_=p;__cxa_increment_exception_refcount(p);return result;
}
exception_ptr current_exception() noexcept {exception_ptr result;result.__ptr_=__cxa_current_primary_exception();return result;}
[[noreturn]] void rethrow_exception(exception_ptr p){if(!p.__ptr_)terminate();__cxa_rethrow_primary_exception(p.__ptr_);}
bool uncaught_exception() noexcept {return __cxa_uncaught_exceptions()!=0;}
int uncaught_exceptions() noexcept {return int(__cxa_uncaught_exceptions());}
nested_exception::nested_exception() noexcept:__ptr_(current_exception()){}
nested_exception::~nested_exception() noexcept=default;
[[noreturn]] void nested_exception::rethrow_nested() const {if(!__ptr_)terminate();rethrow_exception(__ptr_);}
}
extern "C" [[noreturn]] void __cxa_bad_cast(){throw std::bad_cast();}
extern "C" [[noreturn]] void __cxa_bad_typeid(){throw std::bad_typeid();}
extern "C" [[noreturn]] void __cxa_throw_bad_array_new_length(){throw std::bad_array_new_length();}
extern "C" void __s760_destroy_exception(void (*destroy)(void*),void *object) noexcept {
    try{destroy(object);}catch(...){std::terminate();}
}
