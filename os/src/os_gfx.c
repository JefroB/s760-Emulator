#include "os_gfx.h"
#include <stddef.h>

/* Compact 5x7 ASCII bitmap font (0x20..0x7E), 5-bit rows (bit4=left, bit0=right). */
static const uint8_t font5x7[95][7] = {
    {0x00,0x00,0x00,0x00,0x00,0x00,0x00}, /* ' ' */
    {0x04,0x04,0x04,0x04,0x04,0x00,0x04}, /* '!' */
    {0x0A,0x0A,0x00,0x00,0x00,0x00,0x00}, /* '"' */
    {0x0A,0x1F,0x0A,0x0A,0x1F,0x0A,0x00}, /* '#' */
    {0x04,0x0F,0x14,0x0E,0x05,0x1E,0x04}, /* '$' */
    {0x18,0x19,0x02,0x04,0x08,0x13,0x03}, /* '%' */
    {0x08,0x14,0x14,0x08,0x15,0x12,0x0D}, /* '&' */
    {0x04,0x04,0x00,0x00,0x00,0x00,0x00}, /* ''' */
    {0x02,0x04,0x08,0x08,0x08,0x04,0x02}, /* '(' */
    {0x08,0x04,0x02,0x02,0x02,0x04,0x08}, /* ')' */
    {0x00,0x04,0x15,0x0E,0x15,0x04,0x00}, /* '*' */
    {0x00,0x04,0x04,0x1F,0x04,0x04,0x00}, /* '+' */
    {0x00,0x00,0x00,0x00,0x00,0x04,0x08}, /* ',' */
    {0x00,0x00,0x00,0x1F,0x00,0x00,0x00}, /* '-' */
    {0x00,0x00,0x00,0x00,0x00,0x00,0x04}, /* '.' */
    {0x01,0x01,0x02,0x04,0x08,0x10,0x10}, /* '/' */
    {0x0E,0x11,0x13,0x15,0x19,0x11,0x0E}, /* '0' */
    {0x04,0x0C,0x04,0x04,0x04,0x04,0x0E}, /* '1' */
    {0x0E,0x11,0x01,0x06,0x08,0x10,0x1F}, /* '2' */
    {0x1E,0x01,0x01,0x0E,0x01,0x01,0x1E}, /* '3' */
    {0x02,0x06,0x0A,0x12,0x1F,0x02,0x02}, /* '4' */
    {0x1F,0x10,0x1E,0x01,0x01,0x11,0x0E}, /* '5' */
    {0x0E,0x10,0x10,0x1E,0x11,0x11,0x0E}, /* '6' */
    {0x1F,0x01,0x02,0x04,0x08,0x08,0x08}, /* '7' */
    {0x0E,0x11,0x11,0x0E,0x11,0x11,0x0E}, /* '8' */
    {0x0E,0x11,0x11,0x0F,0x01,0x01,0x0E}, /* '9' */
    {0x00,0x04,0x00,0x00,0x00,0x04,0x00}, /* ':' */
    {0x00,0x04,0x00,0x00,0x00,0x04,0x08}, /* ';' */
    {0x02,0x04,0x08,0x10,0x08,0x04,0x02}, /* '<' */
    {0x00,0x00,0x1F,0x00,0x1F,0x00,0x00}, /* '=' */
    {0x08,0x04,0x02,0x01,0x02,0x04,0x08}, /* '>' */
    {0x0E,0x11,0x01,0x06,0x04,0x00,0x04}, /* '?' */
    {0x0E,0x11,0x17,0x15,0x17,0x10,0x0E}, /* '@' */
    {0x0E,0x11,0x11,0x1F,0x11,0x11,0x11}, /* 'A' */
    {0x1E,0x11,0x11,0x1E,0x11,0x11,0x1E}, /* 'B' */
    {0x0E,0x11,0x10,0x10,0x10,0x11,0x0E}, /* 'C' */
    {0x1C,0x12,0x11,0x11,0x11,0x12,0x1C}, /* 'D' */
    {0x1F,0x10,0x10,0x1E,0x10,0x10,0x1F}, /* 'E' */
    {0x1F,0x10,0x10,0x1E,0x10,0x10,0x10}, /* 'F' */
    {0x0E,0x11,0x10,0x17,0x11,0x11,0x0F}, /* 'G' */
    {0x11,0x11,0x11,0x1F,0x11,0x11,0x11}, /* 'H' */
    {0x0E,0x04,0x04,0x04,0x04,0x04,0x0E}, /* 'I' */
    {0x07,0x02,0x02,0x02,0x12,0x12,0x0C}, /* 'J' */
    {0x11,0x12,0x14,0x18,0x14,0x12,0x11}, /* 'K' */
    {0x10,0x10,0x10,0x10,0x10,0x10,0x1F}, /* 'L' */
    {0x11,0x1B,0x15,0x15,0x11,0x11,0x11}, /* 'M' */
    {0x11,0x19,0x15,0x13,0x11,0x11,0x11}, /* 'N' */
    {0x0E,0x11,0x11,0x11,0x11,0x11,0x0E}, /* 'O' */
    {0x1E,0x11,0x11,0x1E,0x10,0x10,0x10}, /* 'P' */
    {0x0E,0x11,0x11,0x11,0x15,0x12,0x0D}, /* 'Q' */
    {0x1E,0x11,0x11,0x1E,0x14,0x12,0x11}, /* 'R' */
    {0x0F,0x10,0x10,0x0E,0x01,0x01,0x1E}, /* 'S' */
    {0x1F,0x04,0x04,0x04,0x04,0x04,0x04}, /* 'T' */
    {0x11,0x11,0x11,0x11,0x11,0x11,0x0E}, /* 'U' */
    {0x11,0x11,0x11,0x11,0x11,0x0A,0x04}, /* 'V' */
    {0x11,0x11,0x11,0x15,0x15,0x1B,0x11}, /* 'W' */
    {0x11,0x11,0x0A,0x04,0x0A,0x11,0x11}, /* 'X' */
    {0x11,0x11,0x0A,0x04,0x04,0x04,0x04}, /* 'Y' */
    {0x1F,0x01,0x02,0x04,0x08,0x10,0x1F}, /* 'Z' */
    {0x0E,0x08,0x08,0x08,0x08,0x08,0x0E}, /* '[' */
    {0x10,0x10,0x08,0x04,0x02,0x01,0x01}, /* '\' */
    {0x0E,0x02,0x02,0x02,0x02,0x02,0x0E}, /* ']' */
    {0x04,0x0A,0x11,0x00,0x00,0x00,0x00}, /* '^' */
    {0x00,0x00,0x00,0x00,0x00,0x00,0x1F}, /* '_' */
    {0x08,0x04,0x00,0x00,0x00,0x00,0x00}, /* '`' */
    {0x00,0x00,0x0E,0x01,0x0F,0x11,0x0F}, /* 'a' */
    {0x10,0x10,0x1E,0x11,0x11,0x11,0x1E}, /* 'b' */
    {0x00,0x00,0x0E,0x10,0x10,0x11,0x0E}, /* 'c' */
    {0x01,0x01,0x0F,0x11,0x11,0x11,0x0F}, /* 'd' */
    {0x00,0x00,0x0E,0x11,0x1F,0x10,0x0E}, /* 'e' */
    {0x06,0x08,0x1E,0x08,0x08,0x08,0x08}, /* 'f' */
    {0x00,0x00,0x0F,0x11,0x0F,0x01,0x0E}, /* 'g' */
    {0x10,0x10,0x1E,0x11,0x11,0x11,0x11}, /* 'h' */
    {0x04,0x00,0x0C,0x04,0x04,0x04,0x0E}, /* 'i' */
    {0x02,0x00,0x06,0x02,0x02,0x12,0x0C}, /* 'j' */
    {0x10,0x10,0x12,0x14,0x18,0x14,0x12}, /* 'k' */
    {0x0C,0x04,0x04,0x04,0x04,0x04,0x0E}, /* 'l' */
    {0x00,0x00,0x1A,0x15,0x15,0x11,0x11}, /* 'm' */
    {0x00,0x00,0x1E,0x11,0x11,0x11,0x11}, /* 'n' */
    {0x00,0x00,0x0E,0x11,0x11,0x11,0x0E}, /* 'o' */
    {0x00,0x00,0x1E,0x11,0x1E,0x10,0x10}, /* 'p' */
    {0x00,0x00,0x0F,0x11,0x0F,0x01,0x01}, /* 'q' */
    {0x00,0x00,0x16,0x19,0x10,0x10,0x10}, /* 'r' */
    {0x00,0x00,0x0F,0x10,0x0E,0x01,0x1E}, /* 's' */
    {0x08,0x08,0x1E,0x08,0x08,0x09,0x06}, /* 't' */
    {0x00,0x00,0x11,0x11,0x11,0x13,0x0D}, /* 'u' */
    {0x00,0x00,0x11,0x11,0x11,0x0A,0x04}, /* 'v' */
    {0x00,0x00,0x11,0x11,0x15,0x15,0x0A}, /* 'w' */
    {0x00,0x00,0x11,0x0A,0x04,0x0A,0x11}, /* 'x' */
    {0x00,0x00,0x11,0x11,0x0F,0x01,0x0E}, /* 'y' */
    {0x00,0x00,0x1F,0x02,0x04,0x08,0x1F}, /* 'z' */
    {0x02,0x04,0x04,0x08,0x04,0x04,0x02}, /* '{' */
    {0x04,0x04,0x04,0x04,0x04,0x04,0x04}, /* '|' */
    {0x08,0x04,0x04,0x02,0x04,0x04,0x08}, /* '}' */
    {0x00,0x08,0x15,0x02,0x00,0x00,0x00}  /* '~' */
};

