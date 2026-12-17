#include "fx_ui.h"
#include <string.h>

#define GFX_FN FX_NOINLINE

/* Pack 8 pixels of 3-bit RGB into 2 RFSC16A VDP graphics words:
 * word0 = (G << 8) | R, word1 = 0xFF00 | B. */
static inline void pack_gfx_cell(uint16_t out2[2], uint8_t r_bits, uint8_t g_bits, uint8_t b_bits) {
 out2[0] = (uint16_t)r_bits | ((uint16_t)g_bits << 8);
 out2[1] = (uint16_t)b_bits | 0xFF00U;
}

static inline void scope_frame_px(unsigned y, unsigned y0, unsigned y1, unsigned c,
 uint8_t *g, uint8_t *b) {
 if (y < y0 || y > y1 || c < 23U || c > 38U) return;
 if (y == y0 || y == y1) {
  if (c == 23U) { *g = 0x0FU; *b = 0x0FU; }
  else if (c == 38U) { *g = 0xF0U; *b = 0xF0U; }
  else { *g = 0xFFU; *b = 0xFFU; }
 } else if (c == 23U) {
  *g = 0x08U; *b = 0x08U;
 } else if (c == 38U) {
  *g = 0x10U; *b = 0x10U;
 }
}

/* Cached meter/needle state (invalidated whenever chrome redraws on page switch) */
static uint8_t g_meter_cache_valid;
static uint8_t g_prev_bar_lit[4];
static int16_t g_prev_lfo_pos;

/* Draw page-specific 320x200 studio pixel chrome (royal-blue top/bottom bars,
 * crisp 1px cyan dividers, and beveled pixel scope frames). */
GFX_FN int s760_fx_ui_draw_chrome(const s760_fx_ui *ui, fx_gfx_span_fn gfx_fn, void *ctx) {
 static uint16_t row_words[80];
 static uint16_t blank_row[80];
 static uint16_t blue_row[80];
 static uint16_t cyan_row[80];
 static uint8_t rows_ready;
 uint8_t page = ui ? ui->active_page : 0U;
 int rc;
 if (!gfx_fn) return S760_OK;
 g_meter_cache_valid = 0U;

 if (!rows_ready) {
  for (unsigned c = 0; c < 40U; ++c) {
   pack_gfx_cell(&blank_row[c * 2U], 0U, 0U, 0U);
   pack_gfx_cell(&blue_row[c * 2U],  0U, 0U, 0xFFU);
   pack_gfx_cell(&cyan_row[c * 2U],  0U, 0xFFU, 0xFFU);
  }
  rows_ready = 1U;
 }

 for (unsigned y = 0; y < 200U; ++y) {
  const uint16_t *src = blank_row;
  if (y < 8U) {
   src = (y == 7U) ? cyan_row : blue_row;
  } else if (y >= 192U) {
   src = (y == 192U) ? cyan_row : blue_row;
  } else if (y == 16U) {
   src = cyan_row;
  } else if (page == FX_PAGE_FILTER && (y == 80U || y == 136U)) {
   src = cyan_row;
  } else if (page == FX_PAGE_MOD && y == 144U) {
   src = cyan_row;
  } else if (page == FX_PAGE_FX && (y == 80U || y == 144U)) {
   src = cyan_row;
  } else if (page == FX_PAGE_SYS && (y == 88U || y == 152U)) {
   src = cyan_row;
  } else if ((page == FX_PAGE_FILTER && y >= 23U && y <= 73U)
          || (page == FX_PAGE_MOD && y >= 24U && y <= 140U)
          || (page == FX_PAGE_FX && ((y >= 24U && y <= 76U) || (y >= 87U && y <= 137U)))
          || (page == FX_PAGE_SYS && y >= 96U && y <= 148U)) {
   memcpy(row_words, blank_row, sizeof(row_words));
   if (page == FX_PAGE_FILTER) {
    for (unsigned c = 23U; c <= 38U; ++c) {
     uint8_t g = 0, b = 0;
     scope_frame_px(y, 23U, 73U, c, &g, &b);
     if (g || b) pack_gfx_cell(&row_words[c * 2U], 0U, g, b);
    }
   } else if (page == FX_PAGE_MOD) {
    pack_gfx_cell(&row_words[19U * 2U], 0U, 0x18U, 0x18U);
    if (y >= 87U && y <= 137U) {
     for (unsigned c = 23U; c <= 38U; ++c) {
      uint8_t g = 0, b = 0;
      scope_frame_px(y, 87U, 137U, c, &g, &b);
      if (g || b) pack_gfx_cell(&row_words[c * 2U], 0U, g, b);
     }
    }
   } else if (page == FX_PAGE_FX) {
    if (y <= 76U) pack_gfx_cell(&row_words[21U * 2U], 0U, 0x18U, 0x18U);
    if (y >= 87U && y <= 137U) {
     for (unsigned c = 23U; c <= 38U; ++c) {
      uint8_t g = 0, b = 0;
      scope_frame_px(y, 87U, 137U, c, &g, &b);
      if (g || b) pack_gfx_cell(&row_words[c * 2U], 0U, g, b);
     }
    }
   } else {
    pack_gfx_cell(&row_words[19U * 2U], 0U, 0x18U, 0x18U);
   }
   src = row_words;
  }
  rc = gfx_fn(ctx, 0x0C00U + y * 80U, src, 80U);
  if (rc != S760_OK) return rc;
 }
 return S760_OK;
}

