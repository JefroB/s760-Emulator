; Independently authored caller and callee; SP+2 is the first 16-bit argument.
.section .text.c_bridges,align=2
.global assembly_transform,assembly_call
.type assembly_transform,function
assembly_transform:
 LD 2[0x18],0x20
 XOR #0x4321,0x20
 RET
.align 2
.type assembly_call,function
assembly_call:
 LD 2[0x18],0x40
 PUSH 0x40
 LCALL cpp_transform
 ADD #2,0x18
 RET
