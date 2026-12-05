#include "model.h"
#include <exception>
Guard::~Guard() noexcept {app_record(n+10);app_record(std::uncaught_exceptions());}
extern "C" __attribute__((noinline)) void cpp_dispatch(Thrower* p){Guard g(34);p->call();}
void Thrower::call(){app_record(35);if(eh_throw_enable)throw Failure{93};app_record(91);}
Thrower object;