/* Page 1: Fast, tear-free 24-scanline phosphor Filter Oscilloscope (y=24..70, cols 24..37). */
static GFX_FN int draw_filter_scope(const s760_fx_engine *fx, uint8_t force,
 fx_gfx_span_fn gfx_fn, void *ctx) {
 static uint8_t curve_row[112];
 static uint16_t span[28];
 static uint8_t prev_cut_x = 255U, prev_res_q = 255U, prev_mode = 255U;
 const uint16_t cut15 = fx->last_hw.tvf_cutoff_15;
 const uint8_t res = fx->last_hw.eff_reso_7;
 const uint8_t mode = fx->last_hw.tvf_mode;
 const uint8_t cut_x = (uint8_t)(((uint16_t)(cut15 >> 7) * 100U >> 8) + 6U);
 const uint8_t res_q = (uint8_t)(res >> 2);
 const int16_t peak_h = (int16_t)(res >> 3);
 const uint8_t high_res = (mode != S760_TVF_BYPASS && res >= 56U) ? 1U : 0U;
 const uint8_t red_peak = (res >= 96U) ? 1U : 0U;
 int rc;

 if (!force && cut_x == prev_cut_x && res_q == prev_res_q && mode == prev_mode) return S760_OK;
 prev_cut_x = cut_x; prev_res_q = res_q; prev_mode = mode;

 for (int16_t x = 0; x < 112; ++x) {
  int16_t d = (int16_t)(x - (int16_t)cut_x);
  int16_t ad = (d < 0) ? (int16_t)(-d) : d;
  int16_t h = 0;
  if (mode == S760_TVF_BYPASS) {
   h = 12;
  } else if (mode == S760_TVF_LPF) {
   int16_t pk = (ad < 12) ? (int16_t)((peak_h * (12 - ad)) >> 4) : 0;
   h = (d <= 0) ? (int16_t)(11 + pk) : (int16_t)(11 - ((d * 3) >> 2) + pk);
  } else if (mode == S760_TVF_HPF) {
   int16_t pk = (ad < 12) ? (int16_t)((peak_h * (12 - ad)) >> 4) : 0;
   h = (d >= 0) ? (int16_t)(11 + pk) : (int16_t)(11 - ((ad * 3) >> 2) + pk);
  } else {
   int16_t w = (int16_t)(24 - (int16_t)(res >> 3));
   if (w < 8) w = 8;
   h = (ad < w) ? (int16_t)(((11 + peak_h) * (w - ad)) / w) : 0;
  }
  if (h < 1) h = 1;
  if (h > 22) h = 22;
  curve_row[x] = (uint8_t)(23 - h);
 }

 for (uint8_t row24 = 0U; row24 < 24U; ++row24) {
  uint8_t grid_row = (row24 == 6U || row24 == 12U || row24 == 18U) ? 1U : 0U;
  uint8_t x = 0U;
  for (uint8_t cell = 0U; cell < 14U; ++cell) {
   uint8_t r_b = 0U, g_b = 0U, b_b = 0U;
   uint8_t mask = 0x80U;
   do {
    uint8_t cy = curve_row[x];
    if (row24 == cy) {
     if (high_res && cy < 10U && x >= (uint8_t)(cut_x > 6U ? cut_x - 6U : 0U) && x <= (uint8_t)(cut_x + 6U)) {
      r_b |= mask;
      if (!red_peak) g_b |= mask;
     } else {
      g_b |= mask; b_b |= mask;
     }
    } else if (row24 > cy) {
     if (((x + row24) & 1U) == 0U) b_b |= mask;
    } else if (grid_row && ((x & 3U) == 0U)) {
     b_b |= mask;
    }
    ++x; mask >>= 1;
   } while (mask);
   pack_gfx_cell(&span[cell * 2U], r_b, g_b, b_b);
  }
  rc = gfx_fn(ctx, 0x0C00U + (unsigned)(24U + row24 * 2U) * 80U + 24U * 2U, span, 28U);
  if (rc != S760_OK) return rc;
 }
 return S760_OK;
}

