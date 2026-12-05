; Stock v1.11 final display control at37ea..380b, with preserved ROM work RAM.
; No unsupported readback of write-only VDP mode register is assumed.
.section .text.crt_boot_mode,align=2
.global diag_crt_boot_mode
.type diag_crt_boot_mode,function
diag_crt_boot_mode:
 PUSHA
 LDB #0,0x14
 PUSH 0x10a[0]
 LD #0x3f0,0x40
 ST 0x40,0x10a[0]
 LDB 0x4d2b[0],0x42
 ANDB #0xc0,0x42
 LD #0xfc,0x20
 CMPB #0x80,0x42
 JNE crt_mode_restore
 LDB 0x4cb5[0],0x42
 CMPB #0,0x42
 JE crt_mode_restore
 LD #0xf8,0x20
crt_mode_restore:
 POP 0x42
 ST 0x42,0x10a[0]
 POPA
 RET
