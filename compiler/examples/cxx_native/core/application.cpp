#include "model.h"
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned v) noexcept {app_results[app_count++]=v;}
constexpr unsigned factorial(unsigned n) noexcept {return n<2?1:n*factorial(n-1);}
constexpr synth::Buffer<unsigned,4> preset{{3,5,7,11}};
static_assert(preset.sum()==26 && factorial(6)==720);
template<unsigned N> struct Choice {static constexpr unsigned value=N*3;};
template<> struct Choice<7> {static constexpr unsigned value=99;};
struct Base {unsigned base; unsigned add(unsigned x) const noexcept {return base+x;}};
struct Extra {unsigned extra; unsigned add(unsigned x) const noexcept {return extra+2*x;}};
struct Derived:Base,Extra {unsigned tail;};
struct Lifetime {
    unsigned &count;
    explicit Lifetime(unsigned &n) noexcept:count(n){count+=3;}
    ~Lifetime() noexcept {count+=7;}
};
extern "C" unsigned cpp_transform(unsigned x) noexcept {return (x*3)^0xa55a;}
extern "C" void app_run() noexcept {
    app_count=0;
    record(factorial(6));record(preset.sum());record(synth::sum(2u,3u,5u,7u));
    record(synth::width(1u));record(synth::width(1ul));record(Choice<7>::value);
    unsigned x=12;auto capture=[x,increment=3u](auto v) noexcept {return x+increment+v;};
    record(capture(9u));auto reference=[&x]() noexcept {x+=5;};reference();record(x);
    synth::State s{4,9};auto [a,b]=s;record(a*10+b);
    record(synth::overload(8u));record(synth::overload(0x120000ul));
    record(synth::other(13));record(synth::shared);
    record(synth::identity()==&synth::twice<unsigned>);record(synth::identity()(21));
    record(synth::shared_address()==&synth::shared);
    Derived d{{11},{13},17};unsigned Derived::*data=&Derived::tail;
    unsigned(Derived::*member)(unsigned)const noexcept=&Extra::add;
    record(d.*data);record((d.*member)(5));record(d.Base::add(7));
    unsigned count=0;{Lifetime first(count);{Lifetime second(count);}record(count);}record(count);
    record(assembly_transform(0x1234));record(assembly_call(51));
    record(sizeof(Derived));record(sizeof(data));record(sizeof(member));
    record(static_cast<unsigned Derived::*>(nullptr)==nullptr);
    // Guaranteed copy elision and aggregate initialization require no library.
    auto factory=[]() noexcept {return synth::State{21,34};};auto value=factory();record(value.a+value.b);
}
