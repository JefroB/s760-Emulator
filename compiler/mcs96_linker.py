#!/usr/bin/env python3
"""Resolve scoped symbols, patch typed fields and place S-760 image sections.

The authored expression path preserves absolute/section-relative algebra and
validates each field at link time. Legacy relocations and image placement remain
supported. Versioned object serialization, archives and board-map reconciliation
are later spec milestones; default flat placement is a legacy profile.
"""

from __future__ import annotations

# Resolve repository packages for direct file invocation as well as python -m.
if not __package__:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))


from dataclasses import dataclass, field
from typing import Iterable

# Object-module data models live in the assembler module (single source of
# truth). Follow the project import-fallback convention (script vs. package).
from compiler.mcs96_assembler import (
    ObjectModule,
    Relocation,
    RelocKind,
    SectionData,
    SymbolDef,
)


# The MCS-96 runtime address space is 16-bit: every resolved address must land
# in this inclusive range (Requirements 4.1, 4.5).
ADDR_MIN = 0x0000
ADDR_MAX = 0xFFFF

# Absolute relocation field ranges (Requirements 5.1-5.3). ABS fields are
# UNSIGNED: an ABS16 field holds 0x0000..0xFFFF, an ABS8 field 0x00..0xFF.
ABS16_MAX = 0xFFFF
ABS8_MAX = 0xFF

# Signed displacement ranges for the two relative branch kinds (Req 5.6, 5.7).
# REL8  (conditional jumps / Jcc): signed 8-bit,  -128..127.
# REL11 (SCALL / 11-bit SJMP):     signed 11-bit, -1024..1023.
REL8_MIN, REL8_MAX = -128, 127
REL11_MIN, REL11_MAX = -1024, 1023

# Legacy flat reconstruction defaults only. Native profiles derive physical and
# file placement from separate selector contexts and the actual loader extent.
RESIDENT_WINDOW = (0x2080, 0xFFFF)
RESIDENT_TO_FILE_DELTA = 0x2780
# Bank id 0 is, by this model's convention, the resident window (Req 14.1/14.3).
RESIDENT_BANK = 0


# Instruction-length adjustment per relative kind (Requirements 5.4, 5.5, 5.8).
#
# The MCS-96 relative branches place their displacement field LAST in the
# instruction, so the "address of the instruction following the branch" equals
# ``section_base + reloc.offset + adjustment`` where the adjustment is the number
# of bytes from the relocation field offset to end-of-instruction:
#
#   * REL8  (Jcc 0xD0-0xDF): opcode + 1 displacement byte. The assembler records
#     ``offset`` AT the displacement byte (the field the ISA encoder marks), so
#     the instruction ends one byte later -> adjustment = 1.
#   * REL11 (SCALL 0x28-0x2F / SJMP 0x20-0x27): the 11-bit displacement is
#     embedded in the opcode's low 3 bits PLUS the one following byte ("opcode+1"
#     per the task note). The relocation field offset points at the opcode byte,
#     and the instruction is 2 bytes long -> adjustment = 2.
#
# This mirrors the assembler's own encoding (see mcs96_assembler /
# mcs96_isa): the relocatable field is always the trailing field, so the field
# offset plus the kind's fixed field span is exactly the next-instruction offset.
# No explicit per-site instruction length is stored on the Relocation model, so
# it is inferred here from the reloc kind as documented above.
_REL_ADJUSTMENT = {
    RelocKind.REL8: 1,
    RelocKind.REL11: 2,
    RelocKind.REL16: 2,
}


# =============================================================================
# Errors
# =============================================================================
class LinkError(Exception):
    """Raised for any link-time failure the linker detects.

    Carries the human-readable diagnostic in the message. When resolution
    detects more than one offending symbol, :meth:`Linker.resolve` collects all
    of them and raises a single ``LinkError`` whose message enumerates every
    offender (Requirement 4.6), so the author sees the full picture in one pass.
    """


# =============================================================================
# Placement data models (task 4.3)
# =============================================================================
#
# The full ``LayoutSpec``/``Section`` parse is task 6.1 (``s760_os_build.py``).
# For THIS task the linker needs only a lightweight *placement view* of a layout:
# a set of sections, each carrying a name, kind, declared runtime base, bank id,
# optional explicit file offset, and optional ``max_size`` cap; plus the target,
# image size, resident window, runtime->file delta, and the per-bank window map.
#
# To avoid a hard dependency on task 6.1 (and to keep this module self-testable),
# ``link`` is DUCK-TYPED: it reads these attributes off whatever ``layout`` object
# is passed. :class:`PlacementSection` and :class:`PlacementLayout` below are
# minimal dataclasses that satisfy that shape; task 6.1's richer ``LayoutSpec``
# can either subclass them or simply expose the same attribute names.


@dataclass
class PlacementSection:
    """A section's placement declaration (the subset ``link`` needs).

    Mirrors the design's ``Section`` model (``name, kind, runtime_addr, bank,
    file_offset, fill_byte, max_size``). ``runtime_addr``/``bank`` being ``None``
    models "no placement declaration" so Requirement 6.2 can name it.
    """

    name: str
    kind: str = "code"                 # 'code'|'data'|'fill'|'reserved'|'header'
    runtime_addr: int | None = None    # declared runtime base; None => undeclared
    bank: int | None = 0               # 0 = resident; >0 = overlay; None => undecl.
    file_offset: int | None = None     # explicit physical placement; else derived
    fill_byte: int | None = None       # for 'fill'/'reserved' spans
    max_size: int | None = None        # hard per-bank/window size cap (Req 6.7)
    bank_context: str | None = None    # opaque selector-context identity
    physical_addr: int | None = None   # explicitly supplied, no board inference
    selector: int | None = None        # actual selector value, not bank ordinal
    callable_entry: bool = False       # stable resident entry/veneer region
    load_addr: int | None = None


@dataclass
class PlacementLayout:
    """The minimal layout view ``link`` consumes (duck-typed at the call site).

    ``windows`` maps a bank id -> ``(start, end)`` inclusive runtime range. Bank
    0 (the resident window) defaults to ``resident_window`` when not listed.
    Task 6.1's ``LayoutSpec`` can populate this or expose the same attributes.
    """

    target: str = "os_disk"
    image_size: int = 0x168000
    resident_window: tuple[int, int] = RESIDENT_WINDOW
    runtime_to_file_delta: int = RESIDENT_TO_FILE_DELTA
    sections: list[PlacementSection] = field(default_factory=list)
    windows: dict[int, tuple[int, int]] = field(default_factory=dict)


@dataclass
class PlacedSection:
    """One section placed at an absolute runtime base + physical file offset.

    Design model: ``name, file_offset, bytes, runtime_base, bank``. ``bytes`` is
    the section's fully relocated byte image; ``file_offset`` is where those
    bytes land in the emitted container; ``runtime_base`` is the assigned
    runtime address and ``bank`` the window it was placed into.
    """

    name: str
    file_offset: int
    bytes: bytes
    runtime_base: int
    bank: int
    zero_fill_size: int = 0
    input_section: str | None = None

    @property
    def size(self) -> int:
        return len(self.bytes)+self.zero_fill_size


