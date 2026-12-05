#include <exception>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct A {unsigned a;virtual ~A() noexcept=default;};
struct B {unsigned b;virtual ~B() noexcept=default;};
struct D:A,B {D() noexcept {a=11;b=23;}};
struct Copy {
    unsigned n;
    Copy(unsigned x) noexcept:n(x){record(100+n);}
    Copy(const Copy& x) noexcept:n(x.n){record(200+n);}
    ~Copy() noexcept {record(300+n);}
};
struct Guard {
    unsigned n;
    Guard(unsigned x) noexcept:n(x){record(n);}
    ~Guard() noexcept {record(10+n);record(std::uncaught_exceptions());}
};
__attribute__((noinline)) static void inner(){Guard g(1);throw D{};}
__attribute__((noinline)) static void middle(){Guard g(2);try{inner();}catch(unsigned){record(999);}}
extern "C" void app_run(){
    try{middle();}catch(const B& b){record(b.b);}
    record(std::uncaught_exceptions());
    try{throw Copy{7};}catch(Copy c){record(c.n);}
    try{throw 41U;}catch(...){
        record(41);try{throw;}catch(unsigned n){record(n);}
    }
    int n=17;int *p=&n;
    try{throw p;}catch(const int* q){record(*q);}
    try{throw 31U;}catch(int){record(999);}catch(...){record(31);}
}
