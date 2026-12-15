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
 ; Keep the saved state for the final latch write. Run the settling loop
 ; with the caller's interrupt state so the MIDI timer can service the UART.
 LD 0[0x18],0x42
 LD 2[0x18],0x44
 PUSH 0x44
 PUSH 0x42
 POPA
 CLRB 0x44
sdk_audio_clock_delay:
 NOP
 INCB 0x44
 CMPB #0xff,0x44
 JNE sdk_audio_clock_delay
 DI
 LDB #0,0x14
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
 ; Media owns the wave interface in the foreground. Restore the caller's
 ; IRQ state for the slot loop while keeping selector3 mapped to IC18.
 ; Keep the original saved frame below selector3 for the final restore.
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 PUSH 0x42
 PUSH 0x40
 POPA
 LDB #0,0x14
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
 DI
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

; High-speed in-bank Wave RAM burst: same hardware-qualified IC18/IC20 word
; sequence as __s760_wave_word, with one far call and one selector map per block.
; int __s760_wave_words(unsigned to_wave, uint32_t address, unsigned short *p,
;                       unsigned count, unsigned ticks)
.section .text.__s760_wave_words,align=2
.global __s760_wave_words
.type __s760_wave_words,function
__s760_wave_words:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 LD 6[0x18],0x44
 LD 8[0x18],0x46
 LD 10[0x18],0x4a
 LD 12[0x18],0x48
 CMP #0,0x4a
 JNE sdk_words_enter
 CLR 0x20
 RET
sdk_words_enter:
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x56
 ST 0x56,0x10e[0]
 LD #1,0x56
 ST 0x56,__s760_wave_word_active[0]
 ST 0x56,__s760_wave_stage[0]
 CMP #0,0x40
 JNE sdk_words_loop
 SUB #1,0x42
 SUBC #0,0x44
sdk_words_loop:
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
 JE sdk_words_begin_read
 LD [0x46],0x4c
 ST 0x4c,0xc008[0]
 SJMP sdk_words_wait
sdk_words_begin_read:
 LD 0xc00a[0],0x4c
sdk_words_wait:
 LD 0x0a,0x50
 LD #0xffff,0x52
sdk_words_poll:
 CLR 0x4e
 LDB 0xc000[0],0x4e
 CMP #0,0x40
 JE sdk_words_poll_read
 JBS 0x4e,1,sdk_words_next
 SJMP sdk_words_clock
sdk_words_poll_read:
 JBC 0x4e,0,sdk_words_store
sdk_words_clock:
 LD 0x0a,0x54
 SUB 0x50,0x54
 CMP 0x48,0x54
 JC sdk_words_tmo
 DEC 0x52
 JNE sdk_words_poll
sdk_words_tmo:
 LD #7,0x20
 SJMP sdk_words_ret
sdk_words_store:
 LD 0xc00a[0],0x4c
 ST 0x4c,[0x46]
sdk_words_next:
 ADD #1,0x42
 ADDC #0,0x44
 ADD #2,0x46
 DEC 0x4a
 JE sdk_words_done
 LJMP sdk_words_loop
sdk_words_done:
 CLR 0x20
sdk_words_ret:
 ST 0,__s760_wave_word_active[0]
 POP 0x56
 ST 0x56,0x10e[0]
 POPA
 RET

; High-speed in-bank MB89352A SCSI data-phase PIO burst.
; Executes the exact phase-check + byte transfer + ACK handshake in-bank
; with zero cross-bank trampoline calls per byte.
; int __s760_scsi_data_pio(unsigned write, unsigned char *p, unsigned bytes, unsigned ticks)
.section .text.__s760_scsi_data_pio,align=2
.global __s760_scsi_data_pio
.type __s760_scsi_data_pio,function
__s760_scsi_data_pio:
 LD 2[0x18],0x40
 LD 4[0x18],0x42
 LD 6[0x18],0x44
 LD 8[0x18],0x46
 CMP #0,0x44
 JNE scsi_pio_enter
 CLR 0x20
 RET
scsi_pio_enter:
 PUSHA
 LDB #0,0x14
 PUSH 0x10e[0]
 LD #0x400,0x56
 ST 0x56,0x10e[0]
 CLR 0x4a
 LDB #0x81,0x48
 CMP #0,0x40
 JE scsi_pio_loop
 LDB #0x80,0x48
scsi_pio_loop:
 CMP #0,0x4a
 JE scsi_pio_xfer
 LDB 0xe40a[0],0x4c
 ANDB #0x87,0x4c
 CMPB 0x48,0x4c
 JE scsi_pio_xfer
 LD #32,0x52
scsi_pio_win:
 LD 0x0a,0x50
scsi_pio_pwait:
 LDB 0xe40a[0],0x4c
 ANDB #0x87,0x4c
 CMPB 0x48,0x4c
 JE scsi_pio_xfer
 LDB 0xe408[0],0x56
 JBS 0x56,2,scsi_pio_nodev
 CMPB #0x83,0x4c
 JE scsi_pio_short
 LD 0x0a,0x54
 SUB 0x50,0x54
 CMP 0x46,0x54
 JNC scsi_pio_pwait
 DEC 0x52
 JNE scsi_pio_win
 LJMP scsi_pio_tmo
scsi_pio_nodev:
 LD #11,0x20
 LJMP scsi_pio_ret
scsi_pio_short:
 LD #13,0x20
 LJMP scsi_pio_ret
scsi_pio_xfer:
 CMP #0,0x40
 JNE scsi_pio_wr
 LDB 0xe416[0],0x4c
 STB 0x4c,[0x42]
 SJMP scsi_pio_ack
scsi_pio_wr:
 LDB [0x42],0x4c
 STB 0x4c,0xe416[0]
scsi_pio_ack:
 INC 0x42
 LDB #0xe4,0x56
 STB 0x56,0xe404[0]
 LD 0x0a,0x50
 LD #0xffff,0x52
scsi_pio_ack1:
 LDB 0xe40a[0],0x4c
 JBC 0x4c,7,scsi_pio_ack1_ok
 LD 0x0a,0x54
 SUB 0x50,0x54
 CMP 0x46,0x54
 JC scsi_pio_ack1_tmo
 DEC 0x52
 JNE scsi_pio_ack1
scsi_pio_ack1_tmo:
 LDB #0xc4,0x56
 STB 0x56,0xe404[0]
 SJMP scsi_pio_tmo
scsi_pio_ack1_ok:
 LDB #0xc4,0x56
 STB 0x56,0xe404[0]
 LD 0x0a,0x50
 LD #0xffff,0x52
scsi_pio_ack2:
 LDB 0xe40a[0],0x4c
 JBC 0x4c,6,scsi_pio_ack2_ok
 LD 0x0a,0x54
 SUB 0x50,0x54
 CMP 0x46,0x54
 JC scsi_pio_tmo
 DEC 0x52
 JNE scsi_pio_ack2
scsi_pio_tmo:
 LD #7,0x20
 SJMP scsi_pio_ret
scsi_pio_ack2_ok:
 INC 0x4a
 ST 0x4a,__s760_scsi_bytes[0]
 DEC 0x44
 JE scsi_pio_done
 LJMP scsi_pio_loop
scsi_pio_done:
 CLR 0x20
scsi_pio_ret:
 POP 0x56
 ST 0x56,0x10e[0]
 POPA
 RET
