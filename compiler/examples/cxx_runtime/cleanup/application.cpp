#include <new>
#include <exception>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
static unsigned attempts;
struct Local {
    Local(){record(++attempts);if(attempts==1)throw 12U;}
    ~Local() noexcept {record(32);}
};
static Local& local(){static Local p;return p;}
static unsigned constructed,destroyed;
struct Element {
    unsigned n;
    Element():n(++constructed){record(n);if(n==3)throw 2U;}
    ~Element() noexcept {++destroyed;record(n);}
};
extern "C" void app_run(){
    try {local();}catch(unsigned x){record(x);}
    local();local();record(attempts);
    try {auto *p=new Element[4];delete[] p;}catch(unsigned x){record(x);}
    record(destroyed);record(std::uncaught_exceptions());
}
