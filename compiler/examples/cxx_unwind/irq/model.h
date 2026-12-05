#pragma once
extern "C" void app_record(unsigned) noexcept;
struct Failure {unsigned n;};
struct Guard {
    unsigned n;
    Guard(unsigned x) noexcept:n(x){app_record(n);}
    ~Guard() noexcept;
};
struct Thrower {virtual void call();virtual ~Thrower() noexcept=default;};
extern Thrower object;
extern "C" volatile unsigned eh_throw_enable;
extern "C" void cpp_dispatch(Thrower*);
