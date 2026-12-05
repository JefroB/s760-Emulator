#include <exception>
#include <typeinfo>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct Base {virtual ~Base() noexcept=default;};
struct Derived:Base {};
struct Other:Base {};
extern "C" void app_run(){
    Base *null=nullptr;
    try {typeid(*null);record(0);}catch(const std::bad_typeid&){record(1);}
    Other other;
    try {dynamic_cast<Derived&>(other);record(0);}catch(const std::bad_cast&){record(1);}
    std::exception_ptr p;record(p==nullptr);record(!std::current_exception());
    p=std::make_exception_ptr(7U);
    {auto copy=p;
     try {std::rethrow_exception(copy);}catch(unsigned n){record(n);}}
    try {throw 7U;}catch(...){
        std::nested_exception nested;
        try {nested.rethrow_nested();}catch(unsigned n){record(n);}
        try {throw;}catch(unsigned n){record(n);}
    }
    p=nullptr;record(std::uncaught_exceptions());record(!std::uncaught_exception());
}
