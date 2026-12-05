.section .text.irq_session,align=2
.global irq_execute
.type irq_execute,function
irq_execute:
 PUSHA
 DI
 LDB #0,0x14
 LDB #0,0x13
 LDB #0x28,8
 ANDB #0xd7,9
 LDB #0x10,0x14
 EI
 NOP
 LCALL irq_body
 DI
 ANDB #0xd7,9
 POPA
 RET
