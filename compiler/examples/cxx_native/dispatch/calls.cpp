#include "model.h"
extern "C" unsigned dispatch_left(const Left* p,unsigned n) noexcept {return p->apply(n);}
extern "C" unsigned dispatch_right(const Right* p,unsigned n) noexcept {return p->apply(n);}
extern "C" unsigned dispatch_member(const Both* p,Member m,unsigned n) noexcept {return (p->*m)(n);}
extern "C" unsigned virtual_base(const Virtual* p) noexcept {return p->root+p->own;}
extern "C" unsigned (*identity_a() noexcept)(const Left*,unsigned) noexcept {return &dispatch_left;}
extern "C" Member adjusted=static_cast<Member>(&Right::apply);
extern "C" unsigned force_left(const Left* p,unsigned n) noexcept {return p->Left::apply(n);}
extern "C" unsigned force_right(const Right* p,unsigned n) noexcept {return p->Right::apply(n);}
