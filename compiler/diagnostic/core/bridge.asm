.section .text.core_assembly,align=2
.global core_asm_transform,core_asm_call,core_asm_saved
.type core_asm_transform,function
core_asm_transform:
 LD 2[0x18],0x20
 XOR #0x4321,0x20
 RET
.align 2
.type core_asm_call,function
core_asm_call:
 LD 2[0x18],0x40
 PUSH 0x6c
 PUSH 0x6e
 LD #0xcafe,0x6c
 LD #0xbeef,0x6e
 PUSH 0x40
 LCALL core_cpp_transform
 ADD #2,0x18
 ST 0x6c,core_asm_saved[0]
 ST 0x6e,core_asm_saved+2[0]
 POP 0x6e
 POP 0x6c
 RET
.section .bss.core_asm_saved,kind=bss,align=2
core_asm_saved: .zero 4
