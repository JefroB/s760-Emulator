#ifndef S760_OS_GFX_H
#define S760_OS_GFX_H

#include <stdint.h>
#include "os_config.h"

#ifdef __cplusplus
extern "C" {
#endif

#define OS_GFX_MAX_DIRTY 12U

typedef struct {
    uint16_t x;
    uint16_t y;
    uint16_t w;
    uint16_t h;
} os_rect;

/* Optional low-level scanline flush callback:
 * word_addr: RF5C16A VRAM word address (OS_GFX_BASE_WORD + y*80 + cell0*2)
 * words:     cell_count * 2 words (word0 = R | (G<<8), word1 = B | (LD<<8))
 * count:     number of 16-bit words (<= 80, always <= 128)
 * Return 0 on success, nonzero on error. */
typedef int (*os_gfx_flush_fn)(void *user, uint16_t word_addr,
                               const uint16_t *words, uint16_t count);

typedef struct {
    os_gfx_flush_fn flush;
    void *flush_user;
    uint16_t height;
    uint8_t bg_color;

    /* Dirty rectangle list */
    os_rect dirty[OS_GFX_MAX_DIRTY];
    uint8_t dirty_count;
    uint8_t full_dirty;

    /* Active scanline band state (160-byte staging buffer in fixed-near RAM) */
    uint16_t row_words[OS_GFX_WORDS_ROW];
    uint16_t row_hash[OS_GFX_HEIGHT];
    uint8_t  row_valid[OS_GFX_HEIGHT];
    uint16_t active_y;
    uint16_t clip_x0;
    uint16_t clip_x1;
    uint16_t clip_cell0;
    uint8_t in_band;

    /* Diagnostics */
    uint32_t flushes_total;
    uint32_t words_total;
} os_gfx_ctx;

typedef void (*os_gfx_draw_fn)(os_gfx_ctx *gfx, void *user);

void os_gfx_init(os_gfx_ctx *gfx, uint16_t height, uint8_t bg_color,
                 os_gfx_flush_fn flush, void *flush_user);

void os_gfx_invalidate(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h);
void os_gfx_invalidate_all(os_gfx_ctx *gfx);

/* Composite all dirty rectangles scanline-by-scanline and flush to VDP. */
int os_gfx_present(os_gfx_ctx *gfx, os_gfx_draw_fn draw_fn, void *user);

/* Scanline-clipped pixel primitives (fast O(1) reject if active_y outside). */
void os_gfx_pixel(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint8_t color);
void os_gfx_hline(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint8_t color);
void os_gfx_vline(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t h, uint8_t color);
void os_gfx_fill_rect(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t color);
void os_gfx_draw_rect(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t color);

/* Modern UI primitives */
void os_gfx_card(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                 uint8_t fill, uint8_t border);
void os_gfx_pill(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                 uint8_t fill, const char *label, uint8_t fg);
void os_gfx_meter(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                  uint16_t value, uint16_t max_value, uint8_t fill, uint8_t track, uint8_t border);

/* Crisp 5x7 ASCII bitmap font (6px horizontal advance, 8px line height). */
void os_gfx_text(os_gfx_ctx *gfx, uint16_t x, uint16_t y, const char *text, uint8_t fg);
void os_gfx_text_fit(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t max_w,
                     const char *text, uint8_t fg);
uint16_t os_gfx_text_width(const char *text);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_GFX_H */
