"""Phase 5 verification: External audio capture (REC) + Roland OS 2.24 SCSI disk writeback (SAVE)."""
import importlib.util
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_build_os():
    spec = importlib.util.spec_from_file_location("s760_os_next_build", ROOT / "os" / "build_os.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_blank_roland_scsi_hdd(path: Path, sectors: int = 6000) -> Path:
    """Create a fresh writable Roland OS 2.24 SCSI HDD image with 0 samples."""
    buf = bytearray(sectors * 512)
    buf[4:15] = b"S770 MR25A\x00"
    buf[15] = 0x00
    buf[0x100:0x110] = b"S760 NEXT HDD   "
    struct.pack_into("<I", buf, 0x110, sectors)
    struct.pack_into("<HHHHH", buf, 0x114, 1, 1, 1, 1, 0)  # vols, perfs, patches, partials, samples=0
    path.write_bytes(buf)
    return path


def test_os_phase5_record_and_save_roland_sample(tmp_path):
    build_os_image = _load_build_os().build_os_image
    from compiler.s760_assembly_probe import MAME, ROM
    from compiler.s760_startup_probe import run_fixture

    out_dir = ROOT / "temp" / "work" / "os-next"
    img_path, symbols = build_os_image(out_dir, optimization="O2")

    assert img_path.is_file()
    assert img_path.stat().st_size == 1474560
    for sym in ("os_rec_count", "os_save_count", "os_io_err", "os_storage_items"):
        assert sym in symbols, f"missing Phase 5 symbol: {sym}"

    if not (MAME.is_file() and ROM.is_file()):
        return

    tb_root = tmp_path / "bluescsi"
    hd10 = tb_root / "HD10"
    hd10.mkdir(parents=True)
    rec_disk = _make_blank_roland_scsi_hdd(hd10 / "REC_DISK.img")

    native_dir = out_dir / "native-phase5"
    if native_dir.exists():
        shutil.rmtree(native_dir)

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
            "os_rec_count": 1,
            "os_save_count": 1,
            "os_io_err": 1,
            "os_storage_items": 1,
        },
        observer_extension=ROOT / "os" / "phase5_observer.lua",
        environment={
            "S760_POINTING_DEVICE": "mouse",
            "S760_NATIVE_VALUE_ENCODER": "1",
            "S760_NATIVE_ADC": "1",
            "S760_NATIVE_WAVE_MONITOR": "1",
            "S760_TOOLBOX_IMAGE_ROOT": str(tb_root),
            "S760_COLLECTIONS_TEST_PROFILE": "1",
        },
        max_frames=6000,
    )

    stats = json.loads((native_dir / "os-phase5.json").read_text())
    assert stats["stage"] == 4, stats
    assert stats["err"] == 0, stats
    assert stats["screen"] == 3, f"Expected OS_SCR_SAMPLE (3): {stats}"
    assert stats["rec"] == 1, f"Expected 1 recorded sample: {stats}"
    assert stats["loaded"] == 1, f"Expected 1 loaded workspace sample: {stats}"
    assert stats["save"] == 1, f"Expected 1 saved Roland sample: {stats}"
    assert stats["io_err"] == 0, f"Expected S760_OK (0) on record/save: {stats}"
    assert stats["items"] == 1, f"Expected Roland HDD sample count updated to 1: {stats}"
    assert stats["crt_nonblack"] > 5000, stats

    # Verify the written Roland OS 2.24 SCSI disk image directly on disk
    persisted = rec_disk.read_bytes()
    sample_count = struct.unpack_from("<H", persisted, 0x11C)[0]
    assert sample_count == 1, f"Expected sample_count=1 in Roland HDD header, got {sample_count}"
    assert b"REC_TAKE" in persisted, "Expected saved sample name 'REC_TAKE' persisted in Roland HDD image"
