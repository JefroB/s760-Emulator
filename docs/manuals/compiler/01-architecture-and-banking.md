# Chapter 1 — Toolchain Architecture and 16 KB Banking

[Back to Compiler Manual Index](README.md) | [Next: Chapter 2 — Build Commands and BSP API](02-building-and-bsp-api.md)

---

## 1. Core Toolchain Modules

| Module | Function |
| :--- | :--- |
| `compiler/mcs96_isa.py` | Holds S80C196KB opcode tables and operand encoders. |
| `compiler/mcs96_assembler.py` | Assembles MCS-96 `.asm` files into relocatable `.s76o` objects. |
| `compiler/mcs96_linker.py` | Resolves symbols, applies relocations, and writes `build.map.json`. |
| `compiler/s760_banking.py` | Packs code into 16 KB bank pages and builds resident trampolines. |
| `compiler/s760_os_build.py` | Emits bootable 1.44 MB OS disk images and 32 KB boot ROMs. |
| `compiler/s760_runtime_build.py` | Builds the freestanding C11/C++17 target runtime library. |

---

## 2. S80C196KB Logical Memory Map and Banking Rules

The S80C196KB CPU addresses a 64 KB logical space through four 16 KB bank selectors. Configure `cxx_layout` with these strict hardware boundaries:

```mermaid
flowchart TD
    R0["0x2080..0x5DFF: Fixed Resident Code (code_limit)"]
    R1["0x3080..0x3FFF: Near-Data Region 0 (3.9 KB)"]
    R2["0x5E00..0x7EFF: Near-Data Region 1 (8.4 KB)"]
    R3["0x8000..0xA77F: Near-Data Region 2 (10.1 KB)"]
    R4["0xA780..0xBF7F: Startup Load / .rodata (6.1 KB)"]
    R5["0xC000..0xEFFF: Stack + Banked Code Windows"]
    R6["0xF000..0xFFFF: Resident Bank Trampolines (4 KB max)"]
    R0 --> R1 --> R2 --> R3 --> R4 --> R5 --> R6
```

### Mandatory Layout Constraints

- **Function Window Limit:** Every compiled C or C++ function must stay under `0x4000` bytes (16 KB).
- **Resident Trampoline Limit:** Keep `bank_code_capacity` at `0x1000` (4,096 bytes) to prevent a physical pool collision at `0x3000`/`0xF000`.
- **Contiguous `.bss` Blocks:** Keep each module `.bss` block smaller than one `data_regions` entry. Split large buffers across `.c` files.
- **Immutable Original Firmware:** Never write build artifacts over original `S760224.IMG` or `Roland_S-760_v1.11.BIN` files. Always output to `temp/work/`.
