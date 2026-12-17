#include "fx_ui.h"
#include <string.h>

#define UI_FN FX_NOINLINE

static uint16_t vdp_cell(uint8_t attr, char ch) {
 return ((uint16_t)attr << 8) | (uint8_t)ch;
}

static void crt_put(s760_fx_ui *ui, unsigned r, unsigned c, uint8_t attr, const char *s) {
 if (r >= FX_CRT_ROWS) return;
 while (*s && c < FX_CRT_COLS) {
  ui->crt_cells[r][c++] = vdp_cell(attr, *s++);
 }
}

static void crt_fill_row(s760_fx_ui *ui, unsigned r, uint8_t attr, char ch) {
 if (r >= FX_CRT_ROWS) return;
 for (unsigned c = 0; c < FX_CRT_COLS; ++c) ui->crt_cells[r][c] = vdp_cell(attr, ch);
}

static void crt_clear_window(s760_fx_ui *ui, unsigned r0, unsigned r1, unsigned c0, unsigned c1) {
 for (unsigned r = r0; r <= r1 && r < FX_CRT_ROWS; ++r) {
  for (unsigned c = c0; c <= c1 && c < FX_CRT_COLS; ++c) {
   ui->crt_cells[r][c] = vdp_cell(0x00U, ' ');
  }
 }
}

static void fmt_u3(char *dst, int16_t v) {
 if (v < 0) v = 0;
 if (v > 999) v = 999;
 dst[0] = (v >= 100) ? (char)('0' + (v / 100) % 10) : ' ';
 dst[1] = (v >= 10) ? (char)('0' + (v / 10) % 10) : ' ';
 dst[2] = (char)('0' + (v % 10));
 dst[3] = '\0';
}

static void fmt_u2z(char *dst, uint8_t v) {
 dst[0] = (char)('0' + (v / 10U) % 10U);
 dst[1] = (char)('0' + (v % 10U));
 dst[2] = '\0';
}

static void fmt_s3(char *dst, int16_t v) {
 char sign = (v < 0) ? '-' : '+';
 int16_t mag = (v < 0) ? (int16_t)(-v) : v;
 if (mag > 99) mag = 99;
 dst[0] = sign;
 dst[1] = (char)('0' + (mag / 10) % 10);
 dst[2] = (char)('0' + (mag % 10));
 dst[3] = '\0';
}

static const char *mode_str(uint8_t m) {
 if (m == S760_TVF_LPF) return "LPF ";
 if (m == S760_TVF_BPF) return "BPF ";
 if (m == S760_TVF_HPF) return "HPF ";
 return "BYP ";
}

static const char *wave_str(uint8_t w) {
 static const char *names[5] = { "TRI ", "SAW+", "SAW-", "SQR ", "RND " };
 return (w < 5U) ? names[w] : "TRI ";
}

static const char *sync_str(uint8_t s) {
 static const char *names[6] = { "FREE", "1/1 ", "1/2 ", "1/4 ", "1/8 ", "1/16" };
 return (s < 6U) ? names[s] : "FREE";
}

static const char *freeze_str(uint8_t f) {
 static const char *names[7] = { "OFF ", "16F ", "32F ", "64F ", "128F", "256F", "512F" };
 return (f < 7U) ? names[f] : "OFF ";
}

static const char *hw_clk_str(uint8_t clk) {
 static const char *names[3] = { "44.1K", "48.0K", "32.0K" };
 return (clk < 3U) ? names[clk] : "44.1K";
}

static void fmt_eff_sr(char out[6], uint8_t clk, uint8_t dec) {
 static const uint16_t base_tenths[3] = { 441U, 480U, 320U };
 uint16_t b = (clk < 3U) ? base_tenths[clk] : 441U;
 uint16_t eff;
 if (dec < 1U) dec = 1U;
 eff = (uint16_t)(b / (uint16_t)dec);
 out[0] = (eff >= 100U) ? (char)('0' + (eff / 100U) % 10U) : ' ';
 out[1] = (char)('0' + (eff / 10U) % 10U);
 out[2] = '.';
 out[3] = (char)('0' + (eff % 10U));
 out[4] = 'K';
 out[5] = '\0';
}

/* Pixel graphics (chrome, scopes, meters) live in fx_ui_gfx.c so each unit stays
 * comfortably inside a single 16 KB MCS-96 bank window. */

/* Per-page ordered parameter lists for Up/Down navigation on CRT & LCD */
static const uint8_t page0_params[] = {
 FX_P_MODE, FX_P_CUTOFF, FX_P_RESO, FX_P_LEVEL, FX_P_GATE, FX_P_INIT_LVL
};
static const uint8_t page1_params[] = {
 FX_P_LFO_WAVE, FX_P_LFO_RATE, FX_P_LFO_SYNC, FX_P_LFO_CUT, FX_P_LFO_RES, FX_P_LFO_LVL,
 FX_P_ENV_ATK, FX_P_ENV_DEC, FX_P_ENV_SUS, FX_P_ENV_REL, FX_P_ENV_CUT, FX_P_ENV_RES
};
static const uint8_t page2_params[] = {
 FX_P_DLY_MS, FX_P_DLY_MIX, FX_P_CHR_DEP, FX_P_CHR_RTE, FX_P_FREEZE,
 FX_P_HW_CLK, FX_P_SR_DEC
};
static const uint8_t page3_params[] = {
 FX_UI_P_FACTORY, FX_UI_P_USER_SLOT, FX_UI_P_STORAGE, FX_UI_P_LOAD, FX_UI_P_SAVE,
 FX_P_MIDI_CH, FX_P_KEYTRK, FX_P_OUT_BUS, FX_UI_P_BYPASS, FX_P_EQ_LOW, FX_P_EQ_HIGH
};

static const uint8_t *page_param_list(uint8_t page, unsigned *count) {
 if (page == FX_PAGE_MOD) { *count = 12U; return page1_params; }
 if (page == FX_PAGE_FX)  { *count = 7U;  return page2_params; }
 if (page == FX_PAGE_SYS) { *count = 11U; return page3_params; }
 *count = 6U; return page0_params;
}

