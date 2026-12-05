# Authored assembly cold-boot fixture

This program boots through the identified IC15 v1.11 ROM and the real native
floppy loader. It contains newly authored assembly and requires no resident
Roland disk-OS routines or annotated firmware bytes.

From the repository root, with the native executable and private firmware
available, run this command with a fresh output directory:

```powershell
python -m compiler.s760_assembly_probe --work temp/work/my-assembly-boot
```

The command builds a 1,474,560-byte disk and maps, launches a fresh native process
with isolated media/NVRAM/configuration, and saves the raw observation, exact
replay command, full loaded bytes, actual CRT frame and a PNG. Required inputs
default to `mame-source/mames760.exe`, `roms/BOOT/Roland_S-760_v1.11.BIN`, and
the private root `S760224.IMG`. `S760_MAME_EXE` and `S760_IC15_ROM` override the
first two locations. Absent prerequisites fail the command; developer pytest
tests skip explicitly, which cannot qualify an acceptance gate.

The `ic15-loaded-disk` profile puts the entry at C000, startup at C080 and main
code at C400. The ROM loads file 4800..1007FF into physical RAM 0..FBFFF.
Entry establishes fetch selectors 0000/0010/0020/0000 and data selectors
0000/0010/0020/0400, sets SP=1800, seeds all sixteen BSS bytes with C7, and clears
them. Initialized data comes from the verified loader span. The guest checks a
BEEF initialized word, an independent BEEF stack round trip, and
`(1234 + 0102) XOR 4321 = 5017`, recording results at logical 0200.

The source uses the canonical native `include/s760_registers.inc` equates.
Legacy flat VDP display-enable/VRAM names are excluded from that include.

The guest clears all 128 KiB of native VDP VRAM, selects its own matrix/font/
graphics bases, hides the cursor, and draws a white 64-by-32 rectangle at the
upper left of an otherwise black 640-by-240 CRT. Each iteration of the named
`main_loop` rewrites one graphics word and increments the guest counter.
The native VDP transaction ports are E800/E802 (low/high data), E804/E806
(word pointer), and E808 (command), under data selector3=0400. These are the
implemented native protocol in `s760_state::native_vdp_w`/`crt_update`, not a
claim of measured silicon parity or the historical flat E818 convenience name.

Read-only Lua taps distinguish the original ROM handoff, mapped guest entry,
seed/clear operations, named loop/result stores and actual VDP stores. Validation
compares every loaded byte and every rendered RGB pixel against independent
expected values. Five fresh-process negative controls cover wrong image, bad
entry, wrong computation, omitted display writes and incorrect loop bank state.
Property11 corrupts mandatory witnesses from the actual positive record and
requires rejection; those host mutations are not additional native boots.

Reservations describe authored stack/heap/DMA/control/vector ownership, not
stock-OS ownership. Interrupts stay disabled; vector installation, interrupt ABI,
C/C++ initialization, normal termination and general runtime facilities remain
later spec tasks. This fixture establishes an assembly foundation, not full
C/C++ support or physical S-760 acceptance.
