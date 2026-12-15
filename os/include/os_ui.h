#ifndef S760_OS_UI_H
#define S760_OS_UI_H

#include <stdint.h>
#include "os_config.h"
#include "os_gfx.h"
#include "os_input.h"
#include "os_lcd.h"
#include "os_storage.h"
#include "os_engine.h"
#include "os_editor.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint8_t bg;
    uint8_t surface;
    uint8_t border;
    uint8_t accent;
    uint8_t accent_text;
    uint8_t text;
    uint8_t text_dim;
    uint8_t ok;
    uint8_t warn;
} os_palette;

typedef void (*os_ui_busy_fn)(void *user, const char *msg);
typedef int  (*os_ui_sys_io_fn)(void *user, uint8_t is_save);

typedef struct {
    uint8_t screen;          /* enum os_screen_id */
    uint8_t subpage;         /* Active sub-page within current screen (0..3) */
    uint8_t theme;           /* enum os_theme_id */
    uint8_t controller_mode; /* S760_GB6 / S760_MOUSE / S760_PANEL_ONLY */
    uint8_t jump_open;       /* 1 when Quick-Jump overlay is active */
    uint8_t jump_sel;        /* 0..OS_SCR_COUNT-1 */
    uint16_t focus_idx;      /* Focused row/widget index on active screen */
    uint8_t active_voices;   /* 0..16 */
    uint8_t scsi_target;     /* 0..6 */
    uint8_t mark_slot;       /* Active Mark/Jump bookmark slot (0..9) */
    uint8_t eq_bus;          /* Active EQ output bus (0..3) */
    uint8_t part_bank;       /* 0 = Parts 1..8, 1 = Parts 9..16 */
    uint8_t rename_pos;      /* On-screen sample rename cursor (0..11) */
    uint8_t audition_note;   /* 88-key interactive audition note (21..108, default 60) */
    uint8_t slice_start_key; /* Auto-Slice -> Keys base MIDI note (21..108, default 36 = C2) */
    uint8_t slice_choke_grp; /* Optional Choke Group on Slice -> Keys (0=OFF, 1..16) */
    uint8_t confirm_action;  /* Two-step guard: 1=format, 2=del_loaded, 3=del_roland */
    uint8_t audition_rel_ticks; /* Deferred Note-Off countdown (~8ms/tick) for Patch Audition */
    uint8_t audition_ch;
    uint8_t audition_notes[3];
    uint8_t audition_cnt;
    uint16_t ram_used_kb;    /* Used Wave RAM (KB) */
    uint16_t ram_total_kb;   /* Total Wave RAM (KB) */
    uint16_t midi_activity;  /* Bitmask of active MIDI channels */
    uint32_t tick_count;
    os_storage_ctx *storage;
    os_engine_ctx  *engine;
    os_editor_ctx  *editor;
    char status_msg[36];
    os_ui_busy_fn on_busy;
    void *busy_user;
    os_ui_sys_io_fn on_sys_eeprom;
    void *sys_eeprom_user;
    os_midi_tx_fn on_midi_tx;
    void *midi_tx_user;
} os_ui_state;

void os_ui_init(os_ui_state *ui, uint8_t controller_mode,
                os_storage_ctx *storage, os_engine_ctx *engine, os_editor_ctx *editor);
const os_palette *os_ui_palette(uint8_t theme);
const char *os_ui_screen_name(uint8_t screen);

/* Handle one normalized input event; invalidates only changed UI regions. */
void os_ui_handle_input(os_ui_state *ui, const os_input_event *ev,
                        os_gfx_ctx *gfx, os_lcd_ctx *lcd);

/* Prepare the active CRT graph once, then paint its dirty scanlines. */
int os_ui_present_gfx(os_gfx_ctx *gfx, const os_ui_state *ui);

/* Sync the front-panel 160x64 LCD mirror from current UI state. */
void os_ui_sync_lcd(const os_ui_state *ui, os_lcd_ctx *lcd);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_UI_H */
