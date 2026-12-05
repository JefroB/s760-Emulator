# C++17 core and separate compilation

`application.cpp` and `other.cpp` independently instantiate the same template and
inline variable. The guest checks their shared address and state, overloads,
constexpr evaluation, parameter packs/folds, generic/init-capture lambdas,
references, structured binding, `if constexpr`, aggregate initialization,
multiple inheritance, adjusted member-function/data pointers and automatic
construction/destruction. `bridges.asm` calls C++ and is called by C++ using an
independently authored stack ABI. No standard C++ library header is used.

Exceptions and RTTI stay enabled. These deliberately nonthrowing routines do not
qualify allocation, guarded/static lifetime, RTTI queries or unwinding; those
remain tasks 17 and 18. Native execution uses the actual IC15 disk loader.
