#ifndef S760_FX_UI_H
#define S760_FX_UI_H
#include "fx_engine.h"
#include <stdint.h>
#ifdef __clang__
#define FX_NOINLINE __attribute__((noinline))
#else
#define FX_NOINLINE
#endif
#ifdef __cplusplus
extern "C" {
#endif

#define FX_CRT_COLS 40U
#define FX_CRT_ROWS 25U
#define FX_LCD_COLS 26U
#define FX_LCD_ROWS 8U

/* Authentic Roland RFSC16A (OP-760) VDP text attributes:
 * bit 7 = text enable, bit 4 = Red, bit 5 = Green, bit 6 = Blue, bit 0 = reverse video.
 * Background colors come from the 320x200 3-plane RGB pixel graphics layer! */
#define FX_ATTR_BLACK   0x80U
#define FX_ATTR_RED     0x90U
#define FX_ATTR_GREEN   0xA0U
#define FX_ATTR_YELLOW  0xB0U
#define FX_ATTR_BLUE    0xC0U
#define FX_ATTR_MAGENTA 0xD0U
#define FX_ATTR_CYAN    0xE0U
#define FX_ATTR_WHITE   0xF0U
#define FX_ATTR_INV     0x01U

#define FX_ATTR_HEADER  FX_ATTR_WHITE
#define FX_ATTR_BORDER  FX_ATTR_CYAN
#define FX_ATTR_SECTION FX_ATTR_YELLOW
#define FX_ATTR_TEXT    FX_ATTR_WHITE
#define FX_ATTR_DIM     FX_ATTR_CYAN
#define FX_ATTR_SELECT  (FX_ATTR_YELLOW | FX_ATTR_INV)
#define FX_ATTR_CURVE   FX_ATTR_CYAN
#define FX_ATTR_PEAK    FX_ATTR_RED
#define FX_ATTR_METER   FX_ATTR_GREEN
#define FX_ATTR_SOFTKEY (FX_ATTR_WHITE | FX_ATTR_INV)

/* 3-bit RGB color indices for the 320x200 pixel graphics plane (bit0=R, bit1=G, bit2=B) */
#define FX_GFX_BLACK   0U
#define FX_GFX_RED     1U
#define FX_GFX_GREEN   2U
#define FX_GFX_YELLOW  3U
#define FX_GFX_BLUE    4U
#define FX_GFX_MAGENTA 5U
#define FX_GFX_CYAN    6U
#define FX_GFX_WHITE   7U

/* Panel / pointer button bit assignments for s760_fx_ui_handle_input */
#define FX_BTN_UP     0x0001U
#define FX_BTN_DOWN   0x0002U
#define FX_BTN_LEFT   0x0004U
#define FX_BTN_RIGHT  0x0008U
#define FX_BTN_F1     0x0010U /* Page 1: FILTER */
#define FX_BTN_F2     0x0020U /* Page 2: MOD */
#define FX_BTN_F3     0x0040U /* Page 3: FX / LO-FI */
#define FX_BTN_F4     0x0080U /* Page 4: PRESETS / SYS */
#define FX_BTN_F5     0x0100U /* Audition Trigger (P1-3) / Save User Slot (P4) */

/* Virtual UI-only parameter IDs on Page 4 (PRESETS / SYS) */
#define FX_UI_P_FACTORY   32U
#define FX_UI_P_USER_SLOT 33U
#define FX_UI_P_STORAGE   34U
#define FX_UI_P_LOAD      35U
#define FX_UI_P_SAVE      36U
#define FX_UI_P_BYPASS    37U

typedef int (*fx_crt_row_fn)(void *ctx, unsigned row, const uint16_t cells[FX_CRT_COLS]);
typedef int (*fx_gfx_span_fn)(void *ctx, unsigned vram_addr, const uint16_t *words, unsigned count);
typedef int (*fx_lcd_row_fn)(void *ctx, unsigned row, const char *text26);

typedef struct {
 uint8_t active_page;    /* 0..3 (enum s760_fx_page_id) */
 uint8_t page_changed;   /* 1 when pixel chrome needs page redraw */
 uint8_t selected_param; /* 0..27 engine params, 28..33 Page 4 sys controls */
 uint8_t controller_kind;/* 0=PANEL, 1=MOUSE, 2=GB-6 */
 uint16_t btn_prev;
 uint16_t btn_armed;
 int16_t pointer_accum_y;
 int16_t cursor_x;       /* 0..319 hardware VDP crosshair X */
 int16_t cursor_y;       /* 0..199 hardware VDP crosshair Y */
 uint8_t ptr_prev_btn;
 uint8_t save_requested;
 uint8_t load_requested;
 uint8_t eeprom_save_requested;
 uint8_t ota_requested;
 uint8_t reboot_requested;
 uint8_t persist_ops;
 s760_fx_engine *bound_fx;
 uint16_t crt_cells[FX_CRT_ROWS][FX_CRT_COLS];
 uint16_t crt_row_hash[FX_CRT_ROWS];
 char lcd_lines[FX_LCD_ROWS][FX_LCD_COLS + 1U];
 char lcd_prev[FX_LCD_ROWS][FX_LCD_COLS + 1U];
 uint8_t force_full_redraw;
} s760_fx_ui;

void s760_fx_ui_init(s760_fx_ui *ui, uint16_t initial_buttons);
void s760_fx_ui_bind_sysex(s760_fx_ui *ui, s760_fx_engine *fx);
void s760_fx_ui_set_page(s760_fx_ui *ui, uint8_t page);
void s760_fx_ui_handle_input(s760_fx_ui *ui, s760_fx_engine *fx,
 uint16_t raw_buttons, int16_t value_delta, int16_t pointer_dy);
void s760_fx_ui_handle_pointer(s760_fx_ui *ui, s760_fx_engine *fx,
 int16_t dx, int16_t dy, uint8_t ptr_buttons);
void s760_fx_ui_render(s760_fx_ui *ui, const s760_fx_engine *fx);
int s760_fx_ui_draw_chrome(const s760_fx_ui *ui, fx_gfx_span_fn gfx_fn, void *ctx);
int s760_fx_ui_draw_scope(const s760_fx_ui *ui, const s760_fx_engine *fx,
 uint8_t force, fx_gfx_span_fn gfx_fn, void *ctx);
typedef int (*fx_lcd_scanline_fn)(void *ctx, unsigned y, const uint8_t row26[26]);

int s760_fx_ui_draw_meters(const s760_fx_ui *ui, const s760_fx_engine *fx,
 fx_gfx_span_fn gfx_fn, void *ctx);
int s760_fx_ui_draw_lcd_gfx(const s760_fx_ui *ui, const s760_fx_engine *fx,
 uint8_t force, fx_lcd_scanline_fn scan_fn, void *ctx);
int s760_fx_ui_flush(s760_fx_ui *ui, fx_crt_row_fn crt_fn, fx_lcd_row_fn lcd_fn, void *ctx);

#ifdef __cplusplus
}
#endif
#endif
