/* S-760FX Graphical 156x64 SED1335 LCD Renderer (FX=6px/cell, 26 cells x 64 rows).
 * Makes S-760FX fully usable with live filter/ADSR/bit-crusher curves, meters,
 * and inverted menus even on S-760 units WITHOUT the OP-760 CRT board!
 */
#include "fx_ui.h"
#include <string.h>

#define LCD_W 156U
#define LCD_H 64U

static uint8_t g_lcd_fb[LCD_H][26];
static uint16_t g_lcd_band_hash[8];
static uint8_t g_lcd_hash_init;
static uint8_t g_div6[LCD_W];
static uint8_t g_bit6[LCD_W];
static uint8_t g_lut_init;

static void init_lut6(void) {
 if (g_lut_init) return;
 uint8_t c = 0U, r = 0U;
 for (unsigned x = 0; x < LCD_W; ++x) {
  g_div6[x] = c;
  g_bit6[x] = (uint8_t)(0x80U >> r);
  if (++r == 6U) { r = 0U; ++c; }
 }
 g_lut_init = 1U;
}

static const uint8_t fx_lcd_glyphs[44][7] = {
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
 {0,4,4,31,4,4,0},      /* 40: '+' */
 {8,4,2,1,2,4,8},       /* 41: '>' */
 {0,21,14,31,14,21,0},  /* 42: '*' */
 {14,8,8,8,8,8,14}      /* 43: '[' */
};

static uint8_t fx_glyph_idx(char c) {
 if (c >= 'a' && c <= 'z') c = (char)(c - 'a' + 'A');
 if (c >= 'A' && c <= 'Z') return (uint8_t)(c - 'A');
 if (c >= '0' && c <= '9') return (uint8_t)(26U + (uint8_t)(c - '0'));
 if (c == '-') return 36U;
 if (c == '.') return 37U;
 if (c == ':') return 38U;
 if (c == '/') return 39U;
 if (c == '+') return 40U;
 if (c == '>') return 41U;
 if (c == '*') return 42U;
 if (c == '[') return 43U;
 return 255U;
}

/* FX=6 SED1335 pixel addressing via zero-division LUT: cell = g_div6[x], bit = g_bit6[x] */
static inline void lpx(unsigned x, unsigned y, uint8_t on) {
 if (x >= LCD_W || y >= LCD_H) return;
 if (on) g_lcd_fb[y][g_div6[x]] |= g_bit6[x];
 else    g_lcd_fb[y][g_div6[x]] &= (uint8_t)(~g_bit6[x]);
}

static void lhline(unsigned x, unsigned y, unsigned w, uint8_t on) {
 if (y >= LCD_H || x >= LCD_W || !w) return;
 unsigned x1 = x + w;
 if (x1 > LCD_W) x1 = LCD_W;
 uint8_t *row = g_lcd_fb[y];
 while (x < x1 && g_bit6[x] != 0x80U) {
  if (on) row[g_div6[x]] |= g_bit6[x]; else row[g_div6[x]] &= (uint8_t)(~g_bit6[x]);
  ++x;
 }
 while (x + 6U <= x1) {
  row[g_div6[x]] = on ? 0xFCU : 0x00U;
  x += 6U;
 }
 while (x < x1) {
  if (on) row[g_div6[x]] |= g_bit6[x]; else row[g_div6[x]] &= (uint8_t)(~g_bit6[x]);
  ++x;
 }
}

static void lvline(unsigned x, unsigned y, unsigned h, uint8_t on) {
 if (x >= LCD_W || y >= LCD_H || !h) return;
 unsigned c = g_div6[x];
 uint8_t m = g_bit6[x];
 for (unsigned i = 0; i < h && (y + i) < LCD_H; ++i) {
  if (on) g_lcd_fb[y + i][c] |= m; else g_lcd_fb[y + i][c] &= (uint8_t)(~m);
 }
}

static void lrect(unsigned x, unsigned y, unsigned w, unsigned h, uint8_t on) {
 if (!w || !h) return;
 lhline(x, y, w, on);
 if (h > 1U) lhline(x, y + h - 1U, w, on);
 lvline(x, y, h, on);
 if (w > 1U) lvline(x + w - 1U, y, h, on);
}

