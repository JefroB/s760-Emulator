"""Build standalone bootable S760FX.IMG (Realtime Filter & Modulation Processor OS)."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from compiler.s760_compile import ROOT, digest
from compiler.s760_diagnostic_disk import prepare
from compiler.s760_runtime_build import build_runtime
from compiler.s760_startup_probe import build_fixture


def build_s760fx(work: Path, runtime: Path | None = None, output_img: Path | None = None) -> tuple[Path, dict]:
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    if runtime is None:
        runtime = work / "runtime"
        build_runtime(runtime)
    else:
        runtime = Path(runtime).resolve()

    src = work / "source"
    if src.exists():
        shutil.rmtree(src)
    src.mkdir()

    inputs: dict[str, str] = {}
    bsp_dir = ROOT / "compiler/bsp"
    fx_dir = ROOT / "compiler/examples/realtime_fx"

    # Include core BSP + new Task 26 SDK sources + S760FX application
    bsp_files = [
        "audio_global.c",
        "basic.c",
        "console.c",
        "console_io.asm",
        "eeprom.c",
        "ic30.c",
        "io.asm",
        "media.c",
        "midi.c",
        "synth.c",
        "wave.asm",
    ]
    fx_files = ["fx_engine.h", "fx_engine.c", "fx_ui.h", "fx_ui.c", "fx_ui_gfx.c", "fx_lcd_gfx.c", "application.c"]

    for name in bsp_files:
        p = bsp_dir / name
        inputs[f"bsp/{name}"] = digest(p)
        shutil.copyfile(p, src / name)
    # Copy audio_default.inc if media.c includes it under authored profile
    inc_p = bsp_dir / "audio_default.inc"
    if inc_p.is_file():
        shutil.copyfile(inc_p, src / "audio_default.inc")
    for name in fx_files:
        p = fx_dir / name
        inputs[f"fx/{name}"] = digest(p)
        shutil.copyfile(p, src / name)

    inputs["runtime.json"] = digest(runtime / "runtime.json")
    identity = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).digest()[:16]

    fixture_dir = work / "fixture"
    if fixture_dir.exists():
        shutil.rmtree(fixture_dir)
    image, symbols = build_fixture(
        fixture_dir,
        runtime,
        optimization="Os",
        application=src,
        cxx_banked=True,
        cxx_layout={
            "load_start": 0xA000,
            "load_limit": 0xC000,
            "data_regions": [(0x3000, 0x4000), (0x6200, 0x8000), (0x8000, 0xA000)],
        },
    )
    dest = Path(output_img).resolve() if output_img else (work / "S760FX.IMG")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    out_path = prepare(image, work / "fixture/build.map.json", dest, identity)
    manifest = {
        "name": "S760FX",
        "build_id": identity.hex(),
        "image_sha256": digest(out_path),
        "symbols": symbols,
        "inputs": inputs,
    }
    (work / "s760fx-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out_path, manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=ROOT / "temp/work/s760fx-build")
    parser.add_argument("--runtime", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)
    img, meta = build_s760fx(args.work, args.runtime, args.output)
    print(json.dumps({"image": str(img), "sha256": meta["image_sha256"], "build_id": meta["build_id"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
