#include "private_typeinfo.h"
extern "C" int __s760_type_can_catch(const std::type_info *handler,const std::type_info *thrown,void **object){
    void *adjusted=*object;
    bool result=static_cast<const __cxxabiv1::__shim_type_info*>(handler)->can_catch(static_cast<const __cxxabiv1::__shim_type_info*>(thrown),adjusted);
    if(result)*object=adjusted;return result;
}
