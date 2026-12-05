; ABI-v1 bounded interrupt exclusion. No lock variable and no spinning.
; At SP: WSR/mask1; at SP+2: PSW/mask0. PUSHA clears both masks.
.section .text.s760_control,align=2
.global __s760_irq_save,__s760_irq_restore,__s760_stack_pointer
.type __s760_irq_save,function
__s760_irq_save:
 PUSHA
 LD 0[0x18],0x20
 LD 2[0x18],0x22
 ADD #4,0x18
 RET
.align 2
.type __s760_irq_restore,function
__s760_irq_restore:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 PUSH 0x42
 PUSH 0x40
 POPA
 RET
.align 2
.type __s760_stack_pointer,function
__s760_stack_pointer:
 LD 0x18,0x20
 ADD #2,0x20
 RET
