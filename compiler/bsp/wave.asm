; Bounded IC4 wave DMA: original005A:6A31/7113/7401 status reads,
; complete address words and sixteen-NOP settling. Entire transaction owns
; selector3/IRQ state. A timeout additionally disables/zeros the shared channel;
; this abort behavior remains physically unqualified.
.section .text.__s760_wave_dma,align=2
.global __s760_wave_dma
.type __s760_wave_dma,function
__s760_wave_dma:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 LD 6[0x18],0x44
 LD 8[0x18],0x46
 LD 10[0x18],0x48
 LD 12[0x18],0x4a
 LD 14[0x18],0x4c
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x4e
 ST 0x4e,0x10e[0]
 LDB 0x11d[0],0x4e
 ST 0x42,0xc00e[0]
 ST 0x44,0xc00c[0]
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 ST 0x46,0x11a[0]
 STB 0x48,0x11c[0]
 ST 0x4a,0x118[0]
 LDB #0xa7,0x4e
 CMP #0,0x40
 JE sdk_dma_enable
 LDB #0xbc,0x4e
sdk_dma_enable:
 LD 0x0a,0x50
 LD #0xffff,0x52
 STB 0x4e,0x11d[0]
sdk_dma_poll:
 LD 0x118[0],0x4e
 CMP #0,0x4e
 JE sdk_dma_done
 LD 0x0a,0x54
 SUB 0x50,0x54
 CMP 0x4c,0x54
 JC sdk_dma_timeout
 DEC 0x52
 JNE sdk_dma_poll
sdk_dma_timeout:
 LDB 0x11d[0],0x4e
 STB 0,0x11d[0]
 ST 0,0x118[0]
 LD #7,0x20
 SJMP sdk_dma_return
sdk_dma_done:
 LDB 0x11d[0],0x4e
 CLR 0x20
sdk_dma_return:
 POP 0x56
 ST 0x56,0x10e[0]
 POPA
 RET

; SDK-owned audio transactions derived from original OS0074 recording helpers.
; The selector and data stay mapped and IRQ-protected for the whole transaction.
.section .text.__s760_audio_parameter,align=2
.global __s760_audio_parameter
.type __s760_audio_parameter,function
__s760_audio_parameter:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x44
 ST 0x44,0x10e[0]
 ST 0,[0x40]
 NOP
 NOP
 ST 0x42,0xc014[0]
 NOP
 NOP
 POP 0x44
 ST 0x44,0x10e[0]
 POPA
 RET

.section .text.__s760_audio_position_set,align=2
.global __s760_audio_position_set
.type __s760_audio_position_set,function
__s760_audio_position_set:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 LD 6[0x18],0x44
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x46
 ST 0x46,0x10e[0]
 SHL 0x40,#4
 ST 0,0xc200[0x40]
 NOP
 NOP
 ST 0x42,0xc010[0]
 NOP
 NOP
 ST 0x44,0xc012[0]
 POP 0x46
 ST 0x46,0x10e[0]
 POPA
 RET

.section .text.__s760_audio_position_get,align=2
.global __s760_audio_position_get
.type __s760_audio_position_get,function
__s760_audio_position_get:
 LD 2[0x18],0x40
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x42
 ST 0x42,0x10e[0]
 SHL 0x40,#4
 LD 0xc200[0x40],0
 NOP
 NOP
 LD 0xc010[0],0x20
 NOP
 NOP
 LD 0xc012[0],0x22
 POP 0x42
 ST 0x42,0x10e[0]
 POPA
 SHLL 0x20,#5
 SHRL 0x20,#8
 RET

; OS0166:A4D1 / A3A2: select clock, latch low, bounded delay, latch high.
; Keep other port bits; invoked both when acquiring and releasing audio.
.section .text.__s760_audio_clock,align=2
.global __s760_audio_clock
.type __s760_audio_clock,function
__s760_audio_clock:
 LD 2[0x18],0x40
 PUSHA
 LDB #0,0x14
 LDB 0x0f,0x42
 ANDB #0x3f,0x42
 ANDB #0xc0,0x40
 ORB 0x40,0x42
 STB 0x42,0x0f
 LDB 0x10,0x42
 ANDB #0xbf,0x42
 STB 0x42,0x10
 CLRB 0x44
