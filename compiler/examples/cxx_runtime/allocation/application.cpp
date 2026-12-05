#include <new>
#include <cstdlib>
#include <exception>
#include <cstdint>
#include <s760/runtime.h>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct Item {static unsigned constructed,destroyed;unsigned value;Item() noexcept:value(7){++constructed;}~Item() noexcept{++destroyed;}};
unsigned Item::constructed,Item::destroyed;
struct alignas(64) Aligned {unsigned value;Aligned() noexcept:value(23){}};
static void recover(){s760_heap_inject_failure(0);std::set_new_handler(nullptr);}
extern "C" void app_run(){
    auto *p=new Item;record(p->value);delete p;
    auto *a=new Item[3];record(a[2].value);delete[] a;
    record(Item::constructed);record(Item::destroyed);
    auto *aligned=new Aligned;record(std::uintptr_t(aligned)%64);record(aligned->value);delete aligned;
    auto *q=new(std::nothrow) Item;record(q!=nullptr);delete q;
    s760_heap_inject_failure(1);
    auto *missing=new(std::nothrow) Item;record(missing==nullptr);
    s760_heap_inject_failure(1);
    try {auto *bad=new Item;delete bad;record(999);}catch(const std::bad_alloc&){record(41);}
    std::set_new_handler(recover);s760_heap_inject_failure(1);
    auto *retried=new Item;record(retried->value);delete retried;
    record(std::get_new_handler()==nullptr);
    record(std::get_terminate()!=nullptr);
    record(std::uncaught_exceptions());
}
