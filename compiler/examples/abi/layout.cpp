#include "layout.h"
int Object::*abi_null_member_data=nullptr;
void(Object::*abi_null_member_function)()=nullptr;
__SIZE_TYPE__ abi_member_layout[]={sizeof(int Object::*),sizeof(void(Object::*)()),sizeof(Object)};
char32_t abi_unicode32=U'\U0001F600';
char16_t abi_unicode16[]=u"\U0001F600";
wchar_t abi_wchar=L'A';