static void step_page_param(s760_fx_ui *ui, int dir) {
 unsigned cnt = 0, idx = 0;
 const uint8_t *list = page_param_list(ui->active_page, &cnt);
 for (unsigned i = 0; i < cnt; ++i) {
  if (list[i] == ui->selected_param) { idx = i; break; }
 }
 if (dir > 0) idx = (idx + 1U) % cnt;
 else idx = (idx == 0U) ? (cnt - 1U) : (idx - 1U);
 ui->selected_param = list[idx];
}

void s760_fx_ui_set_page(s760_fx_ui *ui, uint8_t page) {
 unsigned cnt = 0;
 const uint8_t *list;
 if (!ui) return;
 if (page >= FX_PAGE_COUNT) page = 0U;
 if (ui->active_page != page) {
  ui->active_page = page;
  ui->page_changed = 1U;
  ui->force_full_redraw = 1U;
  list = page_param_list(page, &cnt);
  ui->selected_param = (page == FX_PAGE_FILTER) ? FX_P_CUTOFF : list[0];
 }
}

void s760_fx_ui_init(s760_fx_ui *ui, uint16_t initial_buttons) {
 if (!ui) return;
 memset(ui, 0, sizeof(*ui));
 ui->active_page = FX_PAGE_FILTER;
 ui->page_changed = 1U;
 ui->btn_prev = initial_buttons;
 ui->btn_armed = (uint16_t)(~initial_buttons);
 ui->selected_param = FX_P_CUTOFF;
 ui->cursor_x = 160;
 ui->cursor_y = 100;
 ui->force_full_redraw = 1U;
}

static void adjust_selected(s760_fx_ui *ui, s760_fx_engine *fx, int16_t delta) {
 uint8_t pid = ui->selected_param;
 if (delta == 0) return;
 if (pid < S760_FX_PARAM_COUNT) {
  s760_fx_adjust_param(fx, pid, delta);
  (void)s760_fx_emit_sysex_param(fx, 0x01U, pid, s760_fx_get_param_7bit(fx, pid));
 } else if (pid == FX_UI_P_FACTORY) {
  int next = ((int)fx->preset_index + (delta > 0 ? 1 : -1) + (int)S760_FX_FACTORY_COUNT) % (int)S760_FX_FACTORY_COUNT;
  s760_fx_load_preset(fx, (uint8_t)next);
  (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x00U, fx->preset_index);
 } else if (pid == FX_UI_P_USER_SLOT) {
  int next = ((int)fx->user_slot + (delta > 0 ? 1 : -1) + (int)S760_FX_USER_SLOTS) % (int)S760_FX_USER_SLOTS;
  fx->user_slot = (uint8_t)next;
  (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x01U, fx->user_slot);
 } else if (pid == FX_UI_P_STORAGE) {
  fx->storage_dest ^= 1U;
  (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x02U, fx->storage_dest);
 } else if (pid == FX_UI_P_LOAD && delta > 0) {
  ui->load_requested = 1U;
 } else if (pid == FX_UI_P_SAVE && delta > 0) {
  ui->save_requested = 1U;
 } else if (pid == FX_UI_P_BYPASS) {
  fx->master_bypass ^= 1U;
  (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x03U, fx->master_bypass);
 }
}

static uint8_t fx_ui_sysex_host_cb(void *user, uint8_t is_write, uint8_t ah, uint8_t al, uint8_t val) {
 s760_fx_ui *ui = (s760_fx_ui *)user;
 s760_fx_engine *fx = ui ? ui->bound_fx : 0;
 if (!ui) return 0U;
 if (!is_write && ah == 0x00U) {
  switch (al) {
   case 0x08U: return ui->active_page;
   case 0x09U: return ui->selected_param;
   case 0x0AU: return ui->controller_kind;
   case 0x17U: return (uint8_t)(ui->persist_ops & 0x7FU);
   default:    return 0U;
  }
 }
 if (!is_write || ah != 0x40U) return 0U;
 switch (al) {
  case 0x00U: s760_fx_ui_set_page(ui, val); break;
  case 0x01U: if (val <= FX_UI_P_BYPASS) ui->selected_param = val; break;
  case 0x02U:
   if (fx) {
    int16_t d = (int16_t)val - 64;
    if (d != 0) {
     if (ui->selected_param < S760_FX_PARAM_COUNT) s760_fx_adjust_param(fx, ui->selected_param, d);
     else {
      uint8_t saved_echo = fx->sysex_tx_echo;
      fx->sysex_tx_echo = 0U;
      adjust_selected(ui, fx, d);
      fx->sysex_tx_echo = saved_echo;
     }
    }
   }
   break;
  case 0x03U: if (fx) s760_fx_load_preset(fx, (uint8_t)(val % S760_FX_FACTORY_COUNT)); break;
  case 0x04U: if (fx) { fx->user_slot = (uint8_t)(val % S760_FX_USER_SLOTS); ui->load_requested = 1U; } break;
  case 0x05U: if (fx) { fx->user_slot = (uint8_t)(val % S760_FX_USER_SLOTS); ui->save_requested = 1U; } break;
  case 0x06U:
   if (fx) {
    s760_midi_message m = { S760_MIDI_NOTE_ON, 0U, (uint8_t)(val & 0x7FU), 115U, 0, 0 };
    if (fx->params.midi_channel < 16U) m.channel = fx->params.midi_channel;
    (void)s760_fx_process_midi(fx, &m);
   }
   break;
  case 0x07U:
   if (fx) {
    s760_midi_message m = { S760_MIDI_NOTE_OFF, 0U, (uint8_t)(val & 0x7FU), 0U, 0, 0 };
    if (fx->params.midi_channel < 16U) m.channel = fx->params.midi_channel;
    (void)s760_fx_process_midi(fx, &m);
   }
   break;
  case 0x08U:
   if (val == 1U && fx) fx->master_bypass ^= 1U;
   else if (val == 2U && fx) fx->storage_dest ^= 1U;
   else if (val == 3U) ui->eeprom_save_requested = 1U;
   else if (val == 4U) { ui->page_changed = 1U; ui->force_full_redraw = 1U; }
   else if (val == 5U && fx) { fx->lfo.phase = 0U; fx->clock_target_phase = 0U; }
   else if (val == 0x0BU) ui->ota_requested = 1U;
   else if (val == 0x0CU) ui->reboot_requested = 1U;
   break;
  default: break;
 }
 return 0U;
}

void s760_fx_ui_bind_sysex(s760_fx_ui *ui, s760_fx_engine *fx) {
 if (!ui || !fx) return;
 ui->bound_fx = fx;
 s760_fx_set_sysex_host(fx, fx_ui_sysex_host_cb, ui);
}

