; =============================================================================
; Roland S-760 Clean-Room IC15 Boot ROM — Reset, MMIO & Handoff Runtime
; Target: Intel S80C196KB (16 MHz), AM27C256 32 KB EPROM (0x0000..0x7FFF)
; =============================================================================

.section .entry,align=2
.global entry
entry:
    DI
    LDB     #0,0x08             ; INT_MASK  = 0
    LDB     #0,0x13             ; INT_MASK1 = 0
    ; Establish IC15 ROM fetch context [0780, 0790, 07A0, 07B0]
    LD      #0x0780,0x40
    ST      0x40,0x0100[0]
    LD      #0x0790,0x40
    ST      0x40,0x0102[0]
    LD      #0x07A0,0x40
    ST      0x40,0x0104[0]
    LD      #0x07B0,0x40
    ST      0x40,0x0106[0]
    ; Establish IC15 data context [03F0 (Stack in Work RAM), 03F0 (Work RAM), 0780 (.rodata in EPROM), 0400 (MMIO)]
    LD      #0x03F0,0x40
    ST      0x40,0x0108[0]
    LD      #0x03F0,0x40
    ST      0x40,0x010A[0]
    LD      #0x0780,0x40
    ST      0x40,0x010C[0]
    LD      #0x0400,0x40
    ST      0x40,0x010E[0]
    ; Stack at 0x1FFE in 03F0 Work RAM (physical 0x0FDFFE, inside compiler [0x1000..0x2000] guard)
    LD      #0x1FFE,0x18
    ; Acknowledge IC4 DMA / reset control baseline
    CLRB    0x40
    STB     0x40,0x011D[0]
    ST      0,0x0118[0]
    ; Clear Boot ROM .bss window (0x7FC0..0x7FFF in 03F0 Work RAM)
    LD      #0x7FC0,0x42
    LD      #0x0020,0x44
bss_zero_loop:
    ST      0,[0x42]+
    DEC     0x44
    JNE     bss_zero_loop
    ; Jump to C entry point boot_main() in fetch window 1 (0x4000..0x7FFF)
    LCALL   boot_main
halt_loop:
    SJMP    halt_loop

; -----------------------------------------------------------------------------
; Low-level ABI-v1 hardware helpers (resident in fetch window 0: 0x2100..0x23FF)
; -----------------------------------------------------------------------------
.section .text.boot_low,align=2

.global boot_read8
.type boot_read8,function
boot_read8:
    LD      2[0x18],0x40
    CLR     0x20
    LDB     [0x40],0x20
    RET

.align 2
.global boot_write8
.type boot_write8,function
boot_write8:
    LD      2[0x18],0x40
    LDB     4[0x18],0x42
    STB     0x42,[0x40]
    RET

.align 2
.global boot_read16
.type boot_read16,function
boot_read16:
    LD      2[0x18],0x40
    LD      [0x40],0x20
    RET

.align 2
.global boot_write16
.type boot_write16,function
boot_write16:
    LD      2[0x18],0x40
    LD      4[0x18],0x42
    ST      0x42,[0x40]
    RET

.align 2
.global boot_timer_now
.type boot_timer_now,function
boot_timer_now:
    LD      0x0A,0x20
    RET

; void boot_copy_phys(uint16_t dst_page_sel, uint16_t dst_off, const void *src, uint16_t len_bytes)
; Temporarily maps data window 2 (0x8000..0xBFFF) to dst_page_sel, copies len_bytes
; from src (in 03F0 work RAM 0x4000..0x7FFF) to 0x8000+dst_off, restores 0x0798.
.align 2
.global boot_copy_phys
.type boot_copy_phys,function
boot_copy_phys:
    LD      2[0x18],0x40        ; dst_page_sel (multiple of 0x10)
    LD      4[0x18],0x42        ; dst_off (0x0000..0x3FFF)
    LD      6[0x18],0x44        ; src ptr
    LD      8[0x18],0x46        ; len_bytes
    CMP     #0,0x46
    JE      copy_done
    ADD     #0x8000,0x42        ; logical dst in window 2
    ST      0x40,0x010C[0]      ; map data2 -> target physical 16 KB page
copy_loop:
    LDB     [0x44]+,0x48
    STB     0x48,[0x42]+
    DEC     0x46
    JNE     copy_loop
    LD      #0x0780,0x40
    ST      0x40,0x010C[0]      ; restore .rodata EPROM window data2
copy_done:
    RET

; uint16_t boot_test_ram_page(uint16_t page_sel)
; Tests 16 KB physical RAM page (stride 64 bytes across 0x8000..0xBFFF) with 0x55AA / 0xAA55.
; Returns 1 on PASS, 0 on FAIL. Restores data2 = 0x0780.
.align 2
.global boot_test_ram_page
.type boot_test_ram_page,function
boot_test_ram_page:
    LD      2[0x18],0x40        ; page_sel
    ST      0x40,0x010C[0]      ; map data2 -> target 16 KB page
    LD      #0x8000,0x42
    LD      #256,0x44           ; 256 x 64B = 16 KB
    LD      #0x55AA,0x46
    LD      #0xAA55,0x48
ram_test_loop:
    ST      0x46,[0x42]
    LD      [0x42],0x4A
    CMP     0x46,0x4A
    JNE     ram_test_fail
    ST      0x48,[0x42]
    LD      [0x42],0x4A
    CMP     0x48,0x4A
    JNE     ram_test_fail
    ST      0,[0x42]
    ADD     #64,0x42
    DEC     0x44
    JNE     ram_test_loop
    LD      #1,0x20
    SJMP    ram_test_exit
ram_test_fail:
    CLR     0x20
ram_test_exit:
    LD      #0x0780,0x40
    ST      0x40,0x010C[0]
    RET

; void boot_handoff(void)
; Exact Roland S-760 IC15 -> OS handoff contract:
;   DI, data=[0780, 03F0, 0798, 0400], fetch=[0780, 0790, 07A0, 0000], LJMP 0xC000
.align 2
.global boot_handoff
.type boot_handoff,function
boot_handoff:
    DI
    LDB     #0,0x08
    LDB     #0,0x13
    LD      #0x0780,0x40
    ST      0x40,0x0108[0]
    LD      #0x03F0,0x40
    ST      0x40,0x010A[0]
    LD      #0x0798,0x40
    ST      0x40,0x010C[0]
    LD      #0x0400,0x40
    ST      0x40,0x010E[0]
    LD      #0x0780,0x40
    ST      0x40,0x0100[0]
    LD      #0x0790,0x40
    ST      0x40,0x0102[0]
    LD      #0x07A0,0x40
    ST      0x40,0x0104[0]
    ST      0,0x0106[0]         ; fetch window 3 -> physical 0x000000 (OS entry!)
    LJMP    0xC000
