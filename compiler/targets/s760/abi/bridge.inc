; Include only register/slot definitions; the real runtime exports the ABI anchor.
.local S760_ABI_VERSION,S760_SP,S760_FP,S760_BP,S760_RET0,S760_ARG0
.equ S760_ABI_VERSION,1
.equ S760_SP,0x18
.equ S760_FP,0x6e
.equ S760_BP,0x6c
.equ S760_RET0,0x20
.equ S760_ARG0,2
