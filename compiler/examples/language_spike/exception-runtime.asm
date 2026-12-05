; Authored singleton resident SJLJ feasibility runtime, not the production ABI.
; One catch-all site, one outstanding unsigned exception, no nested exceptions.
.section .text.ehruntime
.global _Unwind_SjLj_Register,_Unwind_SjLj_Unregister
.global __cxa_allocate_exception,__cxa_throw,__cxa_begin_catch,__cxa_end_catch
.global __gxx_personality_sj0,__s760_sjlj_invalid
.type _Unwind_SjLj_Register,function
_Unwind_SjLj_Register:
    LD 2[0x18],0x40
    ST 0x40,eh_context[0]
    LD #0,0x42
    ST 0x42,0[0x40]
    LD #eh_banks,0x42
    ST 0x42,34[0x40]
    LD #1,0x44
    ST 0x44,0[0x42]
    ST 0x44,22[0x42]
    LD #24,0x44
    ST 0x44,2[0x42]
    LD #0,0x44
    ST 0x44,20[0x42]
    LD #0x100,0x42
    LD #eh_banks+4,0x44
    LD #8,0x46
eh_save_banks:
    LD [0x42]+,0x48
    ST 0x48,[0x44]+
    DEC 0x46
    JNE eh_save_banks
    LD eh_registered[0],0x4c
    INC 0x4c
    ST 0x4c,eh_registered[0]
    RET
.type _Unwind_SjLj_Unregister,function
_Unwind_SjLj_Unregister:
    LD 2[0x18],0x40
    CMP eh_context[0],0x40
    JE eh_check1
    LJMP __s760_sjlj_invalid
eh_check1:
    LD 34[0x40],0x42
    LD #0,0x44
    ST 0x44,22[0x42]
    LD #0,0x40
    ST 0x40,eh_context[0]
    LD eh_unregistered[0],0x4c
    INC 0x4c
    ST 0x4c,eh_unregistered[0]
    RET
.type __cxa_allocate_exception,function
__cxa_allocate_exception:
    LD 2[0x18],0x40
    CMP #2,0x40
    JE eh_check2
    LJMP __s760_sjlj_invalid
eh_check2:
    LD #eh_object,0x20
    RET
.type __gxx_personality_sj0,function
__gxx_personality_sj0:
    LD 2[0x18],0x44
    CMP #1,0x44
    JE eh_personality_version_ok
    LJMP __s760_sjlj_invalid
eh_personality_version_ok:
    LD 4[0x18],0x44
    CMP #6,0x44
    JE eh_personality_actions_ok
    LJMP __s760_sjlj_invalid
eh_personality_actions_ok:
    ; Prototype personality consumes the compiler's versioned LSDA. Reject
    ; everything except the described one-site catch-all, rather than guessing.
    LD 16[0x18],0x40
    LD 24[0x40],0x42
    LD [0x42],0x44
    CMP #0x9601,0x44
    JE eh_check3
    LJMP __s760_sjlj_invalid
eh_check3:
    LD 2[0x42],0x44
    CMP #1,0x44
    JE eh_check4
    LJMP __s760_sjlj_invalid
eh_check4:
    LD 4[0x42],0x44
    CMP #36,0x44
    JE eh_check5
    LJMP __s760_sjlj_invalid
eh_check5:
    LD 6[0x42],0x44
    CMP #1,0x44
    JE eh_check6
    LJMP __s760_sjlj_invalid
eh_check6:
    LD 8[0x42],0x44
    CMP #1,0x44
    JE eh_check7
    LJMP __s760_sjlj_invalid
eh_check7:
    LD 10[0x42],0x20
    CMP 2[0x40],0x20
    JE eh_check8
    LJMP __s760_sjlj_invalid
eh_check8:
    LD 12[0x42],0x44
    CMP #0,0x44
    JE eh_check9
    LJMP __s760_sjlj_invalid
eh_check9:
    LD 4[0x40],0x44
    CMP #0,0x44
    JE eh_check10
    LJMP __s760_sjlj_invalid
eh_check10:
    LD 14[0x42],0x44
    CMP #1,0x44
    JE eh_check11
    LJMP __s760_sjlj_invalid
