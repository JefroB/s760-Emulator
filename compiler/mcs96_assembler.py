#!/usr/bin/env python3
"""Source-first MCS-96 assembler with bounded expressions and typed fixups.

Includes preserve source provenance. The authored frontend resolves constants
and scoped symbols, selects stable instruction widths, and returns in-memory
objects with one validated relocation per unresolved field. The export adapter
continues to use the shared byte encoder for legacy reconstruction.
"""

from __future__ import annotations

# Resolve repository packages for direct file invocation as well as python -m.
if not __package__:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))


from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import re

# Canonical MCS-96 ISA tables live in the shared module so the legacy
# reconstruct path and this assembler reference identical tables (no drift).
# Follow the project import-fallback convention (script vs. package import).
from compiler.mcs96_isa import (  # noqa: F401  (classify_operands/encode used by task 2.2)
    INSTRUCTION_FORMS,
    MCS96_MNEMONICS,
    NO_OPERAND_ENCODINGS,
    ZERO_OPERAND_OPCODES,
    EncodedInstruction,
    OperandForm,
    classify_operands,
    encode,
)
from compiler.mcs96_target import KB_PROFILE, validate_instruction, validate_profile, validate_register_operands


# =============================================================================
# Errors
# =============================================================================
class AssemblerError(ValueError):
    """Base class for assembler front-end errors.

    Subclasses :class:`ValueError` so callers (and the design's error contract)
    can treat every front-end failure uniformly. Carries the originating source
    file and the 1-based line number when known, and renders them into the
    message so the error text itself names ``file:line`` (Requirements 3.5-3.8).
    """

    def __init__(self, message: str, file: str | None = None, line: int | None = None):
        self.file = file
        self.line = line
        if file is not None and line is not None:
            full = f"{file}:{line}: {message}"
        elif file is not None:
            full = f"{file}: {message}"
        else:
            full = message
        super().__init__(full)


class IncludeError(AssemblerError):
    """Raised for unresolved ``.include`` targets or circular inclusion."""


# =============================================================================
# Directive model
# =============================================================================
class Directive(Enum):
    """The assembler directives recognized by the front end (Requirement 3.3)."""

    EQU = ".equ"
    SECTION = ".section"
    ORG = ".org"
    ALIGN = ".align"
    BYTE = ".byte"
    WORD = ".word"
    SPACE = ".space"
    INCLUDE = ".include"
    PAGE = ".page"
    GLOBAL = ".global"
    EXTERN = ".extern"
    WEAK = ".weak"
    LOCAL = ".local"
    LONG = '.long'
    QUAD = '.quad'
    FARADDR = '.faraddr'
    BANKADDR = '.bankaddr'
    FUNCADDR = '.funcaddr'
    UNWINDADDR = '.unwindaddr'
    ASCII = '.ascii'
    ASCIZ = '.asciz'
    TYPE = '.type'
    SIZE = '.size'
    HIDDEN = '.hidden'
    COMDAT = '.comdat'
    FILE = '.file'
    LOC = '.loc'
    CFI_STARTPROC = '.cfi_startproc'
    CFI_ENDPROC = '.cfi_endproc'
    CFI_DEF_CFA = '.cfi_def_cfa'
    CFI_OFFSET = '.cfi_offset'
    CFI_RESTORE = '.cfi_restore'


# Source spellings (including aliases) -> canonical Directive. ``.db``/``.dw``
# are common byte/word aliases carried over from the legacy reconstruct path
# (build_firmware_image.py accepts ``.db``), so accept them here too.
_DIRECTIVE_ALIASES: dict[str, Directive] = {
    ".equ": Directive.EQU,
    ".section": Directive.SECTION,
    ".org": Directive.ORG,
    ".align": Directive.ALIGN,
    ".byte": Directive.BYTE,
    ".db": Directive.BYTE,
    ".word": Directive.WORD,
    ".dw": Directive.WORD,
    ".space": Directive.SPACE,
    ".include": Directive.INCLUDE,
    ".page": Directive.PAGE,
}
_DIRECTIVE_ALIASES.update({d.value:d for d in (Directive.GLOBAL,Directive.EXTERN,Directive.WEAK,Directive.LOCAL)})
_DIRECTIVE_ALIASES.update({d.value:d for d in Directive})
_DIRECTIVE_ALIASES['.zero']=Directive.SPACE


