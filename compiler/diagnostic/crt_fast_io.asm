; Fixed-near buffered VDP transaction, <=128 words. No font or unowned memory.
; PUSHA/POPA preserve caller state; one selector3 mapping per bounded block.
.equ CRT_BUSY,0
.equ CRT_BAD_RESTORE,0
.section .text.crt_batch,align=2
.global diag_crt_batch,crt_batch_ticks,crt_batch_end,crt_batch_start,crt_batch_gap
.type diag_crt_batch,function
diag_crt_batch:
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
 ST 0x5a,crt_batch_start[0]
 LD #1,0x20
 CMP #0,0x46
 JE crt_batch_invalid
 CMP #129,0x46
 JC crt_batch_invalid
 CMP #0x800,0x42
 JNC crt_batch_invalid
 LD 0x42,0x48
 ADD 0x46,0x48
 JC crt_batch_invalid
 CMP #0x8901,0x48
 JC crt_batch_invalid
 CMP #0x1200,0x44
 JNC crt_batch_invalid
 JBS 0x44,0,crt_batch_invalid
 LD 0x46,0x48
 SHL 0x48,#1
 ADD 0x44,0x48
 JC crt_batch_invalid
 CMP #0x4001,0x48
 JC crt_batch_invalid
 CMP #8,0x40
 JE crt_batch_valid
 CMP #0x0a,0x40
 JE crt_batch_valid
crt_batch_invalid:
 LJMP crt_batch_return
crt_batch_valid:
 LD #0x400,0x48
 ST 0x48,0x10e[0]
 LCALL crt_batch_ready
 CMP #0,0x20
 JNE crt_batch_return
 STB 0x40,0xe808[0]
 STB 0x43,0xe806[0]
 STB 0x42,0xe804[0]
crt_batch_word:
 LCALL crt_batch_ready
 CMP #0,0x20
 JNE crt_batch_return
 CMP #8,0x40
 JNE crt_batch_read
 LD [0x44]+,0x4e
 STB 0x4f,0xe802[0]
 STB 0x4e,0xe800[0]
 SJMP crt_batch_next
crt_batch_read:
 LDB 0xe802[0],0x4f
 LDB 0xe800[0],0x4e
 ST 0x4e,[0x44]+
crt_batch_next:
 DEC 0x46
 JNE crt_batch_word
 CLR 0x20
crt_batch_return:
 ; Include final data transaction in tick accumulation before reporting.
 LCALL crt_batch_clock
 ST 0x52,crt_batch_ticks[0]
 ST 0x54,crt_batch_ticks+2[0]
 ST 0x5a,crt_batch_end[0]
 ST 0x5c,crt_batch_gap[0]
 POP 0x48
.if CRT_BAD_RESTORE
 LD #0x400,0x48
.endif
 ST 0x48,0x10e[0]
 POPA
 RET
crt_batch_clock:
 LD 0x0a,0x58
 LD 0x58,0x50
 SUB 0x5a,0x50
 CMP 0x5c,0x50
 JNC crt_batch_clock_add
 LD 0x50,0x5c
crt_batch_clock_add:
 ADD 0x50,0x52
 ADDC #0,0x54
 LD 0x58,0x5a
 RET
crt_batch_ready:
 CLR 0x56
 LD #0xffff,0x4c
crt_batch_poll:
 LCALL crt_batch_clock
 ADD 0x50,0x56
 JC crt_batch_timeout
 LDB 0xe808[0],0x4e
.if CRT_BUSY
 CLRB 0x4e
.endif
 JBS 0x4e,1,crt_batch_ready_ok
 CMP #30000,0x56
 JC crt_batch_timeout
 DEC 0x4c
 JNE crt_batch_poll
crt_batch_timeout:
 LD #7,0x20
 RET
crt_batch_ready_ok:
 CLR 0x20
 RET
; Independent direct-call selector probe, before C bank veneers can restore it.
.align 2
.global diag_crt_state_test
.type diag_crt_state_test,function
diag_crt_state_test:
 LD 2[0x18],0x40
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 SUB #8,0x18
 LD #8,0x42
 ST 0x42,0[0x18]
 LD #0xc00,0x42
 ST 0x42,2[0x18]
 ST 0x40,4[0x18]
 LD #128,0x42
 ST 0x42,6[0x18]
 LD #0x20,0x42
 ST 0x42,0x10e[0]
 LCALL diag_crt_batch
 ADD #8,0x18
 LD 0x10e[0],0x42
 CMP #0x20,0x42
 JE crt_state_return
 LD #31,0x20
crt_state_return:
 POP 0x42
 ST 0x42,0x10e[0]
 POPA
 RET
.section .bss.crt_batch,kind=bss,align=2
crt_batch_ticks: .zero 4
crt_batch_end: .zero 2
crt_batch_start: .zero 2
crt_batch_gap: .zero 2
