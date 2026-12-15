"""The OS Next disk profile reuses the gaps in low resident RAM."""

import json

import pytest

from compiler.s760_startup_probe import check_data_regions


def test_os_next_packs_resident_code_and_allocates_low_near_data(os_next_firmware):
    image, _ = os_next_firmware
    fixture = image.parent / "fixture"
    build_map = json.loads((fixture / "build.map.json").read_text())
    metadata = json.loads((fixture / "fixture.json").read_text())
    sections = {row["name"]: row for row in build_map["sections"]}
    midi = sections[".text.os_midi_isr"]
    bsp = sections[".text.bsp_io"]
    bank_state = sections[".data.s760_bank_state"]
    midi_end = midi["physical"] + midi["initialized"]
    bsp_end = bsp["physical"] + bsp["initialized"]
    bank_end = bank_state["physical"] + bank_state["initialized"]
    stack = next(r for r in build_map["board"]["reservations"] if r["kind"] == "stack")

    assert midi_end <= bsp["physical"] < midi_end + bsp["alignment"]
    low_regions = [tuple(region) for region in metadata["data_regions"] if region[0] < 0x1000]
    assert low_regions == [(bsp_end, bank_state["physical"]), (bank_end, stack["physical"])]

    used = 0
    for start, end in low_regions:
        occupied = 0
        for row in build_map["sections"]:
            size = row["initialized"] + row["zero_fill"]
            address = row["physical"]
            if not size or address >= end or address + size <= start:
                continue
            assert row["kind"] in {"bss", "data"}, row["name"]
            assert row["logical"] == address
            assert start <= address and address + size <= end, row["name"]
            occupied += size
        assert occupied > 0
        used += occupied
    assert used >= 1000


def test_low_near_data_is_opt_in_and_excludes_the_stack():
    regions = [(0xA7B, 0xD00), (0xE82, 0x1000), (0x2F80, 0x4000)]
    check_data_regions(regions, bank_code_capacity=0xF00, allow_low_data=True)
    with pytest.raises(ValueError, match=r"invalid C\+\+ data regions"):
        check_data_regions(regions, bank_code_capacity=0xF00)
    with pytest.raises(ValueError, match=r"invalid C\+\+ data regions"):
        check_data_regions([(0xE82, 0x1001)], bank_code_capacity=0xF00, allow_low_data=True)
