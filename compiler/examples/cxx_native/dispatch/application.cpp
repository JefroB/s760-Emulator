#include "model.h"
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned x) noexcept {app_results[app_count++]=x;}
extern "C" void app_run() noexcept {
    app_count=0;
    record(dispatch_left(&foreign_object,5));
    record(dispatch_right(&foreign_object,7));
    record(dispatch_member(&foreign_object,adjusted,9));
    record(virtual_base(&virtual_object));
    record(identity_a()==&dispatch_left);
    record(identity_a()(&foreign_object,11));
    record(sizeof(Both));record(sizeof(Virtual));record(sizeof(Member));
}
