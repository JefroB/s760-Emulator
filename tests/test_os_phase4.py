"""Phase 4 verification: Append real Roland sample -> Waveform overview -> Auto-Slice -> Sample Edit UI."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]



def test_os_phase4_waveform_and_auto_slice(tmp_path, os_next_firmware):
    from compiler.s760_assembly_probe import MAME, ROM
    from compiler.s760_startup_probe import run_fixture

    img_path, symbols = os_next_firmware

    assert img_path.is_file()
    assert img_path.stat().st_size == 1474560
    for sym in ("os_ed_peak", "os_ed_slices", "os_ed_loaded"):
        assert sym in symbols, f"missing Phase 4 symbol: {sym}"

    hd0 = ROOT / "roms" / "FDD" / "L701_1.IMG"
    if not (MAME.is_file() and ROM.is_file() and hd0.is_file()):
        return

    native_dir = tmp_path / "native-phase4"

    run_fixture(
        img_path,
        symbols,
        native_dir,
        arrays={
            "os_boot_stage": 1,
            "os_last_error": 1,
            "os_active_screen": 1,
            "os_frame_count": 2,
            "os_ed_loaded": 1,
            "os_ed_peak": 1,
            "os_ed_slices": 1,
        },
        observer_extension=ROOT / "os" / "phase4_observer.lua",
        scsi_media={"HD0.img": hd0},
        environment={
            "S760_POINTING_DEVICE": "mouse",
            "S760_NATIVE_VALUE_ENCODER": "1",
        },
        max_frames=4800,
    )

    stats = json.loads((native_dir / "os-phase4.json").read_text())
    assert stats["stage"] == 4, stats
    assert stats["err"] == 0, stats
    assert stats["loaded"] >= 1, f"Expected sample appended to Wave RAM: {stats}"
    assert stats["peak"] > 1000, f"Expected real non-silent PCM waveform peak: {stats}"
    assert stats["slices"] >= 1, f"Expected transient auto-slice markers: {stats}"
    assert stats["screen"] == 3, f"Expected OS_SCR_SAMPLE (3): {stats}"
    assert stats["crt_nonblack"] > 5000, stats
