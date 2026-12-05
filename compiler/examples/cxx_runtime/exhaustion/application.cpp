#include <cstdlib>
#include <new>
#include <exception>
#include <cstdint>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
extern void reset_heap(void*,unsigned) noexcept;
extern "C" void app_run(){
    // Fresh private heap: exhaust all descriptors, not an injected failure.
    reset_heap(reinterpret_cast<void*>(0x4000),2048);
    void *blocks[32];unsigned count=0;
    while(count<32 && (blocks[count]=std::malloc(2)))++count;
    record(count);record(std::malloc(2)==nullptr);
    std::exception_ptr retained;
    try {throw 17U;}catch(unsigned n){record(n==17);retained=std::current_exception();}
    try {auto *p=new unsigned;delete p;record(0);}catch(const std::bad_alloc&){record(1);}
    record(bool(retained));retained=nullptr;
    for(unsigned i=0;i<count;++i)std::free(blocks[i]);
    // A request exceeding the actual byte budget must fail independently.
    record(std::malloc(2048)==nullptr);
    auto *p=::operator new(0);record(p!=nullptr);::operator delete(p);
    auto *q=::operator new(3,std::align_val_t(128));
    record(std::uintptr_t(q)%128==0);::operator delete(q,3,std::align_val_t(128));
}