#if defined(__clang__) || defined(__GNUC__)
#define OS_GFX_INLINE static inline __attribute__((always_inline))
#define OS_GFX_HOT    __attribute__((section(".text.os_gfx_hot")))
#else
#define OS_GFX_INLINE static inline
#define OS_GFX_HOT
#endif

OS_GFX_INLINE uint16_t color_word0(uint8_t color) {
    uint16_t r = (color & 1U) ? 0x00FFU : 0x0000U;
    uint16_t g = (color & 2U) ? 0xFF00U : 0x0000U;
    return r | g;
}

OS_GFX_INLINE uint16_t color_word1(uint8_t color) {
    uint16_t b  = (color & 4U) ? 0x00FFU : 0x0000U;
    uint16_t ld = (color & 8U) ? 0xFF00U : 0x0000U;
    return b | ld;
}

OS_GFX_INLINE void apply_cell_mask(uint16_t *cell_words, uint8_t mask, uint8_t color) {
    uint16_t m_lo = (uint16_t)mask;
    uint16_t m_hi = (uint16_t)mask << 8;
    uint16_t inv = (uint16_t)(~(m_lo | m_hi));
    uint16_t w0 = cell_words[0] & inv;
    uint16_t w1 = cell_words[1] & inv;
    if (color & 1U) w0 |= m_lo;
    if (color & 2U) w0 |= m_hi;
    if (color & 4U) w1 |= m_lo;
    if (color & 8U) w1 |= m_hi;
    cell_words[0] = w0;
    cell_words[1] = w1;
}

