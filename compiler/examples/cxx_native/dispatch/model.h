#pragma once
struct Left {
    unsigned left;
    __attribute__((noinline,section(".text.virtual_left")))
    virtual unsigned apply(unsigned n) const noexcept {return left+n;}
};
struct Right {
    unsigned right;
    __attribute__((noinline,section(".text.virtual_right")))
    virtual unsigned apply(unsigned n) const noexcept {return right+2*n;}
};
struct Both:Left,Right {unsigned tail;};
struct Root {unsigned root;};
struct Virtual:virtual Root {unsigned own;};
extern "C" Both foreign_object;
extern "C" Virtual virtual_object;
using Member=unsigned(Both::*)(unsigned)const noexcept;
extern "C" Member adjusted;
extern "C" unsigned dispatch_left(const Left*,unsigned) noexcept;
extern "C" unsigned dispatch_right(const Right*,unsigned) noexcept;
extern "C" unsigned dispatch_member(const Both*,Member,unsigned) noexcept;
extern "C" unsigned virtual_base(const Virtual*) noexcept;
extern "C" unsigned (*identity_a() noexcept)(const Left*,unsigned) noexcept;
