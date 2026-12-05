#!/usr/bin/env python3
"""mcs96_isa.py - Canonical Intel 80C196KB / MCS-96 instruction-set tables.

Single source of truth for the MCS-96 instruction-set architecture tables used
across the S-760 firmware toolchain. These tables were promoted verbatim out of
`build_firmware_image.py` so that the legacy fixed-offset reconstruct path and
the new relocating assembler/linker reference identical table contents and can
never drift (see s760-os-compiler design, Component 1).

Exports (reused byte-identically from the legacy path):
  - MCS96_MNEMONICS:      set[str]            all recognized mnemonics
  - OPCODE_MAP:           dict[int, str]      opcode -> mnemonic
  - ZERO_OPERAND_OPCODES: dict[str, int]      zero-operand mnemonic -> opcode

A module-load guard at the bottom of this file asserts that all three canonical
tables are present and well-formed; if any is absent or unloadable it raises an
ImmutableError identifying the missing table, so downstream importers fail loudly
rather than silently encoding against a partial ISA (Requirement 2.7).
"""

# Resolve repository packages for direct file invocation as well as python -m.
if not __package__:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))


from dataclasses import dataclass, field
from enum import Enum
import re


class ISATableError(RuntimeError):
    """Raised when a canonical MCS-96 ISA table is missing or unloadable."""


# 80C196KB / MCS-96 Instruction Set Mnemonics
MCS96_MNEMONICS = {
    'ADD', 'ADDB', 'ADDC', 'ADDCB', 'AND', 'ANDB', 'BMOV', 'BMOVI', 'BR',
    'CLR', 'CLRB', 'CLRC', 'CLRVT', 'CMP', 'CMPB', 'CMPL', 'DEC', 'DECB',
    'DI', 'DIV', 'DIVB', 'DIVU', 'DIVUB', 'DJNZ', 'DJNZW', 'EI', 'EXT',
    'EXTB', 'IDLPD', 'INC', 'INCB', 'JBC', 'JBS', 'JC', 'JE', 'JGE',
    'JGT', 'JH', 'JLE', 'JLT', 'JNC', 'JNE', 'JNH', 'JNST', 'JNV',
    'JNVT', 'JST', 'JV', 'JVT', 'LCALL', 'LD', 'LDB', 'LDBSE', 'LDBZE',
    'LJMP', 'MUL', 'MULB', 'MULU', 'MULUB', 'NEG', 'NEGB', 'NOP',
    'NORML', 'NOT', 'NOTB', 'OR', 'ORB', 'POP', 'POPA', 'POPF', 'PUSH',
    'PUSHA', 'PUSHF', 'RET', 'RST', 'SCALL', 'SETC', 'SHL', 'SHLB',
    'SHLL', 'SHR', 'SHRA', 'SHRAB', 'SHRAL', 'SHRB', 'SHRL', 'SJMP',
    'SKIP', 'ST', 'STB', 'SUB', 'SUBB', 'SUBC', 'SUBCB', 'TRAP', 'XCH',
    'XCHB', 'XOR', 'XORB'
}

ZERO_OPERAND_OPCODES = {
    'NOP': 0xFD,
    'RET': 0xF0,
    'PUSHA': 0xF4,
    'POPA': 0xF5,
    'PUSHF': 0xF2,
    'POPF': 0xF3,
    'DI': 0xFA,
    'EI': 0xFB,
    'CLRC': 0xF8,
    'SETC': 0xF9,
    'CLRVT': 0xFC,
    'RST': 0xFF,
    'TRAP': 0xF7,
    'IDLPD': 0xF6,
}

# Authored KB instructions differ from the historical family decoder table.
# Intel 1991 handbook p.3-20 specifies F6 followed by an eight-bit key.
# SKIP consumes an ignored second byte; canonical authored padding is zero.
NO_OPERAND_ENCODINGS = {
    name: bytes([opcode]) for name, opcode in ZERO_OPERAND_OPCODES.items()
    if name != "IDLPD"
}
NO_OPERAND_ENCODINGS["SKIP"] = b"\x00\x00"

OPCODE_MAP = {
    0x00: "SKIP", 0x01: "CLR", 0x02: "NOT", 0x03: "NEG", 0x04: "XCH", 0x05: "DEC", 0x06: "EXT", 0x07: "INC",
    0x08: "SHR", 0x09: "SHL", 0x0A: "SHRA", 0x0C: "SHRL", 0x0D: "SHLL", 0x0E: "SHRAL", 0x0F: "NORML", 0x11: "CLRB",
    0x12: "NOTB", 0x13: "NEGB", 0x14: "XCHB", 0x15: "DECB", 0x16: "EXTB", 0x17: "INCB", 0x18: "SHRB", 0x19: "SHLB",
    0x1A: "SHRAB", 0x20: "SJMP", 0x21: "SJMP", 0x22: "SJMP", 0x23: "SJMP", 0x24: "SJMP", 0x25: "SJMP", 0x26: "SJMP",
    0x27: "SJMP", 0x28: "SCALL", 0x29: "SCALL", 0x2A: "SCALL", 0x2B: "SCALL", 0x2C: "SCALL", 0x2D: "SCALL", 0x2E: "SCALL",
    0x2F: "SCALL", 0x30: "JBC", 0x31: "JBC", 0x32: "JBC", 0x33: "JBC", 0x34: "JBC", 0x35: "JBC", 0x36: "JBC",
    0x37: "JBC", 0x38: "JBS", 0x39: "JBS", 0x3A: "JBS", 0x3B: "JBS", 0x3C: "JBS", 0x3D: "JBS", 0x3E: "JBS",
    0x3F: "JBS", 0x40: "AND", 0x41: "AND", 0x42: "AND", 0x43: "AND", 0x44: "ADD", 0x45: "ADD", 0x46: "ADD",
    0x47: "ADD", 0x48: "SUB", 0x49: "SUB", 0x4A: "SUB", 0x4B: "SUB", 0x4C: "MULU", 0x4D: "MULU", 0x4E: "MULU",
    0x4F: "MULU", 0x50: "ANDB", 0x51: "ANDB", 0x52: "ANDB", 0x53: "ANDB", 0x54: "ADDB", 0x55: "ADDB", 0x56: "ADDB",
    0x57: "ADDB", 0x58: "SUBB", 0x59: "SUBB", 0x5A: "SUBB", 0x5B: "SUBB", 0x5C: "MULUB", 0x5D: "MULUB", 0x5E: "MULUB",
    0x5F: "MULUB", 0x60: "AND", 0x61: "AND", 0x62: "AND", 0x63: "AND", 0x64: "ADD", 0x65: "ADD", 0x66: "ADD",
    0x67: "ADD", 0x68: "SUB", 0x69: "SUB", 0x6A: "SUB", 0x6B: "SUB", 0x6C: "MULU", 0x6D: "MULU", 0x6E: "MULU",
    0x6F: "MULU", 0x70: "ANDB", 0x71: "ANDB", 0x72: "ANDB", 0x73: "ANDB", 0x74: "ADDB", 0x75: "ADDB", 0x76: "ADDB",
    0x77: "ADDB", 0x78: "SUBB", 0x79: "SUBB", 0x7A: "SUBB", 0x7B: "SUBB", 0x7C: "MULUB", 0x7D: "MULUB", 0x7E: "MULUB",
    0x7F: "MULUB", 0x80: "OR", 0x81: "OR", 0x82: "OR", 0x83: "OR", 0x84: "XOR", 0x85: "XOR", 0x86: "XOR",
    0x87: "XOR", 0x88: "CMP", 0x89: "CMP", 0x8A: "CMP", 0x8B: "CMP", 0x8C: "DIVU", 0x8D: "DIVU", 0x8E: "DIVU",
    0x8F: "DIVU", 0x90: "ORB", 0x91: "ORB", 0x92: "ORB", 0x93: "ORB", 0x94: "XORB", 0x95: "XORB", 0x96: "XORB",
    0x97: "XORB", 0x98: "CMPB", 0x99: "CMPB", 0x9A: "CMPB", 0x9B: "CMPB", 0x9C: "DIVUB", 0x9D: "DIVUB", 0x9E: "DIVUB",
    0x9F: "DIVUB", 0xA0: "LD", 0xA1: "LD", 0xA2: "LD", 0xA3: "LD", 0xA4: "ADDC", 0xA5: "ADDC", 0xA6: "ADDC",
    0xA7: "ADDC", 0xA8: "SUBC", 0xA9: "SUBC", 0xAA: "SUBC", 0xAB: "SUBC", 0xAC: "LDBZE", 0xAD: "LDBZE", 0xAE: "LDBZE",
    0xAF: "LDBZE", 0xB0: "LDB", 0xB1: "LDB", 0xB2: "LDB", 0xB3: "LDB", 0xB4: "ADDCB", 0xB5: "ADDCB", 0xB6: "ADDCB",
    0xB7: "ADDCB", 0xB8: "SUBCB", 0xB9: "SUBCB", 0xBA: "SUBCB", 0xBB: "SUBCB", 0xBC: "LDBSE", 0xBD: "LDBSE", 0xBE: "LDBSE",
    0xBF: "LDBSE", 0xC0: "ST", 0xC1: "BMOV", 0xC2: "ST", 0xC3: "ST", 0xC4: "STB", 0xC5: "CMPL", 0xC6: "STB",
    0xC7: "STB", 0xC8: "PUSH", 0xC9: "PUSH", 0xCA: "PUSH", 0xCB: "PUSH", 0xCC: "POP", 0xCD: "BMOVI", 0xCE: "POP",
    0xCF: "POP", 0xD0: "JNST", 0xD1: "JNH", 0xD2: "JGT", 0xD3: "JNC", 0xD4: "JNVT", 0xD5: "JNV", 0xD6: "JGE",
    0xD7: "JNE", 0xD8: "JST", 0xD9: "JH", 0xDA: "JLE", 0xDB: "JC", 0xDC: "JVT", 0xDD: "JV", 0xDE: "JLT",
    0xDF: "JE", 0xE0: "DJNZ", 0xE1: "DJNZW", 0xE3: "BR", 0xE7: "LJMP", 0xEF: "LCALL", 0xF0: "RET", 0xF2: "PUSHF",
    0xF3: "POPF", 0xF4: "PUSHA", 0xF5: "POPA", 0xF6: "IDLPD", 0xF7: "TRAP", 0xF8: "CLRC", 0xF9: "SETC", 0xFA: "DI",
    0xFB: "EI", 0xFC: "CLRVT", 0xFD: "NOP", 0xFF: "RST", 0xFE4C: "MUL", 0xFE4D: "MUL", 0xFE4E: "MUL", 0xFE4F: "MUL",
    0xFE5C: "MULB", 0xFE5D: "MULB", 0xFE5E: "MULB", 0xFE5F: "MULB", 0xFE6C: "MUL", 0xFE6D: "MUL", 0xFE6E: "MUL", 0xFE6F: "MUL",
    0xFE7C: "MULB", 0xFE7D: "MULB", 0xFE7E: "MULB", 0xFE7F: "MULB", 0xFE8C: "DIV", 0xFE8D: "DIV", 0xFE8E: "DIV", 0xFE8F: "DIV",
    0xFE9C: "DIVB", 0xFE9D: "DIVB", 0xFE9E: "DIVB", 0xFE9F: "DIVB",
}


