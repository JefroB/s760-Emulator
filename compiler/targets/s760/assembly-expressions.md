# Authored expressions and symbolic fields

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The authored assembler API accepts integer expressions in operands and `.equ`,
`.byte`, `.word`, `.org`, `.space`, and `.align`. The export adapter retains its
legacy normalization and byte-encoder API; exported destination-first syntax
does not become authored source-first syntax.

Precedence, highest first: parentheses; unary `+ - ~`; `* / %`; `+ -`;
`<< >>`; `&`; `^`; `|`. Binary operators associate left. Division truncates
toward zero and remainder follows the dividend. Integers use decimal, `0x`,
`0b`, or `0o`; `R40`, `RW40`, and `RL40` retain hexadecimal register spellings.
`.` is the current section location; an `.equ` captures its definition site.
Limits are 256 tokens, 64 parser nesting levels, 256-bit intermediate integers,
128 constant-dependency levels and shift counts 0..63. No Python evaluation is
used. Source-first v3 adds strings, macro/conditional expansion and wide data; see
[directives and object format](assembly-objects.md).

Forward constants resolve topologically. Values classify as absolute or one
section/symbol base plus an addend. Same-section subtraction can become absolute;
unrepresentable cross-section arithmetic and nonabsolute multiply/bitwise
operations are errors. Layout directives require already resolvable absolute
values: a forward constant is allowed, but a size depending on a future label
is rejected rather than guessed. Cyclic constants and duplicate definitions
name their source sites.

Dot-prefixed labels belong to the preceding non-dot label and are module-local:
`first: ... .loop: ... second: ... .loop:` defines two separate loops. A leading
local label without an enclosing label is an error. `.local name` provides an
explicit module-local name. `.global`, `.extern` and `.weak` accept comma-separated
names. For compatibility, ordinary undeclared labels remain global. An undefined
ordinary reference is diagnosed at link time; an unresolved weak reference is
zero. A strong definition overrides weak definitions; multiple strong definitions
are errors. Archive extraction and COMDAT selection remain later tasks; S76O v1 stores
the in-memory bindings and section/group metadata. Independently assembling two units creates distinct local scopes even
when their module names are equal.

Each unresolved field has a typed entry in `EncodedInstruction.fixups` and the
object's `relocations`: expression, byte offset, encoding kind, bit width,
signedness, final value range/alignment, preserved selector/opcode mask, PC bias,
and source file/line/include/macro stacks. These constraints apply to register
addresses, pointers, bit/shift counts, immediates, indexed displacements and
branch targets. Unresolved fields emit zero placeholders while preserving mode
and opcode bits; placeholders never authorize unresolved output. Link errors do
not mutate the object's bytes. Include stacks are populated today; the macro
stack records nested definition-origin and invocation frames in source-first v3.

The previous `EncodedInstruction.relocation/symbol/addend` triple remains a
compatibility view for a single representable field. Consumers supporting new
authored syntax must iterate `fixups`; a multiple-field result has no single-site
view. The original export adapter fully normalizes its operands to numeric
values and retains its existing use of this single-site interface; both routes
ultimately share the byte encoder.
`Assembler.assemble*`, `ObjectModule`, `SymbolDef`, `Relocation`, and linker APIs
remain available. New dataclass fields have defaults. Constants may now be wide
or negative; their consuming field, rather than the global symbol table, enforces
range. Legacy manually constructed absolute `SymbolDef` objects retain their
16-bit-address validation contract.

## Stable width policy

Use `disp:8[ptr]` or `disp:16[ptr]` to select an exact indexed width. A literal
without a width retains the existing shortest literal form. An expression that
names any symbol uses the long form unless `:8` is explicit, even if a later
constant evaluation yields a small value. Thus forward references cannot shrink
between sizing and emission; section offsets are checked at every instruction
and at final section size. There is no implicit branch promotion or iterative
relaxation in this dialect. `SJMP`/`SCALL` and conditional branches remain strict;
authors select `LJMP`/`LCALL` where needed. This implements the spec's explicit
width option. Compiler branch veneers and other object/link optimizations remain
later work. Final short-index and branch limits are checked after linking.

```asm
.extern pointer, source, destination, target, bit
LD source, destination
JBC source, bit, target
ST source, (0x1000 + 4):16[pointer]
```

Independent Intel byte vectors are rerun with every numeric field replaced by an
external symbol. Separate property tests compare symbolic/literal programs and
check final range/alignment failures; original firmware corpus/relink tests stay
separate. See the task3 qualification record for commands and source identities.
