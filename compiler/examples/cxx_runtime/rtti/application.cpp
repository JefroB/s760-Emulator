#include "model.h"
#include <typeinfo>
#include <cstring>
extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
Derived object;
Other other;
extern "C" void app_run() noexcept {
    Root* root=&object;Left* left=as_left(root);Right* right=as_right(left);
    record(left==static_cast<Left*>(&object));record(right==static_cast<Right*>(&object));
    record(as_derived(right)==&object);record(as_other(root)==nullptr);
    record(as_complete(root)==&object);record(as_left(nullptr)==nullptr);
    record(call_value(*root));record(same_type(*root));record(!same_type(other));
    record(typeid(int)==typeid(int));record(typeid(int)!=typeid(unsigned));
    record(typeid(int).hash_code()==typeid(int).hash_code());
    record(std::strcmp(typeid(Derived).name(),"7Derived")==0);
    record(typeid(int).before(typeid(unsigned))!=typeid(unsigned).before(typeid(int)));
}
