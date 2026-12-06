#ifndef S760_OS_TEXT_H
#define S760_OS_TEXT_H

#include <stdint.h>
#include "os_ui.h"

#ifdef __cplusplus
extern "C" {
#endif

#define OS_TXT_COLS 40U
#define OS_TXT_ROWS 25U
#define OS_TXT_BASE_WORD 0x0800U

/* Hardware-qualified RF5C16A (OP-760) 40x25 foreground text attributes:
 * bit 7 = enable, bit 4 = R, bit 5 = G, bit 6 = B, bit 0 = reverse video.
 * 0x0000 = transparent cell (shows 320x200 background graphics plane behind it). */
#define OS_TA_TRANSPARENT 0x00U
#define OS_TA_BLACK       0x80U
#define OS_TA_RED         0x90U
#define OS_TA_GREEN       0xA0U
#define OS_TA_YELLOW      0xB0U
#define OS_TA_BLUE        0xC0U
#define OS_TA_MAGENTA     0xD0U
#define OS_TA_CYAN        0xE0U
#define OS_TA_WHITE       0xF0U
#define OS_TA_INV         0x01U

typedef int (*os_text_row_fn)(void *user, uint8_t row, const uint16_t cells[OS_TXT_COLS]);

typedef struct {
    uint16_t row_hash[OS_TXT_ROWS];
    uint8_t  prev_valid;
    uint32_t flushes_total;
    os_text_row_fn flush_row;
    void *flush_user;
} os_text_ctx;

void os_text_init(os_text_ctx *txt, os_text_row_fn flush_row, void *flush_user);
int  os_text_present(os_text_ctx *txt, const os_ui_state *ui);

/* Returns 1 if the current screen/subpage uses the 320x200 graphics plane
 * (TVF/TVA curves on PATCH P1, waveform on SAMPLE P1, vertical faders on MIXER). */
uint8_t os_text_screen_has_gfx(const os_ui_state *ui);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_TEXT_H */
