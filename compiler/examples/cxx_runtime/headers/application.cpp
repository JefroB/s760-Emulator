#include <ciso646>
#include <cstddef>
#include <cfloat>
#include <limits>
#include <climits>
#include <cstdint>
#include <cstdlib>
#include <new>
#include <typeinfo>
#include <exception>
#include <initializer_list>
#include <cstdarg>
#include <type_traits>
#include <atomic>
#include <cstdalign>
#include <cstdbool>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
static_assert(__STDC_HOSTED__==0 && sizeof(std::size_t)==2);
static_assert(std::is_same_v<std::remove_cv_t<const unsigned>,unsigned>);
static_assert(std::is_base_of_v<std::exception,std::bad_alloc>);
static_assert(std::is_nothrow_destructible_v<std::exception_ptr>);
static_assert(!std::is_same_v<unsigned,std::uint16_t>); // Same width, distinct ABI types.
static_assert(std::numeric_limits<float>::is_iec559);
static unsigned sum(unsigned n,...) noexcept {
    std::va_list args;va_start(args,n);unsigned s=0;
    while(n--)s+=va_arg(args,unsigned);va_end(args);return s;
}
extern "C" void app_run() noexcept {
    record(std::numeric_limits<unsigned>::digits);record(INT_MAX);record(UINT_MAX);
    record(FLT_MANT_DIG);record(DBL_MANT_DIG);
    unsigned s=0;for(auto n:std::initializer_list<unsigned>{1,2,3})s+=n;record(s);
    record(sum(3,3U,4U,5U));
    alignas(16) unsigned char storage[16];auto *p=new(storage) unsigned(17);record(*p);
    std::atomic<unsigned> a{9};record(!a.is_lock_free());
    std::atomic_flag flag=ATOMIC_FLAG_INIT;
    record(!flag.test_and_set());record(!flag.test_and_set());flag.clear();
    record(!flag.test_and_set());record(ATOMIC_INT_LOCK_FREE);
    unsigned expected=9;record(a.compare_exchange_strong(expected,12));
    record(a.fetch_add(1));record(expected+3);expected=0;
    record(!a.compare_exchange_strong(expected,22));record(expected);record(a.load());
    std::atomic_thread_fence(std::memory_order_seq_cst);
    std::atomic_signal_fence(std::memory_order_acquire);
    record(typeid(unsigned)==typeid(std::uint16_t));
}