@dataclass
class LocatedImage:
    """The linker's placement result (design ``LocatedImage``).

    ``placed`` lists every placed section; ``symbol_map`` is the resolved
    ``name -> runtime address`` table used by ``build.map``. ``free_space`` is a
    per-bank count of unoccupied bytes (Requirement 6.6), computed during
    placement and carried for the map emitter.
    """

    target: str
    image_size: int
    placed: list[PlacedSection] = field(default_factory=list)
    symbol_map: dict[str, int] = field(default_factory=dict)
    free_space: dict[int, int] = field(default_factory=dict)
    manifest: dict = field(default_factory=dict)


# =============================================================================
# Symbol table
# =============================================================================
class SymbolTable(dict):
    """Resolved symbol table: name -> absolute 16-bit runtime address.

    A plain ``dict[str, int]`` subclass so it is trivially usable by the
    relocation applier (task 4.2) and the ``build.map`` emitter (task 4.3) while
    still being an explicit, named type in the design's interface
    (``resolve(...) -> SymbolTable``). Every stored value is a resolved absolute
    address in ``0x0000..0xFFFF``; absolute ``.equ`` symbols carry their declared
    value directly (Requirement 4.1).
    """

    def address_of(self, name: str) -> int:
        """Return the resolved address for `name`, or raise ``LinkError``.

        Used by relocation application (task 4.2): a relocation that references a
        symbol absent from the table is an undefined reference.
        """
        try:
            return self[name]
        except KeyError as exc:
            raise LinkError(f"undefined symbol '{name}'") from exc

    def for_module(self,module):
        return getattr(self,'scopes',{}).get(module.scope_id,self)


# =============================================================================
# Internal bookkeeping for report-all resolution
# =============================================================================
@dataclass
class _Definition:
    """One recorded definition of an exported symbol (for duplicate reporting)."""

    module: str
    symbol: SymbolDef

    @property
    def site(self) -> str:
        """Human-readable definition site: ``module:file:line`` where known."""
        sym = self.symbol
        if sym.file is not None and sym.line is not None:
            return f"{self.module} ({sym.file}:{sym.line})"
        return self.module