# =============================================================================
# Line / token records (consumed by the two-pass engine in task 2.2)
# =============================================================================
@dataclass(frozen=True)
class SourceLine:
    """One physical source line with full provenance.

    ``preprocess`` returns these in final, ``.include``-expanded order so the
    passes never re-open files; ``file`` + ``line`` (1-based) are preserved from
    the ORIGINATING file so every diagnostic names the true source location.
    """

    file: str
    line: int          # 1-based line number within `file`
    text: str          # raw line text (comment + whitespace intact)
    include_stack: tuple = ()
    macro_stack: tuple = ()


@dataclass
class ParsedLine:
    """Structured view of one source line for the assembly passes.

    A single physical line may carry a label AND an instruction/directive
    (e.g. ``reset: DI``), so the fields are independent. ``is_blank`` is True
    for comment-only / empty lines (no label, directive, or instruction).
    """

    file: str
    line: int
    label: str | None = None
    directive: Directive | None = None
    directive_name: str | None = None          # the exact source spelling
    directive_operand: str | None = None        # raw operand text (stripped)
    mnemonic: str | None = None                  # UPPER-cased instruction mnemonic
    operands: str = ""                           # raw operand text for the insn
    include_stack: tuple = ()
    macro_stack: tuple = ()

    @property
    def is_blank(self) -> bool:
        return (
            self.label is None
            and self.directive is None
            and self.mnemonic is None
        )


# =============================================================================
# Lexing helpers
# =============================================================================
def strip_comment(text: str) -> str:
    """Return `text` with any trailing ``;`` comment removed (not in a string).

    The MCS-96 source convention (matching the legacy path) uses ``;`` for
    comments. A ``;`` inside a single- or double-quoted string literal is kept
    so ``.byte ';'`` and ``.include "a;b.inc"`` survive intact.
    """
    out: list[str] = []
    quote: str | None = None
    escaped = False
    for ch in text:
        if quote is not None:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
            continue
        if ch == ";":
            break
        out.append(ch)
    return "".join(out)


def _split_label(code: str) -> tuple[str | None, str]:
    """Split a leading ``name:`` label off `code`, returning (label, rest).

    A label is an identifier immediately followed by ``:`` at the start of the
    (comment-stripped) line. Anything after the colon is returned as the rest so
    ``reset: DI`` yields ``("reset", "DI")``. Hex-address prefixes like
    ``0x2080:`` used by the legacy annotated dumps are NOT treated as labels.
    """
    stripped = code.lstrip()
    colon = stripped.find(":")
    if colon <= 0:
        return None, code
    candidate = stripped[:colon].strip()
    if _is_identifier(candidate):
        return candidate, stripped[colon + 1 :].strip()
    return None, code


def _is_identifier(token: str) -> bool:
    """True if `token` is a valid label/symbol identifier."""
    if not token:
        return False
    if not (token[0].isalpha() or token[0] in "_.$"):
        return False
    return all(ch.isalnum() or ch in "_.$" for ch in token[1:])


# =============================================================================
# Directive operand validation (front-end only; values evaluated in task 2.2)
# =============================================================================
def _require_operand(
    directive_name: str, operand: str, file: str, line: int
) -> str:
    """Raise if a directive that requires an operand was given none."""
    if not operand.strip():
        raise AssemblerError(
            f"directive '{directive_name}' requires an operand", file, line
        )
    return operand.strip()