sdk_audio_clock_delay:
 NOP
 INCB 0x44
 CMPB #0xff,0x44
 JNE sdk_audio_clock_delay
 LDB 0x10,0x42
 ORB #0x40,0x42
 STB 0x42,0x10
 POPA
 RET

; Original OS0166:A459 bounded ADC calibration settling. Caller-clobbered
; registers outside the WSR window; no long interrupt-masked busy wait.
.section .text.__s760_audio_cal_delay,align=2
.global __s760_audio_cal_delay
.type __s760_audio_cal_delay,function
__s760_audio_cal_delay:
 CLRB 0x40
sdk_audio_cal_outer:
 NOP
 INCB 0x40
 CLRB 0x42
sdk_audio_cal_inner:
 NOP
 INCB 0x42
 CMPB #0xff,0x42
 JNE sdk_audio_cal_inner
 CMPB #0xff,0x40
 JNE sdk_audio_cal_outer
 RET

; SDK-owned wave host access, promoted from hardware-qualified S760OV7.
; Authored translation of original OS001F:5150..523B, with ABI state protection.
.section .text.__s760_wave_init,align=2
.global __s760_wave_init
.type __s760_wave_init,function
__s760_wave_init:
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x40
 ST 0x40,0x10e[0]
 LD #1,0x40
 ST 0x40,__s760_wave_init_done[0]
 ST 0,0xc000[0]
 ST 0,0xc002[0]
 LD #0x60,0x40
 ST 0x40,0xc006[0]
 ST 0,0xc004[0]
 ST 0,0xc016[0]
 LD #0xdc09,0x40
 ST 0x40,0xc01c[0]
 LD #0x70,0x40
 ST 0x40,0xc01e[0]
 CLR 0x42
sdk_wave_init_slot:
 LD 0x42,0x44
 SHL 0x44,#4
 ST 0,0xc406[0x44]
 NOP
 NOP
 ST 0,0xc014[0]
 NOP
 NOP
 ST 0,0xc408[0x44]
 NOP
 NOP
 ST 0,0xc014[0]
 LD #5,0x40
 ST 0,0xc40a[0x44]
 NOP
 NOP
 ST 0x40,0xc014[0]
 NOP
 NOP
 ST 0,0xc40c[0x44]
 NOP
 NOP
 ST 0,0xc014[0]
 LD #0x4000,0x40
 ST 0,0xc404[0x44]
 NOP
 NOP
 ST 0x40,0xc014[0]
 ST 0,0xc400[0x44]
 NOP
 NOP
 ST 0,0xc014[0]
 NOP
 NOP
 ST 0,0xc402[0x44]
 NOP
 NOP
 LD #0x2000,0x40
 ST 0x40,0xc014[0]
 ST 0,0xc200[0x44]
 NOP
 NOP
 ST 0,0xc010[0]
 NOP
 NOP
 LD #0xc800,0x40
 ST 0x40,0xc012[0]
 ST 0,0xc602[0x44]
 NOP
 NOP
 ST 0,0xc01a[0]
 ST 0,0xc604[0x44]
 NOP
 NOP
 ST 0,0xc01a[0]
 INC 0x42
 CMP #32,0x42
 JE sdk_wave_init_slots_done
 LJMP sdk_wave_init_slot
sdk_wave_init_slots_done:
 LD 0xc016[0],0x40
 CLRB 0x46
sdk_wave_init_delay:
 DJNZ 0x46,sdk_wave_init_delay
 LD #0x64,0x40
 ST 0x40,0xc006[0]
 LD #4,0x40
 ST 0x40,__s760_wave_init_done[0]
 CLR 0x20
 POP 0x40
 ST 0x40,0x10e[0]
 POPA
 RET