void os_gfx_init(os_gfx_ctx *gfx, uint16_t height, uint8_t bg_color,
                 os_gfx_flush_fn flush, void *flush_user) {
    if (!gfx) return;
    gfx->flush = flush;
    gfx->flush_user = flush_user;
    gfx->height = height ? height : OS_GFX_HEIGHT;
    gfx->bg_color = bg_color;
    gfx->dirty_count = 0;
    gfx->full_dirty = 1;
    gfx->active_y = 0;
    gfx->clip_x0 = 0;
    gfx->clip_x1 = OS_GFX_WIDTH;
    gfx->clip_cell0 = 0;
    gfx->in_band = 0;
    gfx->flushes_total = 0;
    gfx->words_total = 0;
    for (uint16_t y = 0; y < OS_GFX_HEIGHT; ++y) {
        gfx->row_hash[y] = 0;
        gfx->row_valid[y] = 0;
    }
}

void os_gfx_invalidate_all(os_gfx_ctx *gfx) {
    if (!gfx) return;
    gfx->dirty_count = 0;
    gfx->full_dirty = 1;
}

void os_gfx_invalidate(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h) {
    if (!gfx || !w || !h || gfx->full_dirty) return;
    if (x >= OS_GFX_WIDTH || y >= gfx->height) return;
    uint16_t x1 = x + w;
    uint16_t y1 = y + h;
    if (x1 > OS_GFX_WIDTH) x1 = OS_GFX_WIDTH;
    if (y1 > gfx->height) y1 = gfx->height;

    /* Align X to 8-pixel RF5C16A cell boundaries for clean scanline flushes. */
    uint16_t ax0 = x & (uint16_t)~7U;
    uint16_t ax1 = (x1 + 7U) & (uint16_t)~7U;
    if (ax1 > OS_GFX_WIDTH) ax1 = OS_GFX_WIDTH;
    uint16_t aw = ax1 - ax0;
    uint16_t ah = y1 - y;

    /* Coalesce with any overlapping or touching dirty rectangle. */
    for (uint8_t i = 0; i < gfx->dirty_count; ++i) {
        os_rect *d = &gfx->dirty[i];
        uint16_t dx1 = d->x + d->w;
        uint16_t dy1 = d->y + d->h;
        if (ax0 <= dx1 && ax1 >= d->x && y <= dy1 && y1 >= d->y) {
            uint16_t nx0 = ax0 < d->x ? ax0 : d->x;
            uint16_t ny0 = y < d->y ? y : d->y;
            uint16_t nx1 = ax1 > dx1 ? ax1 : dx1;
            uint16_t ny1 = y1 > dy1 ? y1 : dy1;
            d->x = nx0;
            d->y = ny0;
            d->w = nx1 - nx0;
            d->h = ny1 - ny0;
            return;
        }
    }

    if (gfx->dirty_count < OS_GFX_MAX_DIRTY) {
        os_rect *d = &gfx->dirty[gfx->dirty_count++];
        d->x = ax0;
        d->y = y;
        d->w = aw;
        d->h = ah;
    } else {
        gfx->dirty_count = 0;
        gfx->full_dirty = 1;
    }
}

