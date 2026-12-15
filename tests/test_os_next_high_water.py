"""Stack and bank-frame measurement for the production OS Next image."""

import json
from pathlib import Path

import pytest

from compiler.s760_high_water import summarize_high_water


ROOT = Path(__file__).resolve().parents[1]


def _combined_observer(tmp_path, flow):
    high_water = (ROOT / "os" / "high_water_observer.lua").read_text()
    journey = (ROOT / "os" / f"{flow}_observer.lua").read_text()
    assert high_water.count("function peripheral_finish()") == 1
    assert journey.count("function peripheral_finish()") == 1
    combined = tmp_path / f"high-water-{flow}.lua"
    combined.write_text(
        high_water.replace("function peripheral_finish()", "function high_water_finish()")
        + "\n" + journey.replace("function peripheral_finish()",
                                 "function peripheral_finish()\n    high_water_finish()"),
        encoding="utf-8",
    )
    return combined


def test_high_water_summary_counts_stack_and_bank_frames():
    observation = {
        "armed": True, "stack_floor": 0x1000, "stack_top": 0x2000,
        "armed_sp": 0x1E00, "min_sp": 0x1C00,
        "min_stack_write": 0x1BFE, "first_changed_stack_byte": 0x1BFE,
        "bank_base": 0x0D02, "bank_end": 0x0E82,
        "bank_cursor_peak": 0x0D4A, "bank_frames_touched": 3,
        "stack_guard_hit": False, "irq_depth_peak": 2,
    }

    result = summarize_high_water(observation)

    assert result["stack_used_bytes"] == 0x402
    assert result["bank_peak_frames"] == 3
    assert result["bank_used_bytes"] == 72
    assert result["stack_guard_hit"] is False
    assert result["irq_depth_peak"] == 2


@pytest.mark.parametrize("change", [
    {"armed": False},
    {"min_stack_write": 0x0FFE},
    {"bank_cursor_peak": 0x0E84},
    {"bank_cursor_peak": 0x0D03},
])
def test_high_water_summary_rejects_invalid_measurement(change):
    observation = {
        "armed": True, "stack_floor": 0x1000, "stack_top": 0x2000,
        "armed_sp": 0x1E00, "min_sp": 0x1C00,
        "min_stack_write": 0x1BFE, "first_changed_stack_byte": 0x1BFE,
        "bank_base": 0x0D02, "bank_end": 0x0E82,
        "bank_cursor_peak": 0x0D4A, "bank_frames_touched": 3,
        "stack_guard_hit": False,
    }
    observation.update(change)

    with pytest.raises(ValueError):
        summarize_high_water(observation)


def test_high_water_summary_flags_guard_crossing_even_if_tap_misses_flag():
    observation = {
        "armed": True, "stack_floor": 0x1000, "stack_top": 0x2000,
        "armed_sp": 0x1E00, "min_sp": 0x1106,
        "min_stack_write": 0x1106, "first_changed_stack_byte": 0x1106,
        "bank_base": 0x0D02, "bank_end": 0x0E82,
        "bank_cursor_peak": 0x0D1A, "bank_frames_touched": 1,
        "stack_guard_hit": False,
    }

    assert summarize_high_water(observation)["stack_guard_hit"] is True


def test_high_water_summary_accepts_irq_fixture_without_banking():
    observation = {
        "armed": True, "stack_floor": 0x1000, "stack_top": 0x2000,
        "armed_sp": 0x1F00, "min_sp": 0x1B00,
        "min_stack_write": 0x1AFC, "first_changed_stack_byte": 0x1AFC,
        "bank_base": 0, "bank_end": 0, "bank_cursor_peak": 0,
        "bank_frames_touched": 0, "irq_depth_peak": 2, "stack_guard_hit": False,
    }

    result = summarize_high_water(observation)

    assert result["stack_used_bytes"] == 0x504
    assert result["bank_capacity_frames"] == 0
    assert result["irq_depth_peak"] == 2


