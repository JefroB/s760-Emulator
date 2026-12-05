#include <new>
#include <stdint.h>
extern "C" {
void core_record(unsigned);
unsigned core_asm_transform(unsigned);
volatile unsigned core_ctor;
}
struct Startup {Startup() noexcept {++core_ctor;}};
static Startup startup;
static unsigned constructed,destroyed;
struct Base {virtual unsigned value() const=0;virtual ~Base() noexcept=default;};
struct Item:Base {
 unsigned n;Item() noexcept:n(0x760){++constructed;}
 ~Item() noexcept override {++destroyed;}
 unsigned value() const override {return n+3;}
};
struct Cleanup {~Cleanup() noexcept {++destroyed;}};
extern "C" __attribute__((noinline)) unsigned core_cpp_transform(unsigned n){return core_asm_transform(n)+0x1111;}
__attribute__((noinline)) static unsigned dispatch(Base *p){return p->value();}
__attribute__((noinline)) static void throwing(){Cleanup c;throw 0x7654U;}
extern "C" void core_cpp(){
 core_record(core_ctor);
 auto *p=new Item;core_record(p->n);core_record(dispatch(p));
 Base *b=p;core_record(dynamic_cast<Item *>(b)==p);delete b;
 auto *a=new Item[3];core_record(a[2].n);delete[] a;
 core_record(constructed);core_record(destroyed);
 try{throwing();core_record(0xffff);}catch(unsigned n){core_record(n);}
 core_record(destroyed);
}
