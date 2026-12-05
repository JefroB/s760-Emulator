#ifndef S760_BSP_H
#define S760_BSP_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define S760_BSP_NOEXCEPT noexcept
#else
#define S760_BSP_NOEXCEPT
#endif
#define S760_BSP_VERSION 1
typedef uint16_t s760_device;
enum s760_result { S760_OK=0, S760_INVALID=1, S760_UNSUPPORTED=2,
 S760_BUSY=3, S760_BAD_HANDLE=4, S760_CONTEXT=5, S760_AGAIN=6,
 S760_TIMEOUT=7, S760_NOT_READY=8, S760_CAPACITY=9 };
enum s760_kind { S760_LCD=1, S760_CRT=2, S760_PANEL=3, S760_POINTER=4,
 S760_MIDI=5, S760_TIMER=6 };
enum s760_controller { S760_MOUSE=0, S760_GB6=1, S760_PANEL_ONLY=2, S760_RC100=3, S760_AUTO=4 };
#define S760_CAP(kind) (1U << (kind))
/* Fixed-near caller-owned storage; no allocation or OS calls. */
typedef struct { uint16_t rows[4]; int16_t value; } s760_panel_state;
typedef struct { int16_t x,y; uint16_t buttons; } s760_pointer_state;
/* S760_AUTO reads the validated IC15 boot configuration. Explicit controller
 * choices override it. Unknown boot formats return NOT_READY; RC100 is unsupported.
 * Foreground setup. Controller type is an explicit board configuration, not
 * inferred from a mouse/trackball nibble. Unsupported options return an error. */
int s760_bsp_configure(unsigned controller) S760_BSP_NOEXCEPT;
unsigned s760_bsp_controller(void) S760_BSP_NOEXCEPT;
unsigned s760_bsp_capabilities(void) S760_BSP_NOEXCEPT;
int s760_bsp_selectors(uint16_t *eight_words) S760_BSP_NOEXCEPT;
int s760_bsp_open(unsigned kind,s760_device *out) S760_BSP_NOEXCEPT;
int s760_bsp_close(s760_device handle) S760_BSP_NOEXCEPT;
/* Reinitializes display contents/protocol. Foreground only. On error, call
 * init again before writing. Buffers: fixed near RAM 0200..BFFF; count<=128. */
int s760_display_init(s760_device handle,unsigned timeout_ticks) S760_BSP_NOEXCEPT;
int s760_lcd_write(s760_device handle,unsigned offset,const uint8_t *data,unsigned count,unsigned timeout_ticks) S760_BSP_NOEXCEPT;
int s760_crt_write(s760_device handle,unsigned word_address,const uint16_t *data,unsigned count,unsigned timeout_ticks) S760_BSP_NOEXCEPT;
int s760_panel_read(s760_device handle,s760_panel_state *out) S760_BSP_NOEXCEPT;
int s760_pointer_read(s760_device handle,s760_pointer_state *out) S760_BSP_NOEXCEPT;
/* Zero timeout is one attempt (AGAIN); 1..32767 TIMER1 ticks is bounded wait.
 * IRQ callers may only use zero timeout. RX and TX share one operation owner. */
int s760_midi_read(s760_device handle,uint8_t *out,unsigned timeout_ticks) S760_BSP_NOEXCEPT;
int s760_midi_write(s760_device handle,uint8_t value,unsigned timeout_ticks) S760_BSP_NOEXCEPT;
/* Timer1 free-running counter. HSO command18 produces software-timer IRQ5.
 * Caller installs the ABI IRQ5 wrapper and a nonthrowing callback; no OS vector
 * is called. Only one outstanding arm per handle; service clears that arm. */
uint16_t s760_timer_now(void) S760_BSP_NOEXCEPT;
int s760_bsp_timer_arm(s760_device handle,unsigned ticks) S760_BSP_NOEXCEPT;
int s760_timer_service(s760_device handle) S760_BSP_NOEXCEPT;
int s760_timer_pending(s760_device handle) S760_BSP_NOEXCEPT;
#undef S760_BSP_NOEXCEPT
#ifdef __cplusplus
}
#endif
#endif
