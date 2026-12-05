; Independent assembly caller/callee for the prototype's stack ABI.
.global asm_xor
.type asm_xor,function
.section .text.asm_xor
asm_xor:
    LD 2[0x18],0x20
    XOR #0x4321,0x20
    RET
