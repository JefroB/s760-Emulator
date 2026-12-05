#pragma once
struct Root {unsigned root;Root(unsigned n) noexcept:root(n){};virtual unsigned value()const noexcept{return root;}virtual ~Root() noexcept{}};
struct Left:virtual Root {unsigned left;Left() noexcept:Root(7),left(11){};};
struct Right:virtual Root {unsigned right;Right() noexcept:Root(7),right(13){};};
struct Derived:Left,Right {unsigned tail;Derived() noexcept:Root(7),tail(17){};unsigned value()const noexcept override{return root+left+right+tail;}};
struct Other:Root {Other() noexcept:Root(23){}};
extern "C" Left* as_left(Root*) noexcept;
extern "C" Right* as_right(Left*) noexcept;
extern "C" Derived* as_derived(Right*) noexcept;
extern "C" Other* as_other(Root*) noexcept;
extern "C" void* as_complete(Root*) noexcept;
extern "C" unsigned call_value(const Root&) noexcept;
extern "C" bool same_type(const Root&) noexcept;