def _validate_directive_operand(
    directive: Directive,
    directive_name: str,
    operand: str,
    file: str,
    line: int,
) -> None:
    """Shape-check a directive's operand, raising ValueError(file, line) on error.

    This validates *syntactic* well-formedness only (Requirement 3.8); symbol
    values and location counters are evaluated by the two-pass engine (task 2.2).
    Integer literals use Python's ``int(x, 0)`` base-prefix rules (``0x``/``0b``/
    decimal), matching the legacy reconstruct path.
    """
    from compiler.mcs96_directives import METADATA,validate
    if directive.value in METADATA or directive in (Directive.LONG,Directive.QUAD,Directive.FARADDR,Directive.BANKADDR,Directive.FUNCADDR,Directive.UNWINDADDR,Directive.ASCII,Directive.ASCIZ):
        try:validate(directive.value,operand)
        except ValueError as exc:raise AssemblerError(str(exc),file,line) from exc
        return
    if directive in (Directive.GLOBAL,Directive.EXTERN,Directive.WEAK,Directive.LOCAL):
        if not operand or any(not _is_identifier(s.strip()) for s in operand.split(',')):
            raise AssemblerError(f"directive '{directive_name}' requires symbol names",file,line)
        return
    if directive is Directive.PAGE:
        # ``.page`` is a listing/pagination hint; operand optional, ignored.
        return

    if directive is Directive.INCLUDE:
        # Resolution happens in preprocess(); here just ensure a target exists.
        target = _require_operand(directive_name, operand, file, line)
        if _unquote_include_target(target) == "":
            raise AssemblerError(
                f"directive '{directive_name}' has an empty include target",
                file,
                line,
            )
        return

    if directive is Directive.SECTION:
        from compiler.mcs96_directives import section_spec
        try:section_spec(operand)
        except ValueError as exc:raise AssemblerError(f'.section: {exc}',file,line) from exc
        return
    if directive is Directive.EQU:
        # ``.equ NAME, value`` or ``NAME .equ value`` are both common; the front
        # end accepts the ``.equ NAME, value`` form and checks it has two parts.
        text = _require_operand(directive_name, operand, file, line)
        parts = [p.strip() for p in text.split(",", 1)]
        if len(parts) != 2 or not _is_identifier(parts[0]) or parts[1] == "":
            raise AssemblerError(
                f"directive '{directive_name}' expects 'NAME, value', "
                f"got '{text}'",
                file,
                line,
            )
        return

    if directive in (Directive.ORG, Directive.ALIGN, Directive.SPACE):
        text = _require_operand(directive_name, operand, file, line)
        from compiler.mcs96_expressions import parse_expression
        try:
            parse_expression(text)
        except ValueError:
            raise AssemblerError(
                f"directive '{directive_name}' expects an integer operand, "
                f"got '{text}'",
                file,
                line,
            )
        return

    if directive is Directive.BYTE:
        _validate_data_list(directive_name, operand, 0xFF, file, line)
        return

    if directive is Directive.WORD:
        _validate_data_list(directive_name, operand, 0xFFFF, file, line)
        return


def _validate_data_list(
    directive_name: str, operand: str, max_value: int, file: str, line: int
) -> None:
    """Validate a comma-separated ``.byte``/``.word`` literal/symbol list."""
    text = _require_operand(directive_name, operand, file, line)
    items = [p.strip() for p in text.split(",")]
    if any(item == "" for item in items):
        raise AssemblerError(
            f"directive '{directive_name}' has an empty element in '{text}'",
            file,
            line,
        )
    for item in items:
        literal = _parse_int_literal(item)
        if literal is None:
            # A symbol reference is permitted (resolved in task 2.2); only
            # reject tokens that are neither a valid integer nor an identifier.
            from compiler.mcs96_expressions import parse_expression
            try:
                parse_expression(item)
            except ValueError:
                raise AssemblerError(
                    f"directive '{directive_name}' element '{item}' is neither "
                    f"an integer literal nor a valid symbol",
                    file,
                    line,
                )
            continue
        if literal < -(max_value + 1) // 2 or literal > max_value:
            raise AssemblerError(
                f"directive '{directive_name}' element {item} is out of range "
                f"for a {'byte' if max_value == 0xFF else 'word'}",
                file,
                line,
            )


