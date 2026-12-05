; ABI-v1 leaf MMIO transactions. Save/restore data selector3 and complete IRQ
; state around each access. Ordinary code, stack and fixed near data are stable.
.section .text.bsp_io,align=2
.global __s760_bsp_read,__s760_bsp_write,s760_timer_now,__s760_bsp_arm,__s760_bsp_write_restored
.type __s760_bsp_read,function
__s760_bsp_read:
 LD 2[0x18],0x40
 PUSHA
 PUSH 0x10e[0]
 LD #0x400,0x42
 ST 0x42,0x10e[0]
 CLR 0x20
 LDB [0x40],0x20
 POP 0x42
 ST 0x42,0x10e[0]
 POPA
 RET
.align 2
.global __s760_bsp_read16
.type __s760_bsp_read16,function
__s760_bsp_read16:
 LD 2[0x18],0x40
 PUSHA
 PUSH 0x10e[0]
 LD #0x400,0x42
 ST 0x42,0x10e[0]
 LD [0x40],0x20
 POP 0x42
 ST 0x42,0x10e[0]
 POPA
 RET
.align 2
.global __s760_bsp_crt_zero128
.type __s760_bsp_crt_zero128,function
__s760_bsp_crt_zero128:
 LD 2[0x18],0x48
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x42
 ST 0x42,0x10e[0]
 LD #128,0x44
 CLRB 0x40
bsp_crt_zero_loop:
 LD 0x0a,0x4a
bsp_crt_ready:
 LDB 0xe808[0],0x46
 ANDB #2,0x46
 JNE bsp_crt_zero_write
 CMP #0,0x48
 JE bsp_crt_again
 LD 0x0a,0x46
 SUB 0x4a,0x46
 CMP 0x48,0x46
 JNC bsp_crt_ready
 LD #7,0x20
 SJMP bsp_crt_zero_return
bsp_crt_again:
 LD #6,0x20
 SJMP bsp_crt_zero_return
bsp_crt_zero_write:
 STB 0x40,0xe802[0]
 STB 0x40,0xe800[0]
 DEC 0x44
 JNE bsp_crt_zero_loop
 CLR 0x20
bsp_crt_zero_return:
 POP 0x42
 ST 0x42,0x10e[0]
 POPA
 RET
.align 2
.type __s760_bsp_write,function
__s760_bsp_write:
 LD 2[0x18],0x40
 LDB 4[0x18],0x44
 PUSHA
 PUSH 0x10e[0]
 LD #0x400,0x42
 ST 0x42,0x10e[0]
 STB 0x44,[0x40]
 POP 0x42
 ST 0x42,0x10e[0]
__s760_bsp_write_restored:
 POPA
 RET
.align 2
.type s760_timer_now,function
s760_timer_now:
 PUSHA
 LDB #0,0x14
 LD 0x0a,0x20
 POPA
 RET
.align 2
.type __s760_bsp_arm,function
__s760_bsp_arm:
 LD 2[0x18],0x42
 PUSHA
 LDB #0,0x14
 LD 0x0a,0x40
 ADD 0x42,0x40
 LDB #0x18,6
 ST 0x40,4
 POPA
 RET

; DMA count/address registers use one word transaction, matching IC15 4F74/4F9E.
.align 2
.global __s760_bsp_write16
.type __s760_bsp_write16,function
__s760_bsp_write16:
 LD 2[0x18],0x40
 LD 4[0x18],0x44
 PUSHA
 PUSH 0x10e[0]
 LD #0x400,0x42
 ST 0x42,0x10e[0]
 ST 0x44,[0x40]
 POP 0x42
 ST 0x42,0x10e[0]
 POPA
 RET

; Authored equivalent of IC15 motor settling: 50 groups of 256 iterations.
; This is a firmware-matched cycle delay, not a calibrated wall-clock interval.
.align 2
.global __s760_fdc_settle
.type __s760_fdc_settle,function
__s760_fdc_settle:
 PUSHA
 LD #50,0x40
fdc_settle_outer:
 CLRB 0x42
fdc_settle_inner:
 PUSH 0x42
 NOP
 POP 0x42
 DJNZ 0x42,fdc_settle_inner
 DJNZ 0x40,fdc_settle_outer
 POPA
 RET

; Bounded foreground floppy completion. PUSHA holds interrupts for this blocking
; I/O interval and restores masks/PSW/WSR exactly; selector3 is saved separately.
; Return0: count0 and observed ROM latch/ack sequence issued;1: early result;
; 7: timeout. No controller status error is converted to success here.
.align 2
.global __s760_fdc_wait_tc
.type __s760_fdc_wait_tc,function
__s760_fdc_wait_tc:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x44
 ST 0x44,0x10e[0]
fdc_wait_window:
 LD 0x0a,0x46
 LD #65535,0x48
fdc_wait_poll:
 LD 0x118[0],0x4a
 CMP #0,0x4a
 JE fdc_count_complete
 LDB 0xe000[0],0x4e
 ANDB #0xe0,0x4e
 CMPB #0xc0,0x4e
 JE fdc_early_result
 LD 0x0a,0x4a
 SUB 0x46,0x4a
 CMP 0x40,0x4a
 JNC fdc_wait_budget
 DEC 0x42
 JNE fdc_wait_window
 SJMP fdc_wait_timeout
fdc_wait_budget:
 DEC 0x48
 JNE fdc_wait_poll
fdc_wait_timeout:
 LD #7,0x20
 SJMP fdc_wait_restore
fdc_early_result:
 LD #1,0x20
 SJMP fdc_wait_restore
fdc_count_complete:
 ; Original ROM02EA..02FF: OR03, AND FD (clear bit1 only), then011D read.
 LDB 0xf000[0],0x44
 ORB #3,0x44
 STB 0x44,0xf000[0]
 ANDB #0xfd,0x44
 STB 0x44,0xf000[0]
 LDB 0x11d[0],0x44
 LD #1,0x44
 ST 0x44,__s760_fdc_tc[0]
 CLR 0x20
fdc_wait_restore:
 POP 0x44
 ST 0x44,0x10e[0]
 POPA
 RET


; Read the IC15 validated boot-work configuration without changing it.
; Format 2, controller byte 0 panel / 1 mouse / 2 RC100 / 3 patched GB6.
.section .text.boot_controller,align=2
.global __s760_boot_controller
.type __s760_boot_controller,function
__s760_boot_controller:
 PUSHA
 LDB #0,0x14
 PUSH 0x10a[0]
 LD #0x3f0,0x40
 ST 0x40,0x10a[0]
 LD #0xffff,0x20
 LDB 0x4caa[0],0x42
 CMPB #2,0x42
 JNE sdk_boot_restore
 LDB 0x4cb2[0],0x42
 CMPB #0,0x42
 JE sdk_boot_panel
 CMPB #1,0x42
 JE sdk_boot_mouse
 CMPB #2,0x42
 JE sdk_boot_rc100
 CMPB #3,0x42
 JNE sdk_boot_restore
 LD #1,0x20
 SJMP sdk_boot_restore
sdk_boot_panel:
 LD #2,0x20
 SJMP sdk_boot_restore
sdk_boot_mouse:
 CLR 0x20
 SJMP sdk_boot_restore
sdk_boot_rc100:
 LD #3,0x20
sdk_boot_restore:
 POP 0x42
 ST 0x42,0x10a[0]
 POPA
 RET
