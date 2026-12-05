# Roland S-760 MCS-96 Compiler and SDK Manual

**Target CPU:** Intel S80C196KB (16-bit MCS-96, 16,000,000 Hz, 16 KB banked windows)

---

## Table of Contents

1. [Chapter 1 — Toolchain Architecture and 16 KB Banking](01-architecture-and-banking.md)
2. [Chapter 2 — Build Commands and BSP API Reference](02-building-and-bsp-api.md)
3. [Chapter 3 — 16 MHz Hardware Optimization and Qualification](03-optimization-and-qualification.md)

---

## 1. Overview

The S-760 compiler toolchain builds assembly, C11, and C++17 code into bootable `.IMG` disks and `.BIN` boot ROMs. It includes a relocating MCS-96 assembler, a bank-aware linker, a freestanding C/C++ runtime, and a hardware Board Support Package (BSP).

### Build Pipeline

```mermaid
flowchart LR
    SRC["C11 / C++17 / MCS-96 ASM"] --> COMP["Clang / MCS-96 Assembler"]
    COMP --> OBJ["Relocatable .s76o Modules"]
    OBJ --> BANK["16 KB Bank Planner"]
    BANK --> LINK["Relocating Linker + Build Map"]
    LINK --> IMG["S760NEXT.IMG / S760FX.IMG / .BIN"]
    IMG --> RUN["16 MHz Native MAME or Hardware"]
```

### Built Target Gallery (CRT and Graphical LCD)

| OS Next Dark CRT / LCD | OS Next Light CRT / LCD | S-760FX CRT / LCD |
| :---: | :---: | :---: |
| ![OS Next Dark CRT](../screenshots/osnext-patch-crt.png) | ![OS Next Light CRT](../screenshots/osnext-light-theme-crt.png) | ![S-760FX CRT](../screenshots/s760fx-page1-flt-crt.png) |
| ![OS Next Dark LCD](../screenshots/osnext-patch-lcd.png) | ![OS Next System LCD](../screenshots/osnext-system-lcd.png) | ![S-760FX LCD](../screenshots/s760fx-page1-flt-lcd.png) |
