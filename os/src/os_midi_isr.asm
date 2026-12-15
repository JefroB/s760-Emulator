; Ultra-fast (~12 us) resident Software Timer 0 (Vector 5) MIDI RX ring-buffer ISR.
; 128-byte ring (OS_MIDI_RX_RING_SIZE in os_main.c): head/tail indices are masked with 0x7F.
; Polls IC20 MIDI UART (0x114 bit 0 = RX ready, 0x116 = data byte) every 60 timer ticks
; (well under one 320 us MIDI byte even when a short IRQ-masked section delays it)
; without touching bank selectors or the 64-byte C ABI IRQ frame.
.section .text.os_midi_isr,align=2
.global __s760_midi_rx_isr
.type __s760_midi_rx_isr,function
__s760_midi_rx_isr:
 PUSHA
 PUSH 0x40
 PUSH 0x42
 LDB #0,0x14
 ANDB #0xdf,9
 LD 0x0a,0x40
 ; BUG-323 instrumentation (os_midi_dbg): [0]=last entry time, [2]=max gap, [4]=gaps >= 320 ticks
 LD 0x40,0x42
 SUB os_midi_dbg[0],0x42
 ST 0x40,os_midi_dbg[0]
 CMP os_midi_dbg+4[0],0x42
 JNC os_midi_isr_nomax
 ST 0x42,os_midi_dbg+4[0]
os_midi_isr_nomax:
 CMP #320,0x42
 JNC os_midi_isr_ontime
 LD os_midi_dbg+8[0],0x42
 INC 0x42
 ST 0x42,os_midi_dbg+8[0]
os_midi_isr_ontime:
 ADD #60,0x40
 LDB #0x18,6
 ST 0x40,4
 LDB 0x114[0],0x40
 LDB os_midi_dbg+10[0],0x42
 ORB 0x40,0x42
 STB 0x42,os_midi_dbg+10[0]
 JBC 0x40,0,os_midi_isr_done
 LDB 0x116[0],0x40
 LDB s_midi_rx_head[0],0x42
 CLRB 0x43
 STB 0x40,s_midi_rx_ring[0x42]
 INCB 0x42
 ANDB #0x7f,0x42
 CMPB s_midi_rx_tail[0],0x42
 JNE os_midi_isr_store
 LD os_midi_dbg+6[0],0x42
 INC 0x42
 ST 0x42,os_midi_dbg+6[0]
 SJMP os_midi_isr_done
os_midi_isr_store:
 STB 0x42,s_midi_rx_head[0]
os_midi_isr_done:
 POP 0x42
 POP 0x40
 POPA
 RET

; Soft-reboot back into IC15 Boot EPROM (reset vector 0x2080 in bank 0x0780).
; Executes from resident fetch window 3 (0xC8xx), restores IC15 fetch/data
; selectors for windows 0..2, then jumps to 0x2080 to cold-boot from SCSI/FDD.
.align 2
.global __s760_soft_reboot
.type __s760_soft_reboot,function
__s760_soft_reboot:
 DI
 LDB #0,0x14
 LDB #0,8
 LDB #0,0x13
 LDB #0,9
 LDB #0,0x12
 LD #0x0780,0x40
 ST 0x40,0x100[0]
 LD #0x0790,0x40
 ST 0x40,0x102[0]
 LD #0x07a0,0x40
 ST 0x40,0x104[0]
 LD #0x0780,0x40
 ST 0x40,0x108[0]
 LD #0x03f0,0x40
 ST 0x40,0x10a[0]
 LD #0x0798,0x40
 ST 0x40,0x10c[0]
 LD #0x0400,0x40
 ST 0x40,0x10e[0]
 LJMP 0x2080