static void lfill(unsigned x, unsigned y, unsigned w, unsigned h, uint8_t on) {
 for (unsigned r = 0; r < h && (y + r) < LCD_H; ++r) lhline(x, y + r, w, on);
}

static void lline(int16_t x0, int16_t y0, int16_t x1, int16_t y1, uint8_t on) {
 int16_t dx = (x1 >= x0) ? (int16_t)(x1 - x0) : (int16_t)(x0 - x1);
 int16_t sx = (x0 < x1) ? 1 : -1;
 int16_t dy = (y1 >= y0) ? (int16_t)(y0 - y1) : (int16_t)(y1 - y0);
 int16_t sy = (y0 < y1) ? 1 : -1;
 int16_t err = (int16_t)(dx + dy);
 for (unsigned g = 0; g < 200U; ++g) {
  if (x0 >= 0 && y0 >= 0) lpx((unsigned)x0, (unsigned)y0, on);
  if (x0 == x1 && y0 == y1) break;
  int16_t e2 = (int16_t)(err * 2);
  if (e2 >= dy) { err = (int16_t)(err + dy); x0 = (int16_t)(x0 + sx); }
  if (e2 <= dx) { err = (int16_t)(err + dx); y0 = (int16_t)(y0 + sy); }
 }
}

/* Cell-aligned 6px-pitch text (fast byte write directly into FX=6 cell!) */
static void ltext_cell(unsigned col, unsigned y, unsigned max_c, const char *s, uint8_t invert) {
 if (!s) return;
 for (unsigned i = 0; i < max_c && (col + i) < 26U && s[i]; ++i) {
  uint8_t gi = fx_glyph_idx(s[i]);
  for (unsigned gy = 0; gy < 7U && (y + gy) < LCD_H; ++gy) {
   uint8_t bits = (gi < 44U) ? (uint8_t)(fx_lcd_glyphs[gi][gy] << 3) : 0U;
   if (invert) g_lcd_fb[y + gy][col + i] = (uint8_t)((~bits) & 0xFCU);
   else        g_lcd_fb[y + gy][col + i] = (uint8_t)(bits & 0xFCU);
  }
 }
}

static void lbar(unsigned x, unsigned y, unsigned w, unsigned h, uint16_t val, uint16_t max_v) {
 lrect(x, y, w, h, 1U);
 unsigned iw = (w > 4U) ? (w - 4U) : 0U;
 unsigned v = (val > max_v) ? max_v : val;
 unsigned fill = (max_v == 127U) ? (unsigned)((v * iw) >> 7)
  : ((max_v && v) ? (unsigned)(((uint32_t)v * iw) / max_v) : 0U);
 if (fill) lfill(x + 2U, y + 2U, fill, (h > 4U) ? (h - 4U) : 1U, 1U);
}

static uint16_t hash_lcd_band(unsigned band) {
 uint16_t h = 0x4219U;
 unsigned y0 = band * 8U;
 for (unsigned dy = 0; dy < 8U; ++dy) {
  for (unsigned c = 0; c < 26U; ++c) {
   h = (uint16_t)(((h << 5) ^ (h >> 11)) ^ g_lcd_fb[y0 + dy][c]);
  }
 }
 return h;
}

