# S-760 basic BSP

The version1 [C/C++ API](../sysroot/include/s760/bsp.h) is implemented by
`basic.c` and `io.asm`. See the [contract and examples](../targets/s760/bsp-basic.md)
for supported configurations, ownership, timeouts, ISR rules and native tests.

Compile `basic.c` with the identified target compiler and assemble `io.asm` with
the source-first assembler. Link both with the ABI-v1 C runtime and authored
startup/IRQ wrappers. The example builder does these separate compilation steps
and records every resulting object. No Roland disk-OS service is called.
The [media/audio API](../targets/s760/bsp-media.md) adds `media.c`, `wave.asm` and
`s760/media.h` for floppy/SCSI, DMA, sample memory, playback and capture.
The SDK example builders include these sources automatically. Default wave
transfers own initialization and host-memory gate handling; the separately
named DMA entry point remains experimental. See the contract for qualification
limits and caller ownership requirements.

The [public console](../targets/s760/console.md) adds `console.c`,
`console_io.asm` and `s760/console.h`. `s760_console_open()` selects the saved
boot controller and bounded batch rendering by default. Its ordinary C/C++
example is `console-sdk`; S760UI1 passed physical qualification for GB-6 + CRT, including clean startup. Other physical controller profiles are not implied.
