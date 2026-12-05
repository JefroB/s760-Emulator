#include <exception>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct E {unsigned n;E() noexcept:n(71){}~E() noexcept {record(171);}};
extern "C" void app_run(){
    try{throw E{};}catch(const E& e){
        record(e.n);
        try{throw;}catch(const E& nested){record(nested.n);}
        record(72);auto p=std::current_exception();record(bool(p));record(e.n);
    }
    record(73);
}