static FX_NOINLINE void draw_scope_panel(const s760_fx_ui *ui, const s760_fx_engine *fx) {
 const unsigned sx = 86U, sy = 10U, sw = 68U, sh = 42U;
 lrect(sx, sy, sw, sh, 1U);
 if (ui->active_page == FX_PAGE_FILTER) {
  /* Live Filter Frequency Response Curve (y=12..40) + Cutoff/Peak bars (y=42..50) */
  uint8_t mode = fx->last_hw.tvf_mode;
  uint8_t res = fx->last_hw.eff_reso_7;
  int16_t cut_x = (int16_t)(((uint16_t)(fx->last_hw.tvf_cutoff_15 >> 8) * 60U) >> 7);
  int16_t pk_h = (int16_t)(res >> 3);
  int16_t prev_y = -1;
  for (unsigned i = 0; i < 64U; ++i) {
   int16_t d = (int16_t)i - cut_x;
   int16_t ad = (d < 0) ? (int16_t)(-d) : d;
   int16_t v;
   if (mode == S760_TVF_BYPASS) v = 14;
   else if (mode == S760_TVF_LPF) {
    int16_t pk = (ad < 8) ? (int16_t)((pk_h * (8 - ad)) >> 3) : 0;
    v = (d <= 0) ? (int16_t)(12 + pk) : (int16_t)(12 - d + pk);
   } else if (mode == S760_TVF_HPF) {
    int16_t pk = (ad < 8) ? (int16_t)((pk_h * (8 - ad)) >> 3) : 0;
    v = (d >= 0) ? (int16_t)(12 + pk) : (int16_t)(12 - ad + pk);
   } else {
    int16_t bw = (int16_t)(14 - (res >> 4));
    if (bw < 4) bw = 4;
    v = (ad < bw) ? (int16_t)(((12 + pk_h) * (bw - ad)) >> 3) : 1;
   }
   if (v < 1) v = 1;
   if (v > 25) v = 25;
   int16_t py = (int16_t)(39 - v);
   if (prev_y >= 0) lline((int16_t)(sx + 2U + i - 1U), prev_y, (int16_t)(sx + 2U + i), py, 1U);
   else lpx(sx + 2U + i, (unsigned)py, 1U);
   prev_y = py;
  }
  lbar(sx + 2U, 42U, 64U, 4U, (uint16_t)(fx->last_hw.tvf_cutoff_15 >> 8), 127U);
  lbar(sx + 2U, 47U, 64U, 4U, (uint16_t)(fx->audio_env >> 8), 127U);
 } else if (ui->active_page == FX_PAGE_MOD) {
  /* Live ADSR Envelope Polyline + LFO Phase Needle */
  int16_t bx = (int16_t)(sx + 3U), by = 38, top = 13;
  int16_t ax = (int16_t)(bx + 2 + (((uint16_t)fx->params.env.attack * 14U) >> 7));
  int16_t dx = (int16_t)(ax + 2 + (((uint16_t)fx->params.env.decay * 14U) >> 7));
  int16_t ex = (int16_t)(dx + 14);
  int16_t rx = (int16_t)(ex + 2 + (((uint16_t)fx->params.env.release * 14U) >> 7));
  if (rx > (int16_t)(sx + sw - 3U)) rx = (int16_t)(sx + sw - 3U);
  int16_t sus_y = (int16_t)(by - (((uint16_t)fx->params.env.sustain * 24U) >> 7));
  lline(bx, by, ax, top, 1U);
  lline(ax, top, dx, sus_y, 1U);
  lline(dx, sus_y, ex, sus_y, 1U);
  lline(ex, sus_y, rx, by, 1U);
  /* LFO phase bar with moving cursor */
  lrect(sx + 3U, 43U, 62U, 6U, 1U);
  lvline(sx + 34U, 43U, 6U, 1U);
  int32_t shifted = (int32_t)fx->last_hw.lfo_out_15 + 32768L;
  unsigned pos = (unsigned)((shifted * 56L) >> 16);
  if (pos > 56U) pos = 56U;
  lfill(sx + 5U + pos, 44U, 3U, 4U, 1U);
 } else if (ui->active_page == FX_PAGE_FX) {
  /* Live Chorus Phase Scope (dotted dry reference + solid modulated wave) + Delay/Chorus bars */
  static const int8_t sin16[16] = { 0, 4, 8, 11, 12, 11, 8, 4, 0, -4, -8, -11, -12, -11, -8, -4 };
  int16_t delta = fx->params.chorus_depth ? fx->last_hw.chorus_pitch_delta : 0;
  int16_t sh = (int16_t)((delta >> 5) & 15);
  int16_t prev_y = -1;
  for (unsigned i = 0; i < 60U; ++i) {
   unsigned ph = (i >> 1) & 15U;
   int16_t yd = (int16_t)(26 - sin16[ph]);
   int16_t yw = (int16_t)(26 - sin16[(ph + (unsigned)sh) & 15U]);
   if ((i & 1U) == 0U) lpx(sx + 4U + i, (unsigned)yd, 1U);
   if (prev_y >= 0) lline((int16_t)(sx + 4U + i - 1U), prev_y, (int16_t)(sx + 4U + i), yw, 1U);
   else lpx(sx + 4U + i, (unsigned)yw, 1U);
   prev_y = yw;
  }
  lbar(sx + 2U, 42U, 64U, 4U, fx->params.delay_mix, 127U);
  lbar(sx + 2U, 47U, 64U, 4U, fx->params.chorus_depth, 63U);
 } else {
  /* Page 4 (SYS): 4x4 Graphical User Preset Slot Grid (U01..U16) */
  for (unsigned sl = 0; sl < 16U; ++sl) {
   unsigned gx = sx + 4U + (sl & 3U) * 15U;
   unsigned gy = sy + 3U + (sl >> 2) * 8U;
   if (sl == fx->user_slot) lfill(gx, gy, 13U, 6U, 1U);
   else                     lrect(gx, gy, 13U, 6U, 1U);
  }
  ltext_cell(15U, 44U, 10U, fx->storage_dest ? "SCSI ID1" : "FLOPPY", 0U);
 }
}