def _parse_int_literal(token: str) -> int | None:
    """Parse an integer literal (decimal / ``0x`` hex / ``0b`` bin), else None."""
    token = token.strip()
    if not token:
        return None
    try:
        return int(token, 0)
    except ValueError:
        return None


def _unquote_include_target(token: str) -> str:
    """Strip surrounding quotes/angle-brackets from a ``.include`` target."""
    token = token.strip()
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ("'", '"'):
        return token[1:-1].strip()
    if len(token) >= 2 and token[0] == "<" and token[-1] == ">":
        return token[1:-1].strip()
    return token


# =============================================================================
# Line parsing
# =============================================================================
def parse_line(source: SourceLine) -> ParsedLine:
    """Parse one :class:`SourceLine` into a :class:`ParsedLine` record.

    Classifies the line as any combination of a leading label and a trailing
    directive OR instruction. Raises ``ValueError`` (naming file + 1-based line)
    for an unknown ``.``-directive (Requirement 3.7) or a malformed directive
    operand (Requirement 3.8). Mnemonics are normalized to uppercase; deep
    operand validation / encoding is deferred to task 2.2.
    """
    file, line = source.file, source.line
    code = strip_comment(source.text).strip()
    if not code:
        return ParsedLine(file=file, line=line)

    label, rest = _split_label(code)
    rest = rest.strip()

    parsed = ParsedLine(file=file, line=line, label=label,include_stack=source.include_stack,macro_stack=source.macro_stack)
    if not rest:
        return parsed

    # Directive?
    if rest.startswith("."):
        name_token, _, operand = rest.partition(" ")
        if "\t" in name_token:  # tab between directive and operand
            name_token, _, operand2 = rest.partition("\t")
            operand = operand2
        name_lower = name_token.lower()
        directive = _DIRECTIVE_ALIASES.get(name_lower)
        if directive is None:
            raise AssemblerError(
                f"unknown directive '{name_token}'", file, line
            )
        operand = operand.strip()
        _validate_directive_operand(directive, name_token, operand, file, line)
        parsed.directive = directive
        parsed.directive_name = name_token
        parsed.directive_operand = operand
        return parsed

    # Otherwise an instruction: ``MNEMONIC operands``.
    mnem_token, _, operands = rest.partition(" ")
    if "\t" in mnem_token:
        mnem_token, _, operands = rest.partition("\t")
    parsed.mnemonic = mnem_token.upper()
    parsed.operands = operands.strip()
    # NOTE: mnemonic membership and operand encoding are validated/performed by
    # the two-pass engine (task 2.2); the front end only separates the tokens.
    return parsed


# =============================================================================
# Preprocessor: .include expansion (runs BEFORE the assembly passes)
# =============================================================================
def _resolve_include(
    target: str,
    current_dir: Path,
    include_dirs: list[Path],
) -> Path | None:
    """Resolve an include `target` to an existing readable file, or None.

    Search order: the including file's own directory first, then each supplied
    include directory in order. Absolute targets are honored directly.
    """
    candidate = Path(target)
    if candidate.is_absolute():
        return candidate if candidate.is_file() else None
    search = [current_dir, *include_dirs]
    for base in search:
        resolved = (base / candidate)
        if resolved.is_file():
            return resolved
    return None


