#include "model.h"
#include <typeinfo>
extern "C" Left* as_left(Root* p) noexcept {return dynamic_cast<Left*>(p);}
extern "C" Right* as_right(Left* p) noexcept {return dynamic_cast<Right*>(p);}
extern "C" Derived* as_derived(Right* p) noexcept {return dynamic_cast<Derived*>(p);}
extern "C" Other* as_other(Root* p) noexcept {return dynamic_cast<Other*>(p);}
extern "C" void* as_complete(Root* p) noexcept {return dynamic_cast<void*>(p);}
extern "C" unsigned call_value(const Root& p) noexcept {return p.value();}
extern "C" bool same_type(const Root& p) noexcept {return typeid(p)==typeid(Derived);}