# =============================================================================
# Operand-form model + encoding tables (s760-os-compiler Task 1.2)
# =============================================================================
#
# MCS-96 addressing-mode model
# ----------------------------
# The 80C196KB register-memory ALU group (two/three-operand arithmetic/logic,
# plus the LD/ST/CMP/PUSH/POP families) selects its source addressing mode via
# the LOW TWO BITS of the opcode (the "aa" field):
#
#     aa=00  DIRECT     operand is a register-file address byte (8-bit)
#     aa=01  IMMEDIATE  operand is an immediate literal (1 byte for *B ops,
#                       2 bytes little-endian for word ops)
#     aa=10  INDIRECT   operand byte selects a WORD register holding the address;
#                       bit 0 of that operand byte = 0 => plain indirect,
#                       bit 0 = 1 => auto-increment (INDIRECT_AUTOINC)
#     aa=11  INDEXED    operand selects a WORD register + a displacement;
#                       bit 0 of the selector byte = 0 => SHORT (1 disp byte),
#                       bit 0 = 1 => LONG (2 disp bytes little-endian)
#
# So the six Operand_Forms map onto the two mode bits as:
#     DIRECT           -> aa=00
#     IMMEDIATE        -> aa=01
#     INDIRECT         -> aa=10  (operand-byte bit0 = 0)
#     INDIRECT_AUTOINC -> aa=10  (operand-byte bit0 = 1)
#     INDEXED_SHORT    -> aa=11  (selector-byte bit0 = 0, 1 disp byte)
#     INDEXED_LONG     -> aa=11  (selector-byte bit0 = 1, 2 disp bytes)
#
# This matches the MCS-96 / 80C196KB User's Guide (Order #270651) opcode map and
# the project's confirmed decode work (see s760-hardware steering; the SLEIGH
# MCS-96 decoder used by scripts/mcs96_disasm.py decodes the same aa field).
#
# ENCODING SCOPE / UNVERIFIED NOTES
# ---------------------------------
# This task models the *generic* register-memory ALU form that the vast majority
# of MCS-96 mnemonics share. The following are marked explicitly:
#   - Fixed-length figures below assume the common 2-register ALU layout
#     (opcode + src operand bytes + 1 dest register byte). Mnemonics with
#     irregular layouts (the FE-prefixed MUL/DIV long forms, the bit-test
#     jumps JBC/JBS, DJNZ/DJNZW, the BMOV/BMOVI block moves, LDBSE/LDBZE, and
#     the relative-only branches) are handled by their own InstructionForm
#     entries or deferred to the assembler/linker (Tasks 2.x/4.x) and are NOT
#     claimed here. Each such case is annotated (UNVERIFIED) or omitted.
#   - The displacement/immediate widths are the authoritative part; the exact
#     per-mnemonic dest-byte presence is validated against the User's Guide in
#     the assembler unit tests (Task 1.3 / 2.x).


class OperandForm(Enum):
    """The six MCS-96 register-memory addressing forms (Requirement 1.8)."""

    DIRECT = "direct"
    IMMEDIATE = "immediate"
    INDIRECT = "indirect"
    INDIRECT_AUTOINC = "indirect_autoinc"
    INDEXED_SHORT = "indexed_short"
    INDEXED_LONG = "indexed_long"


# Low-two-bit "aa" addressing-mode field for each Operand_Form.
ADDRESSING_MODE_BITS: dict[OperandForm, int] = {
    OperandForm.DIRECT: 0b00,
    OperandForm.IMMEDIATE: 0b01,
    OperandForm.INDIRECT: 0b10,
    OperandForm.INDIRECT_AUTOINC: 0b10,  # distinguished by operand-byte bit0=1
    OperandForm.INDEXED_SHORT: 0b11,
    OperandForm.INDEXED_LONG: 0b11,  # distinguished by selector-byte bit0=1
}


class OperandKind(Enum):
    """How a single parsed Operand carries its value."""

    LITERAL = "literal"      # a resolved integer literal
    SYMBOL = "symbol"        # an unresolved name (linker emits a relocation)
    REGISTER = "register"    # a register-file address (resolved integer)


@dataclass
class Operand:
    """One parsed operand.

    `value` holds the resolved integer for LITERAL/REGISTER operands; `symbol`
    holds the unresolved name for SYMBOL operands (with optional `addend`).
    `width` is the number of encoded bytes this operand contributes.
    """

    kind: OperandKind
    width: int
    value: int | None = None
    symbol: str | None = None
    addend: int = 0
    # Carried through for INDEXED forms: the base register selector byte.
    index_register: int | None = None
    # True when the source token was an ``#immediate`` literal. The shift family
    # uses this to tell an immediate shift count (``#n``, range 0..15) apart from
    # a count-REGISTER address; it is ignored by the generic/other encoders.
    is_immediate: bool = False


@dataclass
class InstructionForm:
    """Encoding descriptor for one (mnemonic, Operand_Form) pair.

    - base_opcode: the opcode with the addressing-mode bits cleared (aa=00).
    - mode_bits:   the low-two-bit aa field OR'd into base_opcode.
    - length:      total fixed encoded length in bytes (opcode + operands).
    - relocatable_fields: byte offsets (relative to instruction start) of
      fields the linker may patch for a symbol reference, each paired with its
      width in bytes. Empty when no field is relocatable.
    """

    base_opcode: int
    mode_bits: int
    length: int
    relocatable_fields: list[tuple[int, int]] = field(default_factory=list)

    @property
    def opcode(self) -> int:
        """The full opcode byte = base opcode OR the addressing-mode bits."""
        return self.base_opcode | self.mode_bits


@dataclass
class EncodedInstruction:
    """Result of encoding one instruction."""

    data: bytes
    form: "OperandForm | None" = None
    # (offset, width) of a field needing linker relocation, or None.
    relocation: tuple[int, int] | None = None
    symbol: str | None = None
    addend: int = 0
    # Authored frontend: one typed field fixup per unresolved value. The single
    # relocation above remains a compatibility adapter for the export encoder.
    fixups: list = field(default_factory=list)


# -----------------------------------------------------------------------------
# INSTRUCTION_FORMS: mnemonic -> {OperandForm -> InstructionForm}
# -----------------------------------------------------------------------------
# Derived from OPCODE_MAP: for every mnemonic that appears as a run of four
# consecutive opcodes differing only in their low two bits, the base opcode is
# the aa=00 member (opcode & 0b11 == 0) and the four forms are generated from
# ADDRESSING_MODE_BITS. The generic register-memory ALU layout is:
#     opcode | src-operand bytes | 1 dest-register byte
# where src-operand bytes are:
#     DIRECT=1, IMMEDIATE=1 (byte op) / 2 (word op), INDIRECT/AUTOINC=1,
#     INDEXED_SHORT=2 (selector + 1 disp), INDEXED_LONG=3 (selector + 2 disp).
#
# IMMEDIATE operand width depends on operand size: byte-ops (mnemonic endswith
# 'B', excluding the branch/misc set) take a 1-byte immediate; word-ops take a
# 2-byte little-endian immediate.


def _immediate_width(mnemonic: str) -> int:
    """Return the immediate literal width in bytes for a mnemonic.

    Byte-ops (mnemonic ends in 'B') carry a 1-byte immediate; word-ops carry a
    2-byte little-endian immediate. (Register/direct operand bytes are always 1
    byte on the MCS-96; only the IMMEDIATE literal varies with operand size.)
    """
    return 1 if (mnemonic.endswith("B") and mnemonic != "SUB") or mnemonic in ("LDBZE", "LDBSE") else 2


def _dest_byte_count(mnemonic: str) -> int:
    """Number of trailing destination-register bytes for the ALU 2-op form.

    STB/ST store the accumulator to memory and take only the destination memory
    operand (no extra dest byte); every other regular ALU op has a 1-byte dest
    register following the source operand. This is the common-case model used
    by the assembler; irregular mnemonics are not generated here.
    """
    if mnemonic in ("ST", "STB"):
        return 0
    return 1