/* Page 2: 24-scanline pixel-drawn ADSR Envelope Graph (y=88..134, cols 24..37). */
static GFX_FN int draw_adsr_scope(const s760_fx_engine *fx, uint8_t force,
 fx_gfx_span_fn gfx_fn, void *ctx) {
 static uint8_t curve_row[112];
 static uint16_t span[28];
 static uint8_t p_a = 255U, p_d = 255U, p_s = 255U, p_r = 255U;
 uint8_t a = fx->params.env.attack;
 uint8_t d = fx->params.env.decay;
 uint8_t s = fx->params.env.sustain;
 uint8_t r = fx->params.env.release;
 uint8_t ax, dx, sx, rx, sy;
 int rc;

 if (!force && a == p_a && d == p_d && s == p_s && r == p_r) return S760_OK;
 p_a = a; p_d = d; p_s = s; p_r = r;

 ax = (uint8_t)(4U + ((uint16_t)a * 28U >> 7));
 dx = (uint8_t)(ax + 4U + ((uint16_t)d * 28U >> 7));
 sx = (uint8_t)(dx + 18U);
 rx = (uint8_t)(sx + 4U + ((uint16_t)r * 24U >> 7));
 if (rx > 110U) rx = 110U;
 sy = (uint8_t)(2U + ((uint16_t)s * 19U >> 7));

 for (uint8_t x = 0U; x < 112U; ++x) {
  uint8_t h = 1U;
  if (x < ax) {
   h = (uint8_t)(1U + ((uint16_t)x * 21U) / ax);
  } else if (x < dx) {
   uint8_t span_d = (uint8_t)(dx - ax);
   uint8_t pos_d = (uint8_t)(x - ax);
   h = (uint8_t)(22U - ((uint16_t)(22U - sy) * pos_d) / span_d);
  } else if (x < sx) {
   h = sy;
  } else if (x < rx) {
   uint8_t span_r = (uint8_t)(rx - sx);
   uint8_t pos_r = (uint8_t)(x - sx);
   h = (uint8_t)(sy - ((uint16_t)(sy - 1U) * pos_r) / span_r);
  }
  if (h < 1U) h = 1U;
  if (h > 22U) h = 22U;
  curve_row[x] = (uint8_t)(23U - h);
 }

 for (uint8_t row24 = 0U; row24 < 24U; ++row24) {
  uint8_t grid_row = (row24 == 6U || row24 == 12U || row24 == 18U) ? 1U : 0U;
  uint8_t x = 0U;
  for (uint8_t cell = 0U; cell < 14U; ++cell) {
   uint8_t r_b = 0U, g_b = 0U, b_b = 0U;
   uint8_t mask = 0x80U;
   do {
    uint8_t cy = curve_row[x];
    if (row24 == cy) {
     g_b |= mask;
     if (x == ax || x == dx || x == sx) r_b |= mask;
    } else if (row24 > cy) {
     if (((x + row24) & 1U) == 0U) { g_b |= mask; b_b |= mask; }
    } else if (grid_row && ((x & 3U) == 0U)) {
     b_b |= mask;
    }
    ++x; mask >>= 1;
   } while (mask);
   pack_gfx_cell(&span[cell * 2U], r_b, g_b, b_b);
  }
  rc = gfx_fn(ctx, 0x0C00U + (unsigned)(88U + row24 * 2U) * 80U + 24U * 2U, span, 28U);
  if (rc != S760_OK) return rc;
 }
 return S760_OK;
}

/* Page 3: 24-scanline pixel-drawn Live Chorus Phase Scope (y=88..134, cols 24..37).
 * Overlays the dry reference wave (cyan) and live pitch-modulated chorus wave (yellow/red). */
