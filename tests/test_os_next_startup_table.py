"""OS Next crt0 table size and equivalence (task #449).

Builds the OS Next image, then decodes the crt0 copy/zero table straight from
the image bytes. A Python model of crt0 runs both the emitted table and the
original per-section rows against the image's load bytes. Both must produce
the same RAM, byte for byte.
"""
import importlib.util
import json
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "temp" / "work" / "startup-449" / "test-build"
VECTOR_BYTES = 15 * 2


def _load_build_os():
    spec = importlib.util.spec_from_file_location("s760_os_next_build_449", ROOT / "os" / "build_os.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def build():
    from compiler.s760_compile import DEFAULT_TOOLS
    if not (DEFAULT_TOOLS / "mcs96-llc.exe").is_file():
        pytest.skip("identified MCS96 compiler tools required")
    image, symbols = _load_build_os().build_os_image(OUT, optimization="O2")
    fixture = OUT / "fixture"
    build_map = json.loads((fixture / "build.map.json").read_text())
    meta = json.loads((fixture / "fixture.json").read_text())
    return Path(image).read_bytes(), symbols, build_map, meta


def _section(build_map, name):
    (row,) = [s for s in build_map["sections"] if s["name"] == name]
    return row


def _image_bytes_by_logical(raw, build_map):
    """Logical run-context address -> image byte, for initialized data."""
    memory = {}
    for s in build_map["sections"]:
        if s["kind"] != "data" or s["context"] != "run" or s["file_offset"] is None:
            continue
        for i in range(s["initialized"]):
            memory[s["logical"] + i] = raw[s["file_offset"] + i]
    return memory


def _run_crt0(copies, zeros, source):
    ram = {}
    for load, run, size in copies:
        for i in range(size):
            ram[run + i] = source[load + i]
    for run, size in zeros:
        for i in range(size):
            ram[run + i] = 0
    return ram


def test_startup_table_rows_fit_in_200_bytes(build):
    _, _, build_map, _ = build
    table = _section(build_map, ".rodata.s760_startup")
    assert table["initialized"] - VECTOR_BYTES <= 200, table["initialized"]


def test_emitted_table_leaves_same_ram_as_per_section_rows(build):
    raw, symbols, build_map, meta = build
    table = _section(build_map, ".rodata.s760_startup")
    blob = raw[table["file_offset"]:table["file_offset"] + table["initialized"]]
    n_copy, n_zero = len(meta["startup_copies"]), len(meta["startup_zeros"])
    assert table["initialized"] == 6 * n_copy + 4 * n_zero + VECTOR_BYTES
    assert symbols["s760_copy_table"] == table["logical"]
    assert symbols["s760_zero_table"] == table["logical"] + 6 * n_copy

    emitted_copies = [struct.unpack_from("<3H", blob, 6 * i) for i in range(n_copy)]
    emitted_zeros = [struct.unpack_from("<2H", blob, 6 * n_copy + 4 * i) for i in range(n_zero)]
    assert all(0 < size <= 0xFFFF for *_, size in emitted_copies + emitted_zeros)

    original_copies = [(symbols[l], symbols[r], n) for l, r, n in meta["copies"]]
    original_zeros = [(symbols[r], n) for r, n in meta["zeros"]]
    source = _image_bytes_by_logical(raw, build_map)

    assert _run_crt0(emitted_copies, emitted_zeros, source) == _run_crt0(original_copies, original_zeros, source)
    # Each pass writes exactly the original bytes: a later pass must not
    # hide an extra write (for example, a copy row one byte too long).
    assert _run_crt0(emitted_copies, [], source).keys() == _run_crt0(original_copies, [], source).keys()
    assert _run_crt0([], emitted_zeros, source).keys() == _run_crt0([], original_zeros, source).keys()


def test_freed_load_space_extends_near_data(build):
    _, _, build_map, _ = build
    loads = [s for s in build_map["sections"] if s["name"].startswith(".load.s760_")]
    table = _section(build_map, ".rodata.s760_startup")
    load_start = min(s["logical"] for s in loads + [table])
    load_end = max(s["logical"] + s["initialized"] for s in loads + [table])
    # Before #449 the load window started at 0x93C0.
    assert load_start >= 0x93C0 + 3000, hex(load_start)
    assert load_end <= 0xBFE0
    # Data region 3 now reaches the new load start: no run section above it.
    for s in build_map["sections"]:
        if s["context"] == "run" and s["kind"] == "data" and 0x8000 <= s["logical"] < load_start:
            assert s["logical"] + s["initialized"] + s["zero_fill"] <= load_start, s["name"]
