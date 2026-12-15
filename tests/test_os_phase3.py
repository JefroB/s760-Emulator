"""Phase 3 verification: live MIDI Note-On polyphony, smoothed CC74 cutoff & UI contrast."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]



def test_os_phase3_live_midi_synth_and_cc(tmp_path, os_next_firmware):
    from compiler.s760_assembly_probe import MAME, ROM
    from compiler.s760_startup_probe import run_fixture

    img_path, symbols = os_next_firmware

    assert img_path.is_file()
    assert img_path.stat().st_size == 1474560
    for sym in ("os_midi_rx_count", "os_active_voices", "os_part0_cutoff"):
        assert sym in symbols, f"missing Phase 3 symbol: {sym}"

    if not (MAME.is_file() and ROM.is_file()):
        return

    native_dir = tmp_path / "native-phase3"

    # Notes only sound from a loaded sample slot, so HD0 is required.
    hd0 = ROOT / "roms" / "FDD" / "L701_1.IMG"
    if not hd0.is_file():
        return
    scsi_media = {"HD0.img": hd0}

    run_fixture(
        img_path,
        symbols,
        native_dir,
        arrays={
            "os_boot_stage": 1,
            "os_last_error": 1,
            "os_midi_rx_count": 1,
            "os_active_voices": 1,
            "os_part0_cutoff": 1,
            "os_midi_dbg": 6,
            "os_ed_loaded": 1,
        },
        observer_extension=ROOT / "os" / "phase3_observer.lua",
        scsi_media=scsi_media,
        environment={
            "S760_IC4_MIDI_EXPERIMENT": "1",
            "S760_POINTING_DEVICE": "mouse",
            "S760_NATIVE_VALUE_ENCODER": "1",
        },
        max_frames=1200,
    )

    stats = json.loads((native_dir / "os-phase3.json").read_text())
    assert stats["stage"] == 4, stats
    assert stats["err"] == 0, stats
    assert stats["loaded"] >= 1, f"Expected a sample loaded from HD0 before MIDI: {stats}"
    assert stats["midi_rx"] >= 3, f"Expected >=3 MIDI messages received: {stats}"
    assert stats["voices"] == 2, f"Expected 2 active polyphonic voices: {stats}"
    assert stats["cutoff"] < 110, f"Expected CC74 smoothed cutoff < 110: {stats}"
    assert stats["crt_nonblack"] > 5000, stats