static GFX_FN int draw_lofi_scope(const s760_fx_engine *fx, uint8_t force,
 fx_gfx_span_fn gfx_fn, void *ctx) {
 static const int16_t sine28[28] = {
  0, 5600, 10900, 15600, 19500, 22400, 24000, 24400, 23600, 21500,
  18200, 13900, 8800, 3100, -2800, -8600, -13800, -18100, -21400, -23500,
  -24400, -24000, -22300, -19400, -15500, -10800, -5500, 0
 };
 static uint8_t dry_row[112];
 static uint8_t wet_row[112];
 static uint16_t span[28];
 static uint8_t p_sig = 255U;
 int16_t delta = fx->params.chorus_depth ? fx->last_hw.chorus_pitch_delta : 0;
 int16_t sh = (int16_t)((delta >> 4) % 28);
 if (sh < 0) sh = (int16_t)(sh + 28);
 uint8_t shift = (uint8_t)sh;
 uint8_t sig = (uint8_t)((shift << 1) | (fx->params.chorus_depth ? 1U : 0U));
 int rc;

 if (!force && sig == p_sig) return S760_OK;
 p_sig = sig;

 for (uint8_t x = 0U; x < 112U; ++x) {
  uint8_t idx = (uint8_t)((x >> 1) % 28U);
  uint8_t widx = (uint8_t)((idx + shift) % 28U);
  int16_t yd = (int16_t)(12 - (sine28[idx] >> 11));
  int16_t yw = (int16_t)(12 - (sine28[widx] >> 11));
  if (yd < 1) yd = 1; else if (yd > 22) yd = 22;
  if (yw < 1) yw = 1; else if (yw > 22) yw = 22;
  dry_row[x] = (uint8_t)yd;
  wet_row[x] = (uint8_t)yw;
 }

 for (uint8_t row24 = 0U; row24 < 24U; ++row24) {
  uint8_t x = 0U;
  for (uint8_t cell = 0U; cell < 14U; ++cell) {
   uint8_t r_b = 0U, g_b = 0U, b_b = 0U;
   uint8_t mask = 0x80U;
   do {
    uint8_t wy = wet_row[x];
    uint8_t wpy = (x > 0U) ? wet_row[x - 1U] : wy;
    uint8_t wlo = (wy < wpy) ? wy : wpy;
    uint8_t whi = (wy > wpy) ? wy : wpy;
    uint8_t dy = dry_row[x];
    if (row24 >= wlo && row24 <= whi) {
     r_b |= mask;
     if (wy > 2U && wy < 21U) g_b |= mask;
    } else if (row24 == dy && ((x & 1U) == 0U)) {
     g_b |= mask;
     b_b |= mask;
    } else if (row24 == 12U && ((x & 3U) == 0U)) {
     b_b |= mask;
    }
    ++x; mask >>= 1;
   } while (mask);
   pack_gfx_cell(&span[cell * 2U], r_b, g_b, b_b);
  }
  rc = gfx_fn(ctx, 0x0C00U + (unsigned)(88U + row24 * 2U) * 80U + 24U * 2U, span, 28U);
  if (rc != S760_OK) return rc;
 }
 return S760_OK;
}

GFX_FN int s760_fx_ui_draw_scope(const s760_fx_ui *ui, const s760_fx_engine *fx,
 uint8_t force, fx_gfx_span_fn gfx_fn, void *ctx) {
 if (!ui || !fx || !gfx_fn) return S760_OK;
 if (ui->active_page == FX_PAGE_FILTER) return draw_filter_scope(fx, force, gfx_fn, ctx);
 if (ui->active_page == FX_PAGE_MOD) return draw_adsr_scope(fx, force, gfx_fn, ctx);
 if (ui->active_page == FX_PAGE_FX) return draw_lofi_scope(fx, force, gfx_fn, ctx);
 return S760_OK;
}

/* Draw one 1px-smooth horizontal RGB pixel bar (11 cells = 88 px, 4 scanlines tall).
 * Uses cached quantized width + 2 precomputed row spans + shift math (no 32-bit div). */
static GFX_FN int draw_px_bar(fx_gfx_span_fn gfx_fn, void *ctx, uint8_t slot,
 unsigned row, unsigned col0, uint16_t val15, uint8_t color_rgb) {
 static uint16_t span_outer[22];
 static uint16_t span_inner[22];
 uint8_t lit = (uint8_t)(((uint32_t)val15 * 86UL) >> 15);
 if (lit > 86U) lit = 86U;
 if (g_meter_cache_valid && g_prev_bar_lit[slot] == lit) return S760_OK;
 g_prev_bar_lit[slot] = lit;

 for (unsigned cell = 0; cell < 11U; ++cell) {
  unsigned base_px = cell * 8U;
  uint8_t fill_mask = 0U;
  if (base_px + 8U <= lit) fill_mask = 0xFFU;
  else if (base_px < lit) fill_mask = (uint8_t)(0xFFU << (8U - (lit - base_px)));
  uint8_t r_o = (color_rgb & 1U) ? fill_mask : 0U;
  uint8_t g_o = (color_rgb & 2U) ? fill_mask : 0U;
  uint8_t b_o = (color_rgb & 4U) ? fill_mask : 0U;
  uint8_t b_i = (uint8_t)(b_o | (uint8_t)((~fill_mask) & 0xAAU));
  pack_gfx_cell(&span_outer[cell * 2U], r_o, g_o, b_o);
  pack_gfx_cell(&span_inner[cell * 2U], r_o, g_o, b_i);
 }
 {
  unsigned base_addr = 0x0C00U + (row * 8U + 2U) * 80U + col0 * 2U;
  int rc = gfx_fn(ctx, base_addr, span_outer, 22U);
  if (rc != S760_OK) return rc;
  rc = gfx_fn(ctx, base_addr + 80U, span_inner, 22U);
  if (rc != S760_OK) return rc;
  rc = gfx_fn(ctx, base_addr + 160U, span_inner, 22U);
  if (rc != S760_OK) return rc;
  return gfx_fn(ctx, base_addr + 240U, span_outer, 22U);
 }
}

