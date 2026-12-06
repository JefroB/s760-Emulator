"""Build the clean-room 32 KB Roland S-760 IC15 Boot ROM (S760BOOT.BIN)."""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compiler.mcs96_assembler import Assembler
from compiler.mcs96_objects import write_object
from compiler.s760_compile import compile_source, digest
from compiler.s760_os_build import build_os


def build_bootrom_image(output_dir: Path, optimization: str = "Os") -> tuple[Path, dict]:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    work = output_dir / "work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    boot_dir = ROOT / "bootrom"
    modules = {}
    modules["boot_crt0"] = Assembler().assemble_text(
        (boot_dir / "boot_crt0.asm").read_text(encoding="utf-8"),
        source_name="boot_crt0.asm",
    )
    for name in ("boot_hw", "boot_main"):
        res = compile_source(boot_dir / f"{name}.c", work / f"compile-{name}", optimization=optimization)
        modules[name] = res.module

    # Also pull any needed compiler runtime helpers (e.g., 32-bit div/mul) if referenced
    from compiler.mcs96_archives import exports, unresolved
    from compiler.s760_runtime_build import build_runtime, read_runtime

    rt_dir = output_dir / "rt"
    if not (rt_dir / "runtime-manifest.json").is_file():
        if rt_dir.exists():
            shutil.rmtree(rt_dir)
        build_runtime(rt_dir)
    rt_candidates, _ = read_runtime(rt_dir)

    while True:
        needed = unresolved(list(modules.values()))
        found = False
        for name, mod in rt_candidates.items():
            if name not in modules and needed.intersection(exports(mod)):
                modules[name] = mod
                found = True
        if not found:
            break
    still_missing = unresolved(list(modules.values()))
    if still_missing:
        raise RuntimeError(f"Unresolved symbols in clean-room boot ROM: {sorted(still_missing)}")

    # Aggregate sections across all modules
    groups: dict[str, list] = {}
    for mod in modules.values():
        for sec_name, sec in mod.sections.items():
            item = groups.setdefault(sec_name, [sec.kind, sec.alignment, 0])
            item[1] = max(item[1], sec.alignment)
            item[2] = (item[2] + sec.alignment - 1) & -sec.alignment
            item[2] += sec.location_counter

    # Exact IC15 32 KB EPROM layout:
    #   boot fetch = [0780, 0790, 07A0, 07B0], data = [0780, 0790, 07A0, 07B0]
    #   run  fetch = [0780, 0790, 07A0, 07B0], data = [0780, 03F0, 0798, 0400]
    #     - .entry at 0x2080 (boot context, EPROM 0x2080)
    #     - .text.boot_low + .rodata* in 0x2100..0x3FFF (run context, EPROM 0x2100..0x3FFF, readable via data0=0780)
    #     - All C code (.text*) in 0x4000..0x7FFF (run context, EPROM 0x4000..0x7FFF, fetched via fetch1=0790)
    #     - All .bss* in 0x4000..0x47FF (run context, Work RAM 0x0FC000..0x0FC7FF via data1=03F0)
    layout = {
        "profile": "ic15-rom",
        "target": "ic15_rom",
        "entry": "entry",
        "entry_context": "boot",
        "contexts": {
            "boot": {
                "fetch": [0x0780, 0x0790, 0x07A0, 0x07B0],
                "data":  [0x0780, 0x0790, 0x07A0, 0x07B0],
            },
            "run": {
                "fetch": [0x0780, 0x0790, 0x07A0, 0x07B0],
                "data":  [0x03F0, 0x03F0, 0x0780, 0x0400],
            },
        },
        "reservations": [
            {"name": "stack",   "kind": "stack",   "physical": 0x0FD000, "size": 0x1000},
            {"name": "heap",    "kind": "heap",    "physical": 0x0FC800, "size": 0x0000},
            {"name": "dma",     "kind": "dma",     "physical": 0x0FC800, "size": 0x0800},
            {"name": "control", "kind": "control", "physical": 0x000120, "size": 0x00E0},
        ],
        "sections": [],
    }

    zero_rom_cursor = 0x0200  # EPROM 0x0200..0x1FFF (extra code / .rodata, fetched via fetch0=0780)
    low_rom_cursor  = 0x2100  # EPROM 0x2100..0x3FFF (.text.boot_low + .rodata* + code)
    hi_rom_cursor   = 0x4000  # EPROM 0x4000..0x7FBF (main C .text*, disjoint from .bss at 0x7FC0)
    bss_cursor      = 0x7FC0  # Work RAM 0x0FFFC0..0x0FFFFF (.bss*, 64B, disjoint from code logical addrs)

    for sec_name, (kind, align, size) in sorted(groups.items()):
        if sec_name == ".entry":
            layout["sections"].append({
                "name": sec_name,
                "runtime_addr": 0x2080,
                "bank_context": "boot",
                "kind": "code",
            })
        elif sec_name == ".text.boot_low":
            low_rom_cursor = (low_rom_cursor + align - 1) & -align
            addr = low_rom_cursor
            low_rom_cursor += size
            layout["sections"].append({
                "name": sec_name,
                "runtime_addr": addr,
                "bank_context": "run",
                "kind": "code",
                "callable_entry": True,
            })
        elif kind == "code":
            hi_cand = (hi_rom_cursor + align - 1) & -align
            low_cand = (low_rom_cursor + align - 1) & -align
            zero_cand = (zero_rom_cursor + align - 1) & -align
            if hi_cand + size <= 0x7FC0:
                addr = hi_cand
                hi_rom_cursor = hi_cand + size
            elif low_cand + size <= 0x4000:
                addr = low_cand
                low_rom_cursor = low_cand + size
            elif zero_cand + size <= 0x2000:
                addr = zero_cand
                zero_rom_cursor = zero_cand + size
            else:
                raise ValueError(f"Boot ROM code overflow at {sec_name} ({size}B), hi={hex(hi_rom_cursor)}, low={hex(low_rom_cursor)}, zero={hex(zero_rom_cursor)}")
            layout["sections"].append({
                "name": sec_name,
                "runtime_addr": addr,
                "bank_context": "run",
                "kind": "code",
                "callable_entry": True,
            })
        elif sec_name.startswith(".bss"):
            bss_cursor = (bss_cursor + align - 1) & -align
            if bss_cursor + size > 0x8000:
                raise ValueError(f"Boot ROM .bss overflow at {sec_name} ({size}B), cursor={hex(bss_cursor)}")
            addr = bss_cursor
            bss_cursor += size
            layout["sections"].append({
                "name": sec_name,
                "runtime_addr": addr,
                "bank_context": "run",
                "kind": "data",
            })
        else:
            # Read-only data (.rodata*): place in EPROM 0x0200..0x1FFF via data2=0780 (logical 0x8200..0x9FFF)
            zero_cand = (zero_rom_cursor + align - 1) & -align
            if zero_cand + size > 0x2000:
                raise ValueError(f"Boot ROM .rodata overflow at {sec_name} ({size}B), zero={hex(zero_rom_cursor)}")
            addr = 0x8000 + zero_cand
            zero_rom_cursor = zero_cand + size
            layout["sections"].append({
                "name": sec_name,
                "runtime_addr": addr,
                "bank_context": "run",
                "kind": "data",
            })

    proj_dir = work / "project"
    src_dir = proj_dir / "src"
    src_dir.mkdir(parents=True)
    for name, mod in modules.items():
        write_object(src_dir / f"{name}.s76o", mod)
    (proj_dir / "project.json").write_text(json.dumps(layout, indent=2) + "\n", encoding="utf-8")

    out_bin = output_dir / "S760BOOT.BIN"
    image = build_os(proj_dir, "ic15_rom", out_bin)
    manifest = json.loads(image.build_manifest_path.read_text(encoding="utf-8"))
    symbols = {s["name"]: s["logical"] for s in manifest["symbols"] if s["logical"] is not None}

    meta = {
        "image": str(out_bin),
        "image_sha256": digest(out_bin),
        "image_bytes": out_bin.stat().st_size,
        "low_rom_end": hex(low_rom_cursor),
        "hi_rom_end": hex(hi_rom_cursor),
        "bss_end": hex(bss_cursor),
        "symbols_count": len(symbols),
    }
    (output_dir / "build-info.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return out_bin, meta


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "temp" / "work" / "bootrom")
    parser.add_argument("--optimization", default="Os", choices=("O0", "O1", "O2", "Os"))
    args = parser.parse_args(argv)
    out_bin, meta = build_bootrom_image(args.output, optimization=args.optimization)
    print(f"Built clean-room IC15 Boot ROM: {out_bin} ({meta['image_bytes']} bytes, "
          f"low={meta['low_rom_end']}, hi={meta['hi_rom_end']}, bss={meta['bss_end']})")


if __name__ == "__main__":
    main()
