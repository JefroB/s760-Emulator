"""The shipped OS image must not carry startup qualification code or RAM."""

import json


def test_os_profile_excludes_probe_and_uses_real_irq_owners(os_next_firmware):
    image, symbols = os_next_firmware
    build_map = json.loads((image.parent / "fixture" / "build.map.json").read_text())
    metadata = json.loads((image.parent / "fixture" / "fixture.json").read_text())
    names = {row["name"] for row in build_map["sections"]}

    assert metadata["startup_self_test"] is False
    assert not any(name.startswith(".text.startup_test") for name in names)
    assert not any(name.startswith(".text.__s760_probe_") for name in names)
    assert not any(name.startswith(".bss.s760_irq_witness") for name in names)
    assert not any(name.startswith(".bss.checks") for name in names)
    assert "s760_irq_3" not in symbols
    assert "s760_irq_5" not in symbols
    assert "__s760_midi_rx_isr" in symbols
    assert "s760_test_foreground" not in symbols
    assert "initialized" not in symbols
    assert "zeroed" not in symbols


def test_os_near_data_starts_at_aligned_resident_code_end(os_next_firmware):
    image, _ = os_next_firmware
    fixture = image.parent / "fixture"
    build_map = json.loads((fixture / "build.map.json").read_text())
    metadata = json.loads((fixture / "fixture.json").read_text())
    resident_end = max(
        row["logical"] + row["initialized"]
        for row in build_map["sections"]
        if row["kind"] == "code" and 0x5100 <= row["logical"] < 0x6000
    )
    (near_start,) = (start for start, _ in metadata["data_regions"] if 0x5100 <= start < 0x8000)
    assert metadata["code_limit"] == near_start
    assert resident_end <= near_start <= resident_end + 15
    assert near_start < 0x5A00


def test_native_observer_accepts_production_symbols(os_next_firmware, tmp_path):
    from compiler.mcs96_board import DISK_START, LOAD_SIZE
    from compiler.s760_assembly_probe import HANDOFF_CONTEXT
    from compiler.s760_startup_probe import run_fixture

    image, symbols = os_next_firmware
    native = tmp_path / "native"
    observation = run_fixture(
        image, symbols, native,
        arrays={"os_boot_stage": 1, "os_frame_count": 1, "os_midi_dbg": 3},
        max_frames=1200,
    )
    assert observation["frames"] == 1200
    assert observation["handoff"] is True
    assert observation["handoff_context"] == HANDOFF_CONTEXT
    assert (native / "loaded.bin").read_bytes() == image.read_bytes()[DISK_START:DISK_START + LOAD_SIZE]
    assert observation["os_boot_stage"] == [4]
    assert observation["os_frame_count"][0] > 0
    assert observation["os_midi_dbg"][2] > 0
    assert observation["selectors"][4] == 0
    assert observation["vectors"][3] == symbols["s760_unhandled_irq"]
    assert observation["vectors"][5] == symbols["__s760_midi_rx_isr"]
