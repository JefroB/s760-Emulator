#ifndef S760_OS_INPUT_H
#define S760_OS_INPUT_H

#include <stdint.h>
#include "os_config.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Normalized action bits produced by GB-6, Mouse, or Front Panel. */
#define OS_ACT_UP          (1U << 0)
#define OS_ACT_DOWN        (1U << 1)
#define OS_ACT_LEFT        (1U << 2)
#define OS_ACT_RIGHT       (1U << 3)
#define OS_ACT_CONFIRM     (1U << 4) /* GB-6 Btn1 / Mouse L / Panel F1 or ENTER */
#define OS_ACT_CANCEL      (1U << 5) /* GB-6 Btn2 / Mouse R / Panel F2 or EXIT */
#define OS_ACT_JUMP        (1U << 6) /* Quick-Jump screen overlay (Panel MENU or Btn1+Btn2 chord) */
#define OS_ACT_AUDITION    (1U << 7) /* Quick sample audition */
#define OS_ACT_PANIC       (1U << 8) /* MIDI Panic (All Notes Off) */
#define OS_ACT_THEME       (1U << 9) /* Toggle Dark/Light theme */
#define OS_ACT_QUICK_SAMP  (1U << 10) /* Shift+F1: Patch Quick-Sampling shortcut */
#define OS_ACT_SERVICE     (1U << 11) /* Shift+MODE: Hidden Service/Diagnostic mode */
#define OS_ACT_PTR_CLICK   (1U << 12) /* Confirm originated from pointer L-click (hit-test / -1) */
#define OS_ACT_PTR_RCLICK  (1U << 13) /* Cancel originated from pointer R-click (param +1 / Back) */

typedef struct {
    uint16_t panel_rows[4];
    int16_t value_delta;
    int16_t ptr_dx;
    int16_t ptr_dy;
    uint16_t ptr_buttons; /* bit0 = primary/L, bit1 = secondary/R */
} os_raw_input;

typedef struct {
    uint16_t actions;     /* Rising-edge normalized OS_ACT_* bits */
    int16_t value_delta;  /* Dial / scroll delta */
    int16_t cursor_x;     /* Clamped 0..OS_GFX_WIDTH-1 */
    int16_t cursor_y;     /* Clamped 0..height-1 */
    uint8_t cursor_moved;
} os_input_event;

typedef struct {
    uint16_t prev_raw_mask;
    uint16_t armed_mask;
    int16_t cursor_x;
    int16_t cursor_y;
    int16_t accum_x;
    int16_t accum_y;
    uint16_t max_y;
    uint8_t controller_mode; /* S760_MOUSE / S760_GB6 / S760_PANEL_ONLY */
} os_input_state;

void os_input_init(os_input_state *st, uint8_t controller_mode, uint16_t screen_height);
void os_input_require_release(os_input_state *st, uint16_t action_mask);
void os_input_step(os_input_state *st, const os_raw_input *raw, os_input_event *out);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_INPUT_H */
