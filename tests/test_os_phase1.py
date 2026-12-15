"""Phase 1 verification for S-760 OS Next: build + IC15 native MAME cold boot."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]



def test_os_phase1_build_and_ic15_boot(tmp_path, os_next_firmware):
    from compiler.s760_assembly_probe import MAME, ROM
    from compiler.s760_startup_probe import run_fixture

    img_path, symbols = os_next_firmware

    assert img_path.is_file()
    assert img_path.stat().st_size == 1474560
    for sym in ("app_run", "os_boot_stage", "os_last_error", "os_has_crt",
                "os_controller_mode", "os_frame_count", "os_flushes_count", "os_active_screen"):
        assert sym in symbols, f"missing symbol: {sym}"

    if not (MAME.is_file() and ROM.is_file()):
        return

    native_dir = tmp_path / "native-boot"

    result = run_fixture(
        img_path,
        symbols,
        native_dir,
        arrays={
            "os_boot_stage": 1,
            "os_last_error": 1,
            "os_has_crt": 1,
            "os_controller_mode": 1,
            "os_active_screen": 1,
            "os_frame_count": 2,
            "os_flushes_count": 2,
        },
        observer_extension=ROOT / "os" / "boot_observer.lua",
        environment={
            "S760_POINTING_DEVICE": "gb6",
            "S760_NATIVE_VALUE_ENCODER": "1",
        },
        max_frames=1200,
    )

    boot_json = native_dir / "os-boot.json"
    assert boot_json.is_file(), f"OS did not reach stage 4 within frame budget; result={result}"
    stats = json.loads(boot_json.read_text())
    assert stats["stage"] == 4, stats
    assert stats["err"] == 0, stats
    assert stats["has_crt"] == 1, stats
    assert stats["crt_nonblack"] > 5000, f"CRT appears blank: {stats}"
    assert stats["lcd_nonblack"] > 50, f"LCD appears blank: {stats}"