static int hit_test_param(uint8_t page, unsigned col, unsigned row) {
 if (page == FX_PAGE_FILTER) {
  if (col < 22U && row >= 3U && row <= 8U) return (int)page0_params[row - 3U];
 } else if (page == FX_PAGE_MOD) {
  if (col < 19U && row >= 3U && row <= 8U) return (int)page1_params[row - 3U];
  if (col >= 20U && row >= 3U && row <= 8U) return (int)page1_params[6U + (row - 3U)];
 } else if (page == FX_PAGE_FX) {
  if (col < 21U && row >= 3U && row <= 7U) return (int)page2_params[row - 3U];
  if (col >= 22U && row >= 3U && row <= 4U) return (int)page2_params[5U + (row - 3U)];
 } else { /* FX_PAGE_SYS */
  if (row == 4U) return FX_UI_P_FACTORY;
  if (row == 6U) return FX_UI_P_USER_SLOT;
  if (row == 7U) return FX_UI_P_STORAGE;
  if (row == 9U && col >= 11U && col <= 23U) return FX_UI_P_LOAD;
  if (row == 9U && col >= 25U && col <= 37U) return FX_UI_P_SAVE;
  if (col < 19U && row == 13U) return FX_P_MIDI_CH;
  if (col < 19U && row == 14U) return FX_P_KEYTRK;
  if (col < 19U && row == 15U) return FX_P_OUT_BUS;
  if (col < 19U && row == 16U) return FX_UI_P_BYPASS;
  if (col < 19U && row == 17U) return FX_P_EQ_LOW;
  if (col < 19U && row == 18U) return FX_P_EQ_HIGH;
 }
 return -1;
}

static void trigger_audition(s760_fx_engine *fx) {
 uint8_t ch = (fx->params.midi_channel < 16U) ? fx->params.midi_channel : 0U;
 if (fx->audition_release_ticks > 0U) {
  s760_midi_message rel = { S760_MIDI_NOTE_OFF, ch, fx->audition_note, 0, 0, 0 };
  s760_fx_process_midi(fx, &rel);
 }
 fx->audition_note = fx->last_note;
 s760_midi_message trig = { S760_MIDI_NOTE_ON, ch, fx->audition_note, 115, 0, 0 };
 s760_fx_process_midi(fx, &trig);
 fx->audition_release_ticks = 160U; /* ~190ms auto Note-Off so held_notes never leaks */
}

UI_FN void s760_fx_ui_handle_pointer(s760_fx_ui *ui, s760_fx_engine *fx,
 int16_t dx, int16_t dy, uint8_t ptr_buttons) {
 uint8_t rising;
 if (!ui || !fx) return;
 ui->cursor_x = (int16_t)(ui->cursor_x + dx);
 ui->cursor_y = (int16_t)(ui->cursor_y + dy);
 if (ui->cursor_x < 0) ui->cursor_x = 0;
 if (ui->cursor_x > 319) ui->cursor_x = 319;
 if (ui->cursor_y < 0) ui->cursor_y = 0;
 if (ui->cursor_y > 199) ui->cursor_y = 199;

 rising = (uint8_t)(ptr_buttons & (uint8_t)(~ui->ptr_prev_btn));
 if (rising & 1U) {
  unsigned col = (unsigned)ui->cursor_x >> 3;
  unsigned row = (unsigned)ui->cursor_y >> 3;
  if (row == 0U) {
   /* Top Menu Tab Bar */
   if (col < 8U) s760_fx_ui_set_page(ui, FX_PAGE_FILTER);
   else if (col < 16U) s760_fx_ui_set_page(ui, FX_PAGE_MOD);
   else if (col < 23U) s760_fx_ui_set_page(ui, FX_PAGE_FX);
   else if (col < 30U) s760_fx_ui_set_page(ui, FX_PAGE_SYS);
   else if (col >= 35U) fx->master_bypass ^= 1U;
  } else if (row == 24U) {
   /* Bottom Softkey Bar */
   if (col < 8U) s760_fx_ui_set_page(ui, FX_PAGE_FILTER);
   else if (col < 16U) s760_fx_ui_set_page(ui, FX_PAGE_MOD);
   else if (col < 24U) s760_fx_ui_set_page(ui, FX_PAGE_FX);
   else if (col < 32U) s760_fx_ui_set_page(ui, FX_PAGE_SYS);
   else {
    if (ui->active_page == FX_PAGE_SYS) ui->save_requested = 1U;
    else trigger_audition(fx);
   }
  } else {
   int pid = hit_test_param(ui->active_page, col, row);
   if (pid >= 0) {
    ui->selected_param = (uint8_t)pid;
    /* Direct one-click actions on Page 4 */
    if (ui->active_page == FX_PAGE_SYS) {
     if (pid == FX_UI_P_FACTORY && col >= 11U && col < 27U) {
      uint8_t fi = (uint8_t)((col - 11U) / 4U);
      if (fi < S760_FX_FACTORY_COUNT) {
       s760_fx_load_preset(fx, fi);
       (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x00U, fi);
      }
     } else if (pid == FX_UI_P_USER_SLOT && col >= 16U && col < 20U) {
      adjust_selected(ui, fx, -1);
     } else if (pid == FX_UI_P_USER_SLOT && col >= 20U && col < 25U) {
      adjust_selected(ui, fx, 1);
     } else if (pid == FX_UI_P_STORAGE) {
      fx->storage_dest ^= 1U;
      (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x02U, fx->storage_dest);
     } else if (pid == FX_UI_P_LOAD) {
      ui->load_requested = 1U;
     } else if (pid == FX_UI_P_SAVE) {
      ui->save_requested = 1U;
     } else if (pid == FX_UI_P_BYPASS) {
      fx->master_bypass ^= 1U;
      (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x03U, fx->master_bypass);
     } else if (pid == FX_P_MIDI_CH || pid == FX_P_KEYTRK || pid == FX_P_OUT_BUS
             || pid == FX_P_EQ_LOW || pid == FX_P_EQ_HIGH) {
      adjust_selected(ui, fx, -1);
     }
    } else {
     /* Classic Roland S-760 interaction: Left-click ticks parameter down (-1);
      * holding and dragging still adjusts continuously below. */
     adjust_selected(ui, fx, -1);
    }
   }
  }
 } else if ((ptr_buttons & 1U) && dy != 0) {
  if (ui->selected_param != FX_UI_P_LOAD && ui->selected_param != FX_UI_P_SAVE) {
   ui->pointer_accum_y = (int16_t)(ui->pointer_accum_y - dy);
   while (ui->pointer_accum_y >= 2) {
    ui->pointer_accum_y -= 2;
    adjust_selected(ui, fx, 1);
   }
   while (ui->pointer_accum_y <= -2) {
    ui->pointer_accum_y += 2;
    adjust_selected(ui, fx, -1);
   }
  }
 } else if (!(ptr_buttons & 1U)) {
  ui->pointer_accum_y = 0;
 }
 if (rising & 2U) {
  unsigned col = (unsigned)ui->cursor_x >> 3;
  unsigned row = (unsigned)ui->cursor_y >> 3;
  int pid = (row > 0U && row < 24U) ? hit_test_param(ui->active_page, col, row) : -1;
  if (pid >= 0) {
   /* Classic Roland S-760 interaction: Right-click ticks parameter up (+1) */
   ui->selected_param = (uint8_t)pid;
   adjust_selected(ui, fx, 1);
  } else {
   trigger_audition(fx);
  }
 }
 ui->ptr_prev_btn = ptr_buttons;
}

