#include <exception>
#include "common.h"
extern "C" {volatile unsigned app_results[48],app_count;
void app_record(unsigned n) noexcept {app_results[app_count++]=n;}
__attribute__((noinline)) void may_throw(unsigned n){if(n)throw 37U;}
unsigned first();unsigned second();void app_run(){app_record(first());app_record(second());}}
Guard::~Guard() noexcept {app_record(81);app_record(std::uncaught_exceptions());}
