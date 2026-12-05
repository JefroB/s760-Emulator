extern "C" unsigned asm_cpp(unsigned) noexcept;
struct AbiObject {
    unsigned value;
    unsigned method(unsigned extra) noexcept { return asm_cpp(value+extra); }
    virtual unsigned virtual_method(unsigned extra) noexcept { return value+extra; }
};
extern "C" unsigned cpp_member(AbiObject *object,unsigned extra) noexcept {return object->method(extra);}
extern "C" unsigned cpp_virtual(AbiObject *object,unsigned extra) noexcept {return object->virtual_method(extra);}
using Member=unsigned(AbiObject::*)(unsigned) noexcept;
Member abi_nonvirtual=&AbiObject::method;
Member abi_virtual=&AbiObject::virtual_method;
extern "C" unsigned cpp_member_pointer(AbiObject *object,Member method,unsigned extra) noexcept {return (object->*method)(extra);}
extern "C" unsigned cpp_identity(unsigned x) noexcept {return x+5;}

extern "C" unsigned cpp_virtual_impl(AbiObject *object,unsigned extra) noexcept {return object->AbiObject::virtual_method(extra);}

struct AbiOther { unsigned value; unsigned method(unsigned x) noexcept { return asm_cpp(value+x); } };
struct AbiDerived : AbiObject,AbiOther {};
using Adjusted=unsigned(AbiDerived::*)(unsigned) noexcept;
Adjusted abi_adjusted=static_cast<Adjusted>(&AbiOther::method);
extern "C" unsigned cpp_adjusted(AbiDerived *object,Adjusted method,unsigned x) noexcept {return (object->*method)(x);}
