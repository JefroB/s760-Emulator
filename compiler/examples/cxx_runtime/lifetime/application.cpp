#include <cstdlib>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned x) noexcept {app_results[app_count++]=x;}
struct Event {
    unsigned n;
    Event(unsigned v) noexcept:n(v){record(n);}
    ~Event() noexcept {record(100+n);}
};
Event first(1),second(2);
thread_local Event tls(5);
static Event& local() noexcept {static Event value(3);return value;}
static void plain_a() noexcept {record(201);}
static void plain_b() noexcept {record(202);}
static void quick() noexcept {record(301);}
extern "C" void app_run() noexcept {
    (void)local();(void)local();
    {Event automatic(4);}
    (void)tls.n;
    std::atexit(plain_a);std::atexit(plain_b);std::at_quick_exit(quick);
}
