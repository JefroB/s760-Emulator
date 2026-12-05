; Authored C/assembly ABI checks. No CPU/OS-specific service dependencies.
.section .text.c_bridges,align=2
.global curve_entry,assembly_mix,assembly_callback
.type curve_entry,function
curve_entry: LJMP curve_linear
.type assembly_mix,function
assembly_mix:
 LD 2[0x18],0x20
 LD 4[0x18],0x40
 ADD 0x20,0x20
 XOR 0x40,0x20
 RET
.type assembly_callback,function
assembly_callback:
 LD 2[0x18],0x20
 PUSH 0x20
 LCALL curve_linear
 ADD #2,0x18
 XOR #0x55aa,0x20
 RET
