"""Check compiler classification and the linked OS Next startup layout."""

import json

import pytest

from compiler.mcs96_assembler import Assembler
from compiler.s760_compile import DEFAULT_TOOLS, compile_source
from compiler.s760_startup import initialization_sections


def test_const_objects_and_literals_stay_initialized(tmp_path):
    if not (DEFAULT_TOOLS / "mcs96-llc.exe").is_file():
        pytest.skip("identified MCS96 compiler tools required")
    source = tmp_path / "data.c"
    source.write_text(
        """
const unsigned short table[] = {0x1234, 0xabcd};
const unsigned short named_table[] __asm__("panel_table") = {0x55aa};
const unsigned short zero_table[2] = {0};
unsigned short writable = 7;
unsigned short named_writable __asm__("panel_control") = 8;
unsigned short zeroed;
char writable_text[] = "writable";
const unsigned short *mutable_pointer = table;
const unsigned short *const fixed_pointer = table + 1;
unsigned short increment(void) { return ++writable; }
unsigned short (*choose(void))(void) { return increment; }
const char *label(void) { return "in place"; }
""",
        encoding="utf-8",
    )
    module = compile_source(source, tmp_path / "compile").module

    assert module.sections[".rodata.table"].data == bytes.fromhex("3412cdab")
    # An all-zero initializer already has no load image to duplicate.
    assert module.sections[".bss.zero_table"].zero_fill_size == 4
    assert any(s.name.startswith(".rodata.") and s.data == b"in place\0" for s in module.sections.values())
    assert module.symbols["writable"].section == ".data.writable"
    assert module.symbols["zeroed"].section == ".bss.zeroed"
    assert module.sections[".data.writable_text"].data == b"writable\0"
    assert module.symbols["mutable_pointer"].section == ".data.mutable_pointer"
    assert any(r.section == ".rodata.fixed_pointer" for r in module.relocations)
    assert any(r.section == ".data.funcptr.choose" and r.kind.name == "FUNC16" for r in module.relocations)
    assert any(name.startswith(".s760.abi.") for name in module.sections)
    assert module.sections[".rodata.panel_table"].data == bytes.fromhex("aa55")
    assert module.symbols["panel_control"].section == ".data.panel_control"


@pytest.mark.parametrize("name", [".rodata", ".rodata.labels"])
def test_startup_preserves_read_only_section_relocations(name):
    module = Assembler().assemble_text(
        f".section {name},kind=data,align=2\n.word text\n"
        "text: .asciz \"label\"\n"
        ".section .data.ptr,kind=data,align=2\n.word text\n"
    )
    original_bytes = bytes(module.sections[name].data)
    original_reloc = next(r for r in module.relocations if r.section == name)

    copies, zeros = initialization_sections([module], rodata_in_place=True)

    assert module.sections[name].data == original_bytes
    assert original_reloc in module.relocations
    [(load, run, size)] = copies
    assert size == 2 and not zeros
    assert module.symbols[run].section == ".data.ptr"
    assert any(r.section == module.symbols[load].section for r in module.relocations)


def test_os_next_reads_constants_at_their_loaded_addresses(os_next_firmware):
    image, symbols = os_next_firmware
    fixture = image.parent / "fixture"
    manifest = json.loads((fixture / "build.map.json").read_text(encoding="utf-8"))
    metadata = json.loads((fixture / "fixture.json").read_text(encoding="utf-8"))
    sections = {section["name"]: section for section in manifest["sections"]}
    raw = image.read_bytes()
    assert sections[".rodata.font5x7"]["initialized"] == 665
    assert sections[".rodata.lcd_glyphs"]["initialized"] == 364
    rodata = [s for name, s in sections.items() if name.startswith(".rodata.") and name != ".rodata.s760_startup"]
    assert sum(s["initialized"] for s in rodata) >= 5000
    # Resolve a linked pointer from the const screen-name table back to its
    # string bytes through the operand-data address map.
    names_offset = sections[".rodata.screen_names"]["file_offset"]
    browser_addr = int.from_bytes(raw[names_offset:names_offset + 2], "little")
    (browser,) = [section for section in rodata if section["logical"] == browser_addr]
    assert raw[browser["file_offset"]:browser["file_offset"] + browser["initialized"]] == b"BROWSER\0"

    startup_writes = [(symbols[run], size) for _, run, size in metadata["startup_copies"]]
    startup_writes += [(symbols[run], size) for run, size in metadata["startup_zeros"]]
    for section in rodata:
        start = section["logical"]
        end = start + section["initialized"]
        assert section["load_physical"] == section["physical"]
        assert section["zero_fill"] == 0
        assert 0xA100 <= start < end <= 0xBFE0
        assert all(end <= run or run + size <= start for run, size in startup_writes), section["name"]

    assert any(symbols[run] == symbols["os_ui_status_offset"] for _, run, _ in metadata["copies"])
    assert any(symbols[run] == symbols["os_boot_stage"] for run, _ in metadata["zeros"])
