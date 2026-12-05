"""Phase 2 verification for S-760 OS Next: live SCSI Roland HD0 mount + Browser UI."""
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


def test_os_phase2_scsi_roland_browser():
    build_os_image = _load_build_os().build_os_image
    from compiler.s760_assembly_probe import MAME, ROM
    from compiler.s760_startup_probe import run_fixture

    out_dir = ROOT / "temp" / "work" / "os-next"
    img_path, symbols = build_os_image(out_dir, optimization="O2")

    assert img_path.is_file()
    assert img_path.stat().st_size == 1474560
    for sym in ("os_storage_ready", "os_storage_fs", "os_storage_items"):
        assert sym in symbols, f"missing Phase 2 symbol: {sym}"

    hd0 = ROOT / "roms" / "FDD" / "L701_1.IMG"
    if not (MAME.is_file() and ROM.is_file() and hd0.is_file()):
        return

    native_dir = out_dir / "native-phase2"
    if native_dir.exists():
        shutil.rmtree(native_dir)

    scsi_media = {"HD0.img": hd0}
    akai_iso = ROOT / "roms" / "SCSI" / "akai.iso"
    if akai_iso.is_file():
        scsi_media["CD1.iso"] = akai_iso

    run_fixture(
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
            "os_storage_ready": 1,
            "os_storage_fs": 1,
            "os_storage_items": 1,
        },
        observer_extension=ROOT / "os" / "boot_observer.lua",
        scsi_media=scsi_media,
        environment={
            "S760_POINTING_DEVICE": "gb6",
            "S760_NATIVE_VALUE_ENCODER": "1",
        },
        max_frames=1200,
    )

    boot_json = native_dir / "os-boot.json"
    assert boot_json.is_file(), "OS did not reach stage 4"
    stats = json.loads(boot_json.read_text())
    assert stats["stage"] == 4, stats
    assert stats["err"] == 0, stats
    assert stats["has_crt"] == 1, stats
    assert stats["storage_ready"] == 1, stats
    assert stats["storage_fs"] == 1, f"Expected Roland FS (1) on HD0: {stats}"
    assert stats["storage_items"] > 16, f"Expected full un-capped Roland sample count (>16): {stats}"
    assert stats["crt_nonblack"] > 5000, stats


def test_os_phase2_bluescsi_many_isos(tmp_path):
    """Verify browsing a BlueSCSI folder containing 25+ Akai/Roland ISO/IMG files."""
    build_os_image = _load_build_os().build_os_image
    from compiler.s760_assembly_probe import MAME, ROM
    from compiler.s760_startup_probe import run_fixture

    out_dir = ROOT / "temp" / "work" / "os-next"
    img_path, symbols = build_os_image(out_dir, optimization="O2")
    hd0 = ROOT / "roms" / "FDD" / "L701_1.IMG"
    if not (MAME.is_file() and ROM.is_file() and hd0.is_file()):
        return

    # Create a BlueSCSI Toolbox CD20/ folder with 25 Akai & Roland .iso files
    tb_root = tmp_path / "bluescsi"
    cd20 = tb_root / "CD20"
    cd20.mkdir(parents=True)
    stub = bytes(8192)
    for i in range(1, 26):
        name = f"AKAI_DISC_{i:02d}.iso" if i % 2 == 0 else f"ROLAND_CD_{i:02d}.iso"
        (cd20 / name).write_bytes(stub)

    native_dir = out_dir / "native-phase2-bluescsi"
    if native_dir.exists():
        shutil.rmtree(native_dir)

    run_fixture(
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
            "os_storage_ready": 1,
            "os_storage_fs": 1,
            "os_storage_items": 1,
        },
        observer_extension=ROOT / "os" / "boot_observer.lua",
        environment={
            "S760_POINTING_DEVICE": "gb6",
            "S760_NATIVE_VALUE_ENCODER": "1",
            "S760_TOOLBOX_IMAGE_ROOT": str(tb_root),
            "S760_COLLECTIONS_TEST_PROFILE": "1",
        },
        max_frames=1200,
    )

    stats = json.loads((native_dir / "os-boot.json").read_text())
    assert stats["stage"] == 4, stats
    assert stats["err"] == 0, stats
    assert stats["storage_ready"] == 1, stats
    assert stats["storage_items"] == 25, f"Expected all 25 BlueSCSI images listed: {stats}"