UI_FN void s760_fx_ui_handle_input(s760_fx_ui *ui, s760_fx_engine *fx,
 uint16_t raw_buttons, int16_t value_delta, int16_t pointer_dy) {
 uint16_t rising, edges;
 if (!ui || !fx) return;
 ui->btn_armed = (uint16_t)(ui->btn_armed | (uint16_t)(~raw_buttons));
 rising = (uint16_t)(raw_buttons & (uint16_t)(~ui->btn_prev));
 edges = (uint16_t)(rising & ui->btn_armed);
 ui->btn_armed = (uint16_t)(ui->btn_armed & (uint16_t)(~edges));
 ui->btn_prev = raw_buttons;

 /* F1..F4 switch pages directly; F5 triggers audition (P1-3) or saves user slot (P4) */
 {
  uint8_t prev_page = ui->active_page;
  if (edges & FX_BTN_F1) s760_fx_ui_set_page(ui, FX_PAGE_FILTER);
  if (edges & FX_BTN_F2) s760_fx_ui_set_page(ui, FX_PAGE_MOD);
  if (edges & FX_BTN_F3) s760_fx_ui_set_page(ui, FX_PAGE_FX);
  if (edges & FX_BTN_F4) s760_fx_ui_set_page(ui, FX_PAGE_SYS);
  if (ui->active_page != prev_page) (void)s760_fx_emit_sysex_param(fx, 0x00U, 0x08U, ui->active_page);
 }
 if (edges & FX_BTN_F5) {
  if (ui->active_page == FX_PAGE_SYS) ui->save_requested = 1U;
  else trigger_audition(fx);
 }

 if (edges & FX_BTN_UP) step_page_param(ui, -1);
 if (edges & FX_BTN_DOWN) step_page_param(ui, 1);
 if (pointer_dy != 0) {
  ui->pointer_accum_y = (int16_t)(ui->pointer_accum_y + pointer_dy);
  while (ui->pointer_accum_y >= 8) { ui->pointer_accum_y -= 8; step_page_param(ui, 1); }
  while (ui->pointer_accum_y <= -8) { ui->pointer_accum_y += 8; step_page_param(ui, -1); }
 }

 if (edges & FX_BTN_LEFT) adjust_selected(ui, fx, -1);
 if (edges & FX_BTN_RIGHT) adjust_selected(ui, fx, 1);
 if (value_delta != 0) adjust_selected(ui, fx, value_delta);
}

static void draw_param_row(s760_fx_ui *ui, unsigned r, unsigned c, uint8_t pid,
 const char *label, const char *val_str) {
 uint8_t sel = (ui->selected_param == pid);
 uint8_t a = sel ? FX_ATTR_SELECT : FX_ATTR_TEXT;
 crt_put(ui, r, c, a, sel ? ">" : " ");
 crt_put(ui, r, c + 1U, a, label);
 crt_put(ui, r, c + 8U, a, val_str);
}