/* Draw 1px-smooth 96px bipolar LFO needle at a chosen row (cols 2..13 = 12 cells = 96 px). */
static GFX_FN int draw_px_lfo_needle(fx_gfx_span_fn gfx_fn, void *ctx, unsigned row, int16_t lfo_out_15) {
 static uint16_t span[24];
 int pos = (int)(((int32_t)lfo_out_15 + 32767L) * 91L >> 16) + 2;
 if (pos < 2) pos = 2;
 if (pos > 93) pos = 93;
 if (g_meter_cache_valid && g_prev_lfo_pos == (int16_t)pos) return S760_OK;
 g_prev_lfo_pos = (int16_t)pos;
 for (unsigned dy = 1U; dy < 7U; ++dy) {
  unsigned y = row * 8U + dy;
  for (unsigned cell = 0; cell < 12U; ++cell) {
   uint8_t r_b = 0, g_b = 0, b_b = 0;
   for (unsigned bit = 0; bit < 8U; ++bit) {
    int px = (int)(cell * 8U + bit);
    uint8_t mask = (uint8_t)(0x80U >> bit);
    int d = px - pos;
    if (d < 0) d = -d;
    if (d <= 1 && dy >= 2U && dy <= 5U) {
     g_b |= mask; b_b |= mask;
    } else if (px == 48 && (dy == 1U || dy == 6U)) {
     r_b |= mask; g_b |= mask; b_b |= mask;
    } else if (dy == 3U || dy == 4U) {
     b_b |= mask;
    }
   }
   pack_gfx_cell(&span[cell * 2U], r_b, g_b, b_b);
  }
  int rc = gfx_fn(ctx, 0x0C00U + y * 80U + 2U * 2U, span, 24U);
  if (rc != S760_OK) return rc;
 }
 return S760_OK;
}

GFX_FN int s760_fx_ui_draw_meters(const s760_fx_ui *ui, const s760_fx_engine *fx,
 fx_gfx_span_fn gfx_fn, void *ctx) {
 int rc = S760_OK;
 if (!ui || !fx || !gfx_fn) return S760_OK;
 if (ui->active_page == FX_PAGE_FILTER) {
  rc = draw_px_bar(gfx_fn, ctx, 0U, 12U, 11U, fx->last_hw.tvf_cutoff_15,    FX_GFX_CYAN);
  if (rc != S760_OK) return rc;
  rc = draw_px_bar(gfx_fn, ctx, 1U, 13U, 11U, fx->last_hw.tvf_resonance_15, FX_GFX_RED);
  if (rc != S760_OK) return rc;
  rc = draw_px_bar(gfx_fn, ctx, 2U, 14U, 11U, fx->last_hw.eff_level_15,     FX_GFX_GREEN);
  if (rc != S760_OK) return rc;
  rc = draw_px_bar(gfx_fn, ctx, 3U, 15U, 11U, fx->audio_env,                FX_GFX_YELLOW);
 } else if (ui->active_page == FX_PAGE_MOD) {
  rc = draw_px_lfo_needle(gfx_fn, ctx, 11U, fx->last_hw.lfo_out_15);
  if (rc != S760_OK) return rc;
  rc = draw_px_bar(gfx_fn, ctx, 0U, 19U, 11U, (uint16_t)fx->last_hw.env_vis << 8, FX_GFX_GREEN);
 } else if (ui->active_page == FX_PAGE_FX) {
  rc = draw_px_bar(gfx_fn, ctx, 0U, 19U, 11U, (uint16_t)fx->params.delay_mix << 8, FX_GFX_CYAN);
  if (rc != S760_OK) return rc;
  rc = draw_px_bar(gfx_fn, ctx, 1U, 20U, 11U, (uint16_t)(fx->params.sr_decimate * 2048U), FX_GFX_RED);
 }
 g_meter_cache_valid = 1U;
 return rc;
}