def preprocess(
    source_path: Path | str,
    include_dirs: list[Path] | None = None,
) -> list[SourceLine]:
    """Expand active includes, bounded macros and conditional assembly.

    Runs BEFORE the assembly passes (Requirement 3.4). Each returned
    :class:`SourceLine` keeps the (file, 1-based line) of its ORIGINATING file,
    so later diagnostics name the true source location even across includes.

    Raises :class:`IncludeError` (a ``ValueError``) when an include target
    cannot be resolved/read in any include directory (Requirement 3.5) or when
    includes form a circular chain (Requirement 3.6); in either case no line
    stream is produced.
    """
    source_path = Path(source_path)
    include_dirs = [Path(d) for d in (include_dirs or [])]

    from compiler.mcs96_preprocessor import Expander
    return Expander(include_dirs).file(source_path)


# =============================================================================
# Convenience front-end entry (parse the whole preprocessed stream)
# =============================================================================
def parse_source(
    source_path: Path | str,
    include_dirs: list[Path] | None = None,
) -> list[ParsedLine]:
    """Preprocess + parse a source file into :class:`ParsedLine` records.

    Front-end extension point for task 2.2: the two-pass engine can consume this
    ordered list of structured, provenance-tagged line records directly. Blank/
    comment-only lines are retained (as ``is_blank`` records) so line numbers in
    later diagnostics stay faithful.
    """
    from compiler.mcs96_preprocessor import parse_expanded
    return parse_expanded(preprocess(source_path,include_dirs))


# =============================================================================
# Object-module data models (s760-os-compiler design, "Data Models")
# =============================================================================
class RelocKind(Enum):
    """The relocation kinds the linker knows how to patch.

    - ``ABS16``  16-bit absolute address (``LD #imm16`` of a
      label), patched little-endian.
    - ``ABS8``   8-bit absolute (a register-file / direct address operand).
    - ``REL8``   signed 8-bit displacement (conditional jumps, short SJMP).
    - ``REL11``  signed 11-bit displacement (the SCALL / SJMP 11-bit forms).
    - ``REL16``  16-bit PC-relative displacement (LJMP / LCALL), modulo 65536.
    """

    ABS16 = "abs16"
    ABS8 = "abs8"
    REL8 = "rel8"
    REL11 = "rel11"
    REL16 = "rel16"
    ABS32 = 'abs32'
    ABS64 = 'abs64'
    FAR32 = 'far32'
    BANK16 = 'bank16'
    FUNC16 = 'func16'
    EH16 = 'eh16'


@dataclass
class Relocation:
    """A patch site needing a resolved address or displacement.

    ``offset`` is the byte offset of the field WITHIN the owning section's byte
    stream (not within the single instruction), so the linker can patch section
    bytes directly. ``addend`` is added to the resolved symbol value before the
    value is encoded into the field (design "Relocation" model).
    """

    section: str
    offset: int
    kind: RelocKind
    symbol: str
    addend: int = 0
    expression: object | None = None
    bit_width: int | None = None
    minimum: int | None = None
    maximum: int | None = None
    alignment: int = 1
    mask: int | None = None
    pc_bias: int = 0
    file: str | None = None
    line: int | None = None
    include_stack: tuple = ()
    macro_stack: tuple = ()
    signedness: str | None = None
    address_space: str | None = None

    @property
    def source_span(self):
        return dict(file=self.file,line=self.line,include_stack=self.include_stack,macro_stack=self.macro_stack)


@dataclass
class SymbolDef:
    """A symbol definition recorded in pass 1.

    A label is bound to a ``section`` and an in-section ``offset`` (its location
    counter at definition time); an ``.equ`` symbol is *absolute* (``section is
    None``) and carries its evaluated ``value`` directly. ``file``/``line`` keep
    the definition site for diagnostics (e.g. duplicate-symbol errors).
    """

    name: str
    section: str | None       # None => absolute (.equ) value
    offset: int = 0           # in-section offset for a label
    value: int | None = None  # evaluated value for an absolute (.equ) symbol
    file: str | None = None
    line: int | None = None
    binding: str = 'global'
    expression: object | None = None
    kind: str = 'notype'
    visibility: str = 'default'
    size: int | None = None
    include_stack: tuple = ()
    macro_stack: tuple = ()

    @property
    def is_absolute(self) -> bool:
        return self.section is None and (self.expression is None or self.value is not None)


