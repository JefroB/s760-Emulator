"""Import locally exported SLEIGH firmware source into the relocating toolchain.

Instruction comments supply physical placement and a test oracle only. Machine
bytes always come from mnemonic/operand text. The exported dialect has destination
first operands and explicit TABLE/LOOKUP long-index syntax; the regular assembler
keeps its existing source-first ALU syntax. No private firmware is bundled here.
"""
from __future__ import annotations

# Resolve repository packages for direct file invocation as well as python -m.
if not __package__:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))


from dataclasses import dataclass
from pathlib import Path
import json
import re

from compiler import mcs96_isa as isa
from compiler.mcs96_assembler import Assembler, ObjectModule, SectionData, Relocation, _reloc_kind_for
from compiler.mcs96_linker import Linker, SymbolTable


ANNOTATION = re.compile(r"\[([0-9a-fA-F]+):\s*((?:[0-9a-fA-F]{2}\s*)+)\]")
SFR_NAMES = (
    "ZRlo ZRhi AD_resultlo AD_resulthi HSI_timelo HSI_timehi HSI_status SBUF "
    "INT_MASK INT_PEND TIMER1lo TIMER1hi TIMER2lo TIMER2hi PORT0 PORT1 PORT2 "
    "SP_STAT INT_PEND1 INT_MASK1 WSR IOS0 IOS1 IOS2"
).split()
REGISTER_ALIASES = dict(zip(SFR_NAMES, range(len(SFR_NAMES))))
REGISTER_ALIASES.update(dict(zip(
    "ZR AD_result HSI_time HSI_SBUF INTERRUPT TIMER1 TIMER2 PORT01 PORT2_SPS INT1 WSR_IOS0 IOS12".split(),
    range(0, 24, 2),
)))
REGISTER_ALIASES.update(SP=0x18, SPR=0x18, SPlo=0x18, SPhi=0x19)


@dataclass(frozen=True)
class FirmwareInstruction:
    source: str
    line: int
    file_offset: int
    pc: int
    page: int
    mnemonic: str
    operands: str
    expected: bytes

    @property
    def site(self):
        return f"{self.source}:{self.line} @0x{self.file_offset:06X} {self.mnemonic} {self.operands}"


def read_instructions(path: Path) -> list[FirmwareInstruction]:
    records = []
    origin = offset = page = None
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        code, _, comment = line.partition(";")
        code = code.strip()
        if not code or code.endswith(":"):
            continue
        fields = code.split(None, 1)
        mnemonic, operands = fields[0], fields[1] if len(fields) > 1 else ""
        if mnemonic == ".org":
            origin = int(operands, 0)
        elif mnemonic == ".file_offset":
            offset = int(operands, 0)
        elif mnemonic == ".page":
            page = int(operands, 0)
        elif mnemonic == ".include":
            continue  # Exported register spellings are defined by SLEIGH above.
        else:
            annotation = ANNOTATION.search(comment)
            if annotation is None or None in (origin, offset, page):
                raise ValueError(f"{path}:{line_no}: missing export placement metadata")
            position = int(annotation[1], 16)
            records.append(FirmwareInstruction(
                str(path), line_no, position, (origin + position - offset) & 0xFFFF,
                page, mnemonic.upper(), operands, bytes.fromhex(annotation[2]),
            ))
    return records


def normalize_operands(mnemonic: str, operands: str) -> str:
    """Translate source syntax only; never consult annotated machine bytes."""
    def register(match):
        name = match[0]
        if name in REGISTER_ALIASES:
            return hex(REGISTER_ALIASES[name])
        reg = re.fullmatch(r"R[WL]?([0-9A-F]+)", name)
        if reg:
            return hex(int(reg[1], 16))
        label = re.fullmatch(r"loc_([0-9a-fA-F]+)", name)
        if label:
            return hex(int(label[1], 16) & 0xFFFF)
        return name
    text = re.sub(r"(?<![\w])[_A-Za-z][\w]*", register, operands)
    # The explicit long-index marker must survive even for small displacements.
    text = re.sub(r"([^,]+),\s*(?:TABLE|LOOKUP)\[([^]]+)\]", r"\1:16[\2]", text)
    parts = [part.strip() for part in isa._split_operands(text)]
    if mnemonic in isa.INSTRUCTION_FORMS or mnemonic in isa.FE_MULDIV_MNEMONICS:
        parts.reverse()  # dest, src2, mode -> mode, src2, dest
    # SLEIGH displays long relative targets outside 16 bits; the CPU wraps PC.
    if mnemonic in ("LCALL", "LJMP", "SCALL", "SJMP") or mnemonic in isa.CONDITIONAL_JUMP_OPCODES or mnemonic in ("JBC", "JBS", "DJNZ", "DJNZW"):
        try:
            parts[-1] = hex(int(parts[-1], 0) & 0xFFFF)
        except ValueError:
            pass
    return ", ".join(parts)