# =============================================================================
# The linker/locator
# =============================================================================
class Linker:
    """Linker/locator producing a located image from object modules + a layout.

    Task 4.1 implements :meth:`resolve`; tasks 4.2/4.3 extend this same class
    with :meth:`apply_relocations` and :meth:`link`. The class holds no mutable
    cross-call state so a single instance can resolve/link independent builds.
    """

    def __init__(self,*,target_profile='s80c196kb'):
        from compiler.mcs96_target import validate_profile
        validate_profile(target_profile);self.target_profile=target_profile

    # -- public API: symbol resolution (task 4.1) ---------------------------
    def resolve(
        self,
        modules: Iterable[ObjectModule],
        section_bases: dict[str, int],
    ) -> SymbolTable:
        """Resolve every exported symbol to an absolute 16-bit runtime address.

        For task 4.1 the ``section name -> runtime base`` mapping is supplied
        directly in ``section_bases`` (the full ``LayoutSpec`` parse is task
        6.1). Each symbol resolves to:

        - an absolute ``.equ`` symbol's declared ``value`` (``section is None``),
          carried through directly (Requirement 4.1); or
        - a section-local label's ``section base + in-section offset``
          (Requirement 4.4).

        Report-all contract (Requirements 4.2, 4.3, 4.5, 4.6): rather than
        failing on the first problem, this collects **every** offending symbol
        and raises a single :class:`LinkError` enumerating all of them:

        - duplicate exported symbols, naming BOTH definition sites (4.3);
        - relocations that reference a symbol defined in NO module (4.2);
        - any resolved address outside ``0x0000..0xFFFF`` (4.5).

        Preconditions: ``section_bases`` contains a base for every section that
        defines a section-local symbol. Postcondition: on success, the returned
        :class:`SymbolTable` maps every defined symbol name to a resolved address
        in ``0x0000..0xFFFF``.
        """
        from compiler.mcs96_symbols import resolve_modules
        return resolve_modules(list(modules),section_bases,self.target_profile)

    # -- public API: relocation application (task 4.2) ----------------------
    def apply_relocations(
        self,
        module: ObjectModule,
        symtab: SymbolTable,
        section_base: int,
    ) -> bytes:
        """Apply `module`'s relocations against `symtab`, returning patched bytes.

        Patches every relocation whose ``section`` belongs to a single module
        section and returns that section's patched byte stream. (A module with
        multiple sections is handled by the caller invoking this once per section
        base; the linker's :meth:`link` placement in task 4.3 drives that.)

        Relocation handling (Requirement 5):

        - **ABS16** (5.1): write ``(value + addend) & 0xFFFF`` little-endian into
          two bytes at the field. If ``value + addend`` is outside
          ``0x0000..0xFFFF`` raise :class:`LinkError` naming the symbol, offset,
          resolved value, and overflow amount, leaving the site UNMODIFIED.
        - **ABS8** (5.2/5.3): write ``value + addend`` into one byte; outside
          ``0x00..0xFF`` raises :class:`LinkError` with the same contract,
          leaving the site UNMODIFIED.
        - **REL8 / REL11** (5.4-5.7): signed displacement ``target - (section
          base + reloc offset + insn-length adjustment)`` where the adjustment is
          ``_REL_ADJUSTMENT[kind]`` (next-instruction address). Out of signed
          range raises :class:`LinkError` naming symbol/source/target/overflow
          plus a long-form rewrite suggestion, leaving the site UNMODIFIED.
        - **Round-trip** (5.8): every in-range displacement is re-decoded from the
          bytes just written and asserted to equal ``target - next-instruction
          address`` before returning.

        The patch is computed and validated FIRST, then written: on any overflow
        the method raises before mutating the output buffer, so a failed
        relocation never leaves a partially patched section (Req 5.1/5.3/5.6/5.7).
        All offenders are NOT batched here (that is resolution's job, Req 4.6);
        a relocation overflow is a hard, site-local error raised immediately.
        """
        if module.target_id is not None or module.abi_id is not None:
            from compiler.mcs96_objects import identity,DIALECT
            target,abi=identity()
            if self.target_profile=='mcs96-family-raw':target=self.target_profile
            if module.target_id not in (None,target) or module.abi_id not in (None,abi):
                raise LinkError(f'incompatible target/ABI in module {module.name}')
            if module.dialect_id not in (None,DIALECT):raise LinkError(f'incompatible assembly dialect in module {module.name}')
        # Identify the single section these relocations patch. Every relocation
        # records the section name; group them and patch that section's bytes.
        # The design calls apply_relocations per placed section, so expect one
        # section per invocation but tolerate a module with exactly one section.
        if not module.relocations:
            # Nothing to patch: return the (single) section's bytes unchanged,
            # or empty if the module has no sections.
            section = self._single_section(module)
            return bytes(section.data) if section is not None else b""

        section_names = {reloc.section for reloc in module.relocations}
        if len(section_names) != 1:
            raise LinkError(
                "apply_relocations expects relocations for a single section per "
                f"call; got sections {sorted(section_names)}. Call once per "
                "section with that section's runtime base."
            )
        section_name = next(iter(section_names))
        section = module.sections.get(section_name)
        if section is None:
            raise LinkError(
                f"relocation references unknown section '{section_name}'"
            )

        out = bytearray(section.data)
        for reloc in module.relocations:
            if reloc.expression is not None:
                values=symtab.for_module(module)
                value=reloc.expression.addend
                for (domain,name),coefficient in reloc.expression.terms.items():
                    if domain=='section':
                        bases=getattr(symtab,'section_bases',{})
                        part=section_base if name==reloc.section else bases.get(name)
                        if part is None:raise LinkError(f'{reloc.file}:{reloc.line}: no base for section {name}')
                    else:
                        if name not in values:raise LinkError(f'{reloc.file}:{reloc.line}: undefined symbol {name}')
                        part=values[name]
                    value+=coefficient*part
                try:
                    from compiler.mcs96_link_addresses import fixup_value
                    value=fixup_value(module,reloc,symtab,value)
                    if reloc.kind in (RelocKind.REL8,RelocKind.REL11,RelocKind.REL16):
                        if not 0<=value<=65535:raise LinkError(f'branch target {value} outside 16-bit address space')
                        self._apply_rel(out,reloc,value,section_base)
                    else:
                        if not reloc.minimum<=value<=reloc.maximum or value%reloc.alignment:
                            raise LinkError(f'field {reloc.symbol or reloc.expression.terms} requires {reloc.minimum}..{reloc.maximum}, alignment {reloc.alignment}; got {value}')
                        width=reloc.bit_width//8;self._check_site(out,reloc,width)
                        if reloc.mask is not None:
                            out[reloc.offset]=(out[reloc.offset]&~reloc.mask)|(value&reloc.mask)
                        else:out[reloc.offset:reloc.offset+width]=(value&((1<<reloc.bit_width)-1)).to_bytes(width,'little')
                except LinkError as exc:raise LinkError(f'{reloc.file}:{reloc.line}: {exc}') from exc
                continue
            values=symtab.for_module(module)
            if reloc.symbol and reloc.symbol not in values:
                raise LinkError(f"undefined symbol '{reloc.symbol}'")
            value = (values[reloc.symbol] if reloc.symbol else 0) + reloc.addend
            from compiler.mcs96_link_addresses import fixup_value
            value=fixup_value(module,reloc,symtab,value)
            if reloc.kind is RelocKind.ABS16:
                self._apply_abs(out, reloc, value, width=2, limit=ABS16_MAX)
            elif reloc.kind is RelocKind.ABS8:
                self._apply_abs(out, reloc, value, width=1, limit=ABS8_MAX)
            elif reloc.kind in (RelocKind.ABS32,RelocKind.ABS64):
                width=4 if reloc.kind is RelocKind.ABS32 else 8
                self._apply_abs(out,reloc,value,width=width,limit=(1<<(width*8))-1)
            elif reloc.kind in (RelocKind.FAR32,RelocKind.BANK16,RelocKind.FUNC16,RelocKind.EH16):
                width=4 if reloc.kind is RelocKind.FAR32 else 2
                self._apply_abs(out,reloc,value,width=width,limit=(1<<(width*8))-1)
            elif reloc.kind in (RelocKind.REL8, RelocKind.REL11, RelocKind.REL16):
                self._apply_rel(out, reloc, value, section_base)
            else:  # pragma: no cover - RelocKind is a closed enum
                raise LinkError(
                    f"unknown relocation kind {reloc.kind!r} for symbol "
                    f"'{reloc.symbol}'"
                )
        return bytes(out)

    @staticmethod
    def _single_section(module: ObjectModule) -> SectionData | None:
        """Return the module's sole section, or ``None`` if it has none."""
        sections = list(module.sections.values())
        return sections[0] if len(sections) == 1 else (
            sections[0] if sections else None
        )

    def _apply_abs(
        self,
        out: bytearray,
        reloc: Relocation,
        value: int,
        width: int,
        limit: int,
    ) -> None:
        """Patch an ABS8/ABS16 field, validating the UNSIGNED range first.

        Computes and bounds-checks ``value`` BEFORE writing (Req 5.1, 5.3): on
        overflow raise :class:`LinkError` naming the symbol, offset, resolved
        value, and the amount past the limit, leaving ``out`` unmodified.
        """
        self._check_site(out, reloc, width)
        if value < 0 or value > limit:
            overflow = (value - limit) if value > limit else -value
            kind = "ABS16" if width == 2 else "ABS8"
            raise LinkError(
                f"{kind} relocation for symbol '{reloc.symbol}' at offset "
                f"0x{reloc.offset:X} overflows: resolved value 0x{value & 0xFFFFFFFF:X} "
                f"({value}) does not fit 0x0..0x{limit:X} "
                f"(over by {overflow}); site left unmodified"
            )
        # Validated: now it is safe to write the little-endian field.
        encoded = (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little")
        out[reloc.offset : reloc.offset + width] = encoded

    def _apply_rel(
        self,
        out: bytearray,
        reloc: Relocation,
        target: int,
        section_base: int,
    ) -> None:
        """Patch a REL8/REL11 field, recomputing the signed displacement.

        displacement = target - (section base + reloc offset + adjustment),
        where ``adjustment`` makes ``section base + reloc offset + adjustment`` the
        address of the instruction FOLLOWING the branch (Req 5.4, 5.5). Out of the
        kind's signed range raises :class:`LinkError` naming symbol/source/target/
        overflow + a long-form rewrite suggestion, leaving the site unmodified
        (Req 5.6, 5.7). In range, the field is written and re-decoded to confirm
        it yields ``target - next_addr`` (round-trip, Req 5.8).
        """
        adjustment = reloc.pc_bias or _REL_ADJUSTMENT[reloc.kind]
        # Field-span convention (documented, since the Relocation model stores no
        # explicit instruction length):
        #   * REL8:  ``reloc.offset`` points at the single displacement byte; the
        #     opcode precedes it, the instruction ends at offset+1 -> adjustment 1.
        #   * REL11: ``reloc.offset`` points at the OPCODE byte. The 11-bit signed
        #     displacement is the opcode's low 3 bits (high part) concatenated
        #     with the FOLLOWING byte (low 8 bits) -> a 2-byte instruction, so
        #     adjustment 2. Both the opcode's low 3 bits and offset+1 are patched.
        field_width = 1 if reloc.kind is RelocKind.REL8 else 2
        self._check_site(out, reloc, width=field_width)

        next_addr = section_base + reloc.offset + adjustment
        if not 0<=target<=65535:raise LinkError(f'{reloc.kind.name} target outside 16-bit address space')
        disp = ((target - next_addr + 32768) & 65535) - 32768
        if reloc.kind is RelocKind.REL16:
            if not 0 <= target <= 0xFFFF:
                raise LinkError(f"REL16 target {target} outside 16-bit address space")
            out[reloc.offset:reloc.offset + 2] = (disp & 0xFFFF).to_bytes(2, "little")
            return

        if reloc.kind is RelocKind.REL8:
            lo, hi = REL8_MIN, REL8_MAX
        else:  # REL11
            lo, hi = REL11_MIN, REL11_MAX

        if disp < lo or disp > hi:
            overflow = (disp - hi) if disp > hi else (lo - disp)
            kind = "REL8" if reloc.kind is RelocKind.REL8 else "REL11"
            source = section_base + reloc.offset
            raise LinkError(
                f"{kind} branch displacement out of range for symbol "
                f"'{reloc.symbol}': source 0x{source & 0xFFFF:X} -> target "
                f"0x{target & 0xFFFF:X} needs displacement {disp} "
                f"(signed {kind} range {lo}..{hi}, over by {overflow}); "
                f"rewrite the branch in its long form (e.g. LJMP/LCALL) to reach "
                f"the target. Site left unmodified"
            )

        # In range: write the two's-complement displacement.
        if reloc.kind is RelocKind.REL8:
            out[reloc.offset] = disp & 0xFF
        else:  # REL11: low 8 bits -> following byte; high 3 bits -> opcode[2:0].
            encoded = disp & 0x7FF  # 11-bit two's-complement field
            out[reloc.offset + 1] = encoded & 0xFF
            out[reloc.offset] = (out[reloc.offset] & 0xF8) | ((encoded >> 8) & 0x07)

        # Round-trip check (Req 5.8): re-decode the written field as a signed
        # value and confirm it reproduces target - next-instruction address.
        decoded = self._decode_signed(out, reloc)
        if decoded != disp:
            raise LinkError(
                f"internal: {reloc.kind.name} round-trip failed for symbol "
                f"'{reloc.symbol}' at offset 0x{reloc.offset:X}: encoded {disp} "
                f"decoded as {decoded}"
            )

    @staticmethod
    def _decode_signed(out: bytearray, reloc: Relocation) -> int:
        """Re-decode the written displacement as a signed value (Req 5.8).

        * REL8:  the single byte at ``reloc.offset`` as a two's-complement int.
        * REL11: the opcode's low 3 bits (high part) with the following byte (low
          8 bits), sign-extended from the 11th bit.
        """
        if reloc.kind is RelocKind.REL8:
            raw = out[reloc.offset]
            return raw - 256 if raw >= 128 else raw
        # REL11: reconstruct the 11-bit field, then sign-extend.
        raw = ((out[reloc.offset] & 0x07) << 8) | out[reloc.offset + 1]
        return raw - 0x800 if raw >= 0x400 else raw

    @staticmethod
    def _check_site(out: bytearray, reloc: Relocation, width: int) -> None:
        """Validate the field lies within the section bytes before patching."""
        if reloc.offset < 0 or reloc.offset + width > len(out):
            raise LinkError(
                f"relocation for symbol '{reloc.symbol}' targets offset "
                f"0x{reloc.offset:X} (+{width}) outside section bytes "
                f"(length {len(out)})"
            )

    # -- public API: placement + build.map (task 4.3) -----------------------
    def link(self, modules: Iterable[ObjectModule], layout: object, *, roots=()) -> "LocatedImage":
        """Resolve, relocate, and place sections into a :class:`LocatedImage`.

        Orchestrates the full locate pipeline (design "Link, relocate, locate"):

        1. **Collect placement declarations.** Read each layout section's
           ``name/kind/runtime_addr/bank/file_offset/max_size`` (duck-typed; see
           :class:`PlacementLayout`). A section selected for placement with no
           declared runtime base/bank is an error naming it (Requirement 6.2).
        2. **Resolve symbols.** Build a ``section -> runtime base`` map from the
           declarations and call :meth:`resolve` (reports-all undefined/duplicate/
           out-of-range, Req 4.x). The resulting table is the ``symbol_map``.
        3. **Validate banks/windows** (Requirement 14). Bank 0 is the resident
           window ``[start, end]``; a section's declared base must lie inside its
           bank's window. An unknown bank id > 0 is rejected naming the section
           and the id (Req 14.4). The windows come ONLY from the project layout —
           this model never references the original firmware banking (Req 14.5/14.6).
        4. **Relocate + place.** For every module section with a placement, apply
           relocations (:meth:`apply_relocations`) at its runtime base and record
           a :class:`PlacedSection` at its physical file offset.
        5. **Overlap / max_size / window-capacity checks.** Physical-byte overlap
           names each conflicting section + the range (Req 6.3); an oversized
           section names section/placed-size/max_size (Req 6.7); resident sections
           exceeding the 64KB window are rejected with the overflow amount
           (Req 14.1/14.2). ANY of these suppresses the build.map (the method
           raises before returning a :class:`LocatedImage`).
        6. **Free-space report.** Per bank/window, count the bytes not occupied by
           any placed section (Requirement 6.6).

        On success returns a :class:`LocatedImage` carrying every placed section,
        the resolved symbol map (Req 6.4), per-section placement (Req 6.5), and
        the per-bank free-space report (Req 6.6). ``build_map_text`` renders it.
        """
        from compiler.mcs96_archives import extract
        from compiler.mcs96_link_units import prepare
        roots=tuple(roots)
        from compiler import mcs96_board as board
        layout=board.prepare(layout)
        if getattr(layout,'entry',None):roots=tuple(dict.fromkeys((*roots,layout.entry)))
        if getattr(layout,'banking',None) is not None:
            # Generated entries introduce these dependencies only after archive
            # selection. Root them now so ordinary lazy extraction reaches the
            # runtime's full dependency closure before section composition.
            from compiler.s760_banking import SUPPORT_ROOTS
            roots=tuple(dict.fromkeys((*roots,*SUPPORT_ROOTS)))
        try:modules, archive_members = extract(list(modules), roots=roots)
        except ValueError as exc:raise LinkError(f'archive dependency evaluation failed: {exc}') from exc
        modules, layout, unit_records, comdat = prepare(modules, layout)
        from compiler.s760_banking import plan as plan_banks
        modules, layout, bank_plan = plan_banks(modules, layout)
        if bank_plan is not None:
            for module in modules:
                for name, section in module.sections.items():
                    if name not in unit_records:
                        unit_records[name]=dict(module=module.name,section=name,input_offset=0,
                            kind=section.kind,alignment=section.alignment,group=section.group,
                            bank_context=section.bank_context,load_region=section.load_region,run_region=section.run_region)

        # ---- 1. collect placement declarations (Req 6.1, 6.2) --------------
        target = getattr(layout, "target", "os_disk")
        image_size = getattr(layout, "image_size", 0x168000)
        resident_window = getattr(layout, "resident_window", RESIDENT_WINDOW)
        file_delta = getattr(layout, "runtime_to_file_delta", RESIDENT_TO_FILE_DELTA)
        layout_sections = list(getattr(layout, "sections", []))

        # Bank -> inclusive (start, end) runtime window. Bank 0 defaults to the
        # resident window; the layout may add overlay windows (Req 14.3).
        windows: dict[int, tuple[int, int]] = dict(getattr(layout, "windows", {}))
        windows.setdefault(RESIDENT_BANK, tuple(resident_window))

        decls: dict[str, PlacementSection] = {}
        for sec in layout_sections:
            decls[getattr(sec, "name")] = sec

        # ---- 2. resolve symbols against declared section bases (Req 4.x) ---
        # Only sections with a declared runtime base contribute a base to the
        # resolver. A section-local symbol in an undeclared section is reported
        # by resolve() ("no declared runtime base"); here we ALSO report any
        # layout section selected for placement that lacks a base/bank (Req 6.2).
        section_bases: dict[str, int] = {}
        placement_errors: list[str] = []
        for name, sec in decls.items():
            base = getattr(sec, "runtime_addr", None)
            bank = getattr(sec, "bank", 0)
            # 'fill'/'reserved'/'header' spans are composed by the emitter, not
            # placed as code/data here; they still need a base to be meaningful
            # but a missing base on a *code/data* section is the 6.2 error.
            kind = getattr(sec, "kind", "code")
            if base is None or bank is None:
                if kind in ("code", "data"):
                    placement_errors.append(
                        f"section '{name}' selected for placement has no declared "
                        f"runtime base/bank/window"
                    )
                continue
            section_bases[name] = int(base)

        if placement_errors:
            # Req 6.2: NO build.map is produced -> raise before resolve/place.
            raise LinkError(
                "section placement failed with "
                f"{len(placement_errors)} error(s):\n  - "
                + "\n  - ".join(placement_errors)
            )

        symtab = self.resolve(modules, section_bases)
        missing=sorted(set(roots)-set(symtab))
        if missing:raise LinkError('undefined required roots: '+', '.join(missing))
        from compiler.mcs96_link_addresses import address_metadata
        address_metadata(modules, decls, symtab)
        board.metadata(symtab,layout)

        # ---- 3. validate bank/window membership (Requirement 14) -----------
        for name, sec in decls.items():
            if name not in section_bases:
                continue  # non-placed span (fill/header) - emitter handles it
            bank = int(getattr(sec, "bank", 0) or 0)
            base = section_bases[name]
            if bank not in windows:
                # Unknown overlay bank id (Req 14.4) -> reject, no build.map.
                raise LinkError(
                    f"section '{name}' declares bank {bank} which corresponds to "
                    f"no window defined in the project layout"
                )
            win_lo, win_hi = windows[bank]
            if not (win_lo <= base <= win_hi):
                raise LinkError(
                    f"section '{name}' runtime base 0x{base:04X} lies outside its "
                    f"bank {bank} window 0x{win_lo:04X}..0x{win_hi:04X}"
                )

        # ---- 4. relocate + place each module section (Req 6.1) -------------
        placed: list[PlacedSection] = []
        for module in modules:
            for sec_name, section in module.sections.items():
                if sec_name not in section_bases:
                    # A module section with no placement declaration is a 6.2
                    # error (it carries bytes that must land somewhere).
                    raise LinkError(
                        f"section '{sec_name}' (module '{module.name}') has no "
                        f"placement declaration in the layout"
                    )
                base = section_bases[sec_name]
                if base%section.alignment:
                    raise LinkError(f"section '{sec_name}' runtime base violates alignment {section.alignment}")
                decl = decls[sec_name]
                bank = int(getattr(decl, "bank", 0) or 0)
                data = self._relocate_section(module, sec_name, symtab, base)
                file_off = self._file_offset_for(
                    decl, base, bank, resident_window, file_delta
                )
                placed.append(
                    PlacedSection(
                        name=sec_name,
                        file_offset=file_off,
                        bytes=data,
                        runtime_base=base,
                        bank=bank,
                        zero_fill_size=section.zero_fill_size,
                        input_section=unit_records[sec_name]['section'],
                    )
                )

        # ---- 5a. max_size cap per section (Req 6.7) ------------------------
        for ps in placed:
            decl = decls[ps.name]
            cap = getattr(decl, "max_size", None)
            if cap is not None and ps.size > cap:
                raise LinkError(
                    f"section '{ps.name}' placed size {ps.size} bytes exceeds its "
                    f"declared max_size {cap} bytes (over by {ps.size - cap})"
                )

        # ---- 5b. resident-window 64KB capacity (Req 14.1, 14.2) ------------
        self._check_resident_capacity(placed, windows)

        # ---- 5c. per-window runtime overflow (a section running past its
        #          window's high bound) also counts as a window overflow -----
        for ps in placed:
            win_lo, win_hi = windows[ps.bank]
            end_runtime = ps.runtime_base + ps.size - 1 if ps.size else ps.runtime_base
            if ps.size and end_runtime > win_hi:
                overflow = end_runtime - win_hi
                raise LinkError(
                    f"section '{ps.name}' (bank {ps.bank}) runs to runtime "
                    f"0x{end_runtime:04X}, past window high 0x{win_hi:04X} "
                    f"(over by {overflow} byte(s))"
                )

        # ---- 5d. physical-byte overlap (Req 6.3) ---------------------------
        self._check_physical_overlap(placed)
        # Every allocated span owns runtime memory within its context, including
        # initialized aliases with distinct file offsets.
        for i,first in enumerate(placed):
            for second in placed[i+1:]:
                if first.size and second.size and symtab.contexts[first.name]['context']==symtab.contexts[second.name]['context']:
                    if max(first.runtime_base,second.runtime_base)<min(first.runtime_base+first.size,second.runtime_base+second.size):
                        prefix='BSS runtime' if first.zero_fill_size or second.zero_fill_size else 'runtime'
                        raise LinkError(f"{prefix} overlap between '{first.name}' and '{second.name}'")

        # ---- 6. per-bank free-space report (Req 6.6) -----------------------
        free_space = self._free_space_report(placed, windows)

        from compiler.mcs96_link_map import manifest
        located = LocatedImage(
            target=target,
            image_size=image_size,
            placed=placed,
            symbol_map=dict(symtab),
            free_space=free_space,
            manifest=manifest(modules,placed,symtab,unit_records,archive_members,comdat,roots,windows,target,image_size),
        )
        from compiler.s760_sjlj import validate as validate_sjlj
        validate_sjlj(located)
        board.validate(located,layout)
        if bank_plan is not None:located.manifest['banking']=bank_plan
        return located

    # -- placement helpers --------------------------------------------------
    def _relocate_section(
        self,
        module: ObjectModule,
        section_name: str,
        symtab: SymbolTable,
        base: int,
    ) -> bytes:
        """Return `section_name`'s fully relocated bytes placed at `base`.

        Applies only the relocations that target this section (a module may hold
        several sections) by delegating to :meth:`apply_relocations` on a
        single-section view; a section with no relocations returns its raw bytes.
        """
        section = module.sections[section_name]
        relocs = [r for r in module.relocations if r.section == section_name]
        if not relocs:
            return bytes(section.data)
        # apply_relocations expects the module's relocations to all target ONE
        # section; build a minimal single-section module view to reuse it.
        view = ObjectModule(name=module.name)
        view.scope_id = module.scope_id
        view.sections[section_name] = section
        view.relocations = relocs
        return self.apply_relocations(view, symtab, section_base=base)

    @staticmethod
    def _file_offset_for(
        decl: PlacementSection,
        base: int,
        bank: int,
        resident_window: tuple[int, int],
        file_delta: int,
    ) -> int:
        """Physical file offset for a placed section.

        Explicit ``file_offset`` wins when declared. Otherwise, for a resident
        (bank 0) section inside the resident window, ``file = runtime + delta``
        (Requirement 7.3): runtime 0x2080 maps to file 0x4800. Overlay (bank > 0)
        sections REQUIRE an explicit ``file_offset`` (their on-disk staging
        offset) since this model defines its own layout and never derives it from
        the original banking scheme (Req 14.5/14.6).
        """
        explicit = getattr(decl, "file_offset", None)
        if explicit is not None:
            return int(explicit)
        win_lo, win_hi = resident_window
        if bank == RESIDENT_BANK and win_lo <= base <= win_hi:
            return base + file_delta
        raise LinkError(
            f"section '{decl.name}' (bank {bank}) has no derivable file offset: "
            f"only resident sections map by runtime-delta; declare an explicit "
            f"file_offset for overlay/banked sections"
        )

    @staticmethod
    def _check_resident_capacity(
        placed: list[PlacedSection],
        windows: dict[int, tuple[int, int]],
    ) -> None:
        """Reject resident sections exceeding the 64KB window (Req 14.1/14.2).

        The first/resident target is resident-only: the summed size of every
        bank-0 section must fit the resident window's byte capacity
        (``end - start + 1``). On overflow raise naming the overflow amount in
        bytes; no output image is produced (the caller raises before returning).
        """
        win_lo, win_hi = windows[RESIDENT_BANK]
        capacity = win_hi - win_lo + 1
        used = sum(ps.size for ps in placed if ps.bank == RESIDENT_BANK)
        if used > capacity:
            overflow = used - capacity
            raise LinkError(
                f"resident sections total {used} bytes exceed the "
                f"{capacity}-byte resident window 0x{win_lo:04X}..0x{win_hi:04X} "
                f"(over by {overflow} byte(s))"
            )

    @staticmethod
    def _check_physical_overlap(placed: list[PlacedSection]) -> None:
        """Raise if any two placed sections share a physical byte (Req 6.3).

        Compares every pair's ``[file_offset, file_offset + size)`` half-open
        physical ranges; on the first overlap raise naming BOTH sections and the
        overlapping byte range. Suppresses the build.map (the caller does not
        return a :class:`LocatedImage`).
        """
        # Sort by file offset so an overlap is always between adjacent spans.
        spans = sorted(
            (ps for ps in placed if ps.bytes), key=lambda p: p.file_offset
        )
        for prev, cur in zip(spans, spans[1:]):
            prev_end = prev.file_offset + len(prev.bytes)  # exclusive
            if cur.file_offset < prev_end:
                lo = cur.file_offset
                hi = min(prev_end, cur.file_offset + len(cur.bytes))  # exclusive
                raise LinkError(
                    f"sections '{prev.name}' and '{cur.name}' overlap at physical "
                    f"byte range 0x{lo:X}..0x{hi - 1:X} "
                    f"(both claim offset 0x{lo:X})"
                )

    @staticmethod
    def _free_space_report(
        placed: list[PlacedSection],
        windows: dict[int, tuple[int, int]],
    ) -> dict[int, int]:
        """Per-bank/window count of bytes not occupied by any placed section.

        For each window ``[start, end]`` the capacity is ``end - start + 1``;
        free = capacity - (sum of that bank's placed section sizes). Never
        negative (capacity overflow is already an error by this point).
        """
        report: dict[int, int] = {}
        for bank, (lo, hi) in windows.items():
            capacity = hi - lo + 1
            used = sum(ps.size for ps in placed if ps.bank == bank)
            report[bank] = max(0, capacity - used)
        return report


# =============================================================================
# build.map rendering (task 4.3 - Requirements 6.4, 6.5, 6.6)
# =============================================================================
def build_map_text(located: LocatedImage) -> str:
    """Render a :class:`LocatedImage` as ``build.map`` text.

    The map has three sections, covering the three build-map requirements:

    * **Symbols** (Req 6.4): every resolved symbol name -> its runtime address,
      sorted by address then name for a stable, reviewable listing.
    * **Sections** (Req 6.5): every placed section's name, assigned runtime base,
      size in bytes, and bank/window id, sorted by (bank, runtime base).
    * **Free space** (Req 6.6): per bank/window, the count of unoccupied bytes.

    This is emitted ONLY on a successful link; every suppress-build.map error
    path in :meth:`Linker.link` raises before a :class:`LocatedImage` exists, so
    reaching this function already implies placement succeeded.
    """
    lines: list[str] = []
    lines.append(f"; build.map  target={located.target}  "
                 f"image_size=0x{located.image_size:X}")
    lines.append("")

    # -- Symbols (Req 6.4) --------------------------------------------------
    lines.append("[symbols]  name -> runtime address")
    for name, addr in sorted(located.symbol_map.items(), key=lambda kv: (kv[1], kv[0])):
        lines.append(f"  0x{addr:04X}  {name}")
    lines.append("")

    # -- Sections (Req 6.5) -------------------------------------------------
    lines.append("[sections]  name  base  size  bank")
    for ps in sorted(located.placed, key=lambda p: (p.bank, p.runtime_base)):
        lines.append(
            f"  {ps.name:<16} base=0x{ps.runtime_base:04X} "
            f"size={ps.size} (0x{ps.size:X}) bank={ps.bank}"
        )
    lines.append("")

    # -- Free space (Req 6.6) -----------------------------------------------
    lines.append("[free-space]  bank -> unoccupied bytes")
    for bank in sorted(located.free_space):
        free = located.free_space[bank]
        lines.append(f"  bank {bank}: {free} (0x{free:X}) bytes free")

    if located.manifest:
        import json
        for category in ('sections','symbols','fixups','sources','unwind','roots','archives','comdat','resources'):
            lines.append(f'\n[manifest-{category}]')
            for record in located.manifest[category]:lines.append('  '+json.dumps(record,sort_keys=True,separators=(',',':')))
        if 'board' in located.manifest:
            lines.append('\n[board]')
            lines.extend(json.dumps(located.manifest['board'],sort_keys=True,indent=2).splitlines())
    return "\n".join(lines) + "\n"


def build_map_json(located: LocatedImage) -> str:
    """Canonical machine-readable map, independent of process IDs/timestamps."""
    import json
    return json.dumps(located.manifest,sort_keys=True,indent=2)+'\n'


__all__ = [
    "LinkError",
    "SymbolTable",
    "Linker",
    "PlacementSection",
    "PlacementLayout",
    "PlacedSection",
    "LocatedImage",
    "build_map_text",
    "ADDR_MIN",
    "ADDR_MAX",
    "ABS16_MAX",
    "ABS8_MAX",
    "REL8_MIN",
    "REL8_MAX",
    "REL11_MIN",
    "REL11_MAX",
    "RESIDENT_WINDOW",
    "RESIDENT_TO_FILE_DELTA",
    "RESIDENT_BANK",
]


# =============================================================================
# Self-check (dedicated property/unit tests are tasks 4.4-4.9)
# =============================================================================
def _self_check() -> None:
    """Minimal in-module sanity run for the task 4.1 resolver.

    Exercises: absolute .equ pass-through, section-local base+offset (4.4),
    report-all collection of duplicate (4.3) + undefined (4.2) + out-of-range
    (4.5) in a single raise (4.6), and the all-clean success path. Dedicated
    pytest/hypothesis coverage lives in tasks 4.4-4.9.
    """

    def _mod(name: str) -> ObjectModule:
        return ObjectModule(name=name)

    linker = Linker()

    # -- success: absolute .equ + section-local label (Req 4.1, 4.4) --------
    m = _mod("ok")
    m.symbols["VDP"] = SymbolDef(name="VDP", section=None, value=0xD018)
    m.sections[".text"] = SectionData(name=".text")
    m.symbols["reset"] = SymbolDef(name="reset", section=".text", offset=4)
    table = linker.resolve([m], {".text": 0x2080})
    assert table["VDP"] == 0xD018, table
    assert table["reset"] == 0x2080 + 4, table
    assert table.address_of("reset") == 0x2084
    print("[ok] success path: .equ pass-through + base+offset")

    # -- report-all: duplicate + undefined + out-of-range in ONE raise ------
    a = _mod("a")
    a.symbols["dup"] = SymbolDef(name="dup", section=None, value=0x10, file="a.asm", line=3)
    a.symbols["big"] = SymbolDef(name="big", section=None, value=0x1_0000)  # > 0xFFFF
    a.relocations.append(Relocation(section=".text", offset=0, kind=_abs16(), symbol="nope"))
    b = _mod("b")
    b.symbols["dup"] = SymbolDef(name="dup", section=None, value=0x20, file="b.asm", line=7)

    raised = False
    try:
        linker.resolve([a, b], {})
    except LinkError as exc:
        raised = True
        msg = str(exc)
        assert "dup" in msg and "a.asm:3" in msg and "b.asm:7" in msg, msg
        assert "nope" in msg, msg
        assert "big" in msg and "0x10000" in msg, msg
        # All three distinct problems reported together (Req 4.6).
        assert msg.count("- ") >= 3, msg
    assert raised, "expected a LinkError enumerating all offenders"
    print("[ok] report-all: duplicate + undefined + out-of-range together")

    # -- missing section base is reported, not crashed ----------------------
    c = _mod("c")
    c.sections[".data"] = SectionData(name=".data")
    c.symbols["x"] = SymbolDef(name="x", section=".data", offset=0)
    raised = False
    try:
        linker.resolve([c], {})  # no base for .data
    except LinkError as exc:
        raised = True
        assert "no declared runtime base" in str(exc)
    assert raised
    print("[ok] missing section base reported")

    print("mcs96_linker self-check passed (task 4.1)")


def _self_check_relocations() -> None:
    """In-module sanity run for the task 4.2 relocation applier (Requirement 5).

    Exercises ABS16/ABS8 patch + overflow (site unmodified), REL8/REL11 in-range
    displacement with the next-instruction round-trip, and REL8/REL11 overflow
    (site unmodified, long-form suggestion). Dedicated property/unit coverage is
    tasks 4.4, 4.5, and 4.9.
    """

    def _mod(name: str, data: bytes) -> ObjectModule:
        m = ObjectModule(name=name)
        m.sections[".text"] = SectionData(name=".text", data=bytearray(data))
        return m

    linker = Linker()

    # -- ABS16: little-endian patch of value+addend (Req 5.1) ---------------
    m = _mod("abs16", b"\xA1\x00\x00\x02")  # LD #imm16 placeholder at offset 1
    m.relocations.append(
        Relocation(section=".text", offset=1, kind=RelocKind.ABS16, symbol="VDP")
    )
    st = SymbolTable({"VDP": 0xD018})
    out = linker.apply_relocations(m, st, section_base=0x2080)
    assert out[1] == 0x18 and out[2] == 0xD0, out.hex()
    print("[ok] ABS16 little-endian patch")

    # -- ABS16 overflow leaves the site UNMODIFIED (Req 5.1) ----------------
    m = _mod("abs16of", b"\xA1\xEE\xEE\x02")
    m.relocations.append(
        Relocation(section=".text", offset=1, kind=RelocKind.ABS16, symbol="big",
                   addend=1)
    )
    st = SymbolTable({"big": 0xFFFF})  # +1 -> 0x10000 overflows
    raised = False
    try:
        linker.apply_relocations(m, st, section_base=0x2080)
    except LinkError as exc:
        raised = True
        assert "ABS16" in str(exc) and "big" in str(exc), exc
        # Site untouched: method computes/validates before writing.
        assert m.sections[".text"].data[1:3] == b"\xEE\xEE"
    assert raised
    print("[ok] ABS16 overflow -> LinkError, site unmodified")

    # -- ABS8: one-byte patch + overflow unmodified (Req 5.2, 5.3) ----------
    m = _mod("abs8", b"\x64\x00\x02")  # ADD direct placeholder at offset 1
    m.relocations.append(
        Relocation(section=".text", offset=1, kind=RelocKind.ABS8, symbol="PORT1")
    )
    out = linker.apply_relocations(m, SymbolTable({"PORT1": 0x0F}), section_base=0)
    assert out[1] == 0x0F, out.hex()
    m = _mod("abs8of", b"\x64\xAB\x02")
    m.relocations.append(
        Relocation(section=".text", offset=1, kind=RelocKind.ABS8, symbol="big")
    )
    raised = False
    try:
        linker.apply_relocations(m, SymbolTable({"big": 0x100}), section_base=0)
    except LinkError as exc:
        raised = True
        assert "ABS8" in str(exc) and m.sections[".text"].data[1] == 0xAB
    assert raised
    print("[ok] ABS8 patch + overflow unmodified")

    # -- REL8 in-range: displacement + next-instruction round-trip (5.4/5.8) -
    # Jcc at section offset 0 (opcode) + disp byte at offset 1. Target symbol
    # resolves to an address a few bytes ahead. section_base 0x2080.
    base = 0x2080
    m = _mod("rel8", b"\xD7\x00\x00\x00\x00\x00")  # JNE + disp; pad target area
    # Put the branch target 2 bytes past the branch's next instruction.
    # next_addr = base + offset(1) + adj(1) = base + 2. Choose target = base+6.
    m.symbols["there"] = SymbolDef(name="there", section=".text", offset=6)
    m.relocations.append(
        Relocation(section=".text", offset=1, kind=RelocKind.REL8, symbol="there")
    )
    st = SymbolTable({"there": base + 6})
    out = linker.apply_relocations(m, st, section_base=base)
    # disp = target - (base + 1 + 1) = (base+6) - (base+2) = 4
    assert out[1] == 4, out.hex()
    print("[ok] REL8 in-range displacement + round-trip")

    # -- REL8 backward displacement (negative two's-complement) -------------
    m = _mod("rel8b", b"\x00" * 8 + b"\xD7\x00")  # branch opcode at offset 8
    st = SymbolTable({"back": base + 2})  # target well behind
    m.relocations.append(
        Relocation(section=".text", offset=9, kind=RelocKind.REL8, symbol="back")
    )
    out = linker.apply_relocations(m, st, section_base=base)
    # disp = (base+2) - (base + 9 + 1) = -8 -> 0xF8
    assert out[9] == 0xF8, out.hex()
    print("[ok] REL8 backward (negative) displacement")

    # -- REL8 out of range -> LinkError + long-form suggestion (Req 5.6) ----
    m = _mod("rel8of", b"\xD7\x00")
    st = SymbolTable({"far": base + 500})  # way past +127
    m.relocations.append(
        Relocation(section=".text", offset=1, kind=RelocKind.REL8, symbol="far")
    )
    raised = False
    try:
        linker.apply_relocations(m, st, section_base=base)
    except LinkError as exc:
        raised = True
        msg = str(exc)
        assert "REL8" in msg and "far" in msg and "long form" in msg, msg
        assert m.sections[".text"].data[1] == 0x00  # site unmodified
    assert raised
    print("[ok] REL8 overflow -> LinkError + long-form suggestion")

    # -- REL11 in-range: opcode+1 encoding round-trips (Req 5.5, 5.8) -------
    # SCALL opcode at offset 0 (low 3 bits = high displacement), disp byte at 1.
    m = _mod("rel11", bytearray(b"\x28") + b"\x00" * 5)
    st = SymbolTable({"sub": base + 300})
    m.relocations.append(
        Relocation(section=".text", offset=0, kind=RelocKind.REL11, symbol="sub")
    )
    out = linker.apply_relocations(m, st, section_base=base)
    # disp = (base+300) - (base + 0 + 2) = 298; re-decode must recover 298.
    decoded = ((out[0] & 0x07) << 8) | out[1]
    decoded = decoded - 0x800 if decoded >= 0x400 else decoded
    assert decoded == 298, (out.hex(), decoded)
    print("[ok] REL11 in-range opcode+1 round-trip (298)")

    # -- REL11 out of range -> LinkError, site unmodified (Req 5.7) ---------
    m = _mod("rel11of", bytearray(b"\x28") + b"\x00" * 3)
    st = SymbolTable({"vfar": base + 5000})
    m.relocations.append(
        Relocation(section=".text", offset=0, kind=RelocKind.REL11, symbol="vfar")
    )
    raised = False
    try:
        linker.apply_relocations(m, st, section_base=base)
    except LinkError as exc:
        raised = True
        msg = str(exc)
        assert "REL11" in msg and "long form" in msg, msg
        assert m.sections[".text"].data[0] == 0x28  # opcode untouched
    assert raised
    print("[ok] REL11 overflow -> LinkError, site unmodified")

    print("mcs96_linker self-check passed (task 4.2)")


def _self_check_placement() -> None:
    """In-module sanity run for the task 4.3 placement + build.map (Req 6, 14).

    Exercises the success path (placement -> build.map with symbols/sections/
    free-space), plus each suppress-build.map error: missing placement (6.2),
    physical overlap (6.3), max_size overflow (6.7), resident 64KB overflow
    (14.1/14.2), unknown bank id (14.4), and a bank>0 overlay placed into its own
    declared window (14.3). Dedicated property/unit coverage is tasks 4.7-4.9.
    """

    def _mod(name: str, sections: dict[str, bytes]) -> ObjectModule:
        m = ObjectModule(name=name)
        for sname, data in sections.items():
            m.sections[sname] = SectionData(name=sname, data=bytearray(data))
        return m

    linker = Linker()
    base = 0x2080

    # -- success: two resident sections + a resolved symbol -> build.map ----
    m = _mod("ok", {".reset": b"\xFA\x00", ".text": b"\x00\x00\x00\x00"})
    m.symbols["reset"] = SymbolDef(name="reset", section=".reset", offset=0)
    m.symbols["main"] = SymbolDef(name="main", section=".text", offset=0)
    layout = PlacementLayout(
        sections=[
            PlacementSection(name=".reset", kind="code", runtime_addr=0x2080, bank=0),
            PlacementSection(name=".text", kind="code", runtime_addr=0x2082, bank=0),
        ],
    )
    located = linker.link([m], layout)
    assert located.target == "os_disk" and located.image_size == 0x168000
    # Req 6.5: section placement recorded, file offset = runtime + delta.
    by_name = {ps.name: ps for ps in located.placed}
    assert by_name[".reset"].file_offset == 0x2080 + 0x2780  # == 0x4800
    assert by_name[".text"].runtime_base == 0x2082 and by_name[".text"].size == 4
    # Req 6.4: symbols resolved into the map.
    assert located.symbol_map["reset"] == 0x2080
    assert located.symbol_map["main"] == 0x2082
    # Req 6.6: resident free space = 64KB window capacity - 6 placed bytes.
    cap = 0xFFFF - 0x2080 + 1
    assert located.free_space[0] == cap - 6, located.free_space
    text = build_map_text(located)
    assert "[symbols]" in text and "reset" in text
    assert "[sections]" in text and ".text" in text
    assert "[free-space]" in text and "bank 0" in text
    print("[ok] placement success -> build.map (symbols/sections/free-space)")

    # -- Req 6.2: a code section with no declared base -> error, no build.map
    m = _mod("nobase", {".text": b"\x00\x00"})
    layout = PlacementLayout(
        sections=[PlacementSection(name=".text", kind="code", runtime_addr=None)]
    )
    raised = False
    try:
        linker.link([m], layout)
    except LinkError as exc:
        raised = True
        assert ".text" in str(exc) and "no declared runtime" in str(exc)
    assert raised
    print("[ok] 6.2 missing placement declaration -> error, no build.map")

    # -- Req 6.3: two sections overlapping a physical byte -> named range ----
    m = _mod("ovl", {".a": b"\x11\x22\x33\x44", ".b": b"\x55\x66"})
    layout = PlacementLayout(
        sections=[
            PlacementSection(name=".a", kind="code", runtime_addr=0x2080, bank=0),
            # .b at 0x2082 overlaps .a's bytes at runtime 0x2082..0x2083.
            PlacementSection(name=".b", kind="code", runtime_addr=0x2082, bank=0),
        ],
    )
    raised = False
    try:
        linker.link([m], layout)
    except LinkError as exc:
        raised = True
        msg = str(exc)
        assert ".a" in msg and ".b" in msg and "overlap" in msg, msg
    assert raised
    print("[ok] 6.3 physical overlap -> error naming both + range")

    # -- Req 6.7: max_size overflow -> named section/size/cap, no build.map --
    m = _mod("big", {".text": b"\x00" * 10})
    layout = PlacementLayout(
        sections=[PlacementSection(name=".text", kind="code", runtime_addr=0x2080,
                                   bank=0, max_size=4)]
    )
    raised = False
    try:
        linker.link([m], layout)
    except LinkError as exc:
        raised = True
        msg = str(exc)
        assert ".text" in msg and "max_size" in msg and "over by 6" in msg, msg
    assert raised
    print("[ok] 6.7 max_size overflow -> error (section/size/cap)")

    # -- Req 14.1/14.2: resident sections exceeding 64KB -> overflow bytes ---
    # One section whose declared size exceeds the whole resident window.
    huge = _mod("huge", {".text": b"\x00" * (0x10000)})
    layout = PlacementLayout(
        sections=[PlacementSection(name=".text", kind="code", runtime_addr=0x2080,
                                   bank=0)]
    )
    raised = False
    try:
        linker.link([huge], layout)
    except LinkError as exc:
        raised = True
        msg = str(exc)
        assert "resident" in msg and "over by" in msg, msg
    assert raised
    print("[ok] 14.1/14.2 resident 64KB overflow -> overflow-amount error")

    # -- Req 14.4: unknown bank id -> error naming section + id --------------
    m = _mod("ovl2", {".ov": b"\x00\x00"})
    layout = PlacementLayout(
        sections=[PlacementSection(name=".ov", kind="code", runtime_addr=0x1000,
                                   bank=7, file_offset=0x90000)],
        # no window declared for bank 7
    )
    raised = False
    try:
        linker.link([m], layout)
    except LinkError as exc:
        raised = True
        msg = str(exc)
        assert ".ov" in msg and "bank 7" in msg, msg
    assert raised
    print("[ok] 14.4 unknown bank id -> error naming section + id")

    # -- Req 14.3: a bank>0 overlay placed in its own declared window --------
    m = _mod("ovl3", {".text": b"\xAA\x00", ".ov": b"\xBB\xCC"})
    layout = PlacementLayout(
        sections=[
            PlacementSection(name=".text", kind="code", runtime_addr=0x2080, bank=0),
            PlacementSection(name=".ov", kind="code", runtime_addr=0x1000, bank=1,
                             file_offset=0x90000),
        ],
        windows={1: (0x1000, 0x1FFF)},  # overlay window for bank 1
    )
    located = linker.link([m], layout)
    ov = {ps.name: ps for ps in located.placed}[".ov"]
    assert ov.bank == 1 and ov.runtime_base == 0x1000 and ov.file_offset == 0x90000
    # Free-space report includes the overlay window.
    assert located.free_space[1] == (0x1FFF - 0x1000 + 1) - 2, located.free_space
    print("[ok] 14.3 bank>0 overlay placed into its declared window")

    print("mcs96_linker self-check passed (task 4.3)")


def _abs16():
    """Fetch RelocKind.ABS16 without a module-level import of the enum."""
    from compiler.mcs96_assembler import RelocKind
    return RelocKind.ABS16


if __name__ == "__main__":
    _self_check()
    _self_check_relocations()
    _self_check_placement()
