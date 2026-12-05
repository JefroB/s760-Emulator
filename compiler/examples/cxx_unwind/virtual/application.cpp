extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct V {unsigned v=52;virtual ~V() noexcept=default;};
struct L:virtual V {unsigned l=53;};struct R:virtual V {unsigned r=54;};
struct D:L,R {};
struct A {unsigned a=60;};struct B:A {};struct C:A {};struct Ambiguous:B,C {};
struct Hidden:private A {unsigned h=62;};
extern "C" void app_run(){
 try{throw D{};}catch(const V& x){record(x.v);}
 try{throw D{};}catch(const R& x){record(x.r);record(dynamic_cast<const D*>(&x)!=nullptr);}
 try{throw Ambiguous{};}catch(const A&){record(901);}catch(const Ambiguous&){record(61);}
 try{throw Hidden{};}catch(const A&){record(902);}catch(const Hidden& x){record(x.h);}
}
