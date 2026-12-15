# S-760 ABI v1 data layout

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

`layout-v1.json` specifies the frozen ABI-v1 data model; tasks10.1–10.3 record its
layout, calling-convention and native interoperability checks. It does not claim
compatibility with Roland's private ABI.

All sizes are bytes; alignments are in parentheses:

| Type | Size (alignment) |
| --- | --- |
| bool, char | 1 (1) |
| short, int, wchar_t, char16_t | 2 (2) |
| long, float, char32_t, explicit physical descriptor | 4 (2) |
| long long, double, long double | 8 (2) |
| near data/function pointer, size_t, ptrdiff_t | 2 (2) |
| pointer to data member | 2 (2) |
| pointer to member function | 4 (2) |

Plain char and wchar_t are signed; char16_t/char32_t and size_t are unsigned.
Signed integers use two's complement. Out-of-range integer casts retain the low
bits; signed right shifts propagate the sign. Signed overflow remains undefined.
Float is software IEEE binary32; both double forms are software binary64. The
runtime arithmetic implementation/rounding acceptance is task12, not a layout test.

Default records pad each member and the total size to their natural alignment;
packed records have byte alignment. Bit fields grow from low bits and do not
cross their declared type's storage boundary. `Bits {unsigned:3,:5,:8}` occupies
two bytes; values5/19/A7 encode9D A7. A leading byte followed by3- and13-bit fields
occupies four bytes. Explicit alignment is preserved in global sections; an
allocation must still fit its image's declared address/resource budget.

Enums use the pinned frontend's Itanium selection, at least16 bits, widening as
needed and unsigned for a wholly nonnegative range. `-fshort-enums` is incompatible.
C11's enum constants must fit int in strict-standard code; larger values are an
extension (and valid C++ subject to its enum rules).

Near pointers are16-bit logical addresses in fixed data mappings, with zero null.
The all-zero function pointer is null; callable addresses must be stable resident
entries/veneers aligned to two bytes. Itanium member-function pointers use an odd
first word for a virtual slot (byte offset+1), otherwise an even canonical entry;
the second word is the signed this adjustment. A null data-member pointer is FFFF,
not zero. These representations are checked independently of host pointer sizes.
An explicit far descriptor is a32-bit physical byte address; physical0 is valid
and FFFFFFFF is the invalid sentinel. Far access helper/runtime work remains later.

size_t spans0..65535 and ptrdiff_t spans-32768..32767. The language object-size
limit is65535 bytes; a pointer difference outside its signed range is not defined.
The board's reserved regions, fixed near windows, actual stack/heap and physical
aliases impose stricter allocatable budgets. No object is silently split across
banks or widened into a host pointer. Allocatable near alignment is bounded by
the16-bit address representation and image placement. Dynamic frames are lowered
by the backend; task12 adds fixed-near bounds, overflow checks and runtime canaries.

The independently authored C/C++ assertions and byte vectors are in
`compiler/examples/abi/layout.*` and `tests/toolchain/test_abi_layout.py`. They
exercise actual Clang/LLVM/assembler output, including supplementary-plane Unicode,
null/member pointers, aggregate padding, bit fields and IEEE bit representations.
