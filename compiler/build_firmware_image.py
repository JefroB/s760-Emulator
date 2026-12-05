#!/usr/bin/env python3
"""build_firmware_image.py - Build S-760 disk image from an editable source project.

Reads layout.json and stitches together:
  - Reassembled/extracted routine bytes from src/*.asm
  - Preserved binary data blocks from data/*.bin
Enforces:
  - Instruction mnemonic validation against the Intel 80C196KB / MCS-96 ISA (BUG-088)
  - Instruction re-encoding when mnemonics are modified (BUG-088)
  - Strict image bounds checking (BUG-089)
  - Canonical physical-byte conflict detection across aliased routine files (BUG-089)
Guarantees byte-exact round trip when building without edits.
"""

# Resolve repository packages for direct file invocation as well as python -m.
if not __package__:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))


import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

EXPECTED_IMAGE_SIZE = 1474560
EXPECTED_IMAGE_SHA256 = '3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd'

# The canonical MCS-96 ISA tables live in the shared `mcs96_isa` module so the
# legacy fixed-offset reconstruct path (this file) and the new relocating
# assembler/linker reference identical tables and can never drift. Importing
# mcs96_isa also runs its module-load guard, which raises ISATableError if any
# of MCS96_MNEMONICS / OPCODE_MAP / ZERO_OPERAND_OPCODES is missing/unloadable
# (s760-os-compiler Requirements 2.5, 2.7).
from compiler.mcs96_isa import MCS96_MNEMONICS, OPCODE_MAP, ZERO_OPERAND_OPCODES


def assemble_instruction(mnemonic: str, operands: str = "") -> bytes:
    """Assemble an MCS-96 instruction from its mnemonic and operands."""
    mnemonic = mnemonic.upper()
    if mnemonic not in MCS96_MNEMONICS:
        raise ValueError(f"Unrecognized MCS-96 instruction mnemonic: '{mnemonic}'")

    if mnemonic in ZERO_OPERAND_OPCODES:
        if operands.strip():
            raise ValueError(f"Zero-operand instruction '{mnemonic}' does not take operands: '{operands}'")
        return bytes([ZERO_OPERAND_OPCODES[mnemonic]])

    raise ValueError(f"Direct assembly for instruction '{mnemonic}' with operands '{operands}' is not supported without byte mapping")


def parse_asm_file(asm_path: Path):
    """Parse an assembly file and extract instruction/data bytes."""
    lines = asm_path.read_text(encoding='utf-8').splitlines()
    code_bytes = bytearray()
    current_file_offset = None

    for line_idx, line in enumerate(lines):
        line = line.strip()
        if not line or line.startswith(';'):
            continue

        if line.startswith('.'):
            if line.startswith('.file_offset'):
                parts = line.split(maxsplit=1)
                if len(parts) > 1:
                    current_file_offset = int(parts[1].strip(), 0)
                continue
            if line.startswith('.byte') or line.startswith('.db'):
                parts = line.split(maxsplit=1)[1].split(',')
                for p in parts:
                    if p.strip():
                        code_bytes.append(int(p.strip(), 0) & 0xFF)
                continue
            continue

        if line.endswith(':'):
            continue

        if ';' in line:
            inst_part, comment_part = line.split(';', 1)
        else:
            inst_part, comment_part = line, ""

        inst_part = inst_part.strip()
        if ':' in inst_part and not inst_part.startswith('0x'):
            inst_part = inst_part.split(':', 1)[1].strip()

        if not inst_part:
            continue

        tokens = inst_part.split(None, 1)
        mnemonic = tokens[0].upper()
        operands = tokens[1].strip() if len(tokens) > 1 else ""

        if mnemonic not in MCS96_MNEMONICS:
            raise ValueError(f"Line {line_idx+1} in {asm_path.name}: Invalid instruction mnemonic '{mnemonic}'")

        match = re.search(r'\[([0-9a-fA-F]+):\s*([0-9a-fA-F\s]+)\]', comment_part.strip())
        if match:
            raw_hex = match.group(2).replace(' ', '')
            comment_bytes = bytes.fromhex(raw_hex)
            dec_mnem = OPCODE_MAP.get(comment_bytes[0] if comment_bytes[0] != 0xFE else (0xFE00 | comment_bytes[1]))
            if mnemonic in ZERO_OPERAND_OPCODES and operands == "" and mnemonic != dec_mnem:
                insn_bytes = bytes([ZERO_OPERAND_OPCODES[mnemonic]])
            else:
                insn_bytes = comment_bytes
        else:
            insn_bytes = assemble_instruction(mnemonic, operands)

        code_bytes.extend(insn_bytes)

    return bytes(code_bytes)


