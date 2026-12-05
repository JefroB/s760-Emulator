; Original-derived one-word transaction; no selector writes between device steps.
.equ OVERLAY_SKIP_DUMMY,0
.equ OVERLAY_WAVE_WRITE_TIMEOUT,0
.equ OVERLAY_SELECTOR_CHURN,0
.section .text.overlay_wave_word,align=2
.global overlay_wave_word
.type overlay_wave_word,function
overlay_wave_word:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 LD 6[0x18],0x44
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #1,0x20
 CMP #2,0x40
 JC word_invalid
 CMP #0xff0,0x42
 JNC word_invalid
 CMP #0x1030,0x42
 JC word_invalid
 CMP #0x1100,0x44
 JNC word_invalid
 JBS 0x44,0,word_invalid
 CMP #0x4000,0x44
 JC word_invalid
 SJMP word_valid
word_invalid:
 LJMP word_return
word_valid:
.if OVERLAY_WAVE_WRITE_TIMEOUT
 CMP #0,0x40
 JE word_map
 LD #7,0x20
 LJMP word_return
.endif
word_map:
 LD #0x400,0x46
 ST 0x46,0x10e[0]
 LD #1,0x46
 ST 0x46,overlay_word_active[0]
 ST 0x46,overlay_wave_stage[0]
 LD 0x42,0x48
 CMP #0,0x40
 JNE word_address
 DEC 0x48
word_address:
 ST 0x48,0xc00e[0]
 ST 0,0xc00c[0]
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
.if OVERLAY_SELECTOR_CHURN
 LD 0x10e[0],0x46
 ST 0x46,0x10e[0]
.endif
 CMP #0,0x40
 JE word_begin_read
 LD [0x44],0x4c
 ST 0x4c,0xc008[0]
 LD #3,0x46
 ST 0x46,overlay_wave_stage[0]
 SJMP word_begin_wait
word_begin_read:
.if OVERLAY_SKIP_DUMMY
.else
 LD 0xc00a[0],0x4c
.endif
 LD #5,0x46
 ST 0x46,overlay_wave_stage[0]
word_begin_wait:
 LD 0x0a,0x50
 LD #0xffff,0x52
word_poll:
 CLR 0x4e
 LDB 0xc000[0],0x4e
 ST 0x4e,overlay_wave_status[0]
 CMP #0,0x40
 JE word_poll_read
 JBS 0x4e,1,word_success
 SJMP word_clock
word_poll_read:
 JBC 0x4e,0,word_read_result
word_clock:
 LD 0x0a,0x54
 SUB 0x50,0x54
 CMP #30000,0x54
 JC word_timeout
 DEC 0x52
 JNE word_poll
word_timeout:
 LD #7,0x20
 SJMP word_return
word_read_result:
 LD 0xc00a[0],0x4c
 ST 0x4c,[0x44]
word_success:
 CLR 0x20
word_return:
 ST 0,overlay_word_active[0]
 POP 0x46
 ST 0x46,0x10e[0]
 POPA
 RET
