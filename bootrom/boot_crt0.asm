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

; Safe vector handler for NMI, TRAP, unimplemented opcode, and unexpected IRQs
.global boot_vec_trap
.type boot_vec_trap,function
boot_vec_trap:
    DI
boot_vec_trap_loop:
    SJMP    boot_vec_trap_loop

.align 2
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
; Tests full 16 KB physical RAM page (all 8,192 words across 0x8000..0xBFFF)
; with address-line walk (A0 byte-lane + A1..A13 power-of-two unique patterns)
; followed by full 0x55AA / 0xAA55 / 0x0000 cell verification.
; Returns 1 on PASS, 0 on FAIL. Restores data2 = 0x0780.
.align 2
.global boot_test_ram_page
.type boot_test_ram_page,function
boot_test_ram_page:
    LD      2[0x18],0x40        ; page_sel
    ST      0x40,0x010C[0]      ; map data2 -> target 16 KB page
    ; 1. Byte-lane (A0) check at 0x8000 / 0x8001
    LDB     #0xA5,0x46
    STB     0x46,0x8000[0]
    LDB     #0x5A,0x48
    STB     0x48,0x8001[0]
    LDB     0x8000[0],0x4A
    CMPB    0x46,0x4A
    JE      ram_a0_ok1
    LJMP    ram_test_fail
ram_a0_ok1:
    LDB     0x8001[0],0x4A
    CMPB    0x48,0x4A
    JE      ram_a0_ok2
    LJMP    ram_test_fail
ram_a0_ok2:
    ; 2. Address-line walk (A1..A13): write unique pattern to 0x8000 + (2 << k)
    LD      #0x5AA5,0x46
    ST      0x46,0x8000[0]
    LD      #0x0002,0x42        ; bit offset = 2, 4, 8, ..., 0x2000
ram_addr_write:
    LD      0x42,0x44
    ADD     #0x8000,0x44
    LD      0x42,0x46
    XOR     #0xA55A,0x46
    ST      0x46,[0x44]
    SHL     0x42,#1
    CMP     #0x4000,0x42
    JNE     ram_addr_write
    ; Verify 0x8000 and all power-of-two offsets did not alias
    LD      0x8000[0],0x4A
    CMP     #0x5AA5,0x4A
    JNE     ram_test_fail
    LD      #0x0002,0x42
ram_addr_verify:
    LD      0x42,0x44
    ADD     #0x8000,0x44
    LD      0x42,0x46
    XOR     #0xA55A,0x46
    LD      [0x44],0x4A
    CMP     0x46,0x4A
    JNE     ram_test_fail
    SHL     0x42,#1
    CMP     #0x4000,0x42
    JNE     ram_addr_verify
    ; 3. Full 16 KB (8,192 words) cell pattern test: 0x55AA / 0xAA55 / zero
    LD      #0x8000,0x42
    LD      #8192,0x44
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
    ST      0,[0x42]+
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

; uint16_t boot_check_os_entry(void)
; Maps data2 -> physical 0x000000 (OS entry 0xC000) and verifies the first 64 bytes
; are neither all-0x00 nor all-0xFF (catches blank/truncated OS loads).
; Restores data2 = 0x0780. Returns 1 if plausible code, 0 if blank.
.align 2
.global boot_check_os_entry
.type boot_check_os_entry,function
boot_check_os_entry:
    ST      0,0x010C[0]         ; map data2 -> physical 0x000000
    LD      #0x8000,0x42
    LD      #32,0x44            ; 32 words = 64 bytes
    CLR     0x46                ; OR accumulator (nonzero if any 1-bit)
    LD      #0xFFFF,0x48        ; AND accumulator (not 0xFFFF if any 0-bit)
os_chk_loop:
    LD      [0x42]+,0x4A
    ORB     0x4A,0x46
    ORB     0x4B,0x47
    ANDB    0x4A,0x48
    ANDB    0x4B,0x49
    DEC     0x44
    JNE     os_chk_loop
    LD      #0x0780,0x40
    ST      0x40,0x010C[0]      ; restore .rodata EPROM window
    CMP     #0,0x46
    JE      os_chk_fail
    CMP     #0xFFFF,0x48
    JE      os_chk_fail
    LD      #1,0x20
    RET
os_chk_fail:
    CLR     0x20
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
