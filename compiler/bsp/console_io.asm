; Fixed-near buffered VDP transaction, <=128 words. No font or unowned memory.
; PUSHA/POPA preserve caller state; one selector3 mapping per bounded block.
.equ SDK_CONSOLE_BUSY,0
.equ SDK_CONSOLE_BAD_RESTORE,0
.section .text.sdk_console_batch,align=2
.global __s760_console_batch,__s760_console_mapped,__s760_console_restored
.type __s760_console_batch,function
__s760_console_batch:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 LD 6[0x18],0x44
 LD 8[0x18],0x46
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 CLR 0x52
 CLR 0x54
 CLR 0x5c
 LD 0x0a,0x5a

 LD #1,0x20
 CMP #0,0x46
 JE sdk_console_batch_invalid
 CMP #129,0x46
 JC sdk_console_batch_invalid
 CMP #0x800,0x42
 JNC sdk_console_batch_invalid
 LD 0x42,0x48
 ADD 0x46,0x48
 JC sdk_console_batch_invalid
 CMP #0x4a81,0x48
 JC sdk_console_batch_invalid
 CMP #0x200,0x44
 JNC sdk_console_batch_invalid
 JBS 0x44,0,sdk_console_batch_invalid
 LD 0x46,0x48
 SHL 0x48,#1
 ADD 0x44,0x48
 JC sdk_console_batch_invalid
 CMP #0xc001,0x48
 JC sdk_console_batch_invalid
 CMP #8,0x40
 JE sdk_console_batch_valid
sdk_console_batch_invalid:
 LJMP sdk_console_batch_return
sdk_console_batch_valid:
 LD #0x400,0x48
 ST 0x48,0x10e[0]
__s760_console_mapped:
 LCALL sdk_console_batch_ready
 CMP #0,0x20
 JNE sdk_console_batch_return
 STB 0x40,0xe808[0]
 STB 0x43,0xe806[0]
 STB 0x42,0xe804[0]
sdk_console_batch_word:
 LCALL sdk_console_batch_ready
 CMP #0,0x20
 JNE sdk_console_batch_return
 CMP #8,0x40
 JNE sdk_console_batch_read
 LD [0x44]+,0x4e
 STB 0x4f,0xe802[0]
 STB 0x4e,0xe800[0]
 SJMP sdk_console_batch_next
sdk_console_batch_read:
 LDB 0xe802[0],0x4f
 LDB 0xe800[0],0x4e
 ST 0x4e,[0x44]+
sdk_console_batch_next:
 DEC 0x46
 JNE sdk_console_batch_word
 CLR 0x20
sdk_console_batch_return:
 ; Include final data transaction in tick accumulation before reporting.
 LCALL sdk_console_batch_clock




 POP 0x48
.if SDK_CONSOLE_BAD_RESTORE
 LD #0x20,0x48
.endif
 ST 0x48,0x10e[0]
__s760_console_restored:
 POPA
 RET
sdk_console_batch_clock:
 LD 0x0a,0x58
 LD 0x58,0x50
 SUB 0x5a,0x50
 CMP 0x5c,0x50
 JNC sdk_console_batch_clock_add
 LD 0x50,0x5c
sdk_console_batch_clock_add:
 ADD 0x50,0x52
 ADDC #0,0x54
 LD 0x58,0x5a
 RET
sdk_console_batch_ready:
 LDB 0xe808[0],0x4e
.if SDK_CONSOLE_BUSY
 CLRB 0x4e
.endif
 JBS 0x4e,1,sdk_console_batch_ready_ok
 CLR 0x56
 LD #0xffff,0x4c
sdk_console_batch_poll:
 LCALL sdk_console_batch_clock
 ADD 0x50,0x56
 JC sdk_console_batch_timeout
 LDB 0xe808[0],0x4e
.if SDK_CONSOLE_BUSY
 CLRB 0x4e
.endif
 JBS 0x4e,1,sdk_console_batch_ready_ok
 CMP #30000,0x56
 JC sdk_console_batch_timeout
 DEC 0x4c
 JNE sdk_console_batch_poll
sdk_console_batch_timeout:
 LD #7,0x20
 RET
sdk_console_batch_ready_ok:
 CLR 0x20
 RET
