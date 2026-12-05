#include <new>
#include <cstdlib>
#include <cstdint>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
static unsigned calls,deletes,fail;
void *operator new(std::size_t n){++calls;if(fail)throw 77U;return std::malloc(n?n:1);}
void operator delete(void *p) noexcept {++deletes;std::free(p);}
extern "C" void app_run(){
    void *p=::operator new(2,std::nothrow);record(p!=nullptr);::operator delete(p,2);
    fail=1;record(::operator new(2,std::nothrow)==nullptr);fail=0;
    p=::operator new[](2,std::nothrow);record(p!=nullptr);::operator delete[](p,std::size_t(2));
    record(calls);record(deletes);
    p=::operator new(3,std::align_val_t(64),std::nothrow);
    record(std::uintptr_t(p)%64==0);::operator delete(p,std::align_val_t(64),std::nothrow);
    p=::operator new[](3,std::align_val_t(64),std::nothrow);
    record(std::uintptr_t(p)%64==0);::operator delete[](p,std::align_val_t(64),std::nothrow);
    p=::operator new(3,std::align_val_t(64));::operator delete(p,std::size_t(3),std::align_val_t(64));
    p=::operator new[](3,std::align_val_t(64));::operator delete[](p,std::size_t(3),std::align_val_t(64));
    p=::operator new(2,std::nothrow);::operator delete(p,std::nothrow);
    p=::operator new[](2,std::nothrow);::operator delete[](p,std::nothrow);
    record(calls);record(deletes);
}
