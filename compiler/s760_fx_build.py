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


_BUILD_MARKER = ".s760-build-marker"


def _safe_clean_dir(path: Path, create: bool = True) -> None:
    if path.exists():
        if any(path.iterdir()) and not (path / _BUILD_MARKER).is_file():
            raise RuntimeError(f"Refusing to delete unmarked non-empty directory: {path}")
        shutil.rmtree(path)
    if create:
        path.mkdir(parents=True, exist_ok=True)
        (path / _BUILD_MARKER).write_text("s760fx\n", encoding="utf-8")


def _norm_digest(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def build_s760fx(work: Path, runtime: Path | None = None, output_img: Path | None = None) -> tuple[Path, dict]:
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    if runtime is None:
        runtime = work / "runtime"
        if not (runtime / "runtime.json").is_file():
            _safe_clean_dir(runtime, create=False)
            build_runtime(runtime)
            (runtime / _BUILD_MARKER).write_text("s760fx\n", encoding="utf-8")
    else:
        runtime = Path(runtime).resolve()

    src = work / "source"
    _safe_clean_dir(src)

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
    fx_files = ["fx_engine.h", "fx_engine.c", "fx_ui.h", "fx_ui.c", "fx_ui_gfx.c", "fx_lcd_gfx.c", "fx_midi_isr.asm", "fx_ota.c", "application.c"]

    for name in bsp_files:
        p = bsp_dir / name
        inputs[f"bsp/{name}"] = _norm_digest(p)
        shutil.copyfile(p, src / name)
    # Copy audio_default.inc if media.c includes it under authored profile
    inc_p = bsp_dir / "audio_default.inc"
    if inc_p.is_file():
        inputs["bsp/audio_default.inc"] = _norm_digest(inc_p)
        shutil.copyfile(inc_p, src / "audio_default.inc")
    for name in fx_files:
        p = fx_dir / name
        inputs[f"fx/{name}"] = _norm_digest(p)
        shutil.copyfile(p, src / name)

    # Hash path-independent runtime content (abi_id, optimization, source_sha256s) for reproducibility (FX-1)
    rt_meta = json.loads((runtime / "runtime.json").read_text(encoding="utf-8"))
    rt_key = {
        "abi_id": rt_meta.get("abi_id"),
        "optimization": rt_meta.get("optimization"),
        "sources": sorted(s.get("source_sha256", "") for s in rt_meta.get("sources", [])),
    }
    inputs["runtime"] = hashlib.sha256(json.dumps(rt_key, sort_keys=True).encode()).hexdigest()
    identity = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).digest()[:16]

    fixture_dir = work / "fixture"
    _safe_clean_dir(fixture_dir, create=False)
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
            "sections": {
                ".text.fx_midi_isr": {"runtime_addr": 0xC800, "bank_context": "run"},
            },
        },
    )
    (fixture_dir / _BUILD_MARKER).write_text("s760fx\n", encoding="utf-8")
    dest = Path(output_img).resolve() if output_img else (work / "S760FX.IMG")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    # Stamp distinct S-760FX sector-0 banner BEFORE prepare() so LBA 2052 S76DIAG1 SHA-256 matches!
    staged_img = work / "fixture" / "s760fx_bannered.img"
    raw = bytearray(Path(image).read_bytes())
    raw[0x10:0x20] = b" " * 16
    raw[0x20:0x40] = b" S-760FX Realtime FX  Ver. 4.00 "
    raw[0x40:0x60] = b"   Realtime Filter & FX Engine  "
    staged_img.write_bytes(bytes(raw))
    out_path = prepare(staged_img, work / "fixture/build.map.json", dest, identity)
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