eh_check11:
    LD 16[0x42],0x44
    CMP #1,0x44
    JE eh_check12
    LJMP __s760_sjlj_invalid
eh_check12:
    LD 18[0x42],0x44
    CMP #0,0x44
    JE eh_check13
    LJMP __s760_sjlj_invalid
eh_check13:
    LD eh_personalities[0],0x4c
    INC 0x4c
    ST 0x4c,eh_personalities[0]
    LD #7,0x20
    RET
.type __cxa_throw,function
__cxa_throw:
    LD 2[0x18],0x46
    LD eh_context[0],0x40
    CMP #0,0x40
    JNE eh_check14
    LJMP __s760_sjlj_invalid
eh_check14:
    LD #eh_unwind_header,0x42
    LD #0x2b00,0x48
    ST 0x48,0[0x42]
    LD #0x432b,0x48
    ST 0x48,2[0x42]
    LD #0x3630,0x48
    ST 0x48,4[0x42]
    LD #0x5337,0x48
    ST 0x48,6[0x42]
    LD #0,0x48
    ST 0x48,8[0x42]
    ST 0x40,10[0x42]
    ST 0x48,12[0x42]
    PUSH 0x46
    PUSH 0x40
    PUSH 0x40
    PUSH #eh_unwind_header
    PUSH #0x5337
    PUSH #0x3630
    PUSH #0x432b
    PUSH #0x2b00
    PUSH #6
    PUSH #1
    LCALL __gxx_personality_sj0
    ADD #16,0x18
    POP 0x40
    POP 0x46
    CMP #7,0x20
    JE eh_install_context
    LJMP __s760_sjlj_invalid
eh_install_context:
    LD #eh_unwind_header,0x42
    ST 0x42,6[0x40]
    LD #0,0x48
    ST 0x48,8[0x40]
    ST 0x48,12[0x40]
    LD #1,0x48
    ST 0x48,10[0x40]
    LD 34[0x40],0x42
    ADD #4,0x42
    LD #0x100,0x44
    LD #8,0x48
eh_restore_banks:
    LD [0x42]+,0x4a
    ST 0x4a,[0x44]+
    DEC 0x48
    JNE eh_restore_banks
    LD eh_transfers[0],0x4c
    INC 0x4c
    ST 0x4c,eh_transfers[0]
    LD 28[0x40],0x42
    LD 30[0x40],0x18
    LD 32[0x40],0x6c
    LD 26[0x40],0x6e
    BR [0x42]
.type __cxa_begin_catch,function
__cxa_begin_catch:
    LD 2[0x18],0x20
    CMP #eh_unwind_header,0x20
    JE eh_header_valid
    LJMP __s760_sjlj_invalid
eh_header_valid:
    LD #eh_object,0x20
    LD eh_begun[0],0x4c
    INC 0x4c
    ST 0x4c,eh_begun[0]
eh_catch_seen:
    RET
.type __cxa_end_catch,function
__cxa_end_catch:
    LD eh_ended[0],0x4c
    INC 0x4c
    ST 0x4c,eh_ended[0]
    RET
.type __s760_sjlj_invalid,function
__s760_sjlj_invalid:
    LD #0xbad,0x40
    ST 0x40,eh_invalid[0]
eh_invalid_seen:
    LJMP eh_invalid_seen
.section .bss.ehruntime,kind=bss,align=2
.global eh_context,eh_banks,eh_object,eh_registered,eh_unregistered,eh_personalities,eh_transfers,eh_begun,eh_ended,eh_invalid
eh_context: .zero 2
eh_banks: .zero 24
eh_object: .zero 2
eh_registered: .zero 2
eh_unregistered: .zero 2
eh_personalities: .zero 2
eh_transfers: .zero 2
eh_begun: .zero 2
eh_ended: .zero 2
eh_invalid: .zero 2
eh_unwind_header: .zero 14
.section .data.ehtype,kind=data,align=2
; Fixture-only identity for the thrown unsigned. Typed RTTI is not exercised.
.global _ZTIj
.type _ZTIj,object
_ZTIj: .word 0x2468
