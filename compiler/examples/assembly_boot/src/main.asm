; Authored native assembly foundation. Operand order: source, destination.
.include "s760_registers.inc"
.equ DRAW,1
.equ BAD_RESULT,0
.equ BAD_BANK,0
.section .entry
entry: DI
    LD #0,0x40
    ST 0x40,0x100[0]
    ST 0x40,0x108[0]
    ST 0x40,0x106[0]
    LD #0x10,0x40
    ST 0x40,0x102[0]
    ST 0x40,0x10a[0]
    LD #0x20,0x40
    ST 0x40,0x104[0]
    ST 0x40,0x10c[0]
    LD #0x400,0x40
    ST 0x40,0x10e[0]
    LJMP startup
.section .start
startup:
    LD #0x1800,0x18
    LD #result,0x42
    LD #16,0x44
    LDB #0xc7,0x40
seed_bss:
    STB 0x40,[0x42]+
bss_seed_written:
    DEC 0x44
    JNE seed_bss
    LD #result,0x42
    LD #16,0x44
    CLRB 0x40
clear_bss:
    STB 0x40,[0x42]+
bss_clear_written:
    DEC 0x44
    JNE clear_bss
    LD #0x7607,0x40
    ST 0x40,result[0]
entry_seen:
    LJMP main
.section .text
main:
    LD initialized[0],0x48
    ST 0x48,result+10[0]
    PUSH #0xbeef
    POP 0x48
    ST 0x48,result+12[0]
    LD #0x1234,0x48
.if BAD_RESULT
    ADD #0x0103,0x48
.else
    ADD #0x0102,0x48
.endif
    XOR #0x4321,0x48
    ST 0x48,result+2[0]
.if DRAW
    CLRB 0x40
    STB 0x40,VDP_ADDRESS_LOW[0]
    STB 0x40,VDP_ADDRESS_HIGH[0]
    LDB #8,0x40
    STB 0x40,VDP_COMMAND[0]
    CLRB 0x40
    CLR 0x44
clear_vram:
    STB 0x40,VDP_DATA_HIGH[0]
    STB 0x40,VDP_DATA_LOW[0]
    DEC 0x44
    JNE clear_vram
    LDB #0x10,0x40
    STB 0x40,VDP_MATRIX_BASE[0]
    CLRB 0x40
    STB 0x40,VDP_FONT_BASE[0]
    LDB #0x30,0x40
    STB 0x40,VDP_GRAPHICS_BASE[0]
    CLRB 0x40
    STB 0x40,VDP_CURSOR_X_LOW[0]
    STB 0x40,VDP_CURSOR_Y[0]
    LDB #2,0x40
    STB 0x40,VDP_CURSOR_X_HIGH[0]
    LD #0x3000,0x46
    LD #32,0x4c
row:
    STB 0x46,VDP_ADDRESS_LOW[0]
    STB 0x47,VDP_ADDRESS_HIGH[0]
    LD #4,0x4a
cell:
    LDB #0xff,0x40
    STB 0x40,VDP_DATA_HIGH[0]
    STB 0x40,VDP_DATA_LOW[0]
    CLRB 0x40
    STB 0x40,VDP_DATA_HIGH[0]
    LDB #0xff,0x40
    STB 0x40,VDP_DATA_LOW[0]
    DEC 0x4a
    JNE cell
    ADD #80,0x46
    DEC 0x4c
    JNE row
.endif
    LD #0xa55a,0x40
    ST 0x40,result+6[0]
.if BAD_BANK
    LD #0x11,0x40
    ST 0x40,0x10a[0]
.endif
main_loop:
.if DRAW
    CLRB 0x40
    STB 0x40,VDP_ADDRESS_LOW[0]
    LDB #0x30,0x40
    STB 0x40,VDP_ADDRESS_HIGH[0]
    LDB #0xff,0x40
    STB 0x40,VDP_DATA_HIGH[0]
    STB 0x40,VDP_DATA_LOW[0]
.endif
display_written:
    LD result+4[0],0x4e
    INC 0x4e
    ST 0x4e,result+4[0]
loop_seen:
    SJMP main_loop
.section .result,kind=bss
result: .zero 16
.section .data
initialized: .word 0xbeef
