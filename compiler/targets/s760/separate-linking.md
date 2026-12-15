# Separate compilation and explicit address fixups

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Task 5 extends source-first v3/S76O v1 with private S76A v1 archives and
`FAR32`, `BANK16`, `FUNC16` fixups. These are SDK formats, not ELF or GNU ar.
The C/C++ compiler, ABI freeze and verified board profiles remain later tasks.

## Composition and symbols

`Linker.link(inputs, layout, roots=())` accepts objects and `StaticArchive`
instances. Explicit objects retain their order. Same-named sections concatenate
at their individual alignments; symbols, fixups, source and unwind records retain
per-input scope. The layout section's size cap applies to the whole composition,
including alignment gaps. Inputs are never mutated. Repeated input section names
receive deterministic internal names such as `.text@unit0` in the map.

Local symbols remain private. Strong definitions override weak definitions;
multiple strong definitions fail with both source sites. Undefined weak symbols
resolve to zero and do not extract archive members. Hidden visibility is retained
in the manifest; it does not turn static-link definitions into local symbols.
This static toolchain provides no dynamic symbol export/interposition mechanism.
C++ mangled names are treated as opaque names.

COMDAT `selection=any` chooses the first selected object's group. Duplicate groups
must have matching public symbol sets and section names. Member sections match
by name, independently of declaration order. Discarded sections,
their fixups, source and unwind records are removed. Retained section-relative
references redirect to the corresponding winning section; out-of-extent fixups
are rejected. Producers must obey the language's equivalent-definition rules;
the linker cannot prove C++ ODR equivalence. Distinct strong definitions outside
permitted groups are errors.

## Archives and retention

`compiler.mcs96_archives` exports `StaticArchive(name, members)`, `dumps`, `loads`,
`write_archive` and `read_archive`. Each member is `(member_name, ObjectModule)`.
Canonical serialization sorts member names, contains no timestamps/host archive
path, and indexes exports and semantic roots with a SHA-256 of the canonical
object. Strict ingestion verifies every member and the complete index. Atomic
`.s76a` publication validates the payload before replacing an existing file.
Limits: 4,096 members, 64 MiB archive; individual object limits still apply.

Extraction repeatedly selects a member needed by a strong unresolved reference,
an explicit root, or a semantic root until no member qualifies. Libraries and
members are searched by archive/member name, independently of command order;
duplicate archive/member identities are rejected. Cycles across archives work.
Ties between providers have this documented deterministic selection policy.
Unused extern declarations and discarded COMDAT fixups create no dependency.

Semantic root section conventions are `.vectors`, `.startup`, `.init`, `.fini`,
`.preinit_array`, `.init_array`, `.fini_array`, `.ctors`, `.dtors`, `.thunks`,
`.eh_frame`, `.gcc_except_table`, `.exception`, `.runtime`, `.vtable`, `.rtti`,
and their dot suffixes. CFI frames also root their owner. Use explicit symbol
roots for other vectors, address-taken entries, runtime helpers or producer
section naming schemes. A missing explicit root is an error. All sections of
selected objects are retained: this release does **not** perform section garbage
collection. Thus selected vtables, RTTI, initialization, exception and runtime
records cannot be silently stripped; conservative retention costs space.

## Address kinds

Existing integer, register/masked-field and ABS8/16/32/64 fixups preserve their
range/alignment contracts. REL8/11/16 compute the displacement using the CPU's
16-bit wrapping PC; short forms still reject signed displacement overflow.

Three source directives each take comma-separated relocatable expressions:

```asm
.faraddr buffer       ; FAR32: explicit physical descriptor, little endian
.bankaddr buffer      ; BANK16: explicit hardware selector, not bank ordinal
.funcaddr resident_f  ; FUNC16: stable callable entry, never raw banked code
```

Numeric literals alone are rejected for these typed address directives. Ordinary
near references to section-backed targets require matching opaque bank-context
identities, even when their numeric logical addresses are equal. Absolute
integer expressions carry no context and cannot qualify a typed address fixup.
Code written as raw numeric addresses remains the author's responsibility.

Layout sections may supply `bank_context` (defaults to the string form of the
layout bank id), `physical_addr` (32 bits), `selector` (16 bits), and
`callable_entry` (boolean). Source `bank=` constraints must match the layout.
FAR32 requires explicit physical placement; BANK16 requires an explicit selector.
FUNC16 requires a `.type symbol,function` at the resolved offset in a code
section declared a stable callable region. The layout author must provide a
region/veneer that remains callable across context changes. No thunk is invented.
These declarations are logical contracts, **not hardware qualification**.
The actual selector formulas, separate fetch/data mappings, reserved regions,
loader reachability and proof that callable regions are resident belong to task6.
An opaque context token represents a complete compatible mapping state; sharing
a token asserts that the required fetch/data mappings are compatible.

## Build outputs

The project build driver discovers `.asm`, `.s76o` and `.s76a` files in `src/`
(or the project directory), then writes the image, `build.map` and
`build.map.json`. `build_map_text` and `build_map_json` expose the same map via
the Python API. The JSON includes input provenance, logical/explicit physical/
file placement, bank contexts, symbol visibility, typed fixups and encoded bytes,
source addresses, unwind ranges, roots, extraction/COMDAT decisions and resource
budgets. Missing physical placement is JSON null: file offset is not physical
RAM. Legacy flat defaults are retained for reconstruction only and do not prove
a bootable board layout. Maps describe a successfully linked image; startup must
still perform BSS clearing and language/runtime initialization.
