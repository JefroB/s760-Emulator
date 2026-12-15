#include "os_lcd.h"
#include "os_ui.h"
#include <string.h>

#if defined(__clang__) || defined(__GNUC__)
#define LCD_NOINLINE __attribute__((noinline))
#else
#define LCD_NOINLINE
#endif

/* 5x7 monochrome font for 160x64 SED1335 LCD (6px pitch = 26 cols). */
#define OS_LCD_GLYPH_COUNT 52U
static const uint8_t lcd_glyphs[OS_LCD_GLYPH_COUNT][7] = {
    {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},
    {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
    {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
    {7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
    {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},
    {30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},
    {14,16,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},
    {14,17,17,15,1,1,14},
    {0,0,0,31,0,0,0},      /* 36: '-' */
    {0,0,0,0,0,0,4},       /* 37: '.' */
    {0,4,0,0,0,4,0},       /* 38: ':' */
    {1,1,2,4,8,16,16},     /* 39: '/' */
    {0,0,31,0,31,0,0},     /* 40: '=' */
    {0,4,4,31,4,4,0},      /* 41: '+' */
    {0,0,0,0,0,0,31},      /* 42: '_' */
    {8,4,2,1,2,4,8},       /* 43: '>' */
    {2,4,8,16,8,4,2},      /* 44: '<' */
    {14,8,8,8,8,8,14},     /* 45: '[' */
    {14,2,2,2,2,2,14},     /* 46: ']' */
    {25,25,2,4,8,19,19},   /* 47: '%' */
    {4,4,4,4,4,0,4},       /* 48: '!' */
    {2,4,8,8,8,4,2},       /* 49: '(' */
    {8,4,2,2,2,4,8},       /* 50: ')' */
    {0,21,14,31,14,21,0}   /* 51: '*' */
};

static inline uint8_t glyph_index(char c) {
    if (c >= 'a' && c <= 'z') c = (char)(c - 'a' + 'A');
    if (c >= 'A' && c <= 'Z') return (uint8_t)(c - 'A');
    if (c >= '0' && c <= '9') return (uint8_t)(26 + (c - '0'));
    switch (c) {
        case '-': return 36U;
        case '.': return 37U;
        case ':': return 38U;
        case '/': return 39U;
        case '=': return 40U;
        case '+': return 41U;
        case '_': return 42U;
        case '>': return 43U;
        case '<': return 44U;
        case '[': return 45U;
        case ']': return 46U;
        case '%': return 47U;
        case '!': return 48U;
        case '(': return 49U;
        case ')': return 50U;
        case '*': return 51U;
        default:  return 255U;
    }
}

static inline uint16_t hash_band(const uint8_t *p) {
    uint16_t h = 0x5A3CU;
    for (unsigned i = 0; i < 160U; ++i) {
        h = (uint16_t)(((h << 5) ^ (h >> 11)) ^ p[i]);
    }
    return h;
}

static uint8_t s_lcd_fb[OS_LCD_FB_SIZE];

void os_lcd_init(os_lcd_ctx *lcd, os_lcd_write_fn write_fn, void *write_user) {
    if (!lcd) return;
    lcd->write_fn = write_fn;
    lcd->write_user = write_user;
    lcd->fb = s_lcd_fb;
    memset(lcd->lines, 0, sizeof(lcd->lines));
    memset(lcd->fb, 0, OS_LCD_FB_SIZE);
    for (unsigned b = 0; b < 8U; ++b) lcd->band_hash[b] = 0xFFFFU;
    lcd->dirty_mask = 0xFFU;
    lcd->gfx_mode = 0U;
}

void os_lcd_set_line(os_lcd_ctx *lcd, uint8_t row, const char *text) {
    if (!lcd || row >= 4U || !text) return;
    char buf[27];
    unsigned i = 0;
    for (; i < 20U && text[i]; ++i) buf[i] = text[i];
    if (text[i] != '\0') {
        buf[18] = '.';
        buf[19] = '.';
    }
    buf[i] = '\0';
    if (strcmp(lcd->lines[row], buf) != 0) {
        memcpy(lcd->lines[row], buf, sizeof(buf));
        if (!lcd->gfx_mode) lcd->dirty_mask |= (uint8_t)(1U << row);
    }
}

static inline void os_lcd_clear(os_lcd_ctx *lcd) {
    if (!lcd || !lcd->fb) return;
    memset(lcd->fb, 0, OS_LCD_FB_SIZE);
    lcd->gfx_mode = 1U;
}

static inline void os_lcd_px(os_lcd_ctx *lcd, uint16_t x, uint16_t y, uint8_t on) {
    if (!lcd || x >= OS_LCD_W || y >= OS_LCD_H) return;
    uint8_t *cell = &lcd->fb[(unsigned)y * OS_LCD_STRIDE + (x >> 3)];
    uint8_t mask = (uint8_t)(0x80U >> (x & 7U));
    if (on) *cell |= mask;
    else    *cell &= (uint8_t)(~mask);
}

static LCD_NOINLINE void lcd_box(os_lcd_ctx *lcd, uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t fill, uint8_t on) {
    if (!lcd || !w || !h || x >= OS_LCD_W || y >= OS_LCD_H) return;
    if (x + w > OS_LCD_W) w = (uint16_t)(OS_LCD_W - x);
    if (y + h > OS_LCD_H) h = (uint16_t)(OS_LCD_H - y);
    for (uint16_t r = 0; r < h; ++r) {
        uint16_t py = (uint16_t)(y + r);
        if (fill || r == 0U || r == (uint16_t)(h - 1U)) {
            uint8_t *row = &lcd->fb[(unsigned)py * OS_LCD_STRIDE];
            uint16_t cx = x, x1 = (uint16_t)(x + w);
            while (cx < x1 && (cx & 7U)) {
                uint8_t m = (uint8_t)(0x80U >> (cx & 7U));
                if (on) row[cx >> 3] |= m; else row[cx >> 3] &= (uint8_t)(~m);
                ++cx;
            }
            while ((uint16_t)(cx + 8U) <= x1) {
                row[cx >> 3] = on ? 0xFFU : 0x00U;
                cx = (uint16_t)(cx + 8U);
            }
            while (cx < x1) {
                uint8_t m = (uint8_t)(0x80U >> (cx & 7U));
                if (on) row[cx >> 3] |= m; else row[cx >> 3] &= (uint8_t)(~m);
                ++cx;
            }
        } else {
            os_lcd_px(lcd, x, py, on);
            if (w > 1U) os_lcd_px(lcd, (uint16_t)(x + w - 1U), py, on);
        }
    }
}
#define os_lcd_hline(l, x, y, w, on)        lcd_box((l), (x), (y), (w), 1U, 1U, (on))
#define os_lcd_vline(l, x, y, h, on)        lcd_box((l), (x), (y), 1U, (h), 1U, (on))
#define os_lcd_rect(l, x, y, w, h, on)      lcd_box((l), (x), (y), (w), (h), 0U, (on))
#define os_lcd_fill_rect(l, x, y, w, h, on) lcd_box((l), (x), (y), (w), (h), 1U, (on))

static void os_lcd_line(os_lcd_ctx *lcd, int16_t x0, int16_t y0, int16_t x1, int16_t y1, uint8_t on) {
    int16_t dx = (x1 >= x0) ? (int16_t)(x1 - x0) : (int16_t)(x0 - x1);
    int16_t sx = (x0 < x1) ? 1 : -1;
    int16_t dy = (y1 >= y0) ? (int16_t)(y0 - y1) : (int16_t)(y1 - y0);
    int16_t sy = (y0 < y1) ? 1 : -1;
    int16_t err = (int16_t)(dx + dy);
    for (unsigned guard = 0; guard < 256U; ++guard) {
        if (x0 >= 0 && y0 >= 0) os_lcd_px(lcd, (uint16_t)x0, (uint16_t)y0, on);
        if (x0 == x1 && y0 == y1) break;
        int16_t e2 = (int16_t)(err * 2);
        if (e2 >= dy) { err = (int16_t)(err + dy); x0 = (int16_t)(x0 + sx); }
        if (e2 <= dx) { err = (int16_t)(err + dx); y0 = (int16_t)(y0 + sy); }
    }
}

static LCD_NOINLINE void os_lcd_text_fit(os_lcd_ctx *lcd, uint16_t x, uint16_t y, uint16_t max_chars,
                     const char *str, uint8_t invert) {
    if (!lcd || !str) return;
    uint8_t fg = invert ? 0U : 1U;
    uint16_t cx = x;
    for (uint16_t n = 0; n < max_chars && str[n] && cx < OS_LCD_W; ++n) {
        uint8_t gi = glyph_index(str[n]);
        if (gi < OS_LCD_GLYPH_COUNT) {
            for (uint8_t gy = 0; gy < 7U; ++gy) {
                uint16_t py = (uint16_t)(y + gy);
                if (py >= OS_LCD_H) break;
                uint8_t bits = lcd_glyphs[gi][gy];
                for (uint8_t gx = 0; gx < 5U; ++gx) {
                    if (bits & (uint8_t)(0x10U >> gx)) {
                        os_lcd_px(lcd, (uint16_t)(cx + gx), py, fg);
                    }
                }
            }
        }
        cx = (uint16_t)(cx + 6U);
    }
}

static inline void os_lcd_text(os_lcd_ctx *lcd, uint16_t x, uint16_t y, const char *str, uint8_t invert) {
    os_lcd_text_fit(lcd, x, y, 26U, str, invert);
}

static void lcd_bar_ex(os_lcd_ctx *lcd, uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                       uint16_t val, uint16_t max_val, uint8_t vert) {
    if (w < 4U || h < 4U) return;
    os_lcd_rect(lcd, x, y, w, h, 1U);
    uint16_t span = vert ? (uint16_t)(h - 4U) : (uint16_t)(w - 4U);
    uint16_t fill = (max_val && val)
        ? (uint16_t)(((uint32_t)(val > max_val ? max_val : val) * span) / max_val)
        : 0U;
    if (!fill) return;
    if (vert) os_lcd_fill_rect(lcd, (uint16_t)(x + 2U), (uint16_t)(y + 2U + (span - fill)), (uint16_t)(w - 4U), fill, 1U);
    else      os_lcd_fill_rect(lcd, (uint16_t)(x + 2U), (uint16_t)(y + 2U), fill, (uint16_t)(h - 4U), 1U);
}
#define os_lcd_bar(l, x, y, w, h, v, m)  lcd_bar_ex((l), (x), (y), (w), (h), (v), (m), 0U)
#define os_lcd_vbar(l, x, y, w, h, v, m) lcd_bar_ex((l), (x), (y), (w), (h), (v), (m), 1U)

int os_lcd_flush(os_lcd_ctx *lcd) {
    if (!lcd || !lcd->write_fn) return 0;
    if (!lcd->gfx_mode) {
        if (!lcd->dirty_mask) return 0;
        uint8_t band[80];
        for (uint8_t row = 0; row < 4U; ++row) {
            if (!(lcd->dirty_mask & (uint8_t)(1U << row))) continue;
            for (uint8_t y0 = 0; y0 < 8U; y0 = (uint8_t)(y0 + 4U)) {
                memset(band, 0, 80U);
                for (uint8_t dy = 0; dy < 4U; ++dy) {
                    uint8_t gy = (uint8_t)(y0 + dy);
                    if (gy >= 7U) continue;
                    uint8_t *dst = &band[dy * 20U];
                    for (uint8_t col = 0; col < 20U && lcd->lines[row][col]; ++col) {
                        uint8_t gi = glyph_index(lcd->lines[row][col]);
                        if (gi < OS_LCD_GLYPH_COUNT) dst[col] = (uint8_t)(lcd_glyphs[gi][gy] << 2);
                    }
                }
                uint16_t offset = (uint16_t)((row * 16U + y0) * 20U);
                int err = lcd->write_fn(lcd->write_user, offset, band, 80U);
                if (err) return err;
            }
            lcd->dirty_mask &= (uint8_t)(~(1U << row));
        }
        return 0;
    }

    /* Graphical 160x64 mode: flush only 8-scanline bands whose hash changed (2 x 80B writes). */
    for (uint8_t b = 0; b < 8U; ++b) {
        uint16_t off = (uint16_t)(b * 160U);
        uint16_t h = hash_band(&lcd->fb[off]);
        if (!(lcd->dirty_mask & (uint8_t)(1U << b)) && h == lcd->band_hash[b]) continue;
        int err = lcd->write_fn(lcd->write_user, off, &lcd->fb[off], 80U);
        if (err) return err;
        err = lcd->write_fn(lcd->write_user, (uint16_t)(off + 80U), &lcd->fb[off + 80U], 80U);
        if (err) return err;
        lcd->band_hash[b] = h;
        lcd->dirty_mask &= (uint8_t)(~(1U << b));
    }
    return 0;
}

/* --- Screen-specific 160x64 graphical LCD UI for standalone (no-OP-760) usability --- */
static inline void lcd_fmt_u(char *dst, uint16_t v) {
    char tmp[8];
    unsigned n = 0;
    if (v == 0U) { dst[0] = '0'; dst[1] = '\0'; return; }
    while (v && n < 6U) { tmp[n++] = (char)('0' + (v % 10U)); v = (uint16_t)(v / 10U); }
    for (unsigned i = 0; i < n; ++i) dst[i] = tmp[n - 1U - i];
    dst[n] = '\0';
}

static void lcd_draw_filter_curve(os_lcd_ctx *lcd, uint16_t x0, uint16_t y0, uint16_t w, uint16_t h,
                                  uint8_t mode, uint8_t cutoff, uint8_t reso) {
    os_lcd_rect(lcd, x0, y0, w, h, 1U);
    uint16_t iw = (uint16_t)(w - 4U);
    uint16_t ih = (uint16_t)(h - 4U);
    int16_t cut_x = (int16_t)(((uint16_t)cutoff * iw) >> 7);
    int16_t pk_h = (int16_t)((reso * (ih >> 1)) >> 7);
    int16_t prev_y = -1;
    for (uint16_t i = 0; i < iw; ++i) {
        int16_t d = (int16_t)i - cut_x;
        int16_t ad = (d < 0) ? (int16_t)(-d) : d;
        int16_t v;
        if (mode == S760_TVF_BYPASS) {
            v = (int16_t)(ih >> 1);
        } else if (mode == S760_TVF_LPF) {
            int16_t pk = (ad < 7) ? (int16_t)((pk_h * (7 - ad)) / 7) : 0;
            v = (d <= 0) ? (int16_t)((ih >> 1) + pk) : (int16_t)((ih >> 1) - d + pk);
        } else if (mode == S760_TVF_HPF) {
            int16_t pk = (ad < 7) ? (int16_t)((pk_h * (7 - ad)) / 7) : 0;
            v = (d >= 0) ? (int16_t)((ih >> 1) + pk) : (int16_t)((ih >> 1) - ad + pk);
        } else {
            int16_t bw = (int16_t)(14 - (reso >> 4));
            if (bw < 4) bw = 4;
            v = (ad < bw) ? (int16_t)((((ih >> 1) + pk_h) * (bw - ad)) / bw) : 1;
        }
        if (v < 1) v = 1;
        if (v >= (int16_t)ih) v = (int16_t)(ih - 1U);
        int16_t py = (int16_t)(y0 + 2U + (ih - 1U - (uint16_t)v));
        if (prev_y >= 0) {
            os_lcd_line(lcd, (int16_t)(x0 + 2U + i - 1U), prev_y, (int16_t)(x0 + 2U + i), py, 1U);
        } else {
            os_lcd_px(lcd, (uint16_t)(x0 + 2U + i), (uint16_t)py, 1U);
        }
        prev_y = py;
    }
}

static void lcd_draw_adsr_curve(os_lcd_ctx *lcd, uint16_t x0, uint16_t y0, uint16_t w, uint16_t h,
                                uint8_t atk, uint8_t dec, uint8_t sus, uint8_t rel) {
    os_lcd_rect(lcd, x0, y0, w, h, 1U);
    uint16_t iw = (uint16_t)(w - 4U);
    uint16_t ih = (uint16_t)(h - 4U);
    int16_t bx = (int16_t)(x0 + 2U);
    int16_t by = (int16_t)(y0 + 2U + ih - 1U);
    int16_t top = (int16_t)(y0 + 2U);
    int16_t ax = (int16_t)(bx + 2 + (((uint16_t)atk * (iw >> 2)) >> 7));
    int16_t dx = (int16_t)(ax + 2 + (((uint16_t)dec * (iw >> 2)) >> 7));
    int16_t sx = (int16_t)(dx + (iw >> 2));
    int16_t rx = (int16_t)(sx + 2 + (((uint16_t)rel * (iw >> 2)) >> 7));
    if (rx >= (int16_t)(bx + iw)) rx = (int16_t)(bx + iw - 1);
    int16_t sy = (int16_t)(by - (((uint16_t)sus * (ih - 2U)) >> 7));
    os_lcd_line(lcd, bx, by, ax, top, 1U);
    os_lcd_line(lcd, ax, top, dx, sy, 1U);
    os_lcd_line(lcd, dx, sy, sx, sy, 1U);
    os_lcd_line(lcd, sx, sy, rx, by, 1U);
}

static void lcd_draw_softkeys(os_lcd_ctx *lcd, uint8_t screen) {
    static const char sk_tbl[OS_SCR_COUNT][21] = {
        "LOADDEV UP  DOWNJUMP", /* 0: BROWSER */
        "EDITPAN PAGEPARTJUMP", /* 1: PERFORM */
        "EDITBACKPAGEPARTJUMP", /* 2: PATCH   */
        "DO  REC PAGEUNDOSAVE", /* 3: SAMPLE  */
        "MUTESOLOLVL-LVL+JUMP", /* 4: MIXER   */
        "EXECBACKPAGETHM JUMP"  /* 5: SYSTEM  */
    };
    uint8_t s = (screen < OS_SCR_COUNT) ? screen : 0U;
    os_lcd_hline(lcd, 0U, 54U, OS_LCD_W, 1U);
    for (uint8_t i = 0; i < 5U; ++i) {
        uint16_t x = (uint16_t)(1U + i * 32U);
        os_lcd_fill_rect(lcd, x, 55U, 30U, 9U, 1U);
        os_lcd_text_fit(lcd, (uint16_t)(x + 3U), 56U, 4U, &sk_tbl[s][i * 4U], 1U);
    }
}

static inline void lcd_draw_jump_popup(os_lcd_ctx *lcd, const os_ui_state *ui) {
    static const char labels[OS_SCR_COUNT][6] = {
        "DISK ", "PERF ", "PATCH", "SAMP ", "MIXER", "SYS  "
    };
    os_lcd_fill_rect(lcd, 8U, 10U, 144U, 43U, 0U);
    os_lcd_rect(lcd, 8U, 10U, 144U, 43U, 1U);
    os_lcd_fill_rect(lcd, 9U, 11U, 142U, 9U, 1U);
    os_lcd_text(lcd, 50U, 12U, "QUICK JUMP", 1U);
    for (uint8_t i = 0; i < OS_SCR_COUNT; ++i) {
        uint16_t px = (uint16_t)(12U + (i % 3U) * 46U);
        uint16_t py = (uint16_t)(23U + (i / 3U) * 14U);
        uint8_t sel = (i == ui->jump_sel);
        if (sel) os_lcd_fill_rect(lcd, px, py, 42U, 11U, 1U);
        else     os_lcd_rect(lcd, px, py, 42U, 11U, 1U);
        os_lcd_text_fit(lcd, (uint16_t)(px + 6U), (uint16_t)(py + 2U), 5U, labels[i], sel);
    }
}

#if defined(__clang__) || defined(__GNUC__)
#define OS_LCD_NOINLINE __attribute__((noinline))
#else
#define OS_LCD_NOINLINE
#endif

static OS_LCD_NOINLINE void lcd_draw_patch_screen(const os_ui_state *ui, os_lcd_ctx *lcd) {
    const os_part_config *pt = &ui->engine->parts[ui->engine->selected_part];
    char num[8];
    if (ui->subpage == 0U) {
        const char *mstr = (pt->tvf_mode == S760_TVF_HPF) ? "HPF" :
                           (pt->tvf_mode == S760_TVF_BPF) ? "BPF" :
                           (pt->tvf_mode == S760_TVF_BYPASS) ? "OFF" : "LPF";
        os_lcd_text(lcd, 2U, 12U, "TVF:", 0U); os_lcd_text(lcd, 28U, 12U, mstr, 0U);
        os_lcd_text(lcd, 2U, 22U, "CUT:", 0U); lcd_fmt_u(num, pt->tvf_cutoff); os_lcd_text(lcd, 28U, 22U, num, 0U);
        os_lcd_text(lcd, 2U, 32U, "RES:", 0U); lcd_fmt_u(num, pt->tvf_resonance); os_lcd_text(lcd, 28U, 32U, num, 0U);
        os_lcd_text_fit(lcd, 2U, 44U, 14U, ui->status_msg, 0U);
        lcd_draw_filter_curve(lcd, 88U, 11U, 70U, 41U, pt->tvf_mode, pt->tvf_cutoff, pt->tvf_resonance);
    } else if (ui->subpage == 1U) {
        os_lcd_text(lcd, 2U, 12U, "ATK:", 0U); lcd_fmt_u(num, pt->tva_attack); os_lcd_text(lcd, 28U, 12U, num, 0U);
        os_lcd_text(lcd, 2U, 22U, "DEC:", 0U); lcd_fmt_u(num, pt->tva_decay); os_lcd_text(lcd, 28U, 22U, num, 0U);
        os_lcd_text(lcd, 2U, 32U, "SUS:", 0U); lcd_fmt_u(num, pt->tva_sustain); os_lcd_text(lcd, 28U, 32U, num, 0U);
        os_lcd_text(lcd, 2U, 42U, "REL:", 0U); lcd_fmt_u(num, pt->tva_release); os_lcd_text(lcd, 28U, 42U, num, 0U);
        lcd_draw_adsr_curve(lcd, 88U, 11U, 70U, 41U, pt->tva_attack, pt->tva_decay, pt->tva_sustain, pt->tva_release);
    } else if (ui->subpage == 4U) {
        for (uint8_t li = 0U; li < 4U; ++li) {
            uint16_t ry = (uint16_t)(12U + li * 10U);
            char lb[3] = { 'L', (char)('1' + li), '\0' };
            os_lcd_text(lcd, 2U, ry, lb, 0U);
            os_lcd_rect(lcd, 18U, ry, 140U, 8U, 1U);
            if (pt->smt_vel_hi[li] > 0U) {
                uint8_t vlo = os_engine_smt_vel_lo(pt, li);
                uint16_t x0 = (uint16_t)(20U + (((uint16_t)vlo * 136U) >> 7));
                uint16_t x1 = (uint16_t)(20U + (((uint16_t)pt->smt_vel_hi[li] * 136U) >> 7));
                if (x1 <= x0) x1 = (uint16_t)(x0 + 2U);
                os_lcd_fill_rect(lcd, x0, (uint16_t)(ry + 2U), (uint16_t)(x1 - x0), 4U, 1U);
            }
        }
    } else {
        os_lcd_text(lcd, 2U, 11U, "KEY RANGE", 0U);
        os_lcd_rect(lcd, 2U, 20U, 156U, 12U, 1U);
        uint16_t kx0 = (uint16_t)(4U + (((uint16_t)pt->key_low * 152U) >> 7));
        uint16_t kx1 = (uint16_t)(4U + (((uint16_t)pt->key_high * 152U) >> 7));
        if (kx1 <= kx0) kx1 = (uint16_t)(kx0 + 2U);
        os_lcd_fill_rect(lcd, kx0, 22U, (uint16_t)(kx1 - kx0), 8U, 1U);
        os_lcd_text(lcd, 2U, 35U, "VEL SPLIT", 0U);
        os_lcd_rect(lcd, 2U, 43U, 156U, 10U, 1U);
        uint16_t vx0 = (uint16_t)(4U + (((uint16_t)pt->vel_low * 152U) >> 7));
        uint16_t vx1 = (uint16_t)(4U + (((uint16_t)pt->vel_high * 152U) >> 7));
        if (vx1 <= vx0) vx1 = (uint16_t)(vx0 + 2U);
        os_lcd_fill_rect(lcd, vx0, 45U, (uint16_t)(vx1 - vx0), 6U, 1U);
    }
}

static OS_LCD_NOINLINE void lcd_draw_sample_screen(const os_ui_state *ui, os_lcd_ctx *lcd) {
    if (ui->subpage == 3U) {
        char num[8];
        os_lcd_text(lcd, 2U, 11U, "KEYMAP", 0U);
        if (ui->editor) {
            os_lcd_text(lcd, 50U, 11U, "SN:", 0U);
            lcd_fmt_u(num, ui->editor->slice_sens); os_lcd_text(lcd, 68U, 11U, num, 0U);
            os_lcd_text(lcd, 100U, 11U, "SL:", 0U);
            lcd_fmt_u(num, ui->editor->slice_count); os_lcd_text(lcd, 118U, 11U, num, 0U);
        }
        os_lcd_rect(lcd, 2U, 21U, 156U, 14U, 1U);
        if (ui->storage && ui->editor && ui->editor->active_sample < ui->storage->loaded_count) {
            const os_loaded_sample *ls = &ui->storage->loaded[ui->editor->active_sample];
            uint16_t kx0 = (uint16_t)(4U + (((uint16_t)ls->low_key * 152U) >> 7));
            uint16_t kx1 = (uint16_t)(4U + (((uint16_t)ls->high_key * 152U) >> 7));
            if (kx1 <= kx0) kx1 = (uint16_t)(kx0 + 2U);
            os_lcd_fill_rect(lcd, kx0, 23U, (uint16_t)(kx1 - kx0), 10U, 1U);
            os_lcd_text(lcd, 2U, 39U, "GRP:", 0U);
            lcd_fmt_u(num, ls->zone_group); os_lcd_text(lcd, 28U, 39U, num, 0U);
            os_lcd_text(lcd, 62U, 39U, "RK:", 0U);
            lcd_fmt_u(num, ls->root_key); os_lcd_text(lcd, 82U, 39U, num, 0U);
        }
        return;
    }
    os_lcd_rect(lcd, 2U, 11U, 156U, 28U, 1U);
    os_lcd_hline(lcd, 4U, 25U, 152U, 1U);
    if (ui->editor && ui->editor->wave_valid) {
        for (uint16_t i = 0; i < OS_WAVE_LCD_COLS; ++i) {
            int8_t hi = ui->editor->wave_max[i];
            int8_t lo = ui->editor->wave_min[i];
            int16_t y_hi = (int16_t)(25 - ((int16_t)hi * 11) / 128);
            int16_t y_lo = (int16_t)(25 - ((int16_t)lo * 11) / 128);
            if (y_hi < 13) y_hi = 13;
            if (y_lo > 37) y_lo = 37;
            if (y_lo < y_hi) y_lo = y_hi;
            os_lcd_vline(lcd, (uint16_t)(8U + i), (uint16_t)y_hi, (uint16_t)(y_lo - y_hi + 1), 1U);
        }
        if (ui->storage && ui->editor->active_sample < ui->storage->loaded_count) {
            const os_loaded_sample *ls = &ui->storage->loaded[ui->editor->active_sample];
            if (ls->frame_count > 0U) {
                uint16_t lx = (uint16_t)(8U + ((ls->loop_start * OS_WAVE_LCD_COLS) / ls->frame_count));
                uint16_t ex = (uint16_t)(8U + ((ls->loop_end * OS_WAVE_LCD_COLS) / ls->frame_count));
                if (lx < 156U) os_lcd_vline(lcd, lx, 12U, 26U, 1U);
                if (ex < 156U) os_lcd_vline(lcd, ex, 12U, 26U, 1U);
            }
        }
    } else {
        os_lcd_text(lcd, 28U, 21U, "NO SAMPLE LOADED", 0U);
    }
    os_lcd_text_fit(lcd, 2U, 42U, 26U, ui->status_msg, 0U);
}

/* Cooperative-yield hook shared with os_text.c; the firmware points it at its MIDI
 * service so long LCD/CRT renders don't stall MIDI. NULL in host builds. */
void (*os_render_yield_hook)(void) = 0;
#define LCD_YIELD() do { if (os_render_yield_hook) os_render_yield_hook(); } while (0)

void os_ui_sync_lcd(const os_ui_state *ui, os_lcd_ctx *lcd) {
    if (!ui || !lcd) return;
    LCD_YIELD();

    /* Keep legacy 4-line text summary populated for host audit/telemetry compatibility. */
    os_lcd_set_line(lcd, 0, OS_NAME_STR);
    os_lcd_set_line(lcd, 1, os_ui_screen_name(ui->screen));
    os_lcd_set_line(lcd, 2, ui->jump_open ? "QUICK JUMP MENU" : ui->status_msg);
    os_lcd_set_line(lcd, 3, ui->controller_mode == 1U ? "CTRL:GB6 F1:OK" : "CTRL:STD F1:OK");

    os_lcd_clear(lcd);

    /* 1. Top Inverted Header Bar (y=0..8) */
    os_lcd_fill_rect(lcd, 0U, 0U, OS_LCD_W, 9U, 1U);
    {
        static const char *const scr_short[OS_SCR_COUNT] = {
            "DISK", "PERF", "PATCH", "SAMP", "MIX", "SYS"
        };
        static const uint8_t sub_cnt[OS_SCR_COUNT] = { 1U, 4U, 5U, 4U, 1U, 3U };
        uint8_t s = (ui->screen < OS_SCR_COUNT) ? ui->screen : 0U;
        char hdr[12];
        os_lcd_text_fit(lcd, 2U, 1U, 5U, scr_short[s], 1U);
        if (sub_cnt[s] > 1U) {
            hdr[0] = 'P'; hdr[1] = (char)('1' + ui->subpage);
            hdr[2] = '/'; hdr[3] = (char)('0' + sub_cnt[s]); hdr[4] = '\0';
            os_lcd_text(lcd, 38U, 1U, hdr, 1U);
        }
        if (ui->engine) {
            uint8_t pnum = (uint8_t)((ui->engine->selected_part % OS_MAX_PARTS) + 1U);
            unsigned ho = 0;
            hdr[ho++] = 'P';
            if (pnum >= 10U) hdr[ho++] = (char)('0' + (pnum / 10U));
            hdr[ho++] = (char)('0' + (pnum % 10U));
            hdr[ho++] = ' '; hdr[ho++] = 'V';
            lcd_fmt_u(&hdr[ho], ui->engine->active_voices);
            os_lcd_text(lcd, 96U, 1U, hdr, 1U);
        }
        if (ui->engine && ui->engine->midi_rx_msgs) {
            os_lcd_text(lcd, 144U, 1U, "M*", 1U);
        }
    }

    LCD_YIELD();
    /* 2. Screen-Specific Graphical Workspace (y=9..53) */
    if (ui->screen == OS_SCR_PERFORM && ui->engine) {
        uint8_t sp = ui->engine->selected_part;
        const os_part_config *pt = &ui->engine->parts[sp];
        char num[8];
        /* Part labels are fixed UI text. Keep one table, not 16 mutable copies
         * in the near-RAM performance state. */
        static const char *const part_labels[OS_MAX_PARTS] = {
            "P1:Lead",  "P2:Bass",  "P3:Pad",   "P4:Keys",
            "P5:Brass", "P6:Strng", "P7:Drums", "P8:FX",
            "P9:Org",   "P10:Perc", "P11:Gtr",  "P12:Flut",
            "P13:Syn1", "P14:Syn2", "P15:Vox",  "P16:Aux"
        };
        os_lcd_text_fit(lcd, 2U, 11U, 14U, part_labels[sp % OS_MAX_PARTS], 0U);
        os_lcd_text(lcd, 2U, 21U, "LVL:", 0U);
        lcd_fmt_u(num, pt->level); os_lcd_text(lcd, 28U, 21U, num, 0U);
        os_lcd_bar(lcd, 2U, 30U, 82U, 9U, pt->level, 127U);
        os_lcd_text_fit(lcd, 2U, 43U, 14U, ui->status_msg, 0U);
        /* Right: 8-channel vertical mini level meters for active bank (1-8 or 9-16) */
        uint8_t base_p = (uint8_t)((ui->part_bank & 1U) * 8U);
        os_lcd_rect(lcd, 90U, 11U, 68U, 41U, 1U);
        for (uint8_t ch = 0; ch < 8U; ++ch) {
            uint8_t pidx = (uint8_t)(base_p + ch);
            uint16_t bx = (uint16_t)(93U + ch * 8U);
            uint8_t lv = ui->engine->parts[pidx].mute ? 0U : ui->engine->parts[pidx].level;
            os_lcd_vbar(lcd, bx, 13U, 6U, 31U, lv, 127U);
            if (pidx == sp) os_lcd_fill_rect(lcd, bx, 46U, 6U, 4U, 1U);
            else            os_lcd_hline(lcd, bx, 48U, 6U, 1U);
        }
    } else if (ui->screen == OS_SCR_PATCH && ui->engine) {
        lcd_draw_patch_screen(ui, lcd);
    } else if (ui->screen == OS_SCR_SAMPLE) {
        lcd_draw_sample_screen(ui, lcd);
    } else if (ui->screen == OS_SCR_MIXER && ui->engine) {
        uint8_t sel_ch = (uint8_t)(ui->focus_idx % OS_MAX_PARTS);
        uint8_t base_p = (uint8_t)((ui->part_bank & 1U) * 8U);
        for (uint8_t ch = 0; ch < 8U; ++ch) {
            uint8_t pidx = (uint8_t)(base_p + ch);
            const os_part_config *pt = &ui->engine->parts[pidx];
            uint16_t bx = (uint16_t)(4U + ch * 19U);
            os_lcd_vbar(lcd, bx, 11U, 14U, 32U, pt->mute ? 0U : pt->level, 127U);
            uint8_t inv = (pidx == sel_ch);
            if (inv) os_lcd_fill_rect(lcd, bx, 44U, 14U, 9U, 1U);
            else     os_lcd_rect(lcd, bx, 44U, 14U, 9U, 1U);
            char tag[3];
            uint8_t pnum = (uint8_t)(pidx + 1U);
            if (pt->mute) { tag[0] = 'M'; tag[1] = '\0'; }
            else if (pt->solo) { tag[0] = 'S'; tag[1] = '\0'; }
            else if (pnum >= 10U) { tag[0] = (char)('0' + (pnum / 10U)); tag[1] = (char)('0' + (pnum % 10U)); tag[2] = '\0'; }
            else { tag[0] = (char)('0' + pnum); tag[1] = '\0'; }
            os_lcd_text(lcd, (uint16_t)(bx + (tag[1] ? 1U : 4U)), 45U, tag, inv);
        }
    } else if (ui->screen == OS_SCR_BROWSER && ui->storage) {
        const os_storage_ctx *st = ui->storage;
        os_lcd_text_fit(lcd, 2U, 11U, 25U, st->summary, 0U);
        os_lcd_hline(lcd, 0U, 19U, OS_LCD_W, 1U);
        uint16_t top = (ui->focus_idx >= st->window_start + 3U)
            ? (uint16_t)(ui->focus_idx - 2U) : st->window_start;
        for (uint16_t r = 0; r < 3U; ++r) {
            uint16_t idx = (uint16_t)(top + r);
            if (idx < st->window_start) continue;
            uint16_t wi = (uint16_t)(idx - st->window_start);
            if (wi >= st->window_count || idx >= st->item_count) break;
            uint16_t ry = (uint16_t)(21U + r * 10U);
            uint8_t sel = (idx == ui->focus_idx);
            if (sel) os_lcd_fill_rect(lcd, 1U, ry, 150U, 9U, 1U);
            os_lcd_text_fit(lcd, 3U, (uint16_t)(ry + 1U), 24U, st->window_items[wi].name, sel);
        }
        /* Vertical scrollbar on right edge */
        os_lcd_rect(lcd, 154U, 21U, 5U, 30U, 1U);
        if (st->item_count > 0U) {
            uint16_t sy = (uint16_t)(22U + (uint16_t)(((uint32_t)ui->focus_idx * 24UL) / st->item_count));
            os_lcd_fill_rect(lcd, 155U, sy, 3U, 5U, 1U);
        }
    } else {
        /* SYSTEM or fallback: status + Wave RAM usage bar */
        os_lcd_text_fit(lcd, 2U, 12U, 26U, ui->status_msg, 0U);
        os_lcd_text(lcd, 2U, 24U, "WAVE RAM:", 0U);
        os_lcd_bar(lcd, 2U, 34U, 156U, 10U,
                   ui->storage ? ui->storage->loaded_count : 0U, OS_MAX_LOADED_SAMPLES);
        os_lcd_text(lcd, 2U, 46U, ui->controller_mode == 1U ? "CTRL: GB-6" : "CTRL: PANEL/STD", 0U);
    }

    LCD_YIELD();
    /* 3. Bottom 5-Softkey Pill Bar (y=54..63) */
    lcd_draw_softkeys(lcd, ui->screen);
    LCD_YIELD();

    /* 4. Optional Quick Jump 2x3 Graphical Overlay */
    if (ui->jump_open) {
        lcd_draw_jump_popup(lcd, ui);
    }
}
