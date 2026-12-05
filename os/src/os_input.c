#include "os_input.h"

#define OS_PTR_STEP_THRESHOLD 12

void os_input_init(os_input_state *st, uint8_t controller_mode, uint16_t screen_height) {
    if (!st) return;
    st->prev_raw_mask = 0;
    st->armed_mask = 0xFFFFU;
    st->cursor_x = (int16_t)(OS_GFX_WIDTH / 2U);
    st->cursor_y = (int16_t)((screen_height ? screen_height : OS_GFX_HEIGHT) / 2U);
    st->accum_x = 0;
    st->accum_y = 0;
    st->max_y = screen_height ? (uint16_t)(screen_height - 1U) : (uint16_t)(OS_GFX_HEIGHT - 1U);
    st->controller_mode = controller_mode;
}

void os_input_require_release(os_input_state *st, uint16_t action_mask) {
    if (!st) return;
    st->armed_mask &= (uint16_t)(~action_mask);
}

static uint16_t build_raw_action_mask(const os_raw_input *raw) {
    uint16_t mask = 0;

    /* Pointer buttons (GB-6 or Mouse): chord -> Quick-Jump, single -> Confirm/Cancel */
    if ((raw->ptr_buttons & 3U) == 3U) {
        mask |= OS_ACT_JUMP;
    } else {
        if (raw->ptr_buttons & 1U) mask |= OS_ACT_CONFIRM;
        if (raw->ptr_buttons & 2U) mask |= OS_ACT_CANCEL;
    }

    /* Front-panel active-high switch matrix (matches qualified BSP panel_rows) */
    if (raw->panel_rows[2] & 0x01U) mask |= OS_ACT_CONFIRM;  /* F1 */
    if (raw->panel_rows[3] & 0x01U) mask |= OS_ACT_CANCEL;   /* F2 */
    if (raw->panel_rows[1] & 0x01U) mask |= OS_ACT_AUDITION; /* F3 */
    if (raw->panel_rows[0] & 0x01U) mask |= OS_ACT_JUMP;     /* MODE */

    /* Front-panel directional cluster */
    if (raw->panel_rows[0] & 0x02U) mask |= OS_ACT_UP;
    if (raw->panel_rows[0] & 0x04U) mask |= OS_ACT_DOWN;
    if (raw->panel_rows[0] & 0x08U) mask |= OS_ACT_LEFT;
    if (raw->panel_rows[0] & 0x10U) mask |= OS_ACT_RIGHT;

    /* Hidden Shift combos:
     * Shift+F1 -> Patch Quick-Sample; Shift+F2 -> MIDI Panic;
     * Shift+F3 -> Theme toggle; Shift+MODE -> Hidden Service Diagnostic mode */
    if (raw->panel_rows[3] & 0x20U) {
        if (raw->panel_rows[2] & 0x01U) mask = (uint16_t)((mask & ~OS_ACT_CONFIRM) | OS_ACT_QUICK_SAMP);
        if (raw->panel_rows[3] & 0x01U) mask = (uint16_t)((mask & ~OS_ACT_CANCEL) | OS_ACT_PANIC);
        if (raw->panel_rows[1] & 0x01U) mask = (uint16_t)((mask & ~OS_ACT_AUDITION) | OS_ACT_THEME);
        if (raw->panel_rows[0] & 0x01U) mask = (uint16_t)((mask & ~OS_ACT_JUMP) | OS_ACT_SERVICE);
    }

    return mask;
}

void os_input_step(os_input_state *st, const os_raw_input *raw, os_input_event *out) {
    if (!st || !raw || !out) return;

    uint16_t raw_mask = build_raw_action_mask(raw);
    /* Arm any bit observed low so held buttons cannot retrigger across transitions. */
    st->armed_mask |= (uint16_t)(~raw_mask);
    uint16_t rising = (uint16_t)(raw_mask & (~st->prev_raw_mask) & st->armed_mask);
    st->prev_raw_mask = raw_mask;

    out->actions = rising;
    out->value_delta = raw->value_delta;
    out->cursor_moved = 0;

    if (raw->ptr_dx != 0 || raw->ptr_dy != 0) {
        int32_t nx = (int32_t)st->cursor_x + (int32_t)raw->ptr_dx;
        int32_t ny = (int32_t)st->cursor_y + (int32_t)raw->ptr_dy;
        if (nx < 0) nx = 0;
        if (nx >= (int32_t)OS_GFX_WIDTH) nx = (int32_t)(OS_GFX_WIDTH - 1U);
        if (ny < 0) ny = 0;
        if (ny > (int32_t)st->max_y) ny = (int32_t)st->max_y;
        if ((int16_t)nx != st->cursor_x || (int16_t)ny != st->cursor_y) {
            st->cursor_x = (int16_t)nx;
            st->cursor_y = (int16_t)ny;
            out->cursor_moved = 1;
        }

        /* Convert GB-6 / Mouse sweeps into discrete focus steps for list navigation. */
        st->accum_x = (int16_t)(st->accum_x + raw->ptr_dx);
        st->accum_y = (int16_t)(st->accum_y + raw->ptr_dy);
        if (st->accum_x >= OS_PTR_STEP_THRESHOLD) {
            out->actions |= OS_ACT_RIGHT;
            st->accum_x = 0;
        } else if (st->accum_x <= -OS_PTR_STEP_THRESHOLD) {
            out->actions |= OS_ACT_LEFT;
            st->accum_x = 0;
        }
        if (st->accum_y >= OS_PTR_STEP_THRESHOLD) {
            out->actions |= OS_ACT_DOWN;
            st->accum_y = 0;
        } else if (st->accum_y <= -OS_PTR_STEP_THRESHOLD) {
            out->actions |= OS_ACT_UP;
            st->accum_y = 0;
        }
    }

    out->cursor_x = st->cursor_x;
    out->cursor_y = st->cursor_y;
}
