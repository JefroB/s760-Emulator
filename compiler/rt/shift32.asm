; ABI-v1 32-bit shifts. Defined counts are0..31, matching C/LLVM contracts.
; R20/R22 form a four-byte-aligned native double word; all scratch is caller saved.
.section .text.s760_shift32,align=2
.global __ashlsi3,__lshrsi3,__ashrsi3
.type __ashlsi3,function
__ashlsi3:
 LD 2[0x18],0x20
 LD 4[0x18],0x22
 LD 6[0x18],0x40
 SHLL 0x20,0x40
 RET
.align 2
.type __lshrsi3,function
__lshrsi3:
 LD 2[0x18],0x20
 LD 4[0x18],0x22
 LD 6[0x18],0x40
 SHRL 0x20,0x40
 RET
.align 2
.type __ashrsi3,function
__ashrsi3:
 LD 2[0x18],0x20
 LD 4[0x18],0x22
 LD 6[0x18],0x40
 SHRAL 0x20,0x40
 RET
