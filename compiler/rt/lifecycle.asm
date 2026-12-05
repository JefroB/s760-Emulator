.section .text.s760_lifecycle,align=2
.global s760_stop,s760_terminal_loop,s760_lifecycle_fault,s760_unhandled_irq
.type s760_stop,function
s760_stop:
 DI
 LD 2[0x18],0x20
 LD 4[0x18],0x22
 LJMP s760_record_stop
.type s760_unhandled_irq,function
s760_unhandled_irq: PUSHA
 LD #7,0x20
s760_lifecycle_fault:
 DI
 LD #4,0x22
s760_record_stop:
 ST 0x20,s760_exit_record+2[0]
 ST 0x22,s760_exit_record+4[0]
 LD s760_irq_depth[0],0x24
 ST 0x24,s760_exit_record+6[0]
 LD #0x760d,0x20
 ST 0x20,s760_exit_record[0]
s760_terminal_loop:
 LJMP s760_terminal_loop
