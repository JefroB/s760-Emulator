# Independent object ABI and banked virtual calls

Clang compiles both virtual member bodies, virtual/indirect call sites,
multiple-base pointer adjustment, converted member-function pointer, and virtual
base lookup. The two member bodies occupy logical 8000 in distinct physical
banks. Typed vtable relocations resolve to distinct resident canonical entries.

`layout.asm` independently supplies the object bytes, vtable address points and
virtual-base displacement using the published two-byte Itanium ABI. This prevents
a matching compiler layout/caller defect from validating itself. No observer
writes guest RAM or selectors. The native result oracle expects 16,31,35,60,1,22,
10,6,4 at O0/O1/O2/Os. Wrong virtual-base displacement and member adjustment
controls must fail that same oracle.

These are ABI interoperability objects: their RTTI header fields are null, so
`typeid`, `dynamic_cast`, construction/destruction, and exceptions may not be used
on them. Production compiler-generated vtable/RTTI/thunk objects are compiled
separately and their required external C++ runtime symbols remain explicit.
Tasks17/18 must provide those implementations before full generated-object
lifetime/RTTI/unwind qualification. This fixture does not stub those symbols or
disable compiler RTTI/exceptions.
