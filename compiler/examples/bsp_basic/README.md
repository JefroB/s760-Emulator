# Basic BSP example

This authored C++ application calls the separately compiled C BSP and assembly
control/MMIO bridges. It draws and reinitializes the LCD, draws a CRT rectangle,
reads panel/mouse or GB-6/encoder input, exchanges MIDI bytes and handles actual
TIMER1/HSO interrupts. See [the BSP contract](../../targets/s760/bsp-basic.md).

Run through `tests/toolchain/test_bsp_basic.py`. Its observer provides external
input, verifies exact device effects and preserves private replay artifacts.
All four supported optimizations keep the normal exceptions/RTTI compile profile.