OS_GFX_HOT static int flush_rect(os_gfx_ctx *gfx, const os_rect *r, os_gfx_draw_fn draw_fn, void *user) {
    uint16_t cell0 = r->x >> 3;
    uint16_t cell_end = (r->x + r->w + 7U) >> 3;
    if (cell_end > OS_GFX_CELLS_X) cell_end = OS_GFX_CELLS_X;
    if (cell0 >= cell_end) return 0;

    uint16_t ncells = cell_end - cell0;
    uint16_t nwords = ncells * 2U;
    uint16_t bg0 = color_word0(gfx->bg_color);
    uint16_t bg1 = color_word1(gfx->bg_color);
    uint16_t y_end = r->y + r->h;
    if (y_end > gfx->height) y_end = gfx->height;

    gfx->clip_cell0 = cell0;
    gfx->clip_x0 = cell0 << 3;
    gfx->clip_x1 = cell_end << 3;
    gfx->in_band = 1;

    for (uint16_t y = r->y; y < y_end; ++y) {
        gfx->active_y = y;
        uint16_t *dst = gfx->row_words;
        for (uint16_t c = ncells; c; --c) {
            *dst++ = bg0;
            *dst++ = bg1;
        }
        draw_fn(gfx, user);
        if (gfx->flush) {
            uint8_t skip = 0U;
            uint16_t h = 0x5A3CU;
            if (cell0 == 0U && ncells == OS_GFX_CELLS_X) {
                const uint16_t *hp = gfx->row_words;
                for (uint16_t i = nwords; i; --i) {
                    uint16_t w = *hp++;
                    h = (uint16_t)((h + w) ^ (h << 3));
                }
                if (gfx->row_valid[y] && gfx->row_hash[y] == h) {
                    skip = 1U;
                }
            } else {
                gfx->row_valid[y] = 0U;
            }
            if (!skip) {
                uint16_t addr = (uint16_t)(OS_GFX_BASE_WORD + y * OS_GFX_WORDS_ROW + cell0 * 2U);
                int err = gfx->flush(gfx->flush_user, addr, gfx->row_words, nwords);
                if (err) {
                    gfx->in_band = 0;
                    return err;
                }
                if (cell0 == 0U && ncells == OS_GFX_CELLS_X) {
                    gfx->row_hash[y] = h;
                    gfx->row_valid[y] = 1U;
                }
                gfx->flushes_total++;
                gfx->words_total += nwords;
            }
        }
    }

    gfx->in_band = 0;
    return 0;
}

