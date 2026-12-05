#pragma once
namespace synth {
template<class T, unsigned N> struct Buffer {
    T data[N];
    constexpr T sum() const noexcept { T s{};for(auto v:data)s+=v;return s; }
};
template<class... T> constexpr auto sum(T... v) noexcept { return (v+...+0u); }
template<class T> constexpr unsigned width(T) noexcept {
    if constexpr(sizeof(T)==2)return 16;else return 32;
}
template<class T> __attribute__((noinline)) T twice(T v) noexcept {return v+v;}
inline unsigned shared=0x1234;
struct State {static unsigned value; unsigned a,b;};
unsigned overload(unsigned) noexcept;
unsigned overload(unsigned long) noexcept;
unsigned other(unsigned) noexcept;
unsigned (*identity() noexcept)(unsigned) noexcept;
unsigned *shared_address() noexcept;
}
extern "C" unsigned assembly_transform(unsigned) noexcept;
extern "C" unsigned assembly_call(unsigned) noexcept;
extern "C" unsigned cpp_transform(unsigned) noexcept;