def encode_instruction(record: FirmwareInstruction) -> bytes:
    """Assemble and relocate a corpus instruction at its original runtime PC."""
    enc = Assembler().assemble_instruction(record.mnemonic, normalize_operands(record.mnemonic, record.operands),
                                           file=record.source, line=record.line)
    module = ObjectModule("corpus", sections={".text": SectionData(".text", bytearray(enc.data))})
    if enc.relocation:
        off, width = enc.relocation
        module.relocations.append(Relocation(".text", off, _reloc_kind_for(record.mnemonic, enc.form, width), enc.symbol or "", enc.addend))
    return Linker().apply_relocations(module, SymbolTable(), record.pc)


def load_exported_project(project: Path):
    """Return assembled modules and explicit physical layout for a local export.

    Opaque data blocks are retained as data. Every code span is independently
    assembled and relocated, with original page/PC/file placement. A gap, size
    change, missing source, or conflicting placement is a hard error.
    """
    from compiler.s760_os_build import LayoutSpec, Section
    raw = json.loads((project / "layout.json").read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("schema") != "s760_source_layout_v1":
        raise ValueError("unsupported exported layout schema")
    sizes = {"os_disk": 0x168000, "ic15_rom": 0x8000}
    if not isinstance(raw.get("target"), str) or raw["target"] not in sizes or raw.get("image_size") != sizes[raw["target"]]:
        raise ValueError("exported layout target/image_size mismatch")
    if not isinstance(raw.get("layout"), list) or not raw["layout"]:
        raise ValueError("exported layout must contain entries")
    layout = LayoutSpec(raw["target"], raw["image_size"], (0, 0xFFFF), 0)
    sources = {}
    modules = []
    for entry in raw["layout"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("source"), str):
            raise ValueError("exported layout entry requires source path")
        if entry.get("type") not in ("code", "data"):
            raise ValueError("exported layout entry requires code/data type")
        if any(type(entry.get(key)) is not int or entry[key] < 0 for key in ("file_offset", "length")):
            raise ValueError("exported layout entry requires nonnegative file_offset/length")
        offset, length = entry["file_offset"], entry["length"]
        if offset + length > layout.image_size:
            raise ValueError("exported layout entry exceeds image_size")
        name = f".{entry['type']}_{offset:06x}"
        source = (project / entry["source"]).resolve()
        if not source.is_relative_to(project.resolve()):
            raise ValueError(f"source escapes project: {source}")
        if entry["type"] == "data":
            data = source.read_bytes()
            if len(data) != length:
                raise ValueError(f"{source}: data length {len(data)} != {length}")
            layout.sections.append(Section(name, kind="header", file_offset=offset, size=length, header_bytes=data))
            continue
        if entry["type"] != "code":
            raise ValueError(f"unknown layout entry type: {entry['type']}")
        if source not in sources:
            sources[source] = read_instructions(source)
        records = [r for r in sources[source] if offset <= r.file_offset < offset + length]
        if not records or records[0].file_offset != offset:
            raise ValueError(f"{source}: no instruction at layout start 0x{offset:X}")
        body = [f".section {name}"]
        cursor = offset
        for record in records:
            if record.file_offset != cursor:
                raise ValueError(f"{record.site}: noncontiguous source, expected 0x{cursor:X}")
            text = normalize_operands(record.mnemonic, record.operands)
            enc = Assembler().assemble_instruction(record.mnemonic, text, file=record.source, line=record.line)
            cursor += len(enc.data)
            body.append(f"{record.mnemonic} {text}")
        if cursor != offset + length:
            raise ValueError(f"{source}: assembled span ends 0x{cursor:X}, expected 0x{offset + length:X}")
        module = Assembler(name).assemble_text("\n".join(body), str(source))
        module.sections.pop(".text", None)
        modules.append(module)
        bank = records[0].page + 1
        layout.windows[bank] = (0, 0xFFFF)
        layout.sections.append(Section(name, runtime_addr=records[0].pc, bank=bank, file_offset=offset, max_size=length))
    return modules, layout


def verify_export_aliases(project: Path, image: bytes) -> None:
    """Check overlapping routine views against the emitted physical owner.

    The original layout assigns one owner per byte; exported routines can also
    describe code owned by another routine. Re-assemble every view so a changed
    alias is diagnosed rather than silently ignored. Annotation BYTES are never
    consulted here.
    """
    for path in sorted((project / "src").glob("*.asm")):
        for record in read_instructions(path):
            actual = encode_instruction(record)
            if image[record.file_offset:record.file_offset + len(actual)] != actual:
                raise ValueError(f"{record.site}: conflicting source alias or layout omission")