FX_NOINLINE int s760_fx_ui_draw_lcd_gfx(const s760_fx_ui *ui, const s760_fx_engine *fx,
 uint8_t force, fx_lcd_scanline_fn scan_fn, void *ctx) {
 if (!ui || !fx || !scan_fn) return S760_OK;
 init_lut6();
 memset(g_lcd_fb, 0, sizeof(g_lcd_fb));

 /* 1. Top Inverted Tab Bar (y=0..8) */
 lfill(0U, 0U, LCD_W, 9U, 1U);
 ltext_cell(0U, 1U, 4U, "1:FL", ui->active_page != FX_PAGE_FILTER);
 ltext_cell(5U, 1U, 4U, "2:MD", ui->active_page != FX_PAGE_MOD);
 ltext_cell(10U, 1U, 4U, "3:FX", ui->active_page != FX_PAGE_FX);
 ltext_cell(15U, 1U, 4U, "4:SY", ui->active_page != FX_PAGE_SYS);
 ltext_cell(21U, 1U, 5U,
  fx->err_blink ? "ERR" : (fx->save_blink ? "SAV" : (fx->load_blink ? "LD " :
  (fx->master_bypass ? "BYP" : (fx->midi_blink ? "M*" : "RUN")))), 1U);

 /* 2. Left Parameter List (cols 0..13, x=0..83) */
 ltext_cell(0U, 11U, 14U, fx->params.name, 0U);
 lhline(0U, 19U, 84U, 1U);
 ltext_cell(0U, 21U, 14U, ui->lcd_lines[4], 0U);
 lfill(0U, 30U, 84U, 9U, 1U);
 ltext_cell(0U, 31U, 14U, ui->lcd_lines[5], 1U);
 ltext_cell(0U, 41U, 14U, ui->lcd_lines[6], 0U);

 /* 3. Right Graphical Scope / Curve / Grid Panel (x=86..153) */
 draw_scope_panel(ui, fx);

 /* 4. Bottom Softkey Pill Bar (y=55..63) */
 lhline(0U, 54U, LCD_W, 1U);
 {
  static const char *const sk[5] = { "F1FL", "F2MD", "F3FX", "F4SY", "F5TR" };
  for (unsigned i = 0; i < 5U; ++i) {
   unsigned c = i * 5U;
   lfill(c * 6U, 55U, 28U, 9U, 1U);
   ltext_cell(c, 56U, 4U, (i == 4U && ui->active_page == FX_PAGE_SYS) ? "F5SV" : sk[i], 1U);
  }
 }

 /* 5. Dirty-band SED1335 flush (only changed 8-scanline bands are sent!) */
 for (unsigned b = 0; b < 8U; ++b) {
  uint16_t h = hash_lcd_band(b);
  if (!force && g_lcd_hash_init && h == g_lcd_band_hash[b]) continue;
  for (unsigned dy = 0; dy < 8U; ++dy) {
   int rc = scan_fn(ctx, b * 8U + dy, g_lcd_fb[b * 8U + dy]);
   if (rc != S760_OK) return rc;
  }
  g_lcd_band_hash[b] = h;
 }
 g_lcd_hash_init = 1U;
 return S760_OK;
}
