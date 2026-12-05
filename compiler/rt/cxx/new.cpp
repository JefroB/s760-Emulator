#include <new>
#include <cstdlib>
#include <limits>
#include <s760/runtime.h>
namespace std {const nothrow_t nothrow{};}
static void *allocate(std::size_t n,std::size_t alignment){
    if(!n)n=1;
    for(;;){
        void *p=nullptr;
        if(alignment<=2)p=std::malloc(n);
        else if(alignment && !(alignment&(alignment-1)) && n<=std::numeric_limits<std::size_t>::max()-(alignment-1))
            p=std::aligned_alloc(alignment,(n+alignment-1)&-alignment);
        if(p)return p;
        if(auto handler=std::get_new_handler())handler();
        else throw std::bad_alloc();
    }
}
__attribute__((weak)) void *operator new(std::size_t n){return allocate(n,2);}
__attribute__((weak)) void *operator new[](std::size_t n){return ::operator new(n);}
__attribute__((weak)) void *operator new(std::size_t n,std::align_val_t a){return allocate(n,std::size_t(a));}
__attribute__((weak)) void *operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
__attribute__((weak)) void *operator new(std::size_t n,const std::nothrow_t&) noexcept {try{return ::operator new(n);}catch(...){return nullptr;}}
__attribute__((weak)) void *operator new[](std::size_t n,const std::nothrow_t&) noexcept {try{return ::operator new[](n);}catch(...){return nullptr;}}
__attribute__((weak)) void *operator new(std::size_t n,std::align_val_t a,const std::nothrow_t&) noexcept {try{return ::operator new(n,a);}catch(...){return nullptr;}}
__attribute__((weak)) void *operator new[](std::size_t n,std::align_val_t a,const std::nothrow_t&) noexcept {try{return ::operator new[](n,a);}catch(...){return nullptr;}}