def _build_regmem_forms(mnemonic: str, base_opcode: int) -> dict[OperandForm, InstructionForm]:
    """Build the four/… Operand_Form entries for a regular register-memory op."""
    imm_w = _immediate_width(mnemonic)
    dest = _dest_byte_count(mnemonic)
    forms: dict[OperandForm, InstructionForm] = {}

    # DIRECT: opcode + 1 src reg byte + dest
    forms[OperandForm.DIRECT] = InstructionForm(
        base_opcode=base_opcode,
        mode_bits=ADDRESSING_MODE_BITS[OperandForm.DIRECT],
        length=1 + 1 + dest,
        relocatable_fields=[(1, 1)],  # the direct address byte (ABS8)
    )
    # IMMEDIATE: opcode + imm literal + dest
    forms[OperandForm.IMMEDIATE] = InstructionForm(
        base_opcode=base_opcode,
        mode_bits=ADDRESSING_MODE_BITS[OperandForm.IMMEDIATE],
        length=1 + imm_w + dest,
        relocatable_fields=[(1, imm_w)],  # the immediate (ABS8/ABS16)
    )
    # INDIRECT: opcode + 1 reg-selector byte + dest
    forms[OperandForm.INDIRECT] = InstructionForm(
        base_opcode=base_opcode,
        mode_bits=ADDRESSING_MODE_BITS[OperandForm.INDIRECT],
        length=1 + 1 + dest,
        relocatable_fields=[],  # register selector is not a symbol target
    )
    # INDIRECT_AUTOINC: identical layout to INDIRECT (bit0 of selector set)
    forms[OperandForm.INDIRECT_AUTOINC] = InstructionForm(
        base_opcode=base_opcode,
        mode_bits=ADDRESSING_MODE_BITS[OperandForm.INDIRECT_AUTOINC],
        length=1 + 1 + dest,
        relocatable_fields=[],
    )
    # INDEXED_SHORT: opcode + selector byte + 1 disp byte + dest
    forms[OperandForm.INDEXED_SHORT] = InstructionForm(
        base_opcode=base_opcode,
        mode_bits=ADDRESSING_MODE_BITS[OperandForm.INDEXED_SHORT],
        length=1 + 1 + 1 + dest,
        relocatable_fields=[(2, 1)],  # the 1-byte displacement
    )
    # INDEXED_LONG: opcode + selector byte + 2 disp bytes + dest
    forms[OperandForm.INDEXED_LONG] = InstructionForm(
        base_opcode=base_opcode,
        mode_bits=ADDRESSING_MODE_BITS[OperandForm.INDEXED_LONG],
        length=1 + 1 + 2 + dest,
        relocatable_fields=[(2, 2)],  # the 2-byte displacement
    )
    return forms


def _derive_regmem_base_opcodes() -> dict[str, int]:
    """Find each regular ALU mnemonic's aa=00 base opcode from OPCODE_MAP.

    A regular register-memory mnemonic appears as a run of four opcodes
    (base+0..base+3) that all decode to the same mnemonic, where base & 0b11 ==
    0. We record the base (aa=00) opcode for each such mnemonic. When a
    mnemonic occupies two quartets, the high quartet is the two-operand form;
    the low quartet is reserved for three operands (Intel 270651, table 3-2).
    """
    bases: dict[str, int] = {}
    for base in range(0x00, 0x100, 4):
        quartet = [OPCODE_MAP.get(base + i) for i in range(4)]
        mnem = quartet[0]
        if mnem is None:
            continue
        # All four must decode to the same mnemonic to be a clean aa-quartet.
        if any(q != mnem for q in quartet):
            continue
        # Low 0x40..0x5F quartets take THREE operands; 0x60..0x7F take two.
        bases[mnem] = base
    return bases


# Mnemonics that have a dedicated irregular-family encoder (Task 15.1) and must
# therefore NOT be generated into the generic INSTRUCTION_FORMS table — their
# byte layout is NOT the generic register-memory one (e.g. PUSH is a 2-byte
# `opcode + operand`, not the generic 3-byte `opcode + src + dest`). Keeping a
# generic entry for them would both mis-encode and desync the assembler's
# pass-1 length from the pass-2 encoder. (FAMILY_ENCODERS is defined far below;
# this is the static list of its keys so generation can exclude them.)
_FAMILY_OWNED_MNEMONICS = frozenset({
    "CLR", "NOT", "NEG", "DEC", "EXT", "INC",
    "CLRB", "NOTB", "NEGB", "DECB", "EXTB", "INCB",
    "SHR", "SHL", "SHRA", "SHRL", "SHLL", "SHRAL", "NORML",
    "SHRB", "SHLB", "SHRAB",
    "ST", "STB", "PUSH", "POP",
    "MUL", "MULB", "DIV", "DIVB", "CMPL", "BMOV", "BMOVI",
})


def _build_instruction_forms() -> dict[str, dict[OperandForm, InstructionForm]]:
    table: dict[str, dict[OperandForm, InstructionForm]] = {}
    for mnem, base in _derive_regmem_base_opcodes().items():
        # Skip the relative-only / irregular mnemonics that happen to land on a
        # clean quartet boundary (SJMP/SCALL/JBC/JBS are relative branch groups,
        # not register-memory ALU ops — they are handled by the assembler's
        # branch path with REL8/REL11 relocations, not INSTRUCTION_FORMS).
        if mnem in ("SJMP", "SCALL", "JBC", "JBS"):
            continue
        # Skip mnemonics owned by a dedicated irregular-family encoder so the
        # generic table never carries a wrong layout/length for them.
        if mnem in _FAMILY_OWNED_MNEMONICS:
            continue
        table[mnem] = _build_regmem_forms(mnem, base)
    return table


INSTRUCTION_FORMS: dict[str, dict[OperandForm, InstructionForm]] = _build_instruction_forms()


# -----------------------------------------------------------------------------
# Operand classification + encoding
# -----------------------------------------------------------------------------
class OperandSyntaxError(ValueError):
    """Raised when an operand string cannot be classified into a single form."""


def _parse_int(token: str) -> int | None:
    """Parse an integer literal (decimal / 0x hex / 0b bin), else None."""
    token = token.strip()
    if not token:
        return None
    try:
        return int(token, 0)
    except ValueError:
        return None


def _parse_value(token: str) -> Operand:
    """Parse a bare value token into a LITERAL or SYMBOL operand (width TBD)."""
    token = token.strip()
    literal = _parse_int(token)
    register = re.fullmatch(r"R[WL]?([0-9A-F]+)", token)
    if literal is None and register:
        literal = int(register[1], 16)
    if literal is not None:
        return Operand(kind=OperandKind.LITERAL, width=0, value=literal)
    # Otherwise an (unresolved) symbol name.
    return Operand(kind=OperandKind.SYMBOL, width=0, symbol=token)


def _parse_operand_token(token: str) -> Operand:
    """Parse a single operand token, honouring a leading ``#`` immediate.

    Trailing operands (a shift count, a destination/stored register, a JBC/JBS
    bit number) may themselves be an immediate ``#n``. A bare token is a
    register/direct value (LITERAL if numeric, SYMBOL if a name); a ``#``-prefixed
    token is the same value flagged ``is_immediate`` so the shift family can tell
    an immediate count from a count-REGISTER address.
    """
    token = token.strip()
    if token.startswith("#"):
        op = _parse_value(token[1:])
        op.is_immediate = True
        return op
    return _parse_value(token)


def _classify_mode_operand(tokens: list[str]) -> tuple[OperandForm, list[Operand]]:
    """Classify an addressing-mode operand (+ any trailing register tokens).

    `tokens` is the already-split operand list whose FIRST element is the
    source/memory-mode operand; the remaining elements are trailing register
    operands appended verbatim. This is the shared core of the six-form model:
    it looks at only the first token to choose EXACTLY ONE OperandForm and parses
    the rest as plain register/value operands (Requirement 1.8).
    """
    src = tokens[0].strip()
    rest = [_parse_operand_token(p) for p in tokens[1:]]

    # IMMEDIATE: leading '#'
    if src.startswith("#"):
        op = _parse_value(src[1:])
        op.is_immediate = True
        return OperandForm.IMMEDIATE, [op, *rest]

    # INDIRECT / INDIRECT_AUTOINC / INDEXED: bracket forms
    if "[" in src and src.endswith(("]", "]+")):
        autoinc = src.endswith("]+")
        inner_end = src.rindex("]")
        disp_text = src[: src.index("[")].strip()
        reg_text = src[src.index("[") + 1 : inner_end].strip()
        reg_op = _parse_value(reg_text)

        if disp_text == "":
            # Pure indirect (optionally auto-increment).
            form = OperandForm.INDIRECT_AUTOINC if autoinc else OperandForm.INDIRECT
            return form, [reg_op, *rest]

        # Indexed: a displacement precedes the [reg]. Choose SHORT/LONG by width.
        forced = None
        if disp_text.endswith((":8", ":16")):
            disp_text, forced = disp_text.rsplit(":", 1)
        disp_op = _parse_value(disp_text)
        disp_op.index_register = reg_op.value
        if forced == "8" or (forced is None and disp_op.kind is OperandKind.LITERAL and disp_op.value is not None and -128 <= disp_op.value <= 127):
            return OperandForm.INDEXED_SHORT, [disp_op, reg_op, *rest]
        # Symbol displacement or out-of-byte-range -> LONG form.
        return OperandForm.INDEXED_LONG, [disp_op, reg_op, *rest]

    # DIRECT: a bare register-file address or symbol.
    op = _parse_value(src)
    return OperandForm.DIRECT, [op, *rest]


