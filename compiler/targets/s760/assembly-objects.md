# Source-first v3 directives and S76O v1 objects

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

Source-first operand order and [v2 expressions/fixups](assembly-expressions.md)
remain compatible. This private SDK dialect is not a claim of GAS/ELF or
destination-first Roland-export syntax compatibility. The export adapter still
normalizes its numeric operands and uses the existing single-site interface.

## Expansion

`.macro NAME parameter, parameter` begins a macro; `.endm` ends it. Invoke the
name followed by comma-separated arguments. Parameters use `\name` or `${name}`.
Commas inside quotes, parentheses or brackets remain in their argument. Names
and parameters are ASCII identifiers beginning with a letter/underscore; macro
names are case-insensitive and cannot shadow instructions. Parameters are
case-sensitive. Nested definitions are unsupported; calls may nest. `%%label`
becomes a unique module-local name per invocation and does not change the
caller's dot-label scope. Substitution applies throughout the macro body.

`.if expression`, `.elseif expression`, `.else`, `.endif` use integer truth.
Conditions require previously defined absolute constants and the documented
expression operators; labels/current location are unavailable. Only active
branches resolve includes, register macros or emit source. Includes resolve
relative to their definition file, then explicit include directories. Include
cycles, duplicate macros/constants, missing ends and invalid arity are errors.
Macro definitions and conditional-control directives cannot carry labels.

Limits: 32 include levels, 32 macro-call levels, 32 conditional levels, 32
parameters, 4,096 lines per macro, 100,000 expanded lines and 200,000 processing
steps. Files/lines retain definition origins; include and nested invocation
stacks survive fixups and serialization. Parse/encoding diagnostics from macro
bodies also show their invocation stack.

```asm
.macro LOAD register, value
    LD #\value, \register
.endm
.equ ENABLE, 1
.if ENABLE
    LOAD 0x40, 7
.endif
```

## Data, sections and compiler metadata

| Directive | Defined behavior |
| --- | --- |
| `.byte/.word/.long/.quad expression,...` | Little-endian 8/16/32/64-bit fields; accept signed minima through unsigned maxima. Symbolic fields retain typed fixups. Raw floating-point representations use explicit integer bits in `.long/.quad`. |
| `.ascii "text",...` | UTF-8 strings with JSON escapes, including escaped quotes/newlines. |
| `.asciz "text",...` | Same, with one zero terminator after each string. |
| `.section name[,kind=code\|data\|bss][,align=N][,group=signature][,load=region][,run=region][,bank=context]` | Named section metadata. Alignment is a literal power of two 1..65536. Repeated explicit attributes must agree. `.bss` defaults to BSS; `.data/.rodata` default to data; other sections default to code. |
| `.space N` / `.zero N`, `.org N`, `.align N` | Initialized zeros in code/data; memory reservation without file bytes in BSS. Existing expression/forward-layout constraints apply. |
| `.global/.extern/.weak/.local names` | Binding declarations from v2. An unused extern declaration alone does not create a link dependency. |
| `.type name,function\|object\|notype`, `.size name,expression`, `.hidden names` | Symbol kind, absolute byte size and hidden visibility; names must be defined or explicitly declared. |
| `.comdat signature` | Attach the current section to an `any` group; serialization preserves membership. Selection/deduplication is task5. `group=` is the equivalent section attribute. |
| `.file id,"filename"`, `.loc id,line[,column]` | Debug-source table and section-relative source locations. File ids 1..65535; line positive, column nonnegative. |
| `.cfi_startproc/.cfi_endproc` | Balanced section-relative unwind frames, with operation locations. |
| `.cfi_def_cfa register,offset`, `.cfi_offset register,offset`, `.cfi_restore register` | Record integer register (0..255) and signed offset (-65536..65536) metadata inside a frame. These records do not implement language exception unwinding. |

BSS cannot contain instructions or initialized data. Its runtime size/alignment
and collisions are checked during placement; it consumes memory budget without
claiming image bytes. Startup must clear it (later boot/runtime tasks); an object
reservation does not prove an authored program has booted or zeroed RAM.

## Canonical object API

`compiler.mcs96_objects` provides `dumps/loads`, `write_object/read_object`.
`.s76o` is UTF-8 canonical JSON with sorted object keys, deterministic arrays and
hex initialized bytes; it contains no timestamp or Python scope identity.
The header binds `format=S76O`, `schema_version=1`, target, ABI, producer and
`dialect_id=s760-source-first-v3`. Defaults come from the current target contract.
Generic raw-family objects cannot masquerade as the SDK target. The default
reader and linker reject incompatible target/ABI identities.
The retained byte-research path requires both
`Assembler(target_profile="mcs96-family-raw")` and an explicitly matching
`Linker(target_profile="mcs96-family-raw")`. It does not qualify the SDK target;
default SDK object publication still rejects its target identity.

Sections carry flags/kind/alignment, initialized bytes, zero-fill reservation,
load/run regions, bank context and group. Symbols carry binding, visibility,
kind/size, expression AST and origin stacks. Fixups carry canonical section/symbol
algebra, encoding, width/ranges/alignment/mask/PC bias and origins. Groups, source
tables/maps and unwind frames are retained. Reading creates a fresh local scope,
so separately loaded same-named modules do not share local symbols.

Unknown fields/schema/dialect, duplicate JSON keys, invalid ASTs, inconsistent
flags/groups, out-of-section sites, overlapping fixup bits and malformed source
or unwind records are rejected. Bounds include 16MiB per document, 1,024 sections,
65,536 symbols, 100,000 fixups/source entries and 64KiB per logical section.
The existing AST/stack limits also apply. Validation is structural/semantic, not
a cryptographic authorship or physical-hardware guarantee.

The compatibility adapter fills identities for legacy in-memory objects,
normalizes their single-site relocations into typed fields, derives section-local
indexes from symbols and validates them. Negative/wide source constants keep
their consuming-field constraints. Loader schemas remain strict; changing a
record shape requires a format migration. Private source scope objects are never
serialized. Task5 adds [S76A archives, COMDAT selection and explicit-context
typed linking](separate-linking.md), including FAR32/BANK16/FUNC16 address
records within the private S76O v1 schema. ELF support, verified board profiles,
ABI freeze and compiled bank-aware execution remain later milestones.

```python
from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object, read_object

module = Assembler().assemble("program.asm")
write_object("temp/work/program.s76o", module)
loaded = read_object("temp/work/program.s76o")
```

Publication validates completely before touching the destination. Successful
writes use a same-directory temporary file and atomic replacement; failed input
leaves an existing destination untouched. Only `.s76o` output paths are accepted.

Task17 adds the EH16 relocation, emitted by `.unwindaddr`. It is an aligned,
typed raw code address for transfer after restoring a saved exception context.
It is distinct from FUNC16/`.funcaddr`, which denotes a stable callable entry.
Bank planning resolves EH16 references to the actual body; it never substitutes
a callable veneer. Data, untyped code and odd addresses are rejected after final
placement. Consumers without EH16 support reject the unknown relocation kind.
