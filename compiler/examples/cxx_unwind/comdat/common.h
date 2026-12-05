#pragma once
extern "C" void app_record(unsigned) noexcept;
extern "C" void may_throw(unsigned);
struct Guard {Guard() noexcept {app_record(71);}~Guard() noexcept;};
__attribute__((noinline)) inline unsigned common(unsigned n){try{Guard g;may_throw(n);return 3;}catch(unsigned x){return x+5;}}
