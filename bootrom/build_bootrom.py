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


_BUILD_MARKER = ".s760-build-marker"


def _safe_clean_dir(path: Path, create: bool = True) -> None:
    if path.exists():
        if any(path.iterdir()) and not (path / _BUILD_MARKER).is_file():
            raise RuntimeError(f"Refusing to delete unmarked non-empty directory: {path}")
        shutil.rmtree(path)
    if create:
        path.mkdir(parents=True, exist_ok=True)
        (path / _BUILD_MARKER).write_text("bootrom\n", encoding="utf-8")


def build_bootrom_image(output_dir: Path, optimization: str = "Os") -> tuple[Path, dict]:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    work = output_dir / "work"
    _safe_clean_dir(work)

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
    if not (rt_dir / "runtime.json").is_file():
        _safe_clean_dir(rt_dir, create=False)
        build_runtime(rt_dir)
        (rt_dir / _BUILD_MARKER).write_text("bootrom\n", encoding="utf-8")
    rt_candidates, _ = read_runtime(rt_dir)

    def _prune_runtime_module(mod, seed_syms: set[str]):
        """Keep only sections transitively needed by seed_syms (avoids pulling 6 KB of dead 64-bit helpers)."""
        from dataclasses import replace
        kept_secs = {n for n in mod.sections if n.startswith(".s760.abi.")}
        pending = set(seed_syms)
        while pending:
            sym_name = pending.pop()
            sym = mod.symbols.get(sym_name)
            if sym is None or sym.section is None or sym.section in kept_secs:
                continue
            kept_secs.add(sym.section)
            for rel in mod.relocations:
                if rel.section == sym.section and rel.symbol in mod.symbols:
                    pending.add(rel.symbol)
        new_secs = {k: v for k, v in mod.sections.items() if k in kept_secs}
        new_syms = {
            k: v for k, v in mod.symbols.items()
            if v.section is None or v.section in kept_secs
        }
        new_rels = [r for r in mod.relocations if r.section in kept_secs]
        new_smap = [m for m in getattr(mod, "source_map", ()) if m["section"] in kept_secs]
        new_unwind = [u for u in getattr(mod, "unwind", ()) if u["section"] in kept_secs]
        return replace(mod, sections=new_secs, symbols=new_syms, relocations=new_rels,
                       source_map=new_smap, unwind=new_unwind)

    rt_kept_seeds: dict[str, set[str]] = {}
    while True:
        needed = unresolved(list(modules.values()))
        found = False
        for name, mod in rt_candidates.items():
            hit = needed.intersection(exports(mod))
            prev = rt_kept_seeds.get(name, set())
            if hit and not hit.issubset(prev):
                rt_kept_seeds[name] = prev | hit
                modules[name] = _prune_runtime_module(mod, rt_kept_seeds[name])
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
    #   run  fetch = [0780, 0790, 07A0, 07B0], data = [03F0, 03F0, 0780, 0400]
    #     - 0x2000..0x207F: MCS-96 interrupt/NMI/TRAP vector table + 0x2018 CCR (0xFF)
    #     - .entry at 0x2080 (boot context, EPROM 0x2080)
    #     - .text.boot_low + code in 0x2100..0x3FFF (run context, EPROM 0x2100..0x3FFF)
    #     - All C code (.text*) in 0x4000..0x7FBF (run context, EPROM 0x4000..0x7FBF, fetched via fetch1=0790)
    #     - All .bss* in 0x7FC0..0x7FFF (64 bytes in Work RAM 0x0FFFC0..0x0FFFFF via data1=03F0)
    #     - All .rodata* in 0x0200..0x1FFF (EPROM, read via data2=0780 at logical 0x8200..0x9FFF)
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

    zero_rom_cursor = 0x0140  # EPROM 0x0140..0x1FFF (above 0x0000..0x011F regs/IC4, fetched via fetch0=0780)
    low_rom_cursor  = 0x2100  # EPROM 0x2100..0x3FFF (.text.boot_low + .rodata* + code)
    hi_rom_cursor   = 0x4000  # EPROM 0x4000..0x7FBF (main C .text*, disjoint from .bss at 0x7FC0)
    bss_cursor      = 0x7FC0  # Work RAM 0x0FFFC0..0x0FFFFF (.bss*, 64B, disjoint from code logical addrs)

    # Verify no mutable non-const globals ended up in .data.* (which is placed in EPROM)
    mutable_globals: set[str] = set()
    for ll_file in work.rglob("*.ll"):
        for line in ll_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("@") and " global " in line and " constant " not in line:
                sym = line.split("=", 1)[0].strip().lstrip("@").strip('"')
                if not sym.startswith("llvm."):
                    mutable_globals.add(sym)

    # Pin .entry (0x2080) and .text.boot_low (0x2100) before FFD packing so neither can overflow
    ordered_groups = sorted(
        groups.items(),
        key=lambda kv: (0 if kv[0] == ".entry" else (1 if kv[0] == ".text.boot_low" else 2), -kv[1][2], kv[0]),
    )
    for sec_name, (kind, align, size) in ordered_groups:
        if sec_name == ".entry":
            if 0x2080 + size > 0x2100:
                raise RuntimeError(f"Boot ROM .entry overflow: 0x2080 + {size} > 0x2100")
            layout["sections"].append({
                "name": sec_name,
                "runtime_addr": 0x2080,
                "bank_context": "boot",
                "kind": "code",
            })
        elif sec_name == ".text.boot_low":
            low_rom_cursor = (low_rom_cursor + align - 1) & -align
            if low_rom_cursor + size > 0x4000:
                raise RuntimeError(f"Boot ROM .text.boot_low overflow: {hex(low_rom_cursor)} + {size} > 0x4000")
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
        elif (
            sec_name.startswith(".rodata")
            or sec_name.startswith(".const")
            or sec_name.startswith(".data.")
            or sec_name.startswith(".s760.abi.")
        ):
            if sec_name.startswith(".data."):
                sym_name = sec_name[len(".data."):]
                if sym_name in mutable_globals:
                    raise RuntimeError(
                        f"Boot ROM forbids initialized mutable global in {sec_name!r}; "
                        "mark const or zero-initialize into .bss"
                    )
            # Read-only data and ABI records live in EPROM via data2=0780.
            # Older compiler objects can also carry read-only bytes in .data.<sym>.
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
        else:
            raise ValueError(
                f"Boot ROM forbids initialized mutable section {sec_name!r} ({size}B); "
                "use const (for .rodata) or zero-initialized static (for .bss)"
            )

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

    # Populate MCS-96 vector table (0x2000..0x2017 and 0x2020..0x207F) with boot_vec_trap,
    # preserving 0x2018 = 0xFF (disabled-EPROM CCR) and 0x2019..0x201F reserved bytes.
    if "boot_vec_trap" not in symbols:
        raise RuntimeError("Missing boot_vec_trap symbol in clean-room boot ROM")
    trap_addr = int(symbols["boot_vec_trap"]) & 0xFFFF
    rom_bytes = bytearray(out_bin.read_bytes())
    vec_lo, vec_hi = trap_addr & 0xFF, (trap_addr >> 8) & 0xFF
    for off in list(range(0x2000, 0x2018, 2)) + list(range(0x2020, 0x2080, 2)):
        rom_bytes[off] = vec_lo
        rom_bytes[off + 1] = vec_hi
    # Reserved bytes 0x2019..0x201F = 0xFF matching stock Roland IC15 EPROM (BR-L7)
    for off in range(0x2019, 0x2020):
        rom_bytes[off] = 0xFF
    if rom_bytes[0x2018] != 0xFF:
        raise RuntimeError(f"Expected disabled-EPROM CCR 0xFF at 0x2018, got {hex(rom_bytes[0x2018])}")
    out_bin.write_bytes(bytes(rom_bytes))

    meta = {
        "image": str(out_bin),
        "image_sha256": digest(out_bin),
        "image_bytes": out_bin.stat().st_size,
        "vec_trap_addr": hex(trap_addr),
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