def classify_operands(
    operands: str, mnemonic: str | None = None
) -> tuple[OperandForm, list[Operand]]:
    """Classify an operand string into EXACTLY ONE of the six Operand_Forms.

    Recognized source syntaxes (MCS-96 assembler conventions):
      - IMMEDIATE:        ``#value``                      e.g. ``#0x1120``
      - INDIRECT:         ``[reg]``                       e.g. ``[R4]`` / ``[0x1C]``
      - INDIRECT_AUTOINC: ``[reg]+``                      e.g. ``[R4]+``
      - INDEXED_SHORT:    ``disp[reg]`` with disp fitting a signed byte
      - INDEXED_LONG:     ``disp[reg]`` with disp needing 16 bits (or explicit ``disp:16[reg]``)
      - DIRECT:           a bare register-file address / symbol   e.g. ``0x40``

    For a REGULAR register-memory op the FIRST operand (the source operand)
    determines the Operand_Form; any trailing operands (destination register)
    are parsed and returned so the encoder can append them.

    ``mnemonic`` (optional) lets the classifier honour the IRREGULAR operand
    *shapes* the Task-15 family encoders consume WITHOUT adding any new
    Operand_Form (Task 15.3). Exactly one of the six forms is always returned:

      - **Store family (ST/STB):** the operand ROLE is reversed — the memory
        operand is the DESTINATION. The classifier derives the Operand_Form from
        the memory-destination operand (operands[1:]) and returns the operand
        list ``[stored_register, *memory_destination_operands]`` so
        ``_encode_store`` emits ``opcode | mode | mem-bytes | stored-reg``.
      - **Shift family (SHL/SHR/…):** the operands are ``(target, count)`` where
        the count is an immediate ``#n`` (flagged ``is_immediate``, range 0..15)
        or a count-register. The classifier returns ``[target, count]`` with the
        placeholder form DIRECT (the shift encoder ignores the addressing mode).
      - **Bare label/symbol branch target:** already classifies as DIRECT with a
        single SYMBOL/LITERAL operand, which the branch encoders read as the
        control-flow target; no special handling needed beyond returning it.
      - **JBC/JBS ``(register, bit, target)``:** the three comma-separated
        operands classify as DIRECT and are returned in order; the bit-test
        encoder reads ``ops[0]=reg, ops[1]=bit, ops[2]=target``.

    Raises :class:`OperandSyntaxError` (a ``ValueError``) for an empty operand
    string (Requirement 1.8).
    """
    text = operands.strip()
    if not text:
        raise OperandSyntaxError("empty operand string has no Operand_Form")

    parts = _split_operands(text)
    mnem = mnemonic.upper() if mnemonic else None

    # --- Store family: reversed memory-destination role (Req 16.1) -----------
    # ``ST stored_reg, mem_dest`` / ``STB stored_reg, mem_dest``. The FORM comes
    # from the memory DESTINATION operand(s), not the stored register. Return
    # [stored_reg, *mem_dest_operands] for _encode_store.
    if mnem in STORE_BASE_OPCODES:
        if len(parts) != 2:
            raise OperandSyntaxError(
                f"'{mnem}' requires a stored register and a memory destination"
            )
        stored = _parse_operand_token(parts[0])
        form, mem_ops = _classify_mode_operand(parts[1:])
        return form, [stored, *mem_ops]

    # --- Shift family: (target, #count | count-register) (Req 16.9) ----------
    if mnem in SHIFT_OPCODES:
        if len(parts) != 2:
            raise OperandSyntaxError(
                f"shift '{mnem}' requires a target register and a shift count"
            )
        target = _parse_operand_token(parts[0])
        count = _parse_operand_token(parts[1])
        # The addressing mode is immaterial to the shift encoder (opcode + count
        # + target); report DIRECT so the single-form contract (Req 1.8) holds.
        return OperandForm.DIRECT, [target, count]

    # --- Regular register-memory / branch-target / JBC-JBS shapes ------------
    return _classify_mode_operand(parts)


def _split_operands(text: str) -> list[str]:
    """Split a comma-separated operand list, ignoring commas inside brackets."""
    parts: list[str] = []
    depth = 0
    current: list[str] = []
    for ch in text:
        if ch == "[":
            depth += 1
            current.append(ch)
        elif ch == "]":
            depth -= 1
            if depth < 0:
                raise OperandSyntaxError("unmatched closing operand bracket")
            current.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    if current:
        parts.append("".join(current))
    if depth or text.rstrip().endswith(",") or any(not part.strip() for part in parts):
        raise OperandSyntaxError("unbalanced brackets or empty operand")
    return parts


