# Assembly startup and display

Copy this entire directory to a new project directory. Its relative include and
source paths remain valid. With an extracted SDK at `D:/SDK/installed`:

```powershell
python -I D:/SDK/installed/compiler/sdk/s760.py build D:/projects/assembly/project.json -o D:/projects/assembly/output
python -I D:/SDK/installed/compiler/sdk/run_assembly.py --output D:/projects/assembly/output --work D:/projects/assembly/native --mame D:/native/mames760.exe --rom D:/private/Roland_S-760_v1.11.BIN
```

Use a new native work directory for each run. The native executable must support
the project's real IC15 loader and read-only Lua observation. No original OS
disk is required. The ROM is privately provisioned and never distributed.

The program establishes its bank selectors and stack, clears 16 bytes of BSS,
checks initialized data and a stack round trip, computes
`(0x1234 + 0x0102) XOR 0x4321 = 0x5017`, and draws a white 64×32 rectangle at
the upper left of an otherwise black 640×240 CRT. A loop increments the result
counter while writing display data. The observer checks all loaded bytes,
named entry/loop contexts, result words, controller writes and every RGB pixel.
`acceptance.json` records a pass only after these checks; `replay.json` records
exact input hashes, environment and command. Physical execution is unqualified.

The project caps initialized sections at 16 KiB and zero fill at 16 bytes.
The explicit layout reserves 4 KiB each for stack and heap and 16 KiB for DMA;
this example disables interrupts and does not use an allocated heap.
