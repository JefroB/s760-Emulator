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
from compiler.s760_runtime_build import build_runtime
from compiler.s760_startup_probe import build_fixture


def build_os_image(output_dir: Path, optimization: str = "O2", runtime_dir: Path | None = None) -> tuple[Path, dict]:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    rt_dir = (runtime_dir.resolve() if runtime_dir else (output_dir / "rt"))
    if not (rt_dir / "runtime-manifest.json").is_file():
        if rt_dir.exists():
            shutil.rmtree(rt_dir)
        build_runtime(rt_dir)

    stage = output_dir / "stage"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)

    # Copy OS headers and C sources into flat stage directory for the compiler
    for path in sorted((ROOT / "os" / "include").glob("*.h")):
        shutil.copyfile(path, stage / path.name)
    for path in sorted((ROOT / "os" / "src").glob("*.c")):
        shutil.copyfile(path, stage / path.name)

    # Copy the complete qualified BSP bundle (keeps audio/media/console/fs/synth symbols together)
    for name in (
        "akai_fs.c",
        "audio_default.inc",
        "audio_global.c",
        "basic.c",
        "console.c",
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
    if fixture_dir.exists():
        shutil.rmtree(fixture_dir)

    image, symbols = build_fixture(
        fixture_dir,
        rt_dir,
        application=stage,
        optimization=optimization,
        cxx_irq_callback="os_irq_tick",
        cxx_banked=True,
        cxx_layout={
            "code_limit": 0x5E00,
            "bank_code_capacity": 0x1100,
            "data_regions": [(0x3180, 0x4000), (0x5E00, 0x7F00), (0x8000, 0xA780)],
            "load_start": 0xA780,
            "load_limit": 0xBF80,
            "contexts": {
                "gfx_hot": {"fetch": [0, 16, 48, 0], "data": [0, 16, 32, 1024]},
            },
            "sections": {
                ".text.c_bridges":         {"runtime_addr": 0xCF00, "bank_context": "run"},
                ".text.os_ui_draw":        {"runtime_addr": 0x8000, "bank_context": "gfx_hot"},
                ".text.flush_rect":        {"runtime_addr": 0x9700, "bank_context": "gfx_hot"},
                ".text.crt_flush_cb":      {"runtime_addr": 0x9A80, "bank_context": "gfx_hot"},
                ".text.sdk_console_batch": {"runtime_addr": 0x9E00, "bank_context": "gfx_hot"},
                ".text.os_gfx_text_fit":   {"runtime_addr": 0x9F80, "bank_context": "gfx_hot"},
                ".text.os_gfx_hline":      {"runtime_addr": 0xA480, "bank_context": "gfx_hot"},
                ".text.os_gfx_card":       {"runtime_addr": 0xA840, "bank_context": "gfx_hot"},
                ".text.os_gfx_meter":      {"runtime_addr": 0xAB40, "bank_context": "gfx_hot"},
                ".text.os_gfx_draw_rect":  {"runtime_addr": 0xADA0, "bank_context": "gfx_hot"},
                ".text.os_gfx_pill":       {"runtime_addr": 0xB000, "bank_context": "gfx_hot"},
                ".text.os_gfx_present":    {"runtime_addr": 0xB240, "bank_context": "gfx_hot"},
                ".text.os_gfx_vline":      {"runtime_addr": 0xB3A0, "bank_context": "gfx_hot"},
                ".text.os_gfx_pixel":      {"runtime_addr": 0xB4E0, "bank_context": "gfx_hot"},
                ".text.os_gfx_fill_rect":  {"runtime_addr": 0xB600, "bank_context": "gfx_hot"},
                ".text.os_gfx_text":       {"runtime_addr": 0xB6D0, "bank_context": "gfx_hot"},
                ".text.os_gfx_text_width": {"runtime_addr": 0xB770, "bank_context": "gfx_hot"},
            },
        },
    )

    out_img = output_dir / "S760NEXT.IMG"
    shutil.copyfile(image, out_img)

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
