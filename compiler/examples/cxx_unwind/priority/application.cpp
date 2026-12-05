extern "C" {volatile unsigned app_results[48],app_count;}
static void record(unsigned n) noexcept {app_results[app_count++]=n;}
struct Base {virtual ~Base() noexcept=default;unsigned a=17;};
struct Derived:Base {unsigned b=29;};
extern "C" void app_run(){
 try{throw Derived{};}catch(const Derived& x){record(x.b);}catch(const Base&){record(901);}catch(...){record(902);}
 try{throw Derived{};}catch(const Base& x){record(x.a);}catch(...){record(903);}
 try{throw 37U;}catch(int){record(904);}catch(unsigned n){record(n);}catch(...){record(905);}
}
