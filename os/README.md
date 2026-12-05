# S-760 Next-Gen OS (`os/`)

Ground-up operating system for the Roland S-760, built on the qualified C11/C++17/MCS-96 toolchain (`compiler/`).

## Design Goals
- **100% OS 2.24 disk/SCSI compatibility** (canonical Roland S-7xx storage format; extended modern metadata kept outside classic Roland records).
- **320×400 / 320×200 pixel-addressable RF5C16A graphics** with a low-RAM dirty-rectangle scanline compositor and batched VDP writes.
- **Unified GB-6 + Mouse + Front Panel input** with release-gated buttons and quick-action shortcuts.
- **BlueSCSI / SCSI image browsing**, Roland/Akai/WAV import, and modern sampler workflow tools.

## Building

From the repository root:

```powershell
python os/build_os.py --output temp/work/os-next
```

This builds the C runtime (cached under `temp/work/os-next/rt`), compiles `os/src/*.c` together with the qualified BSP (`compiler/bsp/`), and emits an IC15-bootable floppy image at `temp/work/os-next/S760NEXT.IMG`.
