#include <exception>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct E {unsigned n;E() noexcept:n(19){}~E() noexcept {record(119);}};
static std::exception_ptr saved;
struct Cleanup {
    ~Cleanup() noexcept {
        record(std::uncaught_exceptions());
        try{std::rethrow_exception(saved);}catch(const E& e){record(e.n);}
        record(std::uncaught_exceptions());
    }
};
extern "C" void app_run(){
    try{throw E{};}catch(...){saved=std::current_exception();}
    try{Cleanup g;std::rethrow_exception(saved);}catch(const E& e){record(e.n);}
    record(std::uncaught_exceptions());saved=nullptr;record(!saved);
}
