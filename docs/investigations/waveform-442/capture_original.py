"""Capture original OS Cut & Splice and W.Graph via normal floppy Load UI.

Example: python docs/investigations/waveform-442/capture_original.py \
    --floppy temp/work/waveform-442/IMPULSES.IMG \
    --out temp/work/waveform-442/recheck-impulses
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from s760_runtime import NativeRuntime, RuntimeConfig  # noqa: E402
from verify_native_scsi_save import controls  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--floppy", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    floppy = args.floppy.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    rom = ROOT / "roms/BOOT/Roland_S-760_v1.11.BIN"
    os_image = ROOT / "roms/System/S760224.IMG"
    cfg = RuntimeConfig(ROOT / "mame-source/mames760.exe", rom, os_image,
                        out / "state", floppy, sound=False, throttle=False)
    with NativeRuntime(cfg) as runtime:
        wait, button, click, shot, _ = controls(runtime, out)
        wait(25)
        button(":NATIVE_MEDIA", "Insert Sample Floppy")
        click(118, 5)   # Disk
        click(80, 22)   # Load
        wait(8)
        click(50, 34)   # Volume row
        click(76, 98)   # Load action
        wait(35)
        click(100, 5)   # Sample menu
        wait(3)
        click(80, 58)   # Cut & Splice
        wait(3)
        shot("cut-splice.png")
        click(142, 90)  # W.Graph
        wait(3)
        shot("wave-graph.png")
    inputs = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (cfg.executable, rom, os_image, floppy)}
    (out / "inputs.json").write_text(json.dumps(inputs, indent=2), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