@dataclass
class SectionData:
    """One section's encoded bytes plus its local symbol names.

    ``data`` accumulates in pass 2; ``local_symbols`` lists the names of labels
    defined inside this section (their offsets live in the module symbol table).
    ``location_counter`` is the running size during each pass; after pass 2 the
    invariant ``len(data) == location_counter`` holds (Requirement 3.12).
    """

    name: str
    data: bytearray = field(default_factory=bytearray)
    local_symbols: list[str] = field(default_factory=list)
    location_counter: int = 0
    alignment: int = 1
    kind: str = 'code'
    zero_fill_size: int = 0
    group: str | None = None
    load_region: str | None = None
    run_region: str | None = None
    bank_context: str | None = None

    @property
    def flags(self):
        return ('alloc','exec') if self.kind=='code' else (('alloc','write','bss') if self.kind=='bss' else ('alloc','write'))


@dataclass
class ObjectModule:
    """The in-memory result of assembling one source file.

    - ``sections``    section name -> :class:`SectionData` (bytes + locals).
    - ``symbols``     symbol name  -> :class:`SymbolDef` (labels + ``.equ``).
    - ``relocations`` every unresolved/forward reference the linker must patch.
    """

    name: str
    sections: dict[str, SectionData] = field(default_factory=dict)
    symbols: dict[str, SymbolDef] = field(default_factory=dict)
    relocations: list[Relocation] = field(default_factory=list)
    scope_id: object = field(default_factory=object, repr=False)
    groups: dict = field(default_factory=dict)
    source_files: dict = field(default_factory=dict)
    source_map: list = field(default_factory=list)
    unwind: list = field(default_factory=list)
    target_id: str | None = None
    abi_id: str | None = None
    producer_id: str | None = None
    dialect_id: str | None = None


# Default section used before any ``.section`` directive is seen. The reset
# vector / resident code conventionally lives here; the linker's layout spec
# assigns the concrete runtime base.
DEFAULT_SECTION = ".text"


# =============================================================================
# Reloc-kind selection for an instruction operand field
# =============================================================================
# Branch/call/jump mnemonics whose relocatable field is a control-flow TARGET
# rather than an absolute operand. The ISA ``encode`` path (task 15.2) emits the
# placeholder field + an ``(offset, width)`` relocation but the EncodedInstruction
# model carries no kind, so the kind is recovered here from the mnemonic:
#   - SJMP/SCALL   -> REL11  (11-bit signed displacement, opcode low 3 bits+byte)
#   - the 16 Jcc, JBC/JBS, DJNZ/DJNZW -> REL8 (8-bit signed displacement byte)
#   - LJMP/LCALL   -> REL16  (16-bit PC-relative displacement)
# This keeps the linker and the ``EncodedInstruction`` model unchanged.
_BRANCH_RELOC_KIND: dict[str, RelocKind] = {
    "SJMP": RelocKind.REL11,
    "SCALL": RelocKind.REL11,
    "LJMP": RelocKind.REL16,
    "LCALL": RelocKind.REL16,
    # Conditional relative jumps (REL8).
    "JC": RelocKind.REL8, "JNC": RelocKind.REL8, "JE": RelocKind.REL8,
    "JNE": RelocKind.REL8, "JGE": RelocKind.REL8, "JLT": RelocKind.REL8,
    "JGT": RelocKind.REL8, "JLE": RelocKind.REL8, "JH": RelocKind.REL8,
    "JNH": RelocKind.REL8, "JV": RelocKind.REL8, "JNV": RelocKind.REL8,
    "JVT": RelocKind.REL8, "JNVT": RelocKind.REL8, "JST": RelocKind.REL8,
    "JNST": RelocKind.REL8,
    # Bit-test and decrement-and-branch relative jumps (REL8).
    "JBC": RelocKind.REL8, "JBS": RelocKind.REL8,
    "DJNZ": RelocKind.REL8, "DJNZW": RelocKind.REL8,
}