def test_native_os_next_high_water_observer(tmp_path, os_next_firmware):
    from compiler.s760_startup_probe import run_fixture

    image, symbols = os_next_firmware
    native = tmp_path / "native-high-water"
    run_fixture(
        image, symbols, native,
        arrays={name: 1 for name in (
            "os_boot_stage", "s760_irq_depth", "__s760_bank_cursor",
            "__s760_bank_frames", "__s760_bank_end"
        )},
        observer_extension=ROOT / "os" / "high_water_observer.lua",
        max_frames=1200,
    )
    raw = json.loads((native / "os-high-water.json").read_text())
    result = summarize_high_water(raw)

    assert raw["boot_stage"] == 4
    assert result["stack_used_bytes"] > 0
    assert result["stack_used_bytes"] < 0x1000
    assert result["bank_peak_frames"] <= 16
    assert result["stack_guard_hit"] is False


def test_native_disk_load_and_dsp_high_water(tmp_path, os_next_firmware):
    """Measure the existing real Roland sample load and auto-slice journey."""
    from compiler.s760_startup_probe import run_fixture

    hd0 = ROOT / "roms" / "FDD" / "L701_1.IMG"
    if not hd0.is_file():
        pytest.skip("Roland sample disk fixture is unavailable")
    image, symbols = os_next_firmware
    combined = _combined_observer(tmp_path, "phase4")
    native = tmp_path / "native-disk-dsp"
    run_fixture(
        image, symbols, native,
        arrays={
            "os_boot_stage": 1, "os_last_error": 1, "os_active_screen": 1,
            "os_frame_count": 2, "os_ed_loaded": 1, "os_ed_peak": 1,
            "os_ed_slices": 1, "__s760_bank_cursor": 1,
            "__s760_bank_frames": 1, "__s760_bank_end": 1, "s760_irq_depth": 1,
        },
        observer_extension=combined,
        scsi_media={"HD0.img": hd0},
        environment={"S760_POINTING_DEVICE": "mouse", "S760_NATIVE_VALUE_ENCODER": "1"},
        max_frames=4800,
    )
    phase = json.loads((native / "os-phase4.json").read_text())
    raw = json.loads((native / "os-high-water.json").read_text())
    result = summarize_high_water(raw)

    assert phase["stage"] == 4 and phase["err"] == 0
    assert phase["loaded"] >= 1 and phase["slices"] >= 1
    assert result["stack_used_bytes"] > 0
    assert result["stack_guard_hit"] is False
    assert result["bank_peak_frames"] <= result["bank_capacity_frames"]


def test_native_record_and_scsi_save_high_water(tmp_path, os_next_firmware):
    """Measure ADC recording and SCSI writeback using the existing Phase 5 journey."""
    from compiler.s760_startup_probe import run_fixture
    from tests.test_os_phase5 import _make_blank_roland_scsi_hdd

    image, symbols = os_next_firmware
    tb_root = tmp_path / "bluescsi"
    hd10 = tb_root / "HD10"
    hd10.mkdir(parents=True)
    _make_blank_roland_scsi_hdd(hd10 / "REC_DISK.img")
    native = tmp_path / "native-record-save"
    run_fixture(
        image, symbols, native,
        arrays={
            "os_boot_stage": 1, "os_last_error": 1, "os_active_screen": 1,
            "os_frame_count": 2, "os_ed_loaded": 1, "os_rec_count": 1,
            "os_save_count": 1, "os_io_err": 1, "os_storage_items": 1,
            "__s760_bank_cursor": 1, "__s760_bank_frames": 1,
            "__s760_bank_end": 1, "s760_irq_depth": 1,
        },
        observer_extension=_combined_observer(tmp_path, "phase5"),
        environment={
            "S760_POINTING_DEVICE": "mouse", "S760_NATIVE_VALUE_ENCODER": "1",
            "S760_NATIVE_ADC": "1", "S760_NATIVE_WAVE_MONITOR": "1",
            "S760_TOOLBOX_IMAGE_ROOT": str(tb_root), "S760_COLLECTIONS_TEST_PROFILE": "1",
        },
        max_frames=6000,
    )
    phase = json.loads((native / "os-phase5.json").read_text())
    result = summarize_high_water(json.loads((native / "os-high-water.json").read_text()))

    assert phase["stage"] == 4 and phase["err"] == 0
    assert phase["rec"] == 1 and phase["save"] == 1
    assert result["stack_used_bytes"] > 0
    assert result["stack_guard_hit"] is False
    assert result["bank_peak_frames"] <= result["bank_capacity_frames"]


