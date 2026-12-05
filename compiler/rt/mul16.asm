; ABI-v1 low product helpers. MULU writes the aligned R20/R22 pair;
; low8/16 product bits agree for signed/unsigned operands modulo the width.
.section .text.s760_mul16,align=2
.global __mulhi3,__mulqi3
.type __mulhi3,function
__mulhi3:
 LD 2[0x18],0x20
 LD 4[0x18],0x40
 MULU 0x40,0x20
 RET
.align 2
.type __mulqi3,function
__mulqi3:
 LD 2[0x18],0x20
 LD 4[0x18],0x40
 MULU 0x40,0x20
 AND #255,0x20
 RET
