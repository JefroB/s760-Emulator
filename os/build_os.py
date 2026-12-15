"""Build S-760 OS Next into an IC15-bootable floppy disk image."""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compiler.s760_compile import digest
from compiler.s760_runtime_build import build_runtime, read_runtime
from compiler.s760_startup_probe import build_fixture


_BUILD_MARKER = ".s760-build-marker"


def _safe_clean_dir(path: Path, create: bool = True) -> None:
    if path.exists():
        if any(path.iterdir()) and not (path / _BUILD_MARKER).is_file():
            raise RuntimeError(f"Refusing to delete unmarked non-empty directory: {path}")
        shutil.rmtree(path)
    if create:
        path.mkdir(parents=True, exist_ok=True)
        (path / _BUILD_MARKER).write_text("os-next\n", encoding="utf-8")


def _build_fixture_marked(fixture_dir: Path, *args, **kwargs):
    # build_fixture creates fixture_dir itself. Mark it even when the build
    # fails, so a partial directory does not block the next clean.
    try:
        return build_fixture(fixture_dir, *args, **kwargs)
    finally:
        if fixture_dir.is_dir():
            (fixture_dir / _BUILD_MARKER).write_text("os-next\n", encoding="utf-8")


def build_os_image(output_dir: Path, optimization: str = "O2", runtime_dir: Path | None = None) -> tuple[Path, dict]:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    rt_dir = (runtime_dir.resolve() if runtime_dir else (output_dir / "rt"))
    try:
        read_runtime(rt_dir)
        runtime_current = True
    except (OSError, ValueError):
        # Missing, or stale after a compiler/rt source change.
        runtime_current = False
    if not runtime_current:
        if (rt_dir / "runtime.json").is_file() and not (rt_dir / _BUILD_MARKER).is_file():
            # A build_runtime() output directory from before build markers existed.
            (rt_dir / _BUILD_MARKER).write_text("os-next\n", encoding="utf-8")
        _safe_clean_dir(rt_dir, create=False)
        build_runtime(rt_dir)
        (rt_dir / _BUILD_MARKER).write_text("os-next\n", encoding="utf-8")

    stage = output_dir / "stage"
    _safe_clean_dir(stage)

    # Copy OS headers, C sources, and resident assembly ISRs into flat stage directory
    for path in sorted((ROOT / "os" / "include").glob("*.h")):
        shutil.copyfile(path, stage / path.name)
    for path in sorted((ROOT / "os" / "src").glob("*.c")):
        shutil.copyfile(path, stage / path.name)
    for path in sorted((ROOT / "os" / "src").glob("*.asm")):
        shutil.copyfile(path, stage / path.name)

    # Copy the complete qualified BSP bundle (keeps audio/media/console/fs/synth symbols together)
    for name in (
        "akai_fs.c",
        "audio_default.inc",
        "audio_global.c",
        "basic.c",
        "console_io.asm",
        "io.asm",
        "media.c",
        "midi.c",
        "roland_fs.c",
        "synth.c",
        "wave.asm",
    ):
        shutil.copyfile(ROOT / "compiler" / "bsp" / name, stage / name)

    fixture_dir = output_dir / "fixture"
    _safe_clean_dir(fixture_dir, create=False)

    image, symbols = _build_fixture_marked(
        fixture_dir,
        rt_dir,
        application=stage,
        optimization=optimization,
        cxx_banked=True,
        heap=None,
        startup_self_test=False,
        # Coalesced crt0 copy/zero tables (task #449).
        compact_startup=True,
        # Const tables and string literals are read in place in the load
        # window, with no RAM run copy (task #450).
        rodata_in_place=True,
        cxx_layout={
            # Last fixed resident section ends at 0x54C2 in the production
            # startup profile. Keep near data adjacent to that linked end.
            "code_limit": 0x54C2,
            # Fetch3 0xE080..0xEF80 maps to physical 0x2080..0x2F80.
            # 0x2000..0x2080 is reserved for CPU vectors; near data starts at 0x2F80.
            # Entries are only generated for functions with a cross-bank or
            # address-taken use (task #451): 300 entries use 3,741 B, which
            # leaves 99 B of headroom. The old 0x11C0 pool (400 entries) had 3 B.
            "bank_code_capacity": 0xF00,
            # 0x4000..0x5000 was the runtime heap; OS Next never allocates
            # (heap=None below), so it is near data (task #448).
            # 0x4000..0x4FA0 holds the 100-row BlueSCSI Toolbox buffer (below).
            # Coalesced crt0 tables (task #449) freed 3,398 B of load window;
            # load_start moved up from 0x93C0 so data region 3 grows by 3,392 B.
            # Fetch3 maps 0xC8E0..0xCA7B to physical 0x08E0..0x0A7B (bsp_io).
            # Run data window 0 maps the gaps around the bank state 1:1 (#454).
            "data_regions": [
                (0x0A7B, 0x0D00), (0x0E82, 0x1000),
                (0x2F80, 0x4000), (0x4FA0, 0x5000),
                (0x54C2, 0x8000), (0x8000, 0xA100),
            ],
            "load_start": 0xA100,
            "load_limit": 0xBFE0,
            "contexts": {
                "gfx_hot": {"fetch": [0, 16, 48, 0], "data": [0, 16, 32, 1024]},
            },
            "sections": {
                ".text.c_bridges":         {"runtime_addr": 0xCF00, "bank_context": "run"},
                ".bss.os_scsi_rows_words": {"runtime_addr": 0x4000, "bank_context": "run"},
                ".text.os_midi_isr":       {"runtime_addr": 0xC800, "bank_context": "run"},
                ".text.bsp_io":            {"runtime_addr": 0xC8E0, "bank_context": "run"},
                ".text.os_ui_draw":        {"runtime_addr": 0x8000, "bank_context": "gfx_hot"},
                ".text.flush_rect":        {"runtime_addr": 0x9700, "bank_context": "gfx_hot"},
                ".text.crt_flush_cb":      {"runtime_addr": 0x9C80, "bank_context": "gfx_hot"},
                ".text.sdk_console_batch": {"runtime_addr": 0xA000, "bank_context": "gfx_hot"},
                ".text.os_gfx_text_fit":   {"runtime_addr": 0xA180, "bank_context": "gfx_hot"},
                ".text.os_gfx_hline":      {"runtime_addr": 0xA680, "bank_context": "gfx_hot"},
                ".text.os_gfx_card":       {"runtime_addr": 0xAA40, "bank_context": "gfx_hot"},
                ".text.os_gfx_meter":      {"runtime_addr": 0xAD40, "bank_context": "gfx_hot"},
                ".text.os_gfx_draw_rect":  {"runtime_addr": 0xAFA0, "bank_context": "gfx_hot"},
                ".text.os_gfx_pill":       {"runtime_addr": 0xB200, "bank_context": "gfx_hot"},
                ".text.os_gfx_present":    {"runtime_addr": 0xB440, "bank_context": "gfx_hot"},
                ".text.os_gfx_vline":      {"runtime_addr": 0xB5A0, "bank_context": "gfx_hot"},
                ".text.os_gfx_pixel":      {"runtime_addr": 0xB6E0, "bank_context": "gfx_hot"},
                ".text.os_gfx_fill_rect":  {"runtime_addr": 0xB800, "bank_context": "gfx_hot"},
                ".text.os_gfx_text":       {"runtime_addr": 0xB8D0, "bank_context": "gfx_hot"},
                ".text.os_gfx_text_width": {"runtime_addr": 0xB970, "bank_context": "gfx_hot"},
            },
        },
    )

    out_img = output_dir / "S760NEXT.IMG"
    raw = bytearray(Path(image).read_bytes())
    # Stamp distinct OS Next sector-0 banner at 0x10..0x5F (preserving 0x00..0x0F IC15 signature)
    raw[0x10:0x20] = b" " * 16
    raw[0x20:0x40] = b" S-760 OS Next        Ver. 1.10 "
    raw[0x40:0x60] = b"       Open-Source Firmware     "
    out_img.write_bytes(bytes(raw))

    meta = {
        "image": str(out_img),
        "image_sha256": digest(out_img),
        "image_bytes": out_img.stat().st_size,
        "optimization": optimization,
        "symbols_count": len(symbols),
    }
    (output_dir / "build-info.json").write_text(json.dumps(meta, indent=2) + "\n")
    return out_img, symbols


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "temp" / "work" / "os-next")
    parser.add_argument("--optimization", default="O2", choices=("O0", "O1", "O2", "Os"))
    parser.add_argument("--runtime", type=Path, default=None)
    args = parser.parse_args(argv)

    out_img, symbols = build_os_image(args.output, optimization=args.optimization, runtime_dir=args.runtime)
    print(f"Built S-760 OS Next image: {out_img} ({out_img.stat().st_size} bytes, {len(symbols)} symbols)")


if __name__ == "__main__":
    main()
