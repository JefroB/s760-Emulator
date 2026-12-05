"""Phase 3 verification: live MIDI Note-On polyphony, smoothed CC74 cutoff & UI contrast."""
import importlib.util
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_build_os():
    spec = importlib.util.spec_from_file_location("s760_os_next_build", ROOT / "os" / "build_os.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_os_phase3_live_midi_synth_and_cc():
    build_os_image = _load_build_os().build_os_image
    from compiler.s760_assembly_probe import MAME, ROM
    from compiler.s760_startup_probe import run_fixture

    out_dir = ROOT / "temp" / "work" / "os-next"
    img_path, symbols = build_os_image(out_dir, optimization="O2")

    assert img_path.is_file()
    assert img_path.stat().st_size == 1474560
    for sym in ("os_midi_rx_count", "os_active_voices", "os_part0_cutoff"):
        assert sym in symbols, f"missing Phase 3 symbol: {sym}"

    if not (MAME.is_file() and ROM.is_file()):
        return

    native_dir = out_dir / "native-phase3"
    if native_dir.exists():
        shutil.rmtree(native_dir)

    hd0 = ROOT / "roms" / "FDD" / "L701_1.IMG"
    scsi_media = {"HD0.img": hd0} if hd0.is_file() else None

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
    assert stats["midi_rx"] >= 3, f"Expected >=3 MIDI messages received: {stats}"
    assert stats["voices"] == 2, f"Expected 2 active polyphonic voices: {stats}"
    assert stats["cutoff"] < 110, f"Expected CC74 smoothed cutoff < 110: {stats}"
    assert stats["crt_nonblack"] > 5000, stats