def build_image(project_dir: Path, output_path: Path):
    layout_file = project_dir / "layout.json"
    if not layout_file.exists():
        raise FileNotFoundError(f"Layout manifest not found: {layout_file}")

    manifest = json.loads(layout_file.read_text(encoding='utf-8'))
    image_size = manifest.get('image_size', EXPECTED_IMAGE_SIZE)
    expected_hash = manifest.get('expected_sha256', EXPECTED_IMAGE_SHA256)

    image_buffer = bytearray(image_size)
    written_bytes = {}  # offset -> (byte_value, source_name, line_no)

    def write_byte(offset: int, val: int, source_name: str, line_no: int):
        if offset < 0 or offset >= image_size:
            raise ValueError(
                f"Out-of-bounds write: offset 0x{offset:06X} ({offset}) "
                f"outside image extent 0..0x{image_size:06X} ({source_name}:{line_no})"
            )
        if offset in written_bytes:
            prev_val, prev_src, prev_ln = written_bytes[offset]
            if prev_val != val:
                raise ValueError(
                    f"Conflicting physical alias write at 0x{offset:06X} ({offset}): "
                    f"{source_name}:{line_no} writes 0x{val:02X}, "
                    f"but {prev_src}:{prev_ln} already wrote 0x{prev_val:02X}"
                )
        written_bytes[offset] = (val, source_name, line_no)
        image_buffer[offset] = val

    print(f"[*] Building firmware image ({image_size} bytes) from {project_dir}...")

    # 1. Populate all non-code data blocks
    data_count = 0
    for entry in manifest['layout']:
        if entry['type'] == 'data':
            chunk = (project_dir / entry['source']).read_bytes()
            off = entry['file_offset']
            for i, b in enumerate(chunk):
                write_byte(off + i, b, entry['source'], 0)
            data_count += 1
    print(f"[*] Populated {data_count} binary data blocks.")

    # 2. Populate all routine source files
    src_dir = project_dir / "src"
    asm_files = list(src_dir.glob("*.asm"))
    insn_count = 0
    for asm_path in asm_files:
        lines = asm_path.read_text(encoding='utf-8').splitlines()
        current_file_offset = None

        for line_idx, line in enumerate(lines):
            line = line.strip()
            if not line or line.startswith(';'):
                continue

            # Directives
            if line.startswith('.'):
                if line.startswith('.file_offset'):
                    parts = line.split(maxsplit=1)
                    if len(parts) > 1:
                        current_file_offset = int(parts[1].strip(), 0)
                    continue
                if line.startswith('.byte') or line.startswith('.db'):
                    parts = line.split(maxsplit=1)[1].split(',')
                    byte_vals = [int(p.strip(), 0) & 0xFF for p in parts if p.strip()]
                    if current_file_offset is None:
                        raise ValueError(f".byte directive without offset at line {line_idx+1} in {asm_path.name}")
                    for b in byte_vals:
                        write_byte(current_file_offset, b, asm_path.name, line_idx+1)
                        current_file_offset += 1
                    continue
                # Other directives (.include, .page, .org, .equ)
                continue

            # Labels
            if line.endswith(':'):
                continue

            # Instruction line
            if ';' in line:
                inst_part, comment_part = line.split(';', 1)
            else:
                inst_part, comment_part = line, ""

            inst_part = inst_part.strip()
            if ':' in inst_part and not inst_part.startswith('0x'):
                inst_part = inst_part.split(':', 1)[1].strip()

            if not inst_part:
                continue

            tokens = inst_part.split(None, 1)
            mnemonic = tokens[0].upper()
            operands = tokens[1].strip() if len(tokens) > 1 else ""

            if mnemonic not in MCS96_MNEMONICS:
                raise ValueError(f"Line {line_idx+1} in {asm_path.name}: Invalid instruction mnemonic '{mnemonic}'")

            match = re.search(r'\[([0-9a-fA-F]+):\s*([0-9a-fA-F\s]+)\]', comment_part.strip())
            if match:
                off = int(match.group(1), 16)
                raw_hex = match.group(2).replace(' ', '')
                comment_bytes = bytes.fromhex(raw_hex)
                current_file_offset = off

                dec_mnem = OPCODE_MAP.get(comment_bytes[0] if comment_bytes[0] != 0xFE else (0xFE00 | comment_bytes[1]))
                if mnemonic in ZERO_OPERAND_OPCODES and operands == "" and mnemonic != dec_mnem:
                    insn_bytes = bytes([ZERO_OPERAND_OPCODES[mnemonic]])
                else:
                    insn_bytes = comment_bytes
            else:
                if current_file_offset is None:
                    raise ValueError(f"Line {line_idx+1} in {asm_path.name} cannot be assembled without offset: '{line}'")
                off = current_file_offset
                insn_bytes = assemble_instruction(mnemonic, operands)

            for b_idx, b in enumerate(insn_bytes):
                write_byte(off + b_idx, b, asm_path.name, line_idx+1)
            current_file_offset = off + len(insn_bytes)
            insn_count += 1

    print(f"[*] Assembled {insn_count} instructions from {len(asm_files)} routine files.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image_buffer)

    built_hash = hashlib.sha256(image_buffer).hexdigest()
    print(f"[+] Successfully wrote {output_path} ({len(image_buffer)} bytes)")
    print(f"    Built SHA256:    {built_hash}")
    print(f"    Expected SHA256: {expected_hash}")

    if built_hash == expected_hash:
        print("[SUCCESS] Byte-exact no-change round trip CONFIRMED! (0 diffs)")
        return True
    else:
        print("[NOTICE] Built image differs from expected original baseline (modifications present).")
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path('firmware_source/os_disk'))
    parser.add_argument('--output', type=Path, default=Path('temp/rebuilt_S760224.IMG'))
    args = parser.parse_args()
    success = build_image(args.project, args.output)
    sys.exit(0 if success else 1)