def _gap_with_high_water(symbols, steps):
    from tests.test_e2e_os_next_gap_closure import _gap_lua

    prefix = (
        "local m=manager.machine; local cpu=m.devices[':maincpu']; "
        "local p=cpu.spaces['program']; local r=cpu.spaces['register'];\n"
        "local s={"
        + ",".join(f"{name}={symbols[name]}" for name in (
            "os_boot_stage", "s760_irq_depth", "__s760_bank_cursor",
            "__s760_bank_frames", "__s760_bank_end"))
        + "}\n"
        + (ROOT / "os" / "high_water_observer.lua").read_text()
    )
    journey = _gap_lua(symbols, steps)
    assert journey.count("f:close(); m:exit();") == 1
    return prefix + journey.replace("f:close(); m:exit();", "f:close(); peripheral_finish(); m:exit();")


def test_native_akai_cd_import_and_sysex_high_water(tmp_path, os_next_firmware):
    from tests.e2e_harness import run_mame_lua_journey
    from tests.test_e2e_os_next_gap_closure import _build_akai_s1000_test_iso

    image, symbols = os_next_firmware
    cd_root = tmp_path / "bluescsi" / "CD20"
    _build_akai_s1000_test_iso(cd_root / "01_AKAI_PRG.iso")
    cd_steps = """
    {'click_load', 10, 6, 1}, {'rec', 'mounted'},
    {'click', 35, 21, 1}, {'click', 29, 21, 1},
    {'click_load', 10, 6, 1}, {'rec', 'prg_loaded'},
    """
    cd = run_mame_lua_journey(
        tmp_path, "high-water-cd", image, _gap_with_high_water(symbols, cd_steps), 80,
        extra_env={
            "S760_F00A": "00", "S760_POINTING_DEVICE": "mouse",
            "S760_TOOLBOX_IMAGE_ROOT": str(cd_root.parent),
            "S760_COLLECTIONS_TEST_PROFILE": "1",
        },
    )
    cd_raw = json.loads((tmp_path / "high-water-cd" / "os-high-water.json").read_text())
    cd_peak = summarize_high_water(cd_raw)
    assert cd["mounted"]["items"] == 9
    assert cd["prg_loaded"]["loaded"] == 2
    assert cd_peak["stack_guard_hit"] is False

    sysex_steps = """
    {'click', 18, 24, 1}, {'click', 22, 15, 1},
    {'click', 13, 24, 1}, {'click', 6, 22, 1},
    {'rec', 'sysex_tx'},
    """
    sysex = run_mame_lua_journey(
        tmp_path, "high-water-sysex", image, _gap_with_high_water(symbols, sysex_steps), 55,
        extra_env={
            "S760_F00A": "00", "S760_POINTING_DEVICE": "mouse",
            "S760_IC4_MIDI_EXPERIMENT": "1",
        },
    )
    sysex_raw = json.loads((tmp_path / "high-water-sysex" / "os-high-water.json").read_text())
    sysex_peak = summarize_high_water(sysex_raw)
    assert sysex["sysex_tx"]["scr"] == 5
    assert "SysEx Dump" in sysex["sysex_tx"]["status"]
    assert sysex_peak["stack_guard_hit"] is False


def test_native_nested_irq_high_water(tmp_path, os_next_firmware):
    from compiler.s760_startup_probe import assert_startup, build_fixture, run_fixture

    production_image, _ = os_next_firmware
    runtime = production_image.parent / "rt"
    image, symbols = build_fixture(tmp_path / "irq-fixture", runtime, mode="irq")
    native = tmp_path / "native-nested-irq"
    observation = run_fixture(
        image, symbols, native,
        observer_extension=ROOT / "os" / "high_water_observer.lua",
    )
    assert_startup(observation, image, native, mode="irq")
    raw = json.loads((native / "os-high-water.json").read_text())
    peak = summarize_high_water(raw)

    assert peak["irq_depth_peak"] >= 2
    assert peak["stack_used_bytes"] > 0
    assert peak["stack_guard_hit"] is False
