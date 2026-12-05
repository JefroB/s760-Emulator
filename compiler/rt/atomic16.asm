; ABI-v1 aligned16-bit CPU-owned RAM operations. All memory orders use a
; bounded interrupt-masked sequence (stronger than relaxed/acquire/release).
; PUSHA/POPA preserve incoming PSW, WSR and both interrupt masks. No spinlock.
; Every address must be even, in fixed near RAM and outside DMA/MMIO ownership.
.section .text.s760_atomic16,align=2
.global __atomic_fetch_add_2,__atomic_compare_exchange_2
.type __atomic_fetch_add_2,function
__atomic_fetch_add_2:
 PUSHA
 LD 6[0x18],0x40
 LD [0x40],0x20
 LD 8[0x18],0x42
 ADD 0x20,0x42
 ST 0x42,[0x40]
 POPA
 RET
.align 2
.type __atomic_compare_exchange_2,function
__atomic_compare_exchange_2:
 PUSHA
 LD 6[0x18],0x40
 LD 8[0x18],0x42
 LD [0x40],0x44
 LD [0x42],0x46
 CMP 0x46,0x44
 JNE atomic16_mismatch
 LD 10[0x18],0x48
 ST 0x48,[0x40]
 LD #1,0x20
 POPA
 RET
atomic16_mismatch:
 ST 0x44,[0x42]
 LD #0,0x20
 POPA
 RET