OS_GFX_HOT int os_gfx_present(os_gfx_ctx *gfx, os_gfx_draw_fn draw_fn, void *user) {
    if (!gfx || !draw_fn) return 0;
    if (gfx->full_dirty) {
        os_rect full = { 0, 0, OS_GFX_WIDTH, gfx->height };
        gfx->full_dirty = 0;
        gfx->dirty_count = 0;
        return flush_rect(gfx, &full, draw_fn, user);
    }
    uint8_t count = gfx->dirty_count;
    gfx->dirty_count = 0;
    for (uint8_t i = 0; i < count; ++i) {
        int err = flush_rect(gfx, &gfx->dirty[i], draw_fn, user);
        if (err) return err;
    }
    return 0;
}

OS_GFX_HOT void os_gfx_pixel(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint8_t color) {
    if (!gfx || !gfx->in_band || y != gfx->active_y) return;
    if (x < gfx->clip_x0 || x >= gfx->clip_x1) return;
    uint16_t cell = (x >> 3) - gfx->clip_cell0;
    uint8_t mask = (uint8_t)(0x80U >> (x & 7U));
    apply_cell_mask(&gfx->row_words[cell * 2U], mask, color);
}

OS_GFX_HOT void os_gfx_hline(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint8_t color) {
    if (!gfx || !gfx->in_band || !w || y != gfx->active_y) return;
    uint16_t x0 = x;
    uint16_t x1 = x + w;
    if (x0 < gfx->clip_x0) x0 = gfx->clip_x0;
    if (x1 > gfx->clip_x1) x1 = gfx->clip_x1;
    if (x0 >= x1) return;

    uint16_t c0 = x0 >> 3;
    uint16_t c1 = (x1 - 1U) >> 3;
    uint8_t start_bit = (uint8_t)(x0 & 7U);
    uint8_t end_bit = (uint8_t)((x1 - 1U) & 7U);

    if (c0 == c1) {
        uint8_t mask = (uint8_t)((0xFFU >> start_bit) & (0xFFU << (7U - end_bit)));
        apply_cell_mask(&gfx->row_words[(c0 - gfx->clip_cell0) * 2U], mask, color);
        return;
    }

    if (start_bit != 0) {
        uint8_t mask = (uint8_t)(0xFFU >> start_bit);
        apply_cell_mask(&gfx->row_words[(c0 - gfx->clip_cell0) * 2U], mask, color);
        c0++;
    }

    uint16_t full0 = color_word0(color);
    uint16_t full1 = color_word1(color);
    uint16_t last_full = (end_bit == 7U) ? c1 : (c1 - 1U);
    if (end_bit == 7U || c0 <= last_full) {
        uint16_t *dst = &gfx->row_words[(c0 - gfx->clip_cell0) * 2U];
        for (uint16_t cnt = (uint16_t)(last_full - c0 + 1U); cnt; --cnt) {
            *dst++ = full0;
            *dst++ = full1;
        }
    }

    if (end_bit != 7U) {
        uint8_t mask = (uint8_t)(0xFFU << (7U - end_bit));
        apply_cell_mask(&gfx->row_words[(c1 - gfx->clip_cell0) * 2U], mask, color);
    }
}

