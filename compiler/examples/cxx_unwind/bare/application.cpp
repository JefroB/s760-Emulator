#include <exception>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct E {unsigned n=19;~E() noexcept {record(119);}};
struct Cleanup {~Cleanup() noexcept {record(std::uncaught_exceptions());try{throw;}catch(const E& e){record(e.n);}record(std::uncaught_exceptions());}};
__attribute__((noinline)) static void propagate(){Cleanup g;throw;}
extern "C" void app_run(){try{throw E{};}catch(const E&){try{propagate();}catch(const E& e){record(e.n);}}record(std::uncaught_exceptions());}
