#ifndef S760_MMIO_H
#define S760_MMIO_H
/* Logical addresses in the caller's fixed data mapping. Word addresses must
 * be even. These accesses do not change selectors or interrupt state.
 * The S80C196KB has in-order uncached accesses; fences constrain compiler
 * motion. Atomic RMW operations use the separately linked target runtime. */
static __inline__ __UINT8_TYPE__ s760_mmio_read8(__UINTPTR_TYPE__ address){return *(volatile __UINT8_TYPE__*)address;}
static __inline__ __UINT16_TYPE__ s760_mmio_read16(__UINTPTR_TYPE__ address){return *(volatile __UINT16_TYPE__*)address;}
static __inline__ void s760_mmio_write8(__UINTPTR_TYPE__ address,__UINT8_TYPE__ value){*(volatile __UINT8_TYPE__*)address=value;}
static __inline__ void s760_mmio_write16(__UINTPTR_TYPE__ address,__UINT16_TYPE__ value){*(volatile __UINT16_TYPE__*)address=value;}
static __inline__ void s760_compiler_barrier(void){__atomic_signal_fence(__ATOMIC_SEQ_CST);}
static __inline__ void s760_memory_barrier(void){__atomic_thread_fence(__ATOMIC_SEQ_CST);}
#endif