OS_GFX_HOT void os_gfx_vline(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t h, uint8_t color) {
    if (!gfx || !gfx->in_band || !h) return;
    if (gfx->active_y < y || gfx->active_y >= y + h) return;
    os_gfx_pixel(gfx, x, gfx->active_y, color);
}

OS_GFX_HOT void os_gfx_fill_rect(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t color) {
    if (!gfx || !gfx->in_band || !w || !h) return;
    if (gfx->active_y < y || gfx->active_y >= y + h) return;
    os_gfx_hline(gfx, x, gfx->active_y, w, color);
}

OS_GFX_HOT void os_gfx_draw_rect(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t color) {
    if (!gfx || !gfx->in_band || w < 2 || h < 2) return;
    uint16_t ay = gfx->active_y;
    if (ay < y || ay >= y + h) return;
    if (ay == y || ay == y + h - 1U) {
        os_gfx_hline(gfx, x, ay, w, color);
    } else {
        os_gfx_pixel(gfx, x, ay, color);
        os_gfx_pixel(gfx, x + w - 1U, ay, color);
    }
}

OS_GFX_HOT void os_gfx_card(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                 uint8_t fill, uint8_t border) {
    if (!gfx || !gfx->in_band || w < 4 || h < 4) return;
    uint16_t ay = gfx->active_y;
    if (ay < y || ay >= y + h) return;
    /* Subtle 1px chamfered modern card corners */
    if (ay == y || ay == y + h - 1U) {
        os_gfx_hline(gfx, x + 1U, ay, w - 2U, border);
    } else {
        os_gfx_hline(gfx, x + 1U, ay, w - 2U, fill);
        os_gfx_pixel(gfx, x, ay, border);
        os_gfx_pixel(gfx, x + w - 1U, ay, border);
    }
}

OS_GFX_HOT void os_gfx_pill(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                 uint8_t fill, const char *label, uint8_t fg) {
    if (!gfx || !gfx->in_band || w < 4 || h < 4) return;
    uint16_t ay = gfx->active_y;
    if (ay < y || ay >= y + h) return;
    if (ay == y || ay == y + h - 1U) {
        os_gfx_hline(gfx, x + 1U, ay, w - 2U, fill);
    } else {
        os_gfx_hline(gfx, x, ay, w, fill);
    }
    if (label) {
        uint16_t ty = (h > 7U) ? (uint16_t)(y + (h - 7U) / 2U) : y;
        if (ay >= ty && ay < (uint16_t)(ty + 7U)) {
            uint16_t inner_w = (w > 2U) ? (uint16_t)(w - 2U) : 0U;
            uint16_t tw = os_gfx_text_width(label);
            uint16_t tx = (w > tw) ? (uint16_t)(x + (w - tw) / 2U) : (uint16_t)(x + 1U);
            os_gfx_text_fit(gfx, tx, ty, inner_w, label, fg);
        }
    }
}