def _encode_little_endian(value: int, width: int) -> bytes:
    """Encode an unsigned/signed integer little-endian in `width` bytes."""
    return (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little")


def encode(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """Encode one instruction given its mnemonic, Operand_Form, and operands.

    Emits exactly the number of bytes declared by the matching INSTRUCTION_FORMS
    entry (Requirement 1.7). A SYMBOL operand yields an EncodedInstruction whose
    `relocation` records the (offset, width) the linker must patch, with
    placeholder zero bytes in that field (Requirement 3.11). Raises ValueError
    when the (mnemonic, form) pair is unsupported (Requirement 1.9) or a literal
    exceeds its field width (Requirement 1.10), producing no output bytes.
    """
    mnemonic = mnemonic.upper()
    _validate_encoding_operands(mnemonic, form, ops)

    # --- irregular-family dispatch (Task 15.1) -------------------------------
    # Consulted BEFORE the register-memory INSTRUCTION_FORMS path so the store,
    # single-operand, shift, PUSH/POP, and extended (FE-prefixed MUL/DIV, CMPL,
    # BMOV/BMOVI) families encode with their own (non-generic) byte layouts.
    # The ALU/LD two-operand forms and the zero-operand opcodes are deliberately
    # NOT in FAMILY_ENCODERS, so their byte output stays identical to before.
    encoder = FAMILY_ENCODERS.get(mnemonic)
    if encoder is not None:
        return encoder(mnemonic, form, ops)

    # The three-operand ALU variant (dest, src2, src1) reuses a generic ALU
    # base opcode but appends an extra source-register byte; it is detected by
    # operand arity here rather than by a dedicated FAMILY_ENCODERS entry so the
    # two-operand ALU path below stays byte-identical.
    if mnemonic in INSTRUCTION_FORMS and _is_three_operand_alu(mnemonic, ops, form):
        return _encode_three_operand_alu(mnemonic, form, ops)

    forms = INSTRUCTION_FORMS.get(mnemonic)
    if forms is None or form not in forms:
        # Requirement 16.13: a known mnemonic with no encoder for its classified
        # form is a hard error naming the mnemonic and the form, never a silent
        # skip or a mis-encode. (Branch/call/jump families land here until Task
        # 15.2 registers their FAMILY_ENCODERS entries.)
        raise ValueError(
            f"No encoder implemented for mnemonic '{mnemonic}' with "
            f"Operand_Form {form.name} (encoding not implemented)"
        )
    spec = forms[form]
    out = bytearray([spec.opcode])
    relocation: tuple[int, int] | None = None
    reloc_symbol: str | None = None
    reloc_addend = 0

    # Determine the source-operand field width from the declared relocatable
    # field (if any) or from the form.
    src = ops[0] if ops else None

    if form is OperandForm.IMMEDIATE:
        width = _immediate_width(mnemonic)
        if src is not None and src.kind is OperandKind.SYMBOL:
            relocation = (len(out), width)
            reloc_symbol, reloc_addend = src.symbol, src.addend
            out.extend(b"\x00" * width)
        else:
            value = src.value if src and src.value is not None else 0
            _check_field_width(mnemonic, form, value, width)
            out.extend(_encode_little_endian(value, width))

    elif form in (OperandForm.DIRECT,):
        width = 1
        if src is not None and src.kind is OperandKind.SYMBOL:
            relocation = (len(out), width)
            reloc_symbol, reloc_addend = src.symbol, src.addend
            out.extend(b"\x00")
        else:
            value = src.value if src and src.value is not None else 0
            _check_field_width(mnemonic, form, value, width)
            out.extend(_encode_little_endian(value, width))

    elif form in (OperandForm.INDIRECT, OperandForm.INDIRECT_AUTOINC):
        # Register selector byte; bit0 set for auto-increment.
        reg = (src.value if src and src.value is not None else 0) & 0xFE
        if form is OperandForm.INDIRECT_AUTOINC:
            reg |= 0x01
        out.append(reg & 0xFF)

    elif form in (OperandForm.INDEXED_SHORT, OperandForm.INDEXED_LONG):
        disp = ops[0] if ops else None
        reg = ops[1] if len(ops) > 1 else None
        disp_width = 1 if form is OperandForm.INDEXED_SHORT else 2
        # Selector byte: base register, bit0 set selects the LONG variant.
        sel = (reg.value if reg and reg.value is not None else 0) & 0xFE
        if form is OperandForm.INDEXED_LONG:
            sel |= 0x01
        out.append(sel & 0xFF)
        if disp is not None and disp.kind is OperandKind.SYMBOL:
            relocation = (len(out), disp_width)
            reloc_symbol, reloc_addend = disp.symbol, disp.addend
            out.extend(b"\x00" * disp_width)
        else:
            value = disp.value if disp and disp.value is not None else 0
            _check_field_width(mnemonic, form, value, disp_width)
            out.extend(_encode_little_endian(value, disp_width))

    # Trailing destination-register byte(s), if this mnemonic has them.
    dest_count = _dest_byte_count(mnemonic)
    if dest_count:
        dest = ops[-1] if len(ops) >= 2 else None
        dval = dest.value if dest and dest.value is not None else 0
        out.extend(_encode_little_endian(dval, dest_count))

    if len(out) != spec.length:
        raise ValueError(
            f"Encoding of '{mnemonic}' {form.name} produced {len(out)} bytes, "
            f"expected declared length {spec.length}"
        )
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _check_field_width(mnemonic: str, form: OperandForm, value: int, width: int) -> None:
    """Raise ValueError if `value` does not fit `width` bytes (Requirement 1.10)."""
    # Accept both signed and unsigned ranges for the field width.
    unsigned_max = (1 << (8 * width)) - 1
    signed_min = -(1 << (8 * width - 1))
    if value > unsigned_max or value < signed_min:
        raise ValueError(
            f"Operand value {value} (0x{value & 0xFFFFFFFF:X}) for '{mnemonic}' "
            f"{form.name} exceeds the declared field width of {width} byte(s) "
            f"(range {signed_min}..{unsigned_max})"
        )


THREE_OPERAND_MNEMONICS = frozenset({
    "AND", "ANDB", "ADD", "ADDB", "SUB", "SUBB", "MULU", "MULUB", "MUL", "MULB",
})


def _validate_encoding_operands(mnemonic, form, ops):
    """Reject unsupported forms/arity before any encoder can drop an operand."""
    indexed = form in (OperandForm.INDEXED_SHORT, OperandForm.INDEXED_LONG)
    memory_count = 2 if indexed else 1
    allowed = set(OperandForm)
    counts = set()
    if mnemonic == "IDLPD":
        allowed, counts = {OperandForm.IMMEDIATE}, {1}
    elif mnemonic in SINGLE_OPERAND_OPCODES:
        allowed, counts = {OperandForm.DIRECT}, {1}
    elif mnemonic in SHIFT_OPCODES or mnemonic in ("CMPL", "BMOV", "BMOVI"):
        allowed, counts = {OperandForm.DIRECT}, {2}
    elif mnemonic in STORE_BASE_OPCODES:
        allowed.discard(OperandForm.IMMEDIATE)
        counts = {memory_count + 1}
    elif mnemonic in PUSH_POP_BASE_OPCODES:
        if mnemonic == "POP":
            allowed.discard(OperandForm.IMMEDIATE)
        counts = {memory_count}
    elif mnemonic in CONDITIONAL_JUMP_OPCODES or mnemonic in ("SJMP", "SCALL", "LJMP", "LCALL"):
        allowed, counts = {OperandForm.DIRECT}, {1}
    elif mnemonic in ("JBC", "JBS", "DJNZ", "DJNZW"):
        allowed = {OperandForm.DIRECT}
        counts = {3 if mnemonic in ("JBC", "JBS") else 2}
    elif mnemonic == "BR":
        allowed, counts = {OperandForm.INDIRECT}, {1}
    elif mnemonic in INSTRUCTION_FORMS or mnemonic in FE_MULDIV_MNEMONICS:
        counts = {memory_count + 1}
        if mnemonic in THREE_OPERAND_MNEMONICS:
            counts.add(memory_count + 2)
    else:
        allowed = set()
    if form not in allowed or len(ops) not in counts:
        raise ValueError(f"{mnemonic} {form.name}: encoding not implemented for {len(ops)} operands")
    if sum(op.kind is OperandKind.SYMBOL for op in ops) > 1:
        raise ValueError(f"{mnemonic} {form.name}: resolve register constants before encoding multiple symbols")
    # Register selectors and trailing register fields may not silently truncate
    # or become zero when their value is unresolved.
    if mnemonic in INSTRUCTION_FORMS or mnemonic in FE_MULDIV_MNEMONICS:
        registers = ops[memory_count:]
    elif mnemonic in STORE_BASE_OPCODES:
        registers = ops[:1]
    elif mnemonic in ("JBC", "JBS", "DJNZ", "DJNZW"):
        registers = ops[:1]
    else:
        registers = []
    for op in registers:
        if op.kind is OperandKind.SYMBOL or op.is_immediate:
            raise ValueError(f"{mnemonic} {form.name}: register operand must resolve to an address")
        _check_field_width(mnemonic, form, op.value, 1)
    if form in (OperandForm.INDIRECT, OperandForm.INDIRECT_AUTOINC) or indexed:
        start = 1 if mnemonic in STORE_BASE_OPCODES else 0
        selector = ops[start + (1 if indexed else 0)]
        if selector.kind is OperandKind.SYMBOL or selector.value is None or not 0 <= selector.value <= 254 or selector.value % 2:
            raise ValueError(f"{mnemonic} {form.name}: indirect/index register must be an even address 0..254")
    if indexed and form is OperandForm.INDEXED_SHORT:
        disp = ops[1 if mnemonic in STORE_BASE_OPCODES else 0]
        if disp.kind is not OperandKind.SYMBOL and not -128 <= disp.value <= 127:
            raise ValueError(f"{mnemonic} {form.name}: signed displacement must fit -128..127")


# =============================================================================
# Irregular-family encoders + dispatch (Task 15.1, Requirement 16)
# =============================================================================
#
# The register-memory ALU/LD group shares one generic layout (handled by
# INSTRUCTION_FORMS above). The remaining 80C196KB families have their own fixed
# byte layouts verified byte-for-byte against the exported firmware corpus
# (`firmware_source/os_disk/src/*.asm`, authoritative `; [offset: HH HH]`
# machine-byte annotations). FAMILY_ENCODERS maps a mnemonic to the function
# that emits its bytes; `encode()` consults it before the generic path. Task
# 15.2 will register the branch/call/jump encoders into this SAME dispatch, so
# the mechanism is deliberately a flat mnemonic->callable table that is trivial
# to extend without touching `encode()`.
#
# Each encoder takes (mnemonic, form, ops) and returns an EncodedInstruction.
# A register/direct operand may arrive either resolved (OperandKind.REGISTER or
# LITERAL) or unresolved (OperandKind.SYMBOL); an unresolved single-byte operand
# yields an ABS8 relocation exactly as the generic DIRECT path does.
#
# Layout evidence (opcode : example annotation):
#   single-operand  INC=07 INCB=17 DEC=05 DECB=15 NOT=02 NOTB=12 NEG=03 NEGB=13
#                   CLR=01 CLRB=11 EXT=06 EXTB=16         ; [.. : 07 68] INC RW68
#   shift           SHL=09 SHLB=19 SHLL=0D SHR=08 SHRB=18 SHRL=0C SHRA=0A
#                   SHRAB=1A SHRAL=0E NORML=0F            ; [.. : 09 05 42] SHL RW42,#5
#                                                         ; [.. : 08 5C 62] SHR RW62,R5C
#   store           ST=C0  STB=C4  (reversed role: memory operand, then the
#                   stored register as the LAST byte, no separate dest byte)
#                                                         ; [.. : C3 01 40 D0 84] ST RW84,0xD040[ZR]
#   push/pop        PUSH=C8 POP=CC  (operand only, no trailing byte)
#                                                         ; [.. : C8 30] PUSH RW30
#   extended mul/div FE prefix + MULU/MULUB/DIVU/DIVUB opcode
#                                                         ; [.. : FE 6C 62 5C] MUL RL5C,RW62
#                                                         ; [.. : FE 8D 40 00 5C] DIV RL5C,#0x40
#   compare-long    CMPL=C5  (two long-register operands) ; [.. : C5 2C 28] CMPL RL28,RL2C
#   block move      BMOV=C1 BMOVI=CD (two register operands)
#   three-operand   dest, src2, src1 -> generic ALU base + src2 reg byte
#                                                         ; [.. : 45 00 18 42 2A] ADD RW2A,RW42,#0x1800
#
# NOTE: LDBZE/LDBSE are left on the generic INSTRUCTION_FORMS path — their
# register-memory layout is already byte-identical to the firmware annotations
# (e.g. `AC F1 42` LDBZE RW42,RF1 / `AF 01 00 F8 D4` indexed-long), so routing
# them here would add risk with no behavioral change.


# Single-operand register-direct ops: opcode + 1 operand byte.
SINGLE_OPERAND_OPCODES: dict[str, int] = {
    "CLR": 0x01, "NOT": 0x02, "NEG": 0x03, "DEC": 0x05, "EXT": 0x06, "INC": 0x07,
    "CLRB": 0x11, "NOTB": 0x12, "NEGB": 0x13, "DECB": 0x15, "EXTB": 0x16, "INCB": 0x17,
}

# Shift ops: opcode + count byte + target-register byte. The count byte is the
# literal shift amount (0..15) for an immediate count, or the count register's
# address (>= 0x10) for a register count.
SHIFT_OPCODES: dict[str, int] = {
    "SHR": 0x08, "SHL": 0x09, "SHRA": 0x0A, "SHRL": 0x0C, "SHLL": 0x0D,
    "SHRAL": 0x0E, "NORML": 0x0F,
    "SHRB": 0x18, "SHLB": 0x19, "SHRAB": 0x1A,
}

# Store family base opcodes (aa=00). The register being stored is emitted LAST.
STORE_BASE_OPCODES: dict[str, int] = {"ST": 0xC0, "STB": 0xC4}

# PUSH/POP operand-form base opcodes (aa=00); distinct from the zero-operand
# PUSHA/POPA/PUSHF/POPF handled by ZERO_OPERAND_OPCODES.
PUSH_POP_BASE_OPCODES: dict[str, int] = {"PUSH": 0xC8, "POP": 0xCC}

# FE-prefixed signed multiply/divide. These reuse the UNSIGNED opcode bases
# (MULU/MULUB/DIVU/DIVUB) behind the 0xFE prefix byte. Like the regular ALU
# group, MUL/MULB expose BOTH a two-operand (dest, src) and a three-operand
# (dest, src2, src1) form, selected by the opcode quartet:
#   - the LOW quartet (0x4C/0x5C) is the THREE-operand form,
#   - the HIGH quartet (0x6C/0x7C) is the TWO-operand form.
# Verified against the firmware annotations:
#   FE 6C 62 5C          MUL  RL5C, RW62                 (2-op, high)
#   FE 4F 87 86 84 5C 60 MUL  RL60, RW5C, 0x8486[RW86]   (3-op, low)
#   FE 7C 6A 60          MULB RW60, R6A                  (2-op, high)
#   FE 5D 02 AD DA       MULB RWDA, RAD, #0x2            (3-op, low)
# DIV/DIVB are two-operand only (a long dest pair divided by the source):
#   FE 8D 40 00 5C       DIV  RL5C, #0x40
#   FE 9D 3F 5C          DIVB RW5C, #0x3F
FE_PREFIX = 0xFE
FE_MULDIV_BASE_2OP: dict[str, int] = {
    "MUL": 0x6C, "MULB": 0x7C, "DIV": 0x8C, "DIVB": 0x9C,
}
FE_MULDIV_BASE_3OP: dict[str, int] = {
    "MUL": 0x4C, "MULB": 0x5C,  # DIV/DIVB have no three-operand form
}
# Membership helper for FAMILY_ENCODERS registration.
FE_MULDIV_MNEMONICS = ("MUL", "MULB", "DIV", "DIVB")

# Compare-long / block-move single-opcode forms (two register operands).
CMPL_OPCODE = 0xC5
BMOV_OPCODE = 0xC1
BMOVI_OPCODE = 0xCD


def _operand_byte(op: "Operand | None") -> tuple[int, bool, str | None, int]:
    """Resolve a single register/direct operand to (value, is_symbol, sym, add)."""
    if op is None:
        return 0, False, None, 0
    if op.kind is OperandKind.SYMBOL:
        return 0, True, op.symbol, op.addend
    return (op.value or 0), False, None, 0


def _encode_single_operand(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """INC/DEC/NOT/NEG/CLR/EXT (+B variants): opcode + one register byte."""
    opcode = SINGLE_OPERAND_OPCODES[mnemonic]
    out = bytearray([opcode])
    src = ops[0] if ops else None
    value, is_sym, sym, add = _operand_byte(src)
    relocation = reloc_symbol = None
    reloc_addend = 0
    if is_sym:
        relocation, reloc_symbol, reloc_addend = (len(out), 1), sym, add
        out.append(0x00)
    else:
        _check_field_width(mnemonic, form, value, 1)
        out.append(value & 0xFF)
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_shift(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """Shift family: opcode + count byte + target-register byte.

    Operand order is (target, count). The 80C196KB encodes the shift amount in
    the SAME count byte two ways (distinguished by value, not by opcode):
      - an IMMEDIATE count ``#n`` (``is_immediate`` set) is the literal 0..15;
      - a count-REGISTER is the register-file address (>= 0x10) whose low byte
        holds the run-time shift amount.
    So an immediate count is range-checked to 0..15; a register count is emitted
    as its 8-bit address (a symbolic count register yields an ABS8 relocation).
    The count byte precedes the target byte (opcode, count, target).
    """
    opcode = SHIFT_OPCODES[mnemonic]
    out = bytearray([opcode])
    target = ops[0] if ops else None
    count = ops[1] if len(ops) > 1 else None

    relocation = reloc_symbol = None
    reloc_addend = 0

    # Count byte first (matches the hardware byte order: opcode, count, target).
    cval, c_sym, c_symbol, c_add = _operand_byte(count)
    is_immediate = count is not None and getattr(count, "is_immediate", False)
    if is_immediate:
        if mnemonic == "NORML":
            raise ValueError("NORML DIRECT: encoding not implemented for immediate count")
        # Immediate shift count: the 80C196KB encodes 0..15 directly.
        if c_sym:
            raise ValueError(
                f"shift '{mnemonic}' immediate count must be a literal 0..15, "
                f"not an unresolved symbol"
            )
        if not 0 <= cval <= 15:
            raise ValueError(
                f"shift '{mnemonic}' immediate count {cval} out of range 0..15"
            )
        out.append(cval & 0xFF)
    else:
        # Count REGISTER: emit its 8-bit register-file address. A symbolic
        # register name records an ABS8 relocation the linker resolves.
        if c_sym:
            relocation, reloc_symbol, reloc_addend = (len(out), 1), c_symbol, c_add
            out.append(0x00)
        else:
            _check_field_width(mnemonic, form, cval, 1)
            if cval < 0 or (cval < 16 and mnemonic != "NORML"):
                raise ValueError(f"shift '{mnemonic}' count register must be an address 16..255")
            out.append(cval & 0xFF)

    tval, t_sym, t_symbol, t_add = _operand_byte(target)
    if t_sym:
        if relocation is not None:
            raise ValueError(
                f"shift '{mnemonic}' cannot carry both a symbolic count register "
                f"and a symbolic target in one instruction; resolve the count "
                f"register via an .equ so only the target relocates"
            )
        relocation, reloc_symbol, reloc_addend = (len(out), 1), t_symbol, t_add
        out.append(0x00)
    else:
        _check_field_width(mnemonic, form, tval, 1)
        out.append(tval & 0xFF)
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_memory_operand(out: bytearray, form: OperandForm, mem_ops: list[Operand],
                           mnemonic: str) -> tuple[tuple[int, int] | None, str | None, int]:
    """Append the addressing-mode operand bytes for a memory operand.

    Shared by the store family (and reusable by future families). Appends the
    source-mode bytes for `form` and returns (relocation, symbol, addend) for a
    symbolic field, mirroring the generic encoder's per-form layout.
    """
    relocation: tuple[int, int] | None = None
    reloc_symbol: str | None = None
    reloc_addend = 0

    if form is OperandForm.DIRECT:
        op = mem_ops[0] if mem_ops else None
        val, is_sym, sym, add = _operand_byte(op)
        if is_sym:
            relocation, reloc_symbol, reloc_addend = (len(out), 1), sym, add
            out.append(0x00)
        else:
            _check_field_width(mnemonic, form, val, 1)
            out.append(val & 0xFF)

    elif form is OperandForm.IMMEDIATE:
        width = _immediate_width(mnemonic)
        op = mem_ops[0] if mem_ops else None
        val, is_sym, sym, add = _operand_byte(op)
        if is_sym:
            relocation, reloc_symbol, reloc_addend = (len(out), width), sym, add
            out.extend(b"\x00" * width)
        else:
            _check_field_width(mnemonic, form, val, width)
            out.extend(_encode_little_endian(val, width))

    elif form in (OperandForm.INDIRECT, OperandForm.INDIRECT_AUTOINC):
        op = mem_ops[0] if mem_ops else None
        reg = (op.value if op and op.value is not None else 0) & 0xFE
        if form is OperandForm.INDIRECT_AUTOINC:
            reg |= 0x01
        out.append(reg & 0xFF)

    elif form in (OperandForm.INDEXED_SHORT, OperandForm.INDEXED_LONG):
        disp = mem_ops[0] if mem_ops else None
        reg = mem_ops[1] if len(mem_ops) > 1 else None
        disp_width = 1 if form is OperandForm.INDEXED_SHORT else 2
        sel = (reg.value if reg and reg.value is not None else 0) & 0xFE
        if form is OperandForm.INDEXED_LONG:
            sel |= 0x01
        out.append(sel & 0xFF)
        dval, is_sym, sym, add = _operand_byte(disp)
        if is_sym:
            relocation, reloc_symbol, reloc_addend = (len(out), disp_width), sym, add
            out.extend(b"\x00" * disp_width)
        else:
            _check_field_width(mnemonic, form, dval, disp_width)
            out.extend(_encode_little_endian(dval, disp_width))

    return relocation, reloc_symbol, reloc_addend


def _encode_store(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """ST/STB: opcode(+mode bits) + memory-destination bytes + stored register.

    The store family reverses the usual role: the memory operand is the
    DESTINATION and its addressing-mode bytes come first, then the register
    being stored is emitted as the final byte (there is no separate dest byte).

    Operand contract (as produced by the Task 15.3 classifier): ops[0] is the
    stored source register; ops[1:] are the memory-destination operand(s)
    (direct addr / immediate / [reg] / disp,[reg]).
    """
    base = STORE_BASE_OPCODES[mnemonic]
    opcode = base | ADDRESSING_MODE_BITS[form]
    out = bytearray([opcode])

    stored_reg = ops[0] if ops else None
    mem_ops = ops[1:]
    relocation, reloc_symbol, reloc_addend = _encode_memory_operand(
        out, form, mem_ops, mnemonic
    )

    # The stored register is the final byte.
    rval, is_sym, sym, add = _operand_byte(stored_reg)
    if is_sym and relocation is None:
        relocation, reloc_symbol, reloc_addend = (len(out), 1), sym, add
        out.append(0x00)
    else:
        _check_field_width(mnemonic, form, rval, 1)
        out.append(rval & 0xFF)
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_push_pop(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """PUSH/POP: opcode(+mode bits) + operand bytes, with NO trailing dest byte.

    Distinct from the zero-operand PUSHA/POPA/PUSHF/POPF. The operand selects a
    register/direct address, an immediate, or an indexed/indirect source using
    the standard addressing-mode bits.
    """
    base = PUSH_POP_BASE_OPCODES[mnemonic]
    opcode = base | ADDRESSING_MODE_BITS[form]
    out = bytearray([opcode])
    relocation, reloc_symbol, reloc_addend = _encode_memory_operand(
        out, form, ops, mnemonic
    )
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_fe_muldiv(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """FE-prefixed signed MUL/MULB/DIV/DIVB.

    Emits the 0xFE prefix then the register-memory encoding using the matching
    UNSIGNED base opcode. Supports the two-operand (dest, src1) and three-operand
    (dest, src2, src1) layouts; the source-operand form drives the addressing
    mode bytes exactly like the generic ALU path.
    """
    # Follows the classify_operands contract: ops[0] (+ ops[1] for INDEXED) is
    # the source-mode operand; the remaining operands are trailing register
    # bytes. A two-operand form has one trailing register; the three-operand
    # form has two and selects the LOW opcode quartet.
    is_three = _is_three_operand_alu(mnemonic, ops, form)
    if is_three:
        if mnemonic not in FE_MULDIV_BASE_3OP:
            raise ValueError(
                f"'{mnemonic}' has no three-operand form (got {len(ops)} operands)"
            )
        base = FE_MULDIV_BASE_3OP[mnemonic]
    else:
        base = FE_MULDIV_BASE_2OP[mnemonic]

    opcode = base | ADDRESSING_MODE_BITS[form]
    out = bytearray([FE_PREFIX, opcode])

    if form in (OperandForm.INDEXED_SHORT, OperandForm.INDEXED_LONG):
        mem_ops = ops[0:2]
        trailing = ops[2:]
    else:
        mem_ops = ops[0:1]
        trailing = ops[1:]

    relocation, reloc_symbol, reloc_addend = _encode_memory_operand(
        out, form, mem_ops, mnemonic
    )
    for reg_op in trailing:
        rval, is_sym, sym, add = _operand_byte(reg_op)
        if is_sym and relocation is None:
            relocation, reloc_symbol, reloc_addend = (len(out), 1), sym, add
            out.append(0x00)
        else:
            _check_field_width(mnemonic, form, rval, 1)
            out.append(rval & 0xFF)
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_two_register(opcode: int, mnemonic: str, form: OperandForm,
                         ops: list[Operand]) -> EncodedInstruction:
    """Single-opcode two-register form: opcode + second-reg byte + first-reg byte.

    Used by CMPL and the block moves. Operand order is (first, second); the
    hardware emits the second operand byte before the first (matching the
    generic ALU `src, dest` byte order).
    """
    out = bytearray([opcode])
    first = ops[0] if ops else None
    second = ops[1] if len(ops) > 1 else None

    sval, s_sym, s_symbol, s_add = _operand_byte(second)
    relocation = reloc_symbol = None
    reloc_addend = 0
    if s_sym:
        relocation, reloc_symbol, reloc_addend = (len(out), 1), s_symbol, s_add
        out.append(0x00)
    else:
        _check_field_width(mnemonic, form, sval, 1)
        out.append(sval & 0xFF)

    fval, f_sym, f_symbol, f_add = _operand_byte(first)
    if f_sym and relocation is None:
        relocation, reloc_symbol, reloc_addend = (len(out), 1), f_symbol, f_add
        out.append(0x00)
    else:
        _check_field_width(mnemonic, form, fval, 1)
        out.append(fval & 0xFF)
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_cmpl(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """CMPL: compare two long registers (opcode + second + first)."""
    return _encode_two_register(CMPL_OPCODE, mnemonic, form, ops)


# =============================================================================
# Branch / call / jump family encoders (Task 15.2, Requirement 16.2-16.7)
# =============================================================================
#
# These share one principle: the operand that names a control-flow TARGET
# (a label/symbol, or a resolved literal address) is turned into a placeholder
# field plus a `relocation` record so the linker's EXISTING REL8/REL11/REL16
# machinery patches it with no linker change. The `EncodedInstruction.relocation`
# model carries only `(offset, width)`; the assembler's `_reloc_kind_for` maps a
# branch mnemonic to its RelocKind (REL8/REL11/REL16) using `BRANCH_RELOC_KIND`
# below, so the family's kind travels to the linker without widening the model.
#
# Field-offset/width conventions MUST match the linker (`compiler/mcs96_linker.py`
# `_apply_rel`/`_apply_abs`) and are verified byte-for-byte against the firmware
# `; [offset: HH HH]` annotations:
#   REL8  (Jcc / JBC / JBS / DJNZ / DJNZW): the single displacement byte is the
#         LAST byte; relocation offset points AT that byte, width 1.
#             Jcc:   [opcode][disp]                 reloc (1, 1)
#             JBC/S: [opcode|bit][reg][disp]        reloc (2, 1)
#             DJNZ:  [opcode][counter][disp]        reloc (2, 1)
#   REL11 (SJMP / SCALL): the 11-bit signed displacement is the opcode's low 3
#         bits (high part) + the following byte (low 8 bits); relocation offset
#         points AT THE OPCODE, width 2 (the linker patches both bytes).
#             SJMP:  [opcode(0x20)][displo]         reloc (0, 2)
#             SCALL: [opcode(0x28)][displo]         reloc (0, 2)
#   REL16 (LJMP / LCALL): opcode + 2 little-endian displacement bytes; the
#         relocation offset points at the first address byte, width 2.
#             LJMP:  [opcode(0xE7)][lo][hi]         reloc (1, 2)
#             LCALL: [opcode(0xEF)][lo][hi]         reloc (1, 2)
#   BR [reg]: opcode 0xE3 + indirect register selector byte; NO relocation (the
#         jump target is computed at run time from the register).
#
# Firmware annotation evidence (exported os_disk source):
#   SJMP  loc_5927   ; [014D19: 20 0C]      SCALL 0x5a74 ; [014D16: 29 5C]
#   JNE   loc_a16e   ; [060195: D7 D7]      JE    loc_81cf; [05E1C9: DF 04]
#   LJMP  loc_815c   ; [00FCFB: E7 5E 00]   LCALL 0xce62 ; [05E1F7: EF 68 4C]
#   JBS   R29,0x7,.. ; [014EB4: 3F 29 04]   JBC   R63,0x7,..; [0100AE: 37 63 04]
#   DJNZ  R54,loc_.. ; [05E482: E0 54 F7]   BR  [RW5C]   ; [00E3AD: E3 5C]
# LJMP/LCALL use REL16 from the following PC, with 16-bit wrap. This is the
# same ISA for authored and reconstructed firmware (Intel 270651, table 3-1).

# Conditional-jump opcodes (REL8): mnemonic -> fixed opcode (from OPCODE_MAP).
CONDITIONAL_JUMP_OPCODES: dict[str, int] = {
    "JNST": 0xD0, "JNH": 0xD1, "JGT": 0xD2, "JNC": 0xD3,
    "JNVT": 0xD4, "JNV": 0xD5, "JGE": 0xD6, "JNE": 0xD7,
    "JST": 0xD8, "JH": 0xD9, "JLE": 0xDA, "JC": 0xDB,
    "JVT": 0xDC, "JV": 0xDD, "JLT": 0xDE, "JE": 0xDF,
}

# Relative jump/call (REL11) base opcodes (aa=0; the opcode's low 3 bits carry
# the displacement high bits, filled in by the linker).
SJMP_BASE_OPCODE = 0x20
SCALL_BASE_OPCODE = 0x28

# Long jump/call (REL16) opcodes.
LJMP_OPCODE = 0xE7
LCALL_OPCODE = 0xEF

# Bit-test relative jumps (REL8): base opcode | tested-bit number (low 3 bits).
JBC_BASE_OPCODE = 0x30
JBS_BASE_OPCODE = 0x38

# Decrement-and-branch (REL8).
DJNZ_OPCODE = 0xE0
DJNZW_OPCODE = 0xE1

# Indirect jump (no relocation).
BR_OPCODE = 0xE3


def _branch_target_field(out: bytearray, target: "Operand | None", width: int,
                         mnemonic: str) -> tuple[tuple[int, int] | None, str | None, int]:
    """Append a `width`-byte control-flow target field, returning its relocation.

    Both symbolic and literal addresses remain relocations until placement.
    A literal uses an empty symbol and its absolute address as the addend.
    """
    if target is None:
        raise ValueError(f"'{mnemonic}' requires a branch target operand")
    if target.kind is OperandKind.SYMBOL:
        reloc = (len(out), width)
        out.extend(b"\x00" * width)
        return reloc, target.symbol, target.addend
    # Resolved literal target.
    value = target.value or 0
    if not 0 <= value <= 0xFFFF:
        raise ValueError(f"{mnemonic}: branch target outside 16-bit address space: {value}")
    relocation = (len(out), width)
    out.extend(b"\x00" * width)
    return relocation, None, value


def _encode_rel_jmp_call(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """SJMP/SCALL: opcode(REL11 base) + one displacement byte (linker-patched).

    The whole 2-byte instruction is the relocation site: offset 0 (the opcode)
    with width 2, matching the linker's REL11 field convention (low 3 bits of
    the opcode + the following byte). A placeholder opcode (aa bits 0) and a
    zero displacement byte are emitted; the linker writes both.
    """
    base = SJMP_BASE_OPCODE if mnemonic == "SJMP" else SCALL_BASE_OPCODE
    out = bytearray([base])
    target = ops[-1] if ops else None
    if target is None:
        raise ValueError(f"'{mnemonic}' requires a branch target")
    # The relocation spans the opcode + the following displacement byte.
    relocation = (0, 2)
    if target.kind is OperandKind.SYMBOL:
        reloc_symbol, reloc_addend = target.symbol, target.addend
    else:
        if not 0 <= target.value <= 0xFFFF:
            raise ValueError(f"{mnemonic}: branch target outside 16-bit address space")
        reloc_symbol, reloc_addend = None, target.value
    out.append(0x00)  # placeholder displacement low byte
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_long_jmp_call(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """LJMP/LCALL: opcode + 2 little-endian displacement bytes (REL16 relocation)."""
    opcode = LJMP_OPCODE if mnemonic == "LJMP" else LCALL_OPCODE
    out = bytearray([opcode])
    target = ops[-1] if ops else None
    relocation, reloc_symbol, reloc_addend = _branch_target_field(
        out, target, 2, mnemonic
    )
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_conditional_jump(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """Conditional jumps (16): opcode + one REL8 displacement byte."""
    opcode = CONDITIONAL_JUMP_OPCODES[mnemonic]
    out = bytearray([opcode])
    target = ops[-1] if ops else None
    relocation, reloc_symbol, reloc_addend = _branch_target_field(
        out, target, 1, mnemonic
    )
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_bit_test_jump(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """JBC/JBS: opcode|bit + tested-register byte + one REL8 displacement byte.

    Operand order is (register, bit, target). The tested bit number (0..7) is
    OR'd into the opcode's low 3 bits; the tested register is the second byte;
    the branch displacement is the trailing REL8 field.
    """
    base = JBC_BASE_OPCODE if mnemonic == "JBC" else JBS_BASE_OPCODE
    reg = ops[0] if len(ops) >= 1 else None
    bit = ops[1] if len(ops) >= 2 else None
    target = ops[2] if len(ops) >= 3 else None

    bval, b_sym, _bs, _ba = _operand_byte(bit)
    if b_sym:
        raise ValueError(
            f"'{mnemonic}' tested bit number must be a literal 0..7, not a symbol"
        )
    if not 0 <= bval <= 7:
        raise ValueError(
            f"'{mnemonic}' tested bit number {bval} out of range 0..7"
        )
    out = bytearray([base | bval])

    relocation = reloc_symbol = None
    reloc_addend = 0

    # Tested register byte (may itself be a symbolic register name).
    rval, r_sym, r_symbol, r_add = _operand_byte(reg)
    if r_sym:
        relocation, reloc_symbol, reloc_addend = (len(out), 1), r_symbol, r_add
        out.append(0x00)
    else:
        _check_field_width(mnemonic, form, rval, 1)
        out.append(rval & 0xFF)

    # Trailing REL8 branch target. A symbolic target's relocation takes priority
    # (the register's own relocation, if any, was already recorded above; the
    # assembler model carries a single relocation per instruction, and the
    # branch target is the relocation of interest for a Jcc-style site).
    trel, tsym, tadd = _branch_target_field(out, target, 1, mnemonic)
    if trel is not None:
        if relocation is not None:
            raise ValueError(
                f"'{mnemonic}' cannot carry both a symbolic tested register and "
                f"a symbolic branch target in one instruction; resolve the "
                f"register via an .equ so only the branch target relocates"
            )
        relocation, reloc_symbol, reloc_addend = trel, tsym, tadd
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_djnz(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """DJNZ/DJNZW: opcode + counter-register byte + one REL8 displacement byte.

    Operand order is (counter, target). DJNZ decrements a byte counter, DJNZW a
    word counter; both branch while non-zero via a trailing REL8 displacement.
    """
    opcode = DJNZ_OPCODE if mnemonic == "DJNZ" else DJNZW_OPCODE
    out = bytearray([opcode])
    counter = ops[0] if len(ops) >= 1 else None
    target = ops[1] if len(ops) >= 2 else None

    relocation = reloc_symbol = None
    reloc_addend = 0

    cval, c_sym, c_symbol, c_add = _operand_byte(counter)
    if c_sym:
        relocation, reloc_symbol, reloc_addend = (len(out), 1), c_symbol, c_add
        out.append(0x00)
    else:
        _check_field_width(mnemonic, form, cval, 1)
        out.append(cval & 0xFF)

    trel, tsym, tadd = _branch_target_field(out, target, 1, mnemonic)
    if trel is not None:
        if relocation is not None:
            raise ValueError(
                f"'{mnemonic}' cannot carry both a symbolic counter register and "
                f"a symbolic branch target in one instruction; resolve the "
                f"counter via an .equ so only the branch target relocates"
            )
        relocation, reloc_symbol, reloc_addend = trel, tsym, tadd
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


def _encode_br_indirect(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """BR [reg]: opcode 0xE3 + indirect register selector byte (NO relocation).

    The branch target is computed at run time from the register, so there is no
    link-time relocation (Requirement 16.7). The operand is the indirect
    register; it is classified as INDIRECT (``[reg]``) by the parser, but a bare
    register operand is also accepted.
    """
    out = bytearray([BR_OPCODE])
    reg = ops[0] if ops else None
    rval, is_sym, _s, _a = _operand_byte(reg)
    if is_sym:
        raise ValueError(
            f"'{mnemonic}' indirect register must resolve to a register-file "
            f"address, not an unresolved symbol"
        )
    # Indirect selector byte: bit0 cleared (plain indirect, no auto-increment).
    out.append(rval & 0xFE)
    return EncodedInstruction(data=bytes(out), form=form, relocation=None)


def _encode_bmov(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """BMOV/BMOVI block move: opcode + ptr-pair reg + count/dest reg."""
    opcode = BMOV_OPCODE if mnemonic == "BMOV" else BMOVI_OPCODE
    return _encode_two_register(opcode, mnemonic, form, ops)


def _is_three_operand_alu(mnemonic: str, ops: list[Operand], form: OperandForm) -> bool:
    """True when an ALU-style mnemonic carries a three-operand (dest, src2, src1).

    The generic two-operand ALU form carries a source operand plus a single
    destination register; the three-operand form inserts a second source
    register. For an IMMEDIATE/DIRECT/INDIRECT source the three-operand form has
    exactly one more operand than the two-operand form (3 vs 2); for the INDEXED
    forms the displacement+register already occupy two operand slots, so the
    three-operand form has 4 operands (disp, reg, src2, dest) vs 3.
    """
    n = len(ops)
    # INDEXED forms carry (disp, reg, ...); detect by a set index_register.
    indexed = form in (OperandForm.INDEXED_SHORT, OperandForm.INDEXED_LONG)
    return (indexed and n >= 4) or (not indexed and n >= 3)


def _encode_three_operand_alu(mnemonic: str, form: OperandForm, ops: list[Operand]) -> EncodedInstruction:
    """Three-operand ALU: base opcode + source-mode bytes + two register bytes.

    Follows the `classify_operands` contract: ops[0] is the source operand that
    determines the Operand_Form (its addressing-mode bytes come first), and the
    remaining operands are appended in order as single register bytes. The
    80C196KB three-operand form therefore encodes as:

        opcode(form) | src1-mode-bytes | reg_b | reg_c

    selecting the low quartet by subtracting 0x20 from the two-operand base
    stored in INSTRUCTION_FORMS. For the INDEXED source forms the
    displacement+register already occupy ops[0]/ops[1], so the two trailing
    register bytes are ops[2]/ops[3].

    Byte-identity reference (firmware, assembler source order):
        ADD RW2A, RW42, #0x1800  ->  45 00 18 42 2A
    classify of the source `#0x1800` as IMMEDIATE yields the same byte layout
    `opcode | imm | reg | reg` once the operands are given in classifier order.
    A SYMBOL in the source-mode field records a relocation exactly as the generic
    IMMEDIATE/DIRECT/INDEXED paths do.
    """
    base_form = INSTRUCTION_FORMS[mnemonic][form]
    opcode = (base_form.base_opcode - 0x20) | ADDRESSING_MODE_BITS[form]
    out = bytearray([opcode])

    # ops[0] (+ ops[1] for INDEXED) form the source-mode bytes; the remaining
    # operands are the two trailing register bytes.
    if form in (OperandForm.INDEXED_SHORT, OperandForm.INDEXED_LONG):
        mem_ops = ops[0:2]
        trailing = ops[2:]
    else:
        mem_ops = ops[0:1]
        trailing = ops[1:]

    relocation, reloc_symbol, reloc_addend = _encode_memory_operand(
        out, form, mem_ops, mnemonic
    )
    for reg_op in trailing:
        rval, is_sym, sym, add = _operand_byte(reg_op)
        if is_sym and relocation is None:
            relocation, reloc_symbol, reloc_addend = (len(out), 1), sym, add
            out.append(0x00)
        else:
            _check_field_width(mnemonic, form, rval, 1)
            out.append(rval & 0xFF)
    return EncodedInstruction(
        data=bytes(out), form=form, relocation=relocation,
        symbol=reloc_symbol, addend=reloc_addend,
    )


# -----------------------------------------------------------------------------
# FAMILY_ENCODERS dispatch: mnemonic -> encoder(mnemonic, form, ops)
# -----------------------------------------------------------------------------
# A flat, extensible table consulted by `encode()` before INSTRUCTION_FORMS.
# Task 15.2 appends the branch/call/jump mnemonics (SJMP/SCALL/LJMP/LCALL, the
# conditional jumps, JBC/JBS, DJNZ/DJNZW, BR) here without touching `encode()`.
def _encode_idlpd(mnemonic, form, ops):
    key = ops[0]
    if key.kind is OperandKind.SYMBOL or not key.is_immediate or key.value is None or not 0 <= key.value <= 255:
        raise ValueError("IDLPD requires an explicit eight-bit immediate key #0..#255")
    return EncodedInstruction(data=bytes([0xF6, key.value]), form=form)


FAMILY_ENCODERS: dict[str, "callable"] = {"IDLPD": _encode_idlpd}

for _m in SINGLE_OPERAND_OPCODES:
    FAMILY_ENCODERS[_m] = _encode_single_operand
for _m in SHIFT_OPCODES:
    FAMILY_ENCODERS[_m] = _encode_shift
for _m in STORE_BASE_OPCODES:
    FAMILY_ENCODERS[_m] = _encode_store
for _m in PUSH_POP_BASE_OPCODES:
    FAMILY_ENCODERS[_m] = _encode_push_pop
for _m in FE_MULDIV_MNEMONICS:
    FAMILY_ENCODERS[_m] = _encode_fe_muldiv
FAMILY_ENCODERS["CMPL"] = _encode_cmpl
FAMILY_ENCODERS["BMOV"] = _encode_bmov
FAMILY_ENCODERS["BMOVI"] = _encode_bmov
# Branch / call / jump families (Task 15.2).
FAMILY_ENCODERS["SJMP"] = _encode_rel_jmp_call
FAMILY_ENCODERS["SCALL"] = _encode_rel_jmp_call
FAMILY_ENCODERS["LJMP"] = _encode_long_jmp_call
FAMILY_ENCODERS["LCALL"] = _encode_long_jmp_call
for _m in CONDITIONAL_JUMP_OPCODES:
    FAMILY_ENCODERS[_m] = _encode_conditional_jump
FAMILY_ENCODERS["JBC"] = _encode_bit_test_jump
FAMILY_ENCODERS["JBS"] = _encode_bit_test_jump
FAMILY_ENCODERS["DJNZ"] = _encode_djnz
FAMILY_ENCODERS["DJNZW"] = _encode_djnz
FAMILY_ENCODERS["BR"] = _encode_br_indirect
del _m


# --- module-load guard (Requirement 2.7) -------------------------------------
# Verify every canonical table is present, of the expected type, and non-empty.
# If any is absent or unloadable, raise an error identifying the missing table
# so no downstream code encodes instructions against a partial ISA.
_REQUIRED_TABLES = (
    ("MCS96_MNEMONICS", set),
    ("OPCODE_MAP", dict),
    ("ZERO_OPERAND_OPCODES", dict),
    ("INSTRUCTION_FORMS", dict),
)


def _verify_isa_tables() -> None:
    module_globals = globals()
    for name, expected_type in _REQUIRED_TABLES:
        if name not in module_globals:
            raise ISATableError(
                f"Canonical MCS-96 ISA table '{name}' is missing from mcs96_isa"
            )
        table = module_globals[name]
        if not isinstance(table, expected_type):
            raise ISATableError(
                f"Canonical MCS-96 ISA table '{name}' is unloadable: expected "
                f"{expected_type.__name__}, got {type(table).__name__}"
            )
        if not table:
            raise ISATableError(
                f"Canonical MCS-96 ISA table '{name}' is empty/unloadable"
            )


_verify_isa_tables()