def _reloc_kind_for(mnemonic: str, form: OperandForm, width: int) -> RelocKind:
    """Map an instruction's relocatable operand field to a :class:`RelocKind`.

    Branch/call/jump mnemonics (task 15.2) carry a control-flow TARGET field
    whose kind is fixed by the mnemonic, not its width: SJMP/SCALL are REL11,
    the conditional / bit-test / decrement-and-branch jumps are REL8, and the
    long LJMP/LCALL are REL16 (Req 16.2-16.6). Those are resolved first from
    :data:`_BRANCH_RELOC_KIND`.

    Every other mnemonic is a register-memory ALU/LD/store form whose field is
    *absolute*: a 1-byte field is an ``ABS8`` (direct register-file address /
    short index displacement), a 2-byte field is an ``ABS16`` (immediate address
    or long index displacement). For that generic-form seam, width selects ABS8
    vs ABS16.
    """
    branch_kind = _BRANCH_RELOC_KIND.get(mnemonic.upper())
    if branch_kind is not None:
        return branch_kind
    return RelocKind.ABS16 if width >= 2 else RelocKind.ABS8


# =============================================================================
# The relocating two-pass assembler
# =============================================================================
class Assembler:
    """Assemble source-first code with scoped expressions and typed fixups.

    Constants are resolved before sizing, label sections before instruction
    layout, and field constraints after final symbol resolution. Explicit indexed
    widths prevent a forward value from silently changing section offsets.
    The shared byte encoder remains the export adapter's compatibility layer.
    """

    def __init__(self, module_name: str | None = None, *, target_profile: str = KB_PROFILE):
        validate_profile(target_profile)
        self._module_name = module_name
        self.target_profile = target_profile

    # -- public API ----------------------------------------------------------
    def assemble(
        self,
        source_path: Path | str,
        include_dirs: list[Path] | None = None,
    ) -> ObjectModule:
        """Assemble one source file into an :class:`ObjectModule`.

        Preconditions: ``source_path`` exists and is UTF-8 MCS-96 assembly and
        ``include_dirs`` resolve every ``.include`` target. Postcondition: the
        returned module's sections satisfy ``len(data) + zero_fill == location_counter`` and
        its relocations cover every unresolved symbol reference.
        """
        source_path = Path(source_path)
        name = self._module_name or source_path.stem
        parsed = parse_source(source_path, include_dirs)

        module = ObjectModule(name=name)
        self._identify_module(module)
        from compiler.mcs96_source import assemble_parsed
        assemble_parsed(self,parsed,module)
        return module

    def assemble_text(self, text: str, source_name: str = "<string>") -> ObjectModule:
        """Expand and assemble source text with diagnostic provenance."""
        from compiler.mcs96_preprocessor import Expander,parse_expanded
        expanded=Expander().lines([SourceLine(source_name,i,line) for i,line in enumerate(text.splitlines(),1)])
        parsed = parse_expanded(expanded)
        module = ObjectModule(self._module_name or Path(source_name).stem)
        self._identify_module(module)
        from compiler.mcs96_source import assemble_parsed
        assemble_parsed(self,parsed,module)
        return module

    def _identify_module(self,module):
        from compiler.mcs96_objects import identity,PRODUCER,DIALECT
        target,abi=identity()
        module.target_id=target if self.target_profile==KB_PROFILE else self.target_profile
        module.abi_id=abi;module.producer_id=PRODUCER
        module.dialect_id=DIALECT

    def assemble_instruction(
        self,
        mnemonic: str,
        operands: str,
        location_counter: int = 0,
        symbols: dict[str, SymbolDef] | None = None,
        file: str | None = None,
        line: int | None = None,
    ) -> EncodedInstruction:
        """Encode one authored instruction with an independent fixup per field.

        Source operand order is source-first. Symbols and expressions retain
        typed final constraints in ``result.fixups``. The single relocation
        triple is a compatibility view only for one representable field.
        Current location uses ``location_counter``; constants and label context
        use ``symbols``. Unknown mnemonics and invalid known fields name their
        originating file/line. See targets/s760/assembly-expressions.md.
        """
        # --- normalize + validate mnemonic BEFORE producing any bytes --------
        mnem = mnemonic.upper()
        try:
            validate_instruction(mnem, self.target_profile)
        except ValueError as exc:
            raise AssemblerError(str(exc), file, line) from exc
        if mnem not in MCS96_MNEMONICS:
            # Requirement 2.4: file + 1-based line + offending token, no bytes.
            raise AssemblerError(
                f"Unrecognized MCS-96 instruction mnemonic: '{mnem}'",
                file,
                line,
            )

        from compiler.mcs96_source import encode_authored
        try:
            return encode_authored(self,mnem,operands,symbols or {},location_counter,file,line)
        except ValueError as exc:
            raise AssemblerError(str(exc),file,line) from exc

    # -- symbol table helpers ------------------------------------------------
    def _define_label(
        self,
        module: ObjectModule,
        name: str,
        section: SectionData,
        file: str | None,
        line: int | None,
    ) -> None:
        self._check_duplicate(module, name, file, line)
        module.symbols[name] = SymbolDef(
            name=name,
            section=section.name,
            offset=section.location_counter,
            file=file,
            line=line,
        )
        section.local_symbols.append(name)

    def _define_equ(
        self,
        module: ObjectModule,
        name: str,
        value: int,
        file: str | None,
        line: int | None,
    ) -> None:
        self._check_duplicate(module, name, file, line)
        module.symbols[name] = SymbolDef(
            name=name, section=None, value=value, file=file, line=line
        )

    def _check_duplicate(
        self,
        module: ObjectModule,
        name: str,
        file: str | None,
        line: int | None,
    ) -> None:
        existing = module.symbols.get(name)
        if existing is not None:
            where = ""
            if existing.file is not None and existing.line is not None:
                where = f" (first defined at {existing.file}:{existing.line})"
            raise AssemblerError(
                f"duplicate symbol '{name}'{where}", file, line
            )

    # -- misc helpers --------------------------------------------------------
    def _get_section(self, module: ObjectModule, name: str) -> SectionData:
        section = module.sections.get(name)
        if section is None:
            section = SectionData(name=name)
            module.sections[name] = section
        return section

    def _align_up(self, value: int, align: int, pl: ParsedLine) -> int:
        if align <= 0:
            raise AssemblerError(
                f"'.align' boundary must be positive, got {align}",
                pl.file, pl.line,
            )
        remainder = value % align
        return value if remainder == 0 else value + (align - remainder)

    def _pad_to(self, section: SectionData, target: int, pl: ParsedLine) -> None:
        """Pad a section's bytes forward to `target` (``.org``/``.align``)."""
        if target < section.location_counter:
            raise AssemblerError(
                f"cannot move location counter backward in section "
                f"'{section.name}' (from {section.location_counter} to {target})",
                pl.file, pl.line,
            )
        pad = target - section.location_counter
        section.data.extend(b"\x00" * pad)
        section.location_counter = target


__all__ = [
    "AssemblerError",
    "IncludeError",
    "Directive",
    "SourceLine",
    "ParsedLine",
    "strip_comment",
    "parse_line",
    "parse_source",
    "preprocess",
    # task 2.2 additions
    "RelocKind",
    "Relocation",
    "SymbolDef",
    "SectionData",
    "ObjectModule",
    "Assembler",
    "DEFAULT_SECTION",
]
