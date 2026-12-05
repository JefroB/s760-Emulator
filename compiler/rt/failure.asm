; Terminal failures require no usable stack, heap, host service or OS routine.
.section .text.s760_failure,align=2
.global __s760_runtime_fail,__s760_stack_overflow,__s760_failure_loop
.type __s760_runtime_fail,function
__s760_runtime_fail:
 LD 2[0x18],0x20
 LJMP __s760_failure_stop
.align 2
.type __s760_stack_overflow,function
__s760_stack_overflow:
 LD #2,0x20
__s760_failure_stop:
 DI
 ST 0x20,__s760_failure_code[0]
 LD #0xdead,0x20
 ST 0x20,__s760_failure_magic[0]
__s760_failure_loop:
 LJMP __s760_failure_loop
.section .bss.s760_failure,kind=bss,align=2
.global __s760_failure_code,__s760_failure_magic
__s760_failure_code: .zero 2
__s760_failure_magic: .zero 2