static void lcd_set(s760_fx_ui *ui, unsigned row, const char *src) {
 unsigned i = 0;
 if (row >= FX_LCD_ROWS) return;
 while (src[i] && i < FX_LCD_COLS) {
  char ch = src[i];
  if (ch >= 'a' && ch <= 'z') ch = (char)(ch - 'a' + 'A');
  if (!((ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') ||
        ch == '-' || ch == '+' || ch == '.' || ch == '/' || ch == ':')) ch = ' ';
  ui->lcd_lines[row][i++] = ch;
 }
 ui->lcd_lines[row][i] = '\0';
}

static const char *lcd_param_name(uint8_t pid) {
 static const char *names[38] = {
  "MODE    ", "CUTOFF  ", "RESO    ", "LEVEL   ", "GATE    ", "AUTO WAH",
  "LFO WAVE", "LFO RATE", "LFO SYNC", "LFO CUT ", "LFO RES ", "LFO LVL ",
  "ENV ATK ", "ENV DEC ", "ENV SUS ", "ENV REL ", "ENV CUT ", "ENV RES ",
  "DLY MS  ", "DLY MIX ", "CHORUS  ", "CHR RATE", "FREEZE  ", "SR DEC  ",
  "BIT DPTH", "DRIVE   ", "MIDI CH ", "KEY TRK ", "HW CLOCK",
  "OUT BUS ", "LOW EQ  ", "HIGH EQ ",
  "FACTORY ", "USR SLOT", "STORAGE ", "LOAD USR", "SAVE USR", "BYPASS  "
 };
 return (pid < 38U) ? names[pid] : "PARAM   ";
}

static void lcd_fmt_param_line(char out[27], const s760_fx_engine *fx, uint8_t pid) {
 char vbuf[8];
 out[0] = ' ';
 memcpy(out + 1, lcd_param_name(pid), 8);
 out[9] = ' ';
 if (pid == FX_P_MODE) { memcpy(out + 10, mode_str(fx->params.tvf_mode), 4); out[14] = '\0'; }
 else if (pid == FX_P_GATE) { memcpy(out + 10, fx->params.gate_mode ? "MIDI" : "THRU", 4); out[14] = '\0'; }
 else if (pid == FX_P_LFO_WAVE) { memcpy(out + 10, wave_str(fx->params.lfo_wave), 4); out[14] = '\0'; }
 else if (pid == FX_P_LFO_SYNC) { memcpy(out + 10, sync_str(fx->params.lfo_sync), 4); out[14] = '\0'; }
 else if (pid == FX_P_FREEZE) { memcpy(out + 10, freeze_str(fx->params.freeze_mode), 4); out[14] = '\0'; }
 else if (pid == FX_P_HW_CLK) { memcpy(out + 10, fx->params.hw_clock == 1U ? "48.0" : (fx->params.hw_clock == 2U ? "32.0" : "44.1"), 4); out[14] = '\0'; }
 else if (pid == FX_P_OUT_BUS) {
  static const char *const k_bus[4] = { "1/2", "3/4", "5/6", "7/8" };
  memcpy(out + 10, k_bus[fx->params.out_bus & 3U], 3); out[13] = '\0';
 }
 else if (pid == FX_P_MIDI_CH) {
  if (fx->params.midi_channel >= 16U) { memcpy(out + 10, "OMNI", 4); out[14] = '\0'; }
  else { fmt_u3(vbuf, (int16_t)(fx->params.midi_channel + 1U)); memcpy(out + 10, vbuf, 3); out[13] = '\0'; }
 } else if (pid == FX_UI_P_FACTORY) {
  out[10] = 'F'; out[11] = (char)('1' + fx->preset_index); out[12] = '\0';
 } else if (pid == FX_UI_P_USER_SLOT) {
  out[10] = 'U'; fmt_u2z(out + 11, (uint8_t)(fx->user_slot + 1U));
 } else if (pid == FX_UI_P_STORAGE) {
  memcpy(out + 10, fx->storage_dest ? "SCSI" : "FDD ", 4); out[14] = '\0';
 } else if (pid == FX_UI_P_LOAD) {
  memcpy(out + 10, "LOAD", 4); out[14] = '\0';
 } else if (pid == FX_UI_P_SAVE) {
  memcpy(out + 10, "SAVE", 4); out[14] = '\0';
 } else if (pid == FX_UI_P_BYPASS) {
  memcpy(out + 10, fx->master_bypass ? "BYP " : "ACT ", 4); out[14] = '\0';
 } else {
  int16_t pv = s760_fx_get_param(fx, pid);
  if (pv < 0) { fmt_s3(out + 10, pv); out[14] = '\0'; }
  else { fmt_u3(out + 10, pv); out[13] = '\0'; }
 }
}

static UI_FN void render_page_filter(s760_fx_ui *ui, const s760_fx_engine *fx) {
 char buf[8];
 crt_put(ui, 2, 2, FX_ATTR_SECTION, "TVF FILTER");
 crt_put(ui, 2, 24, FX_ATTR_SECTION, "FILTER SCOPE");

 draw_param_row(ui, 3, 1, FX_P_MODE,   "MODE  :", mode_str(fx->params.tvf_mode));
 fmt_u3(buf, fx->params.cutoff);    draw_param_row(ui, 4, 1, FX_P_CUTOFF, "CUTOFF:", buf);
 fmt_u3(buf, fx->params.resonance); draw_param_row(ui, 5, 1, FX_P_RESO,   "RESO  :", buf);
 fmt_u3(buf, fx->params.level);     draw_param_row(ui, 6, 1, FX_P_LEVEL,  "LEVEL :", buf);
 draw_param_row(ui, 7, 1, FX_P_GATE,   "GATE  :", fx->params.gate_mode ? "MIDI" : "THRU");
 fmt_u3(buf, fx->params.init_level); draw_param_row(ui, 8, 1, FX_P_INIT_LVL, "INIT  :", buf);
 crt_clear_window(ui, 3U, 8U, 24U, 37U);

 crt_put(ui, 10, 2, FX_ATTR_SECTION, "REALTIME HARDWARE METERS");
 crt_put(ui, 12, 2, FX_ATTR_DIM, "MOD CUT:"); fmt_u3(buf, fx->last_hw.eff_cutoff_7); crt_put(ui, 12, 24, FX_ATTR_CURVE, buf);
 crt_put(ui, 13, 2, FX_ATTR_DIM, "MOD RES:"); fmt_u3(buf, fx->last_hw.eff_reso_7);   crt_put(ui, 13, 24, FX_ATTR_PEAK,  buf);
 crt_put(ui, 14, 2, FX_ATTR_DIM, "OUT LVL:"); fmt_u3(buf, fx->last_hw.eff_level_7);  crt_put(ui, 14, 24, FX_ATTR_METER, buf);
 crt_put(ui, 15, 2, FX_ATTR_DIM, "IN PEAK:"); fmt_u3(buf, fx->last_hw.audio_vis);    crt_put(ui, 15, 24, FX_ATTR_SECTION, buf);
 crt_clear_window(ui, 12U, 15U, 11U, 21U);

 crt_put(ui, 17, 2, FX_ATTR_SECTION, "SIGNAL PATH");
 crt_put(ui, 19, 2, FX_ATTR_TEXT, "IN>[LO-FI]>[TVF ");
 crt_put(ui, 19, 18, FX_ATTR_CURVE, mode_str(fx->params.tvf_mode));
 crt_put(ui, 19, 22, FX_ATTR_TEXT, "]>[DLY/CHR]>OUT");

 crt_put(ui, 21, 2, FX_ATTR_DIM, "NOTE:"); fmt_u3(buf, fx->last_note);     crt_put(ui, 21, 8,  FX_ATTR_CURVE, buf);
 crt_put(ui, 21, 13, FX_ATTR_DIM, "VEL:"); fmt_u3(buf, fx->last_velocity); crt_put(ui, 21, 18, FX_ATTR_CURVE, buf);
 crt_put(ui, 21, 23, FX_ATTR_DIM, "HELD:"); fmt_u3(buf, fx->held_notes);   crt_put(ui, 21, 29, FX_ATTR_CURVE, buf);
 crt_put(ui, 22, 2, FX_ATTR_DIM, "F1-F4:PAGES  CLICK/DRAG  F5:AUDITION");
}

static UI_FN void render_page_mod(s760_fx_ui *ui, const s760_fx_engine *fx) {
 char buf[8];
 crt_put(ui, 2, 2, FX_ATTR_SECTION, "LFO 1 MODULATOR");
 crt_put(ui, 2, 21, FX_ATTR_SECTION, "MIDI ADSR ENV");

 draw_param_row(ui, 3, 1, FX_P_LFO_WAVE, "WAVE  :", wave_str(fx->params.lfo_wave));
 fmt_u3(buf, fx->params.lfo_rate);      draw_param_row(ui, 4, 1, FX_P_LFO_RATE, "RATE  :", buf);
 draw_param_row(ui, 5, 1, FX_P_LFO_SYNC, "SYNC  :", sync_str(fx->params.lfo_sync));
 fmt_s3(buf, fx->params.lfo_cut_depth); draw_param_row(ui, 6, 1, FX_P_LFO_CUT,  "->CUT :", buf);
 fmt_s3(buf, fx->params.lfo_res_depth); draw_param_row(ui, 7, 1, FX_P_LFO_RES,  "->RES :", buf);
 fmt_s3(buf, fx->params.lfo_lvl_depth); draw_param_row(ui, 8, 1, FX_P_LFO_LVL,  "->LVL :", buf);

 crt_put(ui, 10, 2, FX_ATTR_SECTION, "LFO PHASE");
 crt_clear_window(ui, 11U, 11U, 2U, 13U);
 crt_put(ui, 13, 2, FX_ATTR_DIM, "LFO OUT:");
 fmt_s3(buf, fx->last_hw.lfo_vis); crt_put(ui, 13, 11, FX_ATTR_CURVE, buf);

 fmt_u3(buf, fx->params.env.attack);    draw_param_row(ui, 3, 21, FX_P_ENV_ATK, "ATK   :", buf);
 fmt_u3(buf, fx->params.env.decay);     draw_param_row(ui, 4, 21, FX_P_ENV_DEC, "DEC   :", buf);
 fmt_u3(buf, fx->params.env.sustain);   draw_param_row(ui, 5, 21, FX_P_ENV_SUS, "SUS   :", buf);
 fmt_u3(buf, fx->params.env.release);   draw_param_row(ui, 6, 21, FX_P_ENV_REL, "REL   :", buf);
 fmt_s3(buf, fx->params.env_cut_depth); draw_param_row(ui, 7, 21, FX_P_ENV_CUT, "->CUT :", buf);
 fmt_s3(buf, fx->params.env_res_depth); draw_param_row(ui, 8, 21, FX_P_ENV_RES, "->RES :", buf);

 crt_put(ui, 10, 24, FX_ATTR_SECTION, "ADSR ENVELOPE");
 crt_clear_window(ui, 11U, 16U, 24U, 37U);

 crt_put(ui, 19, 2, FX_ATTR_DIM, "ENV LVL:");
 crt_clear_window(ui, 19U, 19U, 11U, 21U);
 fmt_u3(buf, fx->last_hw.env_vis); crt_put(ui, 19, 24, FX_ATTR_METER, buf);
 crt_put(ui, 21, 2, FX_ATTR_DIM, "PRESS F5 OR RIGHT-CLICK TO TRIGGER");
}

static UI_FN void render_page_fx(s760_fx_ui *ui, const s760_fx_engine *fx) {
 char buf[8];
 crt_put(ui, 2, 2, FX_ATTR_SECTION, "DELAY / CHR / FRZ");
 crt_put(ui, 2, 23, FX_ATTR_SECTION, "CONVERTER / LOFI");

 fmt_u3(buf, fx->params.delay_ms);     draw_param_row(ui, 3, 1, FX_P_DLY_MS,  "DLY MS:", buf);
 fmt_u3(buf, fx->params.delay_mix);    draw_param_row(ui, 4, 1, FX_P_DLY_MIX, "DLYMX :", buf);
 fmt_u3(buf, fx->params.chorus_depth); draw_param_row(ui, 5, 1, FX_P_CHR_DEP, "CHORUS:", buf);
 fmt_u3(buf, fx->params.chorus_rate);  draw_param_row(ui, 6, 1, FX_P_CHR_RTE, "CHR RT:", buf);
 draw_param_row(ui, 7, 1, FX_P_FREEZE, "FREEZE:", freeze_str(fx->params.freeze_mode));

 draw_param_row(ui, 3, 22, FX_P_HW_CLK, "HW CLK:", hw_clk_str(fx->params.hw_clock));
 fmt_u3(buf, fx->params.sr_decimate); buf[3] = 'X'; buf[4] = '\0';
 draw_param_row(ui, 4, 22, FX_P_SR_DEC, "IC20  :", buf);
 fmt_eff_sr(buf, fx->params.hw_clock, fx->params.sr_decimate);
 crt_put(ui, 6, 23, FX_ATTR_DIM, "EFF SR:");
 crt_put(ui, 6, 31, FX_ATTR_CURVE, buf);

 crt_put(ui, 10, 2, FX_ATTR_SECTION, "FX ENGINE STATUS");
 crt_put(ui, 10, 24, FX_ATTR_SECTION, "CHORUS PHASE");
 crt_clear_window(ui, 11U, 16U, 24U, 37U);

 crt_put(ui, 12, 2, FX_ATTR_DIM, "CHR PITCH:");
 fmt_s3(buf, (int16_t)(fx->last_hw.chorus_pitch_delta >> 3));
 crt_put(ui, 12, 13, FX_ATTR_CURVE, buf);
 crt_put(ui, 14, 2, FX_ATTR_DIM, "FRZ LOOP :");
 crt_put(ui, 14, 13, fx->last_hw.freeze_frames ? FX_ATTR_PEAK : FX_ATTR_CURVE,
  freeze_str(fx->params.freeze_mode));
 crt_put(ui, 16, 2, FX_ATTR_DIM, "RING LAG :");
 fmt_u3(buf, (int16_t)(fx->last_hw.delay_lag_frames / 10U));
 crt_put(ui, 16, 13, FX_ATTR_CURVE, buf);

 crt_put(ui, 19, 2, FX_ATTR_DIM, "DLY MIX:");
 crt_clear_window(ui, 19U, 19U, 11U, 21U);
 fmt_u3(buf, fx->params.delay_mix); crt_put(ui, 19, 24, FX_ATTR_CURVE, buf);
 crt_put(ui, 20, 2, FX_ATTR_DIM, "SR DEC :");
 crt_clear_window(ui, 20U, 20U, 11U, 21U);
 fmt_u3(buf, fx->params.sr_decimate); buf[3] = 'X'; buf[4] = '\0';
 crt_put(ui, 20, 24, FX_ATTR_PEAK, buf);
}

static UI_FN void render_page_sys(s760_fx_ui *ui, const s760_fx_engine *fx) {
 char buf[8];
 const char *ctrl_name = (ui->controller_kind == 2U) ? "SONY GB-6"
  : (ui->controller_kind == 1U ? "MOUSE+CRT" : "PANEL+LCD");

 crt_put(ui, 2, 2, FX_ATTR_SECTION, "PRESET BANK (FLOPPY / SCSI)");

 /* Row 4: Factory presets 1..4 */
 crt_put(ui, 4, 1, (ui->selected_param == FX_UI_P_FACTORY) ? FX_ATTR_SELECT : FX_ATTR_TEXT,
  (ui->selected_param == FX_UI_P_FACTORY) ? ">FACTORY:" : " FACTORY:");
 for (uint8_t i = 0U; i < S760_FX_FACTORY_COUNT; ++i) {
  buf[0] = '['; buf[1] = (char)('1' + i); buf[2] = ']'; buf[3] = '\0';
  crt_put(ui, 4, 11U + i * 4U, (fx->preset_index == i) ? FX_ATTR_SELECT : FX_ATTR_CURVE, buf);
 }

 /* Row 6: User Slot U01..U16 */
 buf[0] = 'U'; fmt_u2z(buf + 1, (uint8_t)(fx->user_slot + 1U));
 draw_param_row(ui, 6, 1, FX_UI_P_USER_SLOT, "USER  :", buf);
 crt_put(ui, 6, 16, FX_ATTR_CURVE, "[-] [+]");
 crt_put(ui, 6, 25, FX_ATTR_DIM, "(U01-U16)");

 /* Row 7: Storage Medium */
 draw_param_row(ui, 7, 1, FX_UI_P_STORAGE, "MEDIA :",
  fx->storage_dest ? "SCSI ID 1" : "FLOPPY   ");

 /* Row 9: Load / Save Actions */
 crt_put(ui, 9, 2, FX_ATTR_DIM, "ACTION:");
 crt_put(ui, 9, 11, (ui->selected_param == FX_UI_P_LOAD) ? FX_ATTR_SELECT : FX_ATTR_METER,
  "[ LOAD SLOT ]");
 crt_put(ui, 9, 25, (ui->selected_param == FX_UI_P_SAVE) ? FX_ATTR_SELECT : FX_ATTR_SECTION,
  "[ SAVE SLOT ]");

 crt_put(ui, 11, 2, FX_ATTR_SECTION, "MIDI & BYPASS");
 crt_put(ui, 11, 21, FX_ATTR_SECTION, "SYSTEM INFO");

 if (fx->params.midi_channel >= 16U) {
  draw_param_row(ui, 13, 1, FX_P_MIDI_CH, "MIDICH:", "OMNI");
 } else {
  fmt_u3(buf, (int16_t)(fx->params.midi_channel + 1U));
  draw_param_row(ui, 13, 1, FX_P_MIDI_CH, "MIDICH:", buf);
 }
 fmt_u3(buf, fx->params.key_track);
 draw_param_row(ui, 14, 1, FX_P_KEYTRK, "KEYTRK:", buf);
 {
  static const char *buses[4] = { "1/2   ", "3/4   ", "5/6   ", "7/8   " };
  draw_param_row(ui, 15, 1, FX_P_OUT_BUS, "OUTBUS:", buses[fx->params.out_bus & 3U]);
 }
 draw_param_row(ui, 16, 1, FX_UI_P_BYPASS, "BYPASS:",
  fx->master_bypass ? "BYPASS" : "ACTIVE");
 fmt_s3(buf, fx->params.eq_low_db);
 draw_param_row(ui, 17, 1, FX_P_EQ_LOW, "LOW EQ:", buf);
 fmt_s3(buf, fx->params.eq_high_db);
 draw_param_row(ui, 18, 1, FX_P_EQ_HIGH, "HI  EQ:", buf);

 crt_put(ui, 13, 21, FX_ATTR_DIM, "CTRL :"); crt_put(ui, 13, 28, FX_ATTR_CURVE, ctrl_name);
 crt_put(ui, 14, 21, FX_ATTR_DIM, "CRT  :"); crt_put(ui, 14, 28, FX_ATTR_TEXT,  "OP-760 320X");
 crt_put(ui, 15, 21, FX_ATTR_DIM, "LCD  :"); crt_put(ui, 15, 28, FX_ATTR_TEXT,  "SED1335");
 crt_put(ui, 16, 21, FX_ATTR_DIM, "SLOTS:"); crt_put(ui, 16, 28, FX_ATTR_CURVE, "16X+EEPROM");
 crt_put(ui, 17, 21, FX_ATTR_DIM, "IC30 :"); crt_put(ui, 17, 28, FX_ATTR_METER, "4-BUS EQ  ");

 crt_put(ui, 20, 2, FX_ATTR_DIM, "FLOPPY/SCSI LBA 2053-2068 (U01-U16)");
 crt_put(ui, 21, 2, FX_ATTR_DIM, "CLICK LOAD/SAVE OR PRESS F5 TO SAVE");
}

UI_FN void s760_fx_ui_render(s760_fx_ui *ui, const s760_fx_engine *fx) {
 char buf[8];
 if (!ui || !fx) return;

 for (unsigned r = 0; r < FX_CRT_ROWS; ++r) crt_fill_row(ui, r, FX_ATTR_TEXT, ' ');

 /* Row 0: 4-Page Top Tabbed Menu Bar */
 crt_fill_row(ui, 0, FX_ATTR_HEADER, ' ');
 crt_put(ui, 0, 0,  (ui->active_page == FX_PAGE_FILTER) ? FX_ATTR_SELECT : FX_ATTR_HEADER, "[1:FLT]");
 crt_put(ui, 0, 8,  (ui->active_page == FX_PAGE_MOD)    ? FX_ATTR_SELECT : FX_ATTR_HEADER, "[2:MOD]");
 crt_put(ui, 0, 16, (ui->active_page == FX_PAGE_FX)     ? FX_ATTR_SELECT : FX_ATTR_HEADER, "[3:FX]");
 crt_put(ui, 0, 23, (ui->active_page == FX_PAGE_SYS)    ? FX_ATTR_SELECT : FX_ATTR_HEADER, "[4:SYS]");
 crt_put(ui, 0, 31, FX_ATTR_HEADER, fx->midi_blink ? "[M*]" : "[M ]");
 crt_put(ui, 0, 35, (fx->err_blink || fx->master_bypass) ? FX_ATTR_PEAK : FX_ATTR_HEADER,
  fx->err_blink ? "[ERR]" : (fx->master_bypass ? "[BYP]" : (fx->save_blink ? "[SAV]" : (fx->load_blink ? "[LOD]" : "[RUN]"))));

 /* Row 1: Preset & Live Converter Sample-Rate Strip */
 crt_put(ui, 1, 1, FX_ATTR_SECTION, "PATCH:");
 buf[0] = (char)('1' + fx->preset_index); buf[1] = ':'; buf[2] = '\0';
 crt_put(ui, 1, 8, FX_ATTR_TEXT, buf);
 crt_put(ui, 1, 10, FX_ATTR_CURVE, fx->params.name);
 fmt_eff_sr(buf, fx->params.hw_clock, fx->params.sr_decimate);
 crt_put(ui, 1, 29, FX_ATTR_DIM, buf);

 /* Active Page Body */
 if (ui->active_page == FX_PAGE_FILTER) render_page_filter(ui, fx);
 else if (ui->active_page == FX_PAGE_MOD) render_page_mod(ui, fx);
 else if (ui->active_page == FX_PAGE_FX) render_page_fx(ui, fx);
 else render_page_sys(ui, fx);

 /* Row 24: Softkey Toolbar */
 crt_put(ui, 24, 0, FX_ATTR_HEADER,
  (ui->active_page == FX_PAGE_SYS)
   ? "F1:FLT  F2:MOD  F3:FX   F4:SYS  F5:SAVE"
   : "F1:FLT  F2:MOD  F3:FX   F4:SYS  F5:TRG ");

 /* Synchronized 8-row 160x64 LCD view scoped to the active page */
 {
  static const char *pg_tag[4] = { "P1 FLT ", "P2 MOD ", "P3 FX  ", "P4 SYS " };
  char line[28];
  unsigned cnt = 0, idx = 0;
  const uint8_t *list = page_param_list(ui->active_page, &cnt);
  for (unsigned i = 0; i < cnt; ++i) {
   if (list[i] == ui->selected_param) { idx = i; break; }
  }
  uint8_t prev_p = list[(idx == 0U) ? (cnt - 1U) : (idx - 1U)];
  uint8_t next_p = list[(idx + 1U) % cnt];

  memcpy(line, pg_tag[ui->active_page], 7);
  memcpy(line + 7, fx->save_blink ? "SAVED SLOT       "
   : (fx->load_blink ? "LOADED SLOT      " : fx->params.name), 16);
  line[23] = '\0';
  lcd_set(ui, 0, line);

  memcpy(line, "MD ", 3); memcpy(line + 3, mode_str(fx->params.tvf_mode), 4);
  memcpy(line + 7, " CT ", 4); fmt_u3(line + 11, fx->last_hw.eff_cutoff_7);
  memcpy(line + 14, " RS ", 4); fmt_u3(line + 18, fx->last_hw.eff_reso_7);
  line[21] = '\0';
  lcd_set(ui, 1, line);

  memcpy(line, "LF ", 3); memcpy(line + 3, wave_str(fx->params.lfo_wave), 4);
  memcpy(line + 7, " CH ", 4); fmt_u3(line + 11, fx->params.chorus_depth);
  memcpy(line + 14, " FR ", 4); memcpy(line + 18, freeze_str(fx->params.freeze_mode), 4);
  line[22] = '\0';
  lcd_set(ui, 2, line);

  memcpy(line, "SR ", 3); fmt_u3(line + 3, fx->params.sr_decimate);
  memcpy(line + 6, " CK ", 4); memcpy(line + 10, hw_clk_str(fx->params.hw_clock), 5);
  memcpy(line + 15, " U", 2); fmt_u2z(line + 17, (uint8_t)(fx->user_slot + 1U));
  memcpy(line + 19, fx->storage_dest ? " SC" : " FL", 3);
  line[22] = '\0';
  lcd_set(ui, 3, line);

  lcd_fmt_param_line(line, fx, prev_p); lcd_set(ui, 4, line);
  lcd_fmt_param_line(line, fx, ui->selected_param); lcd_set(ui, 5, line);
  lcd_fmt_param_line(line, fx, next_p); lcd_set(ui, 6, line);

  lcd_set(ui, 7, "F1 FL F2 MD F3 FX F4 SY");
 }
}

static uint16_t hash_crt_row(const uint16_t cells[FX_CRT_COLS]) {
 uint16_t h = 0x5A5AU;
 for (unsigned c = 0; c < FX_CRT_COLS; ++c) {
  h = (uint16_t)((h << 5) ^ (h >> 11) ^ cells[c]);
 }
 return h;
}

UI_FN int s760_fx_ui_flush(s760_fx_ui *ui, fx_crt_row_fn crt_fn, fx_lcd_row_fn lcd_fn, void *ctx) {
 int rc;
 if (!ui) return S760_INVALID;
 if (crt_fn) {
  for (unsigned r = 0; r < FX_CRT_ROWS; ++r) {
   uint16_t h = hash_crt_row(ui->crt_cells[r]);
   if (ui->force_full_redraw || h != ui->crt_row_hash[r]) {
    rc = crt_fn(ctx, r, ui->crt_cells[r]);
    if (rc != S760_OK) return rc;
    ui->crt_row_hash[r] = h;
   }
  }
 }
 if (lcd_fn) {
  for (unsigned r = 0; r < FX_LCD_ROWS; ++r) {
   if (ui->force_full_redraw || strcmp(ui->lcd_lines[r], ui->lcd_prev[r]) != 0) {
    rc = lcd_fn(ctx, r, ui->lcd_lines[r]);
    if (rc != S760_OK) return rc;
    memcpy(ui->lcd_prev[r], ui->lcd_lines[r], sizeof(ui->lcd_prev[r]));
   }
  }
 }
 ui->force_full_redraw = 0U;
 return S760_OK;
}