OS_GFX_HOT void os_gfx_meter(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                  uint16_t value, uint16_t max_value, uint8_t fill, uint8_t track, uint8_t border) {
    if (!gfx || !gfx->in_band || w < 4 || h < 3) return;
    uint16_t ay = gfx->active_y;
    if (ay < y || ay >= y + h) return;
    os_gfx_draw_rect(gfx, x, y, w, h, border);
    if (ay > y && ay < y + h - 1U) {
        uint16_t inner_w = w - 2U;
        uint16_t filled = 0;
        if (max_value > 0) {
            uint32_t scaled = ((uint32_t)value * (uint32_t)inner_w) / (uint32_t)max_value;
            filled = (scaled > inner_w) ? inner_w : (uint16_t)scaled;
        }
        if (filled > 0) os_gfx_hline(gfx, x + 1U, ay, filled, fill);
        if (filled < inner_w) os_gfx_hline(gfx, x + 1U + filled, ay, inner_w - filled, track);
    }
}

OS_GFX_HOT uint16_t os_gfx_text_width(const char *text) {
    if (!text) return 0;
    uint16_t len = 0;
    while (text[len]) len++;
    return len ? (uint16_t)(len * 6U - 1U) : 0;
}

OS_GFX_HOT void os_gfx_text_fit(os_gfx_ctx *gfx, uint16_t x, uint16_t y, uint16_t max_w,
                     const char *text, uint8_t fg) {
    if (!gfx || !gfx->in_band || !text || !max_w) return;
    uint16_t ay = gfx->active_y;
    if (ay < y || ay >= y + 7U) return;
    uint16_t limit_x = (uint16_t)(x + max_w);
    if (limit_x > OS_GFX_WIDTH) limit_x = OS_GFX_WIDTH;
    if (x >= limit_x) return;

    uint16_t avail = (uint16_t)(limit_x - x);
    uint16_t max_chars = (uint16_t)((avail + 1U) / 6U);
    if (max_chars == 0U) return;
    uint8_t truncated = 0U;
    {
        const char *tp = text;
        uint16_t cnt = 0U;
        while (*tp++) {
            if (++cnt > max_chars) { truncated = 1U; break; }
        }
    }

    uint8_t row_idx = (uint8_t)(ay - y);
    uint16_t cx = x;
    uint16_t drawn = 0;
    for (const char *p = text; *p && drawn < max_chars; ++p, cx += 6U, ++drawn) {
        unsigned char ch = (unsigned char)*p;
        if (truncated && max_chars >= 3U && drawn >= (uint16_t)(max_chars - 2U)) {
            ch = '.';
        }
        if (cx >= gfx->clip_x1 || cx + 5U > limit_x) break;
        if (cx + 5U <= gfx->clip_x0) continue;
        if (ch < 0x20U || ch > 0x7EU) ch = '?';
        uint8_t bits = font5x7[ch - 0x20U][row_idx];
        if (!bits) continue;
        /* Fast cell-aligned 5-bit blit (1-2 cell ops instead of 5 pixel calls) */
        uint8_t bit_off = (uint8_t)(cx & 7U);
        uint16_t cell = (uint16_t)((cx >> 3) - gfx->clip_cell0);
        uint16_t shifted = (uint16_t)bits << (11U - bit_off);
        uint8_t m_hi = (uint8_t)(shifted >> 8);
        uint8_t m_lo = (uint8_t)(shifted & 0xFFU);
        if (m_hi && cx >= gfx->clip_x0) {
            apply_cell_mask(&gfx->row_words[cell * 2U], m_hi, fg);
        }
        if (m_lo && (uint16_t)((cx & (uint16_t)~7U) + 8U) < gfx->clip_x1) {
            apply_cell_mask(&gfx->row_words[(cell + 1U) * 2U], m_lo, fg);
        }
    }
}

OS_GFX_HOT void os_gfx_text(os_gfx_ctx *gfx, uint16_t x, uint16_t y, const char *text, uint8_t fg) {
    if (!gfx || !text || x >= OS_GFX_WIDTH) return;
    os_gfx_text_fit(gfx, x, y, (uint16_t)(OS_GFX_WIDTH - x), text, fg);
}
