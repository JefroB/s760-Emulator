.section .text.c_bridges,align=2
.global bsp_irq_enable,bsp_irq_disable,bsp_asm_version
.type bsp_irq_enable,function
bsp_irq_enable:
 LDB #0,0x14
 LDB #0,0x13
 LDB #0x20,8
 EI
 RET
.align 2
.type bsp_irq_disable,function
bsp_irq_disable:
 DI
 LDB #0,8
 LDB #0,0x13
 RET
.align 2
.type bsp_asm_version,function
bsp_asm_version:
 LD #1,0x20
 RET
