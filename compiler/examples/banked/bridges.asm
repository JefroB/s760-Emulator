.section .text.c_bridges,align=2
.global bank_irq_pulse,bank_sentinel,bank_irq_begin,bank_irq_end
.type bank_irq_pulse,function
bank_irq_pulse:
 PUSHA
 LDB #0,0x14
 LDB #0,0x13
 LDB #0x20,8
 EI
 LDB #0x20,9
 NOP
 NOP
 DI
 POPA
 RET
.type bank_irq_begin,function
bank_irq_begin:
 LDB #0,0x14
 LDB #0,0x13
 LDB #0x20,8
 EI
 RET
.type bank_irq_end,function
bank_irq_end:
 DI
 LDB #0,8
 LDB #0,0x13
 RET
.align 2
.type bank_sentinel,function
bank_sentinel:
 PUSH 0x6e
 PUSH 0x6c
 LD #0xbeef,0x6e
 LD #0xcafe,0x6c
 PUSH #0x1234
 PUSH #0x5678
 PUSH #3
 LCALL page_a
 ADD #6,0x18
 ST 0x6e,bank_results+20[0]
 ST 0x6c,bank_results+22[0]
 POP 0x6c
 POP 0x6e
 RET
.section .text.bank_timer,align=2
.global bank_timer_arm
.type bank_timer_arm,function
bank_timer_arm:
 PUSHA
 LDB #0,0x14
 LD 0x0a,0x40
 LD 6[0x18],0x42
 ADD 0x42,0x40
 LDB #0x18,6
 ST 0x40,4
 POPA
 RET