; Original003B:6F90 clears PA3/RAS_CNT before the memory-test caller.
; Own only bit3; preserve geometry bits4/5 and every unrelated latch bit.
.section .text.__s760_wave_gate_begin,align=2
.global __s760_wave_gate_begin
.type __s760_wave_gate_begin,function
__s760_wave_gate_begin:
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x40
 ST 0x40,0x10e[0]
 CLR 0x42
 LDB 0xf000[0],0x42
 ST 0x42,__s760_wave_gate_before[0]
 ANDB #0xf7,0x42
 STB 0x42,0xf000[0]
 LDB 0xf000[0],0x42
 ST 0x42,__s760_wave_gate_during[0]
 POP 0x40
 ST 0x40,0x10e[0]
 POPA
 RET

.section .text.__s760_wave_gate_end,align=2
.global __s760_wave_gate_end
.type __s760_wave_gate_end,function
__s760_wave_gate_end:
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x40
 ST 0x40,0x10e[0]
 CLR 0x42
 LDB 0xf000[0],0x42
 ANDB #0xf7,0x42
 LD __s760_wave_gate_before[0],0x44
 ANDB #8,0x44
 ORB 0x44,0x42
 STB 0x42,0xf000[0]
 LDB 0xf000[0],0x42
 ST 0x42,__s760_wave_gate_after[0]
 POP 0x40
 ST 0x40,0x10e[0]
 POPA
 RET

.section .text.__s760_wave_word,align=2
.global __s760_wave_word
.type __s760_wave_word,function
__s760_wave_word:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 LD 6[0x18],0x44
 LD 8[0x18],0x46
 LD 10[0x18],0x48
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
sdk_word_map:
 LD #0x400,0x56
 ST 0x56,0x10e[0]
 LD #1,0x56
 ST 0x56,__s760_wave_word_active[0]
 ST 0x56,__s760_wave_stage[0]
 CMP #0,0x40
 JNE sdk_word_address
 SUB #1,0x42
 SUBC #0,0x44
sdk_word_address:
 ST 0x42,0xc00e[0]
 ST 0x44,0xc00c[0]
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 NOP
 CMP #0,0x40
 JE sdk_word_begin_read
 LD [0x46],0x4c
 ST 0x4c,0xc008[0]
 LD #3,0x56
 ST 0x56,__s760_wave_stage[0]
 SJMP sdk_word_begin_wait
sdk_word_begin_read:
 LD 0xc00a[0],0x4c
 LD #5,0x56
 ST 0x56,__s760_wave_stage[0]
sdk_word_begin_wait:
 LD 0x0a,0x50
 LD #0xffff,0x52
sdk_word_poll:
 CLR 0x4e
 LDB 0xc000[0],0x4e
 ST 0x4e,__s760_wave_status[0]
 CMP #0,0x40
 JE sdk_word_poll_read
 JBS 0x4e,1,sdk_word_success
 SJMP sdk_word_clock
sdk_word_poll_read:
 JBC 0x4e,0,sdk_word_read_result
sdk_word_clock:
 LD 0x0a,0x54
 SUB 0x50,0x54
 CMP 0x48,0x54
 JC sdk_word_timeout
 DEC 0x52
 JNE sdk_word_poll
sdk_word_timeout:
 LD #7,0x20
 SJMP sdk_word_return
sdk_word_read_result:
 LD 0xc00a[0],0x4c
 ST 0x4c,[0x46]
sdk_word_success:
 CLR 0x20
sdk_word_return:
 ST 0,__s760_wave_word_active[0]
 POP 0x56
 ST 0x56,0x10e[0]
 POPA
 RET

; Original002D:9ADD..9AED, bounded per-voice auxiliary-parameter2 start.
; The transaction owns selector3 and IRQ state; no invented chip bit meanings.
.section .text.__s760_audio_voice_start,align=2
.global __s760_audio_voice_start
.type __s760_audio_voice_start,function
__s760_audio_voice_start:
 LD 2[0x18],0x40
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x42
 ST 0x42,0x10e[0]
 SHL 0x40,#4
 ST 0,0xc604[0x40]
 NOP
 NOP
 NOP
 LD #0x1fff,0x42
 ST 0x42,0xc01a[0]
 NOP
 NOP
 POP 0x42
 ST 0x42,0x10e[0]
 POPA
 RET
