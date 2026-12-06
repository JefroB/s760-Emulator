#include "os_ui.h"
#include <string.h>

#if defined(__clang__) || defined(__GNUC__)
#define OS_NOINLINE __attribute__((noinline))
#else
#define OS_NOINLINE
#endif

static void ui_notify_busy(const os_ui_state *ui, const char *msg) {
    if (ui && ui->on_busy && msg) ui->on_busy(ui->busy_user, msg);
}

static const os_palette palettes[OS_THEME_COUNT] = {
    /* OS_THEME_DARK: hardware-qualified OP-760 RF5C16A palette (every visible color
     * sets bit 3 = 1 so cards, borders and dim labels are never masked out on silicon). */
    {
        OS_COL_BLACK,      /* bg */
        OS_COL_BLUE,       /* surface (authentic Roland studio blue panels) */
        OS_COL_CYAN,       /* border */
        OS_COL_YELLOW,     /* accent */
        OS_COL_BLACK,      /* accent_text */
        OS_COL_WHITE,      /* text */
        OS_COL_CYAN,       /* text_dim */
        OS_COL_GREEN,      /* ok */
        OS_COL_RED         /* warn */
    },
    /* OS_THEME_LIGHT: high-contrast light surface + blue accent (all bit 3 = 1) */
    {
        OS_COL_WHITE,      /* bg */
        OS_COL_CYAN,       /* surface */
        OS_COL_BLUE,       /* border */
        OS_COL_BLUE,       /* accent */
        OS_COL_WHITE,      /* accent_text */
        OS_COL_BLACK,      /* text */
        OS_COL_BLUE,       /* text_dim */
        OS_COL_GREEN,      /* ok */
        OS_COL_RED         /* warn */
    }
};

static const char *const screen_names[OS_SCR_COUNT] = {
    "BROWSER", "PERFORM", "PATCH", "SAMPLE", "MIXER", "SYSTEM"
};

static const char *const dev_labels[OS_DEV_COUNT] = {
    "HD0", "HD1", "CD2", "CD3", "CD4", "FDD"
};

static const uint8_t screen_subpages[OS_SCR_COUNT] = {
    1U, /* BROWSER */
    4U, /* PERFORM: Parts, Setup/Setlist, MIDI Filters, Output EQ */
    4U, /* PATCH:   TVF/TVA, Splits/Tuning, SMT/LFO/88-Key, Env/Mod/Drift */
    3U, /* SAMPLE:  Waveform/Core, DSP+REC, Splice/Scrub/Rename */
    1U, /* MIXER */
    3U  /* SYSTEM:  Config/EEPROM, Utilities/SysEx, HW Clk/Boost/SCSI/Disk */
};

static inline void copy_str(char *dst, unsigned cap, const char *src) {
    unsigned i = 0;
    if (!dst || !cap) return;
    if (src) {
        for (; i + 1U < cap && src[i]; ++i) dst[i] = src[i];
    }
    dst[i] = '\0';
}

static inline void fmt_u16(char *dst, uint16_t val) {
    char tmp[6];
    unsigned n = 0;
    if (val == 0U) { dst[0] = '0'; dst[1] = '\0'; return; }
    while (val > 0U && n < 5U) { tmp[n++] = (char)('0' + (val % 10U)); val /= 10U; }
    for (unsigned i = 0; i < n; ++i) dst[i] = tmp[n - 1U - i];
    dst[n] = '\0';
}

static inline void fmt_i16(char *dst, int16_t val) {
    if (val < 0) {
        dst[0] = '-';
        fmt_u16(dst + 1, (uint16_t)(-val));
    } else {
        fmt_u16(dst, (uint16_t)val);
    }
}

static inline void fmt_kv(char *out, unsigned cap, const char *key, const char *val) {
    unsigned p = 0;
    for (unsigned i = 0; key && key[i] && p + 1U < cap; ++i) out[p++] = key[i];
    if (p + 2U < cap) { out[p++] = ':'; out[p++] = ' '; }
    for (unsigned i = 0; val && val[i] && p + 1U < cap; ++i) out[p++] = val[i];
    out[p] = '\0';
}

static inline int clamp_int(int v, int lo, int hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

const os_palette *os_ui_palette(uint8_t theme) {
    return &palettes[(theme < OS_THEME_COUNT) ? theme : OS_THEME_DARK];
}

const char *os_ui_screen_name(uint8_t screen) {
    return screen_names[(screen < OS_SCR_COUNT) ? screen : OS_SCR_BROWSER];
}

void os_ui_init(os_ui_state *ui, uint8_t controller_mode,
                os_storage_ctx *storage, os_engine_ctx *engine, os_editor_ctx *editor) {
    if (!ui) return;
    memset(ui, 0, sizeof(*ui));
    ui->screen = OS_SCR_BROWSER;
    ui->subpage = 0U;
    ui->theme = OS_THEME_DARK;
    ui->controller_mode = controller_mode;
    ui->audition_note = 60U;
    ui->storage = storage;
    ui->engine = engine;
    ui->editor = editor;
    ui->ram_used_kb = 0U;
    ui->ram_total_kb = 32768U;
    copy_str(ui->status_msg, sizeof(ui->status_msg),
             (storage && storage->summary[0]) ? storage->summary : "Ready - OS 2.24");
}

static inline int current_max_focus(const os_ui_state *ui) {
    if (ui->screen == OS_SCR_BROWSER) {
        return (ui->storage && ui->storage->item_count > 0U)
             ? (int)ui->storage->item_count - 1 : 0;
    }
    if (ui->screen == OS_SCR_PERFORM) {
        if (ui->subpage == 0U) return (int)OS_MAX_PARTS - 1;
        if (ui->subpage == 1U) return 7;
        if (ui->subpage == 2U) return 7;
        return 6; /* subpage 3: EQ */
    }
    if (ui->screen == OS_SCR_PATCH) {
        if (ui->subpage == 0U) return 6; /* 0..5 TVF/TVA + 6 Template A-J */
        return 7; /* P2/3: 0..7 Splits/Tune/Decay/Choke; P3/3: 0..7 4-SMT/LFO/Audition */
    }
    if (ui->screen == OS_SCR_SAMPLE) {
        if (ui->subpage == 0U) return 9; /* 0..5 Actions + 6 RootKey + 7 LoopMode + 8 LP + 9 LE */
        if (ui->subpage == 1U) return 8; /* 0..5 DSP + 6 REC Rate + 7 REC Mode/Len + 8 REC Trig */
        return 8; /* 0..5 Edit/RAM + 6 Stereo/Mono + 7 Start Trim + 8 Rename */
    }
    if (ui->screen == OS_SCR_MIXER) return (int)(OS_MAX_PARTS * 3U - 1U); /* LVL, PAN, BUS */
    if (ui->screen == OS_SCR_SYSTEM) {
        if (ui->subpage == 0U) return 9; /* 0..7 Settings + 8 Save EEPROM + 9 Reload */
        if (ui->subpage == 1U) return 8; /* 0..7 Utilities + 8 MIDI SysEx Dump */
        return 7; /* P3/3: 0..5 HW Clk/Boost/SCSI/Preview/Focus/Thru + 6..7 Disk Ops */
    }
    return 4;
}

static void adjust_focused_param(os_ui_state *ui, int delta) {
    if (!ui || !delta) return;
    os_engine_ctx *eng = ui->engine;
    os_storage_ctx *st = ui->storage;
    uint16_t f = ui->focus_idx;

    if (ui->screen == OS_SCR_MIXER && eng) {
        uint8_t p = (uint8_t)(f % OS_MAX_PARTS);
        eng->selected_part = p;
        ui->part_bank = (p >= 8U) ? 1U : 0U;
        if (f >= OS_MAX_PARTS * 2U) {
            eng->parts[p].out_bus = (uint8_t)((eng->parts[p].out_bus + 4 + delta) & 3U);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Mixer bus updated");
        } else if (f >= OS_MAX_PARTS) {
            eng->parts[p].pan = (int8_t)clamp_int((int)eng->parts[p].pan + delta, -64, 63);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Mixer pan updated");
        } else {
            eng->parts[p].level = (uint8_t)clamp_int((int)eng->parts[p].level + delta, 0, 127);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Mixer level updated");
        }
        return;
    }
    if (ui->screen == OS_SCR_PERFORM && eng) {
        os_part_config *pt = &eng->parts[eng->selected_part];
        if (ui->subpage == 0U) {
            uint8_t p = (uint8_t)(f % OS_MAX_PARTS);
            eng->selected_part = p;
            ui->part_bank = (p >= 8U) ? 1U : 0U;
            eng->parts[p].level = (uint8_t)clamp_int((int)eng->parts[p].level + delta, 0, 127);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Part level updated");
        } else if (ui->subpage == 1U) {
            if (f == 0U) pt->midi_ch = (uint8_t)((pt->midi_ch + 16 + delta) % 16);
            else if (f == 1U) pt->pan = (int8_t)clamp_int((int)pt->pan + delta, -64, 63);
            else if (f == 2U) pt->out_bus = (uint8_t)((pt->out_bus + 4 + delta) % 4);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Part setup updated");
        } else if (ui->subpage == 2U) {
            if (f == 6U) pt->transpose = (int8_t)clamp_int((int)pt->transpose + delta, -24, 24);
            else if (f == 7U) pt->vel_curve = (uint8_t)((pt->vel_curve + 3 + delta) % 3);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "MIDI filter updated");
        } else if (ui->subpage == 3U) {
            os_eq_band *eq = &eng->out_eq[ui->eq_bus % OS_MAX_EQ_BUSES];
            if (f == 0U) ui->eq_bus = (uint8_t)((ui->eq_bus + OS_MAX_EQ_BUSES + delta) % OS_MAX_EQ_BUSES);
            else if (f == 1U) eq->low_freq_hz = (uint16_t)clamp_int((int)eq->low_freq_hz + delta * 20, 50, 800);
            else if (f == 2U) eq->low_gain_db = (int8_t)clamp_int((int)eq->low_gain_db + delta, -12, 12);
            else if (f == 3U) eq->high_freq_hz = (uint16_t)clamp_int((int)eq->high_freq_hz + delta * 200, 1000, 12000);
            else if (f == 4U) eq->high_gain_db = (int8_t)clamp_int((int)eq->high_gain_db + delta, -12, 12);
            else if (f == 5U) eq->q_factor = (uint8_t)clamp_int((int)eq->q_factor + delta, 1, 16);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Output EQ updated");
        }
        return;
    }
    if (ui->screen == OS_SCR_PATCH && eng) {
        os_part_config *pt = &eng->parts[eng->selected_part];
        if (ui->subpage == 0U) {
            if (f == 0U) {
                static const uint8_t modes[4] = { S760_TVF_LPF, S760_TVF_BPF, S760_TVF_HPF, S760_TVF_BYPASS };
                int cur = 0;
                for (int i = 0; i < 4; ++i) if (modes[i] == pt->tvf_mode) cur = i;
                pt->tvf_mode = modes[(cur + 4 + delta) % 4];
            } else if (f == 1U) pt->tvf_cutoff = (uint8_t)clamp_int((int)pt->tvf_cutoff + delta, 0, 127);
            else if (f == 2U) pt->tvf_resonance = (uint8_t)clamp_int((int)pt->tvf_resonance + delta, 0, 127);
            else if (f == 3U) pt->tvf_env_depth = (int8_t)clamp_int((int)pt->tvf_env_depth + delta, -63, 63);
            else if (f == 4U) pt->tva_attack = (uint8_t)clamp_int((int)pt->tva_attack + delta, 0, 127);
            else if (f == 5U) pt->tva_release = (uint8_t)clamp_int((int)pt->tva_release + delta, 0, 127);
            else if (f == 6U) {
                /* Roland S-760 Manual 7-21 Factory Templates A..J */
                static uint8_t s_tmpl = 0U;
                static const uint8_t t_mode[10] = { 255,255,255,255,255,255,255,255,0,0 };
                static const uint8_t t_cut[10]  = { 110,100,90,115,120,127,85,105,64,72 };
                static const uint8_t t_res[10]  = { 16,16,24,16,16,16,20,24,40,48 };
                static const uint8_t t_atk[10]  = { 0,0,12,0,0,0,40,15,48,0 };
                static const uint8_t t_rel[10]  = { 8,16,20,12,64,24,40,32,40,40 };
                s_tmpl = (uint8_t)((s_tmpl + 10 + delta) % 10);
                pt->tvf_mode = t_mode[s_tmpl];
                pt->tvf_cutoff = t_cut[s_tmpl];
                pt->tvf_resonance = t_res[s_tmpl];
                pt->tva_attack = t_atk[s_tmpl];
                pt->tva_release = t_rel[s_tmpl];
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Applied Template");
                return;
            }
            copy_str(ui->status_msg, sizeof(ui->status_msg), "TVF/TVA updated");
        } else if (ui->subpage == 1U) {
            if (f == 0U) pt->key_low = (uint8_t)clamp_int((int)pt->key_low + delta, 0, pt->key_high);
            else if (f == 1U) pt->key_high = (uint8_t)clamp_int((int)pt->key_high + delta, pt->key_low, 127);
            else if (f == 2U) pt->key_assign = (uint8_t)((pt->key_assign + 3 + delta) % 3);
            else if (f == 3U) pt->coarse_tune = (int8_t)clamp_int((int)pt->coarse_tune + delta, -24, 24);
            else if (f == 4U) pt->fine_tune = (int8_t)clamp_int((int)pt->fine_tune + delta, -50, 50);
            else if (f == 5U) pt->octave_shift = (int8_t)clamp_int((int)pt->octave_shift + delta, -2, 2);
            else if (f == 6U) pt->tva_decay = (uint8_t)clamp_int((int)pt->tva_decay + delta, 0, 127);
            else if (f == 7U) pt->choke_group = (uint8_t)((pt->choke_group + 17 + delta) % 17);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Patch tune/split OK");
        } else if (ui->subpage == 2U) {
            if (f < 4U) {
                pt->smt_slots[f] = (uint8_t)clamp_int((int)pt->smt_slots[f] + delta, 0, (int)OS_MAX_LOADED_SAMPLES - 1);
                pt->smt_vel_hi[f] = (uint8_t)((f + 1U) * 32U - 1U);
                if (f == 3U) pt->smt_vel_hi[3] = 127U;
            } else if (f == 4U) pt->lfo_waveform = (uint8_t)((pt->lfo_waveform + 8 + delta) % 8);
            else if (f == 5U) pt->lfo_rate = (uint8_t)clamp_int((int)pt->lfo_rate + delta, 1, 127);
            else if (f == 6U) pt->lfo_tvf_depth = (int8_t)clamp_int((int)pt->lfo_tvf_depth + delta, -63, 63);
            else if (f == 7U) ui->audition_note = (uint8_t)clamp_int((int)ui->audition_note + delta, 21, 108);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "SMT/LFO updated");
        } else if (ui->subpage == 3U) {
            if (f == 0U) pt->tva_sustain = (uint8_t)clamp_int((int)pt->tva_sustain + delta, 0, 127);
            else if (f == 1U) pt->tvf_key_follow = (int8_t)clamp_int((int)pt->tvf_key_follow + delta * 5, -100, 100);
            else if (f == 2U) pt->tvf_attack = (uint8_t)clamp_int((int)pt->tvf_attack + delta, 0, 127);
            else if (f == 3U) pt->analog_feel = (uint8_t)clamp_int((int)pt->analog_feel + delta, 0, 127);
            else if (f == 4U) pt->bend_range = (uint8_t)clamp_int((int)pt->bend_range + delta, 0, 12);
            else if (f == 5U) pt->at_target = (uint8_t)((pt->at_target + 5 + delta) % 5);
            else if (f == 6U) pt->lfo_pitch_depth = (int8_t)clamp_int((int)pt->lfo_pitch_depth + delta, -63, 63);
            else if (f == 7U) pt->vel_xfade = (uint8_t)clamp_int((int)pt->vel_xfade + delta, 0, 64);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Env/Mod updated");
        }
        return;
    }
    if (ui->screen == OS_SCR_SAMPLE && st && ui->editor) {
        uint8_t sidx = ui->editor->active_sample;
        if (ui->subpage == 0U && sidx < st->loaded_count && st->loaded[sidx].in_use) {
            os_loaded_sample *ls = &st->loaded[sidx];
            if (f == 6U) {
                ls->root_key = (uint8_t)clamp_int((int)ls->root_key + delta, 21, 108);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Root Key updated");
                return;
            }
            if (f == 7U) {
                ls->loop_mode = (uint8_t)((ls->loop_mode + 7 + delta) % 7);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Loop Mode updated");
                return;
            }
            if (f == 8U) {
                int32_t ns = (int32_t)ls->loop_start + (int32_t)delta * 16L;
                if (ns < 0) ns = 0;
                uint32_t ne = ls->loop_end ? ls->loop_end : ls->frame_count;
                if ((uint32_t)ns < ne) ls->loop_start = (uint32_t)ns;
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Loop Start updated");
                return;
            }
            if (f == 9U) {
                uint32_t cur_e = ls->loop_end ? ls->loop_end : ls->frame_count;
                int32_t ne = (int32_t)cur_e + (int32_t)delta * 16L;
                if (ne > (int32_t)ls->frame_count) ne = (int32_t)ls->frame_count;
                if (ne > (int32_t)ls->loop_start + 16L) ls->loop_end = (uint32_t)ne;
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Loop End updated");
                return;
            }
        } else if (ui->subpage == 1U) {
            if (f == 6U) {
                st->rec_rate_idx = (uint8_t)((st->rec_rate_idx + 5 + delta) % 5);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "REC Rate updated");
                return;
            }
            if (f == 7U) {
                if (delta > 0) {
                    if (!st->rec_stereo) st->rec_stereo = 1U;
                    else { st->rec_stereo = 0U; st->rec_len_idx = (uint8_t)((st->rec_len_idx + 1U) % 4U); }
                } else {
                    st->rec_len_idx = (uint8_t)((st->rec_len_idx + 3U) % 4U);
                }
                copy_str(ui->status_msg, sizeof(ui->status_msg), "REC Mode/Len OK");
                return;
            }
            if (f == 8U) {
                st->rec_thresh_7bit = (uint8_t)clamp_int((int)st->rec_thresh_7bit + delta * 4, 0, 127);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "REC Trig updated");
                return;
            }
        } else if (ui->subpage == 2U && sidx < st->loaded_count && st->loaded[sidx].in_use) {
            os_loaded_sample *ls = &st->loaded[sidx];
            if (f == 6U) {
                ls->is_stereo = ls->is_stereo ? 0U : 1U;
                copy_str(ui->status_msg, sizeof(ui->status_msg), ls->is_stereo ? "Set STEREO" : "Set MONO");
                return;
            }
            if (f == 7U) {
                int32_t ns = (int32_t)ls->sample_start + (int32_t)delta * 16L;
                if (ns < 0) ns = 0;
                if ((uint32_t)ns < ls->frame_count) ls->sample_start = (uint32_t)ns;
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Start Trim updated");
                return;
            }
            if (f == 8U) {
                static const char k_abc[39] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_ ";
                uint8_t pos = ui->rename_pos % 12U;
                unsigned len = 0; while (ls->name[len] && len < 12U) ++len;
                while (len <= pos) { ls->name[len++] = ' '; ls->name[len] = '\0'; }
                int cur = 0;
                for (int i = 0; i < 39; ++i) if (k_abc[i] == ls->name[pos]) { cur = i; break; }
                ls->name[pos] = k_abc[(cur + 39 + delta) % 39];
                copy_str(ui->status_msg, sizeof(ui->status_msg), ls->name);
                return;
            }
        }
    }
    if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 2U && f == 4U && eng && st && ui->editor) {
        uint8_t sidx = ui->editor->active_sample;
        if (sidx < st->loaded_count && st->loaded[sidx].in_use) {
            os_loaded_sample *ls = &st->loaded[sidx];
            int32_t ns = (int32_t)ls->loop_start + (int32_t)delta * 8L;
            if (ns < 0) ns = 0;
            uint32_t ne = ls->loop_end ? ls->loop_end : ls->frame_count;
            if ((uint32_t)ns + 4U < ne) {
                (void)os_engine_scrub_loop(eng, st, sidx, (uint32_t)ns, ne);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Loop scrubbed live");
            }
        }
        return;
    }
    if (ui->screen == OS_SCR_SYSTEM && eng) {
        if (ui->subpage == 0U) {
            if (f == 0U) { ui->theme = (uint8_t)((ui->theme + 1U) % OS_THEME_COUNT); }
            else if (f == 1U) { eng->learn_armed = eng->learn_armed ? 0U : 1U; }
            else if (f == 2U) eng->master_tune_tenths_hz = (uint16_t)clamp_int((int)eng->master_tune_tenths_hz + delta, 4153, 4662);
            else if (f == 3U) eng->master_out_level = (uint8_t)clamp_int((int)eng->master_out_level + delta, 0, 127);
            else if (f == 4U) eng->input_preamp_gain = (uint8_t)clamp_int((int)eng->input_preamp_gain + delta, 0, 127);
            else if (f == 5U) eng->control_ch = (uint8_t)((eng->control_ch + 16 + delta) % 16);
            else if (f == 6U) eng->sysex_device_id = (uint8_t)clamp_int((int)eng->sysex_device_id + delta, 17, 32);
            else if (f == 7U) eng->lcd_contrast = (uint8_t)clamp_int((int)eng->lcd_contrast + delta, 0, 15);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "System cfg updated");
        } else if (ui->subpage == 1U && f == 0U) {
            ui->mark_slot = (uint8_t)((ui->mark_slot + OS_MARK_SLOTS + delta) % OS_MARK_SLOTS);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Mark slot selected");
        } else if (ui->subpage == 2U) {
            if (f == 0U) eng->master_freq_idx = (uint8_t)((eng->master_freq_idx + 3 + delta) % 3);
            else if (f == 1U) eng->digital_booster = (uint8_t)clamp_int((int)eng->digital_booster + delta, 0, 3);
            else if (f == 2U) eng->init_drive = (uint8_t)((eng->init_drive + 6 + delta) % 6);
            else if (f == 3U) eng->preview_chord = eng->preview_chord ? 0U : 1U;
            else if (f == 4U) eng->output_focus = eng->output_focus ? 0U : 1U;
            else if (f == 5U) eng->midi_thru_en = eng->midi_thru_en ? 0U : 1U;
            copy_str(ui->status_msg, sizeof(ui->status_msg), "HW Sys cfg updated");
        }
    }
}

static OS_NOINLINE void handle_confirm_action(os_ui_state *ui, os_gfx_ctx *gfx) {
    os_engine_ctx *eng = ui->engine;
    os_storage_ctx *st = ui->storage;
    os_editor_ctx *ed = ui->editor;
    uint16_t f = ui->focus_idx;

    if (ui->screen == OS_SCR_SYSTEM) {
        if (ui->subpage == 0U) {
            if (f == 0U) {
                ui->theme = (uint8_t)((ui->theme + 1U) % OS_THEME_COUNT);
                gfx->bg_color = os_ui_palette(ui->theme)->bg;
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         ui->theme == OS_THEME_DARK ? "Theme: Dark" : "Theme: Light");
                os_gfx_invalidate_all(gfx);
            } else if (f == 1U && eng) {
                os_engine_start_cc_learn(eng, OS_CC_TGT_CUTOFF);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "CC Learn: Move CC");
            } else if (f == 8U && ui->on_sys_eeprom) {
                int r = ui->on_sys_eeprom(ui->sys_eeprom_user, 1U);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Saved to EEPROM!" : "EEPROM save fail");
            } else if (f == 9U && ui->on_sys_eeprom) {
                int r = ui->on_sys_eeprom(ui->sys_eeprom_user, 0U);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Loaded EEPROM!" : "No saved settings");
            } else {
                adjust_focused_param(ui, 1);
            }
        } else if (ui->subpage == 1U) {
            if (f == 0U && ed) {
                (void)os_editor_mark(ed, ui->mark_slot, ui->screen, ui->focus_idx,
                                     eng ? eng->selected_part : 0U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Bookmark Marked");
            } else if (f == 1U && ed) {
                uint8_t js = ui->screen, jp = 0U;
                uint16_t jf = 0U;
                if (os_editor_jump(ed, ui->mark_slot, &js, &jf, &jp) == S760_OK) {
                    ui->screen = js; ui->subpage = 0U; ui->focus_idx = jf;
                    if (eng && jp < OS_MAX_PARTS) eng->selected_part = jp;
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Jumped to Mark");
                    os_gfx_invalidate_all(gfx);
                } else {
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Mark slot empty");
                }
            } else if (f == 2U && eng) {
                os_engine_init_performance(eng);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Perf Initialized");
            } else if (f == 3U && st) {
                (void)os_editor_defrag_wave_ram(st);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Wave RAM Defragged");
            } else if (f == 4U && st) {
                (void)os_storage_format_roland(st, "S760 NEXT VOL   ");
                copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
            } else if (f == 5U && st) {
                st->write_protect = st->write_protect ? 0U : 1U;
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         st->write_protect ? "Write Protect: ON" : "Write Protect: OFF");
            } else if (f == 6U && st && st->loaded_count > 0U) {
                (void)os_storage_delete_loaded(st, (uint8_t)(st->loaded_count - 1U));
                copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
            } else if (f == 7U && ed) {
                (void)os_editor_run_service_diag(ed, st, eng);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Service Diag: OK");
            } else if (f == 8U && eng && ui->on_midi_tx) {
                int r = os_engine_send_sysex_dump(eng, ui->on_midi_tx, ui->midi_tx_user);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Sent SysEx Dump!" : "SysEx TX fail");
            }
        } else if (ui->subpage == 2U) {
            if (f == 6U && st && eng) {
                const os_part_config *pt = &eng->parts[eng->selected_part];
                (void)os_storage_save_roland_partial(st, 0U, pt->coarse_tune, pt->tvf_mode,
                                                     pt->tvf_cutoff, pt->tvf_resonance, pt->tvf_env_depth);
                copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
            } else if (f == 7U && st && st->roland_fs.sample_count > 0U) {
                (void)os_storage_delete_roland_sample(st, (uint16_t)(st->roland_fs.sample_count - 1U));
                copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
            } else {
                adjust_focused_param(ui, 1);
            }
        }
    } else if (ui->screen == OS_SCR_SAMPLE && ed && st) {
        if (f == 8U && ui->subpage == 2U) {
            ui->rename_pos = (uint8_t)((ui->rename_pos + 1U) % 12U);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Rename cursor +1");
            return;
        }
        if (f >= 6U) {
            adjust_focused_param(ui, 1);
            return;
        }
        uint8_t act = (uint8_t)f;
        uint8_t sidx = ed->active_sample;
        if (ui->subpage == 0U) {
            if (act == 0U) {
                (void)os_editor_snap_zero_crossing(ed, st, sidx);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Loop zero-snapped");
            } else if (act == 1U) {
                (void)os_editor_auto_slice(ed, st, sidx);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Auto-sliced OK");
            } else if (act == 2U) {
                (void)os_editor_normalize(ed, st, sidx);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Normalized peak");
            } else if (act == 3U) {
                if (os_storage_record_sample(st, "REC_TAKE", 0U) == S760_OK) {
                    uint8_t nidx = (uint8_t)(st->loaded_count - 1U);
                    if (eng) eng->parts[eng->selected_part].sample_slot = nidx;
                    (void)os_editor_build_waveform(ed, st, nidx);
                    (void)os_editor_auto_slice(ed, st, nidx);
                    ui->ram_used_kb = (uint16_t)((st->next_wave_word - OS_WAVE_USER_BASE) >> 9);
                }
                copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
            } else if (act == 4U) {
                if (st->mounted_fs == OS_FS_FAT16) {
                    (void)os_storage_save_wav(st, sidx);
                } else {
                    (void)os_storage_save_roland_sample(st, sidx, st->roland_fs.sample_count);
                }
                copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
            } else {
                (void)os_editor_undo(ed, st, sidx);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Undo applied");
            }
        } else if (ui->subpage == 1U) {
            if (act == 0U) {
                (void)os_editor_crossfade_loop(ed, st, sidx, 32U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Crossfade loop OK");
            } else if (act == 1U) {
                (void)os_editor_auto_trim(ed, st, sidx, 256U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Auto-trimmed OK");
            } else if (act == 2U) {
                (void)os_editor_bit_reduce(ed, st, sidx, 8U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Bit-reduced 8-bit");
            } else if (act == 3U) {
                (void)os_editor_rate_convert(ed, st, sidx, 2U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Rate converted /2");
            } else if (act == 4U) {
                (void)os_editor_time_stretch(ed, st, sidx, 125U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Time stretched 125");
            } else {
                (void)os_editor_compress(ed, st, sidx, 10000U, 4U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Compressed 4:1");
            }
        } else {
            if (act == 0U && sidx < st->loaded_count && st->loaded[sidx].frame_count > 32U) {
                (void)os_editor_splice_cut(ed, st, sidx, 0U, 16U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Spliced cut 16f");
            } else if (act == 1U && sidx < st->loaded_count && st->loaded[sidx].frame_count > 16U) {
                (void)os_editor_splice_erase(ed, st, sidx, 0U, 16U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Erased 16 frames");
            } else if (act == 2U) {
                (void)os_editor_reverse(ed, st, sidx);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Sample reversed");
            } else if (act == 3U && st->loaded_count >= 2U) {
                (void)os_editor_mix(ed, st, sidx, (uint8_t)((sidx + 1U) % st->loaded_count));
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Mixed 2 samples");
            } else if (act == 4U) {
                adjust_focused_param(ui, 1);
            } else {
                (void)os_editor_defrag_wave_ram(st);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Wave RAM Defragged");
            }
        }
    } else if (ui->screen == OS_SCR_PERFORM && eng) {
        os_part_config *pt = &eng->parts[eng->selected_part];
        if (ui->subpage == 0U) {
            uint8_t p = (uint8_t)(f % OS_MAX_PARTS);
            eng->selected_part = p;
            eng->parts[p].mute = eng->parts[p].mute ? 0U : 1U;
            copy_str(ui->status_msg, sizeof(ui->status_msg),
                     eng->parts[p].mute ? "Part Muted" : "Part Unmuted");
        } else if (ui->subpage == 1U) {
            if (f == 3U) { pt->solo = pt->solo ? 0U : 1U; copy_str(ui->status_msg, sizeof(ui->status_msg), pt->solo ? "Part Soloed" : "Part Unsoloed"); }
            else if (f == 4U) { os_engine_init_performance(eng); copy_str(ui->status_msg, sizeof(ui->status_msg), "Perf Initialized"); }
            else if (f == 5U) { os_engine_delete_part(eng, eng->selected_part); copy_str(ui->status_msg, sizeof(ui->status_msg), "Part Deleted"); }
            else if (f == 6U && ed) { os_editor_save_setlist(ed, 0U, "SLOT1", eng); copy_str(ui->status_msg, sizeof(ui->status_msg), "Setlist 1 Saved"); }
            else if (f == 7U && ed) { os_editor_recall_setlist(ed, 0U, eng); copy_str(ui->status_msg, sizeof(ui->status_msg), "Setlist 1 Loaded"); }
            else adjust_focused_param(ui, 1);
        } else if (ui->subpage == 2U) {
            if (f < 6U) {
                pt->rx_flags ^= (uint8_t)(1U << f);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "MIDI RX toggled");
            } else {
                adjust_focused_param(ui, 1);
            }
        } else if (ui->subpage == 3U) {
            if (f == 6U) {
                os_eq_band *eq = &eng->out_eq[ui->eq_bus % OS_MAX_EQ_BUSES];
                eq->bypass = eq->bypass ? 0U : 1U;
                copy_str(ui->status_msg, sizeof(ui->status_msg), eq->bypass ? "EQ Bypassed" : "EQ Active");
            } else {
                adjust_focused_param(ui, 1);
            }
        }
    } else if (ui->screen == OS_SCR_PATCH && eng) {
        if (ui->subpage == 2U && f == 7U) {
            uint8_t ch = eng->parts[eng->selected_part].midi_ch & 0x0FU;
            uint8_t notes[3] = { ui->audition_note, (uint8_t)(ui->audition_note + 4U), (uint8_t)(ui->audition_note + 7U) };
            uint8_t cnt = eng->preview_chord ? 3U : 1U;
            for (uint8_t ni = 0U; ni < cnt; ++ni) {
                if (notes[ni] > 127U) break;
                os_engine_feed_midi_byte(eng, (uint8_t)(0x90U | ch), st);
                os_engine_feed_midi_byte(eng, notes[ni], st);
                os_engine_feed_midi_byte(eng, 100U, st);
            }
            copy_str(ui->status_msg, sizeof(ui->status_msg), eng->preview_chord ? "Chord Preview Sent" : "Audition Note Sent");
        } else {
            adjust_focused_param(ui, 1);
        }
    } else if (ui->screen == OS_SCR_MIXER && eng) {
        uint8_t p = (uint8_t)(f % OS_MAX_PARTS);
        eng->parts[p].mute = eng->parts[p].mute ? 0U : 1U;
        copy_str(ui->status_msg, sizeof(ui->status_msg),
                 eng->parts[p].mute ? "Part Muted" : "Part Unmuted");
    } else {
        copy_str(ui->status_msg, sizeof(ui->status_msg), "Selected item");
    }
}

void os_ui_handle_input(os_ui_state *ui, const os_input_event *ev,
                        os_gfx_ctx *gfx, os_lcd_ctx *lcd) {
    if (!ui || !ev || !gfx) return;

    uint16_t h = gfx->height;
    uint16_t work_y = 18U;
    uint16_t work_h = (h > 38U) ? (uint16_t)(h - 38U) : 100U;

    /* Pointer (Mouse / GB-6) spatial hit-testing on the 40x25 hardware text grid:
     * col = cursor_x >> 3 (0..39), row = cursor_y >> 3 (0..24).
     * - Top/bottom bars, Quick-Jump, Browser pills/rows: direct click actions
     * - Parameter screens: classic Roland S-760 Left-click = -1, Right-click = +1 */
    os_input_event local_ev = *ev;
    if (local_ev.actions & (OS_ACT_PTR_CLICK | OS_ACT_PTR_RCLICK)) {
        uint8_t is_rclick = (local_ev.actions & OS_ACT_PTR_RCLICK) ? 1U : 0U;
        uint8_t col = (uint8_t)((local_ev.cursor_x < 0 ? 0 : local_ev.cursor_x) >> 3);
        uint8_t row = (uint8_t)((local_ev.cursor_y < 0 ? 0 : local_ev.cursor_y) >> 3);
        local_ev.actions &= (uint16_t)(~(OS_ACT_CONFIRM | OS_ACT_CANCEL | OS_ACT_PTR_CLICK | OS_ACT_PTR_RCLICK));

        if (is_rclick) {
            if (!ui->jump_open && ui->screen == OS_SCR_PERFORM && ui->subpage == 0U && ui->engine &&
                row >= 6U && row <= 17U) {
                uint8_t p = (uint8_t)((row - 6U) >> 1);
                if (p < 6U) {
                    os_part_config *rp = &ui->engine->parts[p];
                    ui->focus_idx = p;
                    ui->engine->selected_part = p;
                    if (col >= 34U) {
                        rp->midi_ch = (uint8_t)((rp->midi_ch + 1U) % 16U);
                        copy_str(ui->status_msg, sizeof(ui->status_msg), "MIDI Ch +1");
                    } else if (col >= 29U) {
                        rp->mute = rp->mute ? 0U : 1U;
                        copy_str(ui->status_msg, sizeof(ui->status_msg), rp->mute ? "Part Muted" : "Part Active");
                    } else {
                        rp->level = (uint8_t)clamp_int((int)rp->level + 4, 0, 127);
                        copy_str(ui->status_msg, sizeof(ui->status_msg), "Part level +");
                    }
                    os_ui_sync_lcd(ui, lcd);
                    return;
                }
            }
            if (!ui->jump_open && ui->screen == OS_SCR_PATCH && ui->engine && row == 3U) {
                if (col >= 1U && col < 6U) {
                    ui->engine->selected_part = (uint8_t)((ui->engine->selected_part + 1U) % OS_MAX_PARTS);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Selected next Part");
                    os_ui_sync_lcd(ui, lcd);
                    return;
                } else if (col >= 6U && col < 25U && ui->storage && ui->storage->loaded_count > 0U) {
                    os_part_config *pt = &ui->engine->parts[ui->engine->selected_part];
                    pt->sample_slot = (uint8_t)((pt->sample_slot + 1U) % ui->storage->loaded_count);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->loaded[pt->sample_slot].name);
                    os_ui_sync_lcd(ui, lcd);
                    return;
                }
            }
            if (!ui->jump_open && ui->screen != OS_SCR_BROWSER && row >= 2U && row < 23U) {
                if (ui->screen == OS_SCR_PATCH && ui->subpage == 0U && row >= 16U && row <= 19U && col >= 2U) {
                    uint8_t t = (uint8_t)((col - 2U) / 6U);
                    if (t < 6U) ui->focus_idx = t;
                } else if (ui->screen == OS_SCR_MIXER && col >= 6U && col < 38U) {
                    uint8_t ch = (uint8_t)((col - 6U) / 4U);
                    if (ch < OS_MAX_PARTS) {
                        ui->focus_idx = (row >= 11U && row <= 13U) ? (uint16_t)(OS_MAX_PARTS + ch) : ch;
                    }
                } else if (ui->screen == OS_SCR_SYSTEM && ui->subpage == 1U && row == 22U &&
                   col >= 2U && col <= 15U && ui->engine && ui->on_midi_tx) {
            int r = os_engine_send_sysex_dump(ui->engine, ui->on_midi_tx, ui->midi_tx_user);
            copy_str(ui->status_msg, sizeof(ui->status_msg),
                     r == S760_OK ? "Sent SysEx Dump!" : "SysEx TX fail");
            os_ui_sync_lcd(ui, lcd);
            return;
        } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 1U && row == 22U && col >= 2U && col <= 14U) {
            ui->focus_idx = 8U;
            local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
        } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 2U && row == 22U && col >= 2U && col <= 24U) {
            ui->focus_idx = 8U;
            if (col <= 9U) local_ev.actions |= OS_ACT_CONFIRM;
            else local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
        } else if (ui->screen == OS_SCR_SYSTEM && ui->subpage == 0U && row == 22U && ui->on_sys_eeprom) {
            if (col >= 2U && col <= 15U) {
                int r = ui->on_sys_eeprom(ui->sys_eeprom_user, 1U);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Saved to EEPROM!" : "EEPROM save fail");
                os_ui_sync_lcd(ui, lcd);
                return;
            } else if (col >= 17U && col <= 25U) {
                int r = ui->on_sys_eeprom(ui->sys_eeprom_user, 0U);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Loaded EEPROM!" : "No saved settings");
                os_ui_sync_lcd(ui, lcd);
                return;
            }
        } else if (row >= 6U && row <= 20U &&
                           ((ui->screen == OS_SCR_PERFORM && ui->subpage > 0U) ||
                            (ui->screen == OS_SCR_PATCH && ui->subpage > 0U) ||
                            ui->screen == OS_SCR_SYSTEM)) {
                    uint8_t r = (uint8_t)((row - 6U) >> 1);
                    if ((int)r <= current_max_focus(ui)) ui->focus_idx = r;
                }
                local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
            } else {
                local_ev.actions |= OS_ACT_CANCEL;
            }
        } else if (ui->jump_open) {
            if (col >= 6U && col <= 33U && row >= 6U && row <= 18U) {
                if (row >= 9U && row <= 17U) {
                    uint8_t r = (uint8_t)((row - 9U) / 3U);
                    uint8_t c = (col >= 20U) ? 1U : 0U;
                    uint8_t idx = (uint8_t)(r * 2U + c);
                    if (r < 3U && idx < OS_SCR_COUNT) {
                        ui->jump_sel = idx;
                        local_ev.actions |= OS_ACT_CONFIRM;
                    }
                }
            } else {
                local_ev.actions |= OS_ACT_CANCEL;
            }
        } else if (row <= 1U) {
            if (col < 20U) {
                local_ev.actions |= OS_ACT_JUMP;
            } else if (col >= 30U) {
                ui->screen = OS_SCR_SYSTEM;
                ui->subpage = 0U;
                ui->focus_idx = 0U;
                os_gfx_invalidate_all(gfx);
                os_ui_sync_lcd(ui, lcd);
                return;
            }
        } else if (row >= 23U) {
            /* Bottom softkeys: OK (0..5), BACK (6..10), AUD/PAGE/SOLO (11..15), JUMP (16..20) */
            if (col <= 5U) local_ev.actions |= OS_ACT_CONFIRM;
            else if (col <= 10U) local_ev.actions |= OS_ACT_CANCEL;
            else if (col <= 15U) local_ev.actions |= OS_ACT_AUDITION;
            else if (col <= 20U) local_ev.actions |= OS_ACT_JUMP;
        } else if (ui->screen == OS_SCR_BROWSER && ui->storage) {
            if (row == 3U && col >= 1U && col < 25U) {
                uint8_t d = (uint8_t)((col - 1U) / 4U);
                if (d < OS_DEV_COUNT) {
                    ui_notify_busy(ui, " >>> SCANNING DEVICE... <<< ");
                    (void)os_storage_select_device(ui->storage, d);
                    ui->focus_idx = 0U;
                    copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->summary);
                    os_ui_sync_lcd(ui, lcd);
                    return;
                }
            } else if (row >= 6U && row <= 17U && ui->storage->window_count > 0U) {
                uint8_t r = (uint8_t)((row - 6U) >> 1);
                if (r < ui->storage->window_count) {
                    ui->focus_idx = (uint16_t)(ui->storage->window_start + r);
                    local_ev.actions |= OS_ACT_CONFIRM;
                }
            } else if (row >= 20U && row <= 22U && ui->storage->item_count > 6U && col >= 26U) {
                uint16_t ws = ui->storage->window_start;
                if (col < 33U) {
                    ws = (ws >= 6U) ? (uint16_t)(ws - 6U) : 0U;
                } else {
                    uint16_t max_ws = (uint16_t)(ui->storage->item_count - 6U);
                    ws = (uint16_t)(ws + 6U);
                    if (ws > max_ws) ws = max_ws;
                }
                os_storage_load_window(ui->storage, ws);
                ui->focus_idx = ws;
                os_ui_sync_lcd(ui, lcd);
                return;
            }
        } else if (ui->screen == OS_SCR_PERFORM && ui->subpage == 0U && row == 3U && col >= 29U) {
            ui->part_bank = ui->part_bank ? 0U : 1U;
            if (ui->engine) ui->engine->selected_part = (uint8_t)(ui->part_bank * 8U);
            ui->focus_idx = (uint16_t)(ui->part_bank * 8U);
            copy_str(ui->status_msg, sizeof(ui->status_msg), ui->part_bank ? "Parts 9-16" : "Parts 1-8");
            os_ui_sync_lcd(ui, lcd);
            return;
        } else if (ui->screen == OS_SCR_PERFORM && ui->subpage == 0U && ui->engine &&
                   row >= 6U && row <= 17U) {
            uint8_t p = (uint8_t)((row - 6U) >> 1);
            if (p < 6U) {
                uint8_t pidx = (uint8_t)((ui->part_bank & 1U) * 8U + p);
                os_part_config *rp = &ui->engine->parts[pidx];
                ui->focus_idx = pidx;
                ui->engine->selected_part = pidx;
                if (col >= 29U && col < 34U) {
                    rp->mute = rp->mute ? 0U : 1U;
                    copy_str(ui->status_msg, sizeof(ui->status_msg), rp->mute ? "Part Muted" : "Part Active");
                } else if (col >= 34U) {
                    rp->midi_ch = (uint8_t)((rp->midi_ch + 15U) % 16U);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "MIDI Ch -1");
                } else if (col >= 12U && col < 29U) {
                    rp->level = (uint8_t)clamp_int((int)rp->level - 1, 0, 127);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Part level -");
                } else if (col < 12U && ui->storage && ui->storage->loaded_count > 0U) {
                    rp->sample_slot = (uint8_t)((rp->sample_slot + 1U) % ui->storage->loaded_count);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->loaded[rp->sample_slot].name);
                }
                os_ui_sync_lcd(ui, lcd);
                return;
            }
        } else if (ui->screen == OS_SCR_PATCH && ui->engine && row == 3U) {
            if (col >= 1U && col < 6U) {
                ui->engine->selected_part = (uint8_t)((ui->engine->selected_part + 1U) % OS_MAX_PARTS);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Selected next Part");
                os_ui_sync_lcd(ui, lcd);
                return;
            } else if (col >= 6U && col < 25U && ui->storage && ui->storage->loaded_count > 0U) {
                os_part_config *pt = &ui->engine->parts[ui->engine->selected_part];
                pt->sample_slot = (uint8_t)((pt->sample_slot + 1U) % ui->storage->loaded_count);
                copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->loaded[pt->sample_slot].name);
                os_ui_sync_lcd(ui, lcd);
                return;
            }
        } else if (ui->screen == OS_SCR_PATCH && ui->subpage == 0U && row == 20U && col >= 23U && col <= 34U) {
            ui->focus_idx = 6U;
            local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
        } else if (ui->screen == OS_SCR_PATCH && ui->subpage == 0U && row >= 16U && row <= 19U && col >= 2U) {
            uint8_t t = (uint8_t)((col - 2U) / 6U);
            if (t < 6U) ui->focus_idx = t;
            local_ev.value_delta = (int16_t)(local_ev.value_delta - 1);
        } else if (ui->screen == OS_SCR_SAMPLE && row == 3U && col >= 1U && col < 25U &&
                   ui->editor && ui->storage && ui->storage->loaded_count > 0U) {
            ui->editor->active_sample = (uint8_t)((ui->editor->active_sample + 1U) % ui->storage->loaded_count);
            (void)os_editor_build_waveform(ui->editor, ui->storage, ui->editor->active_sample);
            copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->loaded[ui->editor->active_sample].name);
            os_ui_sync_lcd(ui, lcd);
            return;
        } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 0U && row == 19U && col >= 2U && col < 38U) {
            ui->focus_idx = (col < 10U) ? 6U : ((col < 21U) ? 7U : ((col < 29U) ? 8U : 9U));
            local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
        } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 0U && row >= 16U && row <= 17U && col >= 2U) {
            uint8_t a = (uint8_t)((col - 2U) / 6U);
            if (a < 6U) { ui->focus_idx = a; local_ev.actions |= OS_ACT_CONFIRM; }
        } else if (ui->screen == OS_SCR_MIXER && row == 3U && col >= 29U) {
            ui->part_bank = ui->part_bank ? 0U : 1U;
            if (ui->engine) ui->engine->selected_part = (uint8_t)(ui->part_bank * 8U);
            ui->focus_idx = (uint16_t)(ui->part_bank * 8U);
            copy_str(ui->status_msg, sizeof(ui->status_msg), ui->part_bank ? "Mixer Bank 9-16" : "Mixer Bank 1-8");
            os_ui_sync_lcd(ui, lcd);
            return;
        } else if (ui->screen == OS_SCR_MIXER && col >= 6U && col < 38U) {
            uint8_t ch = (uint8_t)((col - 6U) / 4U);
            uint8_t pidx = (uint8_t)((ui->part_bank & 1U) * 8U + ch);
            if (ch < 8U && pidx < OS_MAX_PARTS && ui->engine) {
                ui->engine->selected_part = pidx;
                if (row >= 17U && row <= 19U) {
                    ui->focus_idx = pidx;
                    local_ev.actions |= OS_ACT_CONFIRM; /* Toggle Mute */
                } else if (row >= 14U && row <= 16U) {
                    ui->focus_idx = pidx;
                    ui->engine->parts[pidx].out_bus = (uint8_t)((ui->engine->parts[pidx].out_bus + 1U) & 3U);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Output Bus updated");
                    os_ui_sync_lcd(ui, lcd);
                    return;
                } else if (row >= 11U && row <= 13U) {
                    ui->focus_idx = (uint16_t)(OS_MAX_PARTS + pidx); /* PAN */
                    local_ev.value_delta = (int16_t)(local_ev.value_delta - 1);
                } else {
                    ui->focus_idx = pidx; /* LEVEL */
                    local_ev.value_delta = (int16_t)(local_ev.value_delta - 1);
                }
            }
        } else if (ui->screen == OS_SCR_SYSTEM && ui->subpage == 1U && row == 22U &&
                   col >= 2U && col <= 15U && ui->engine && ui->on_midi_tx) {
            int r = os_engine_send_sysex_dump(ui->engine, ui->on_midi_tx, ui->midi_tx_user);
            copy_str(ui->status_msg, sizeof(ui->status_msg),
                     r == S760_OK ? "Sent SysEx Dump!" : "SysEx TX fail");
            os_ui_sync_lcd(ui, lcd);
            return;
        } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 1U && row == 22U && col >= 2U && col <= 14U) {
            ui->focus_idx = 8U;
            local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
        } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 2U && row == 22U && col >= 2U && col <= 24U) {
            ui->focus_idx = 8U;
            if (col <= 9U) local_ev.actions |= OS_ACT_CONFIRM;
            else local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
        } else if (ui->screen == OS_SCR_SYSTEM && ui->subpage == 0U && row == 22U && ui->on_sys_eeprom) {
            if (col >= 2U && col <= 15U) {
                int r = ui->on_sys_eeprom(ui->sys_eeprom_user, 1U);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Saved to EEPROM!" : "EEPROM save fail");
                os_ui_sync_lcd(ui, lcd);
                return;
            } else if (col >= 17U && col <= 25U) {
                int r = ui->on_sys_eeprom(ui->sys_eeprom_user, 0U);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Loaded EEPROM!" : "No saved settings");
                os_ui_sync_lcd(ui, lcd);
                return;
            }
        } else if (row >= 6U && row <= 20U &&
                   ((ui->screen == OS_SCR_PERFORM && ui->subpage > 0U) ||
                    (ui->screen == OS_SCR_PATCH && ui->subpage > 0U) ||
                    ui->screen == OS_SCR_SAMPLE || ui->screen == OS_SCR_SYSTEM)) {
            uint8_t r = (uint8_t)((row - 6U) >> 1);
            if ((int)r <= current_max_focus(ui)) {
                ui->focus_idx = r;
                if ((ui->screen == OS_SCR_SAMPLE && r < 6U) || (ui->screen == OS_SCR_SYSTEM && ui->subpage == 1U)) {
                    local_ev.actions |= OS_ACT_CONFIRM;
                } else {
                    local_ev.value_delta = (int16_t)(local_ev.value_delta + (ui->screen == OS_SCR_SAMPLE ? 1 : -1));
                }
            }
        } else {
            local_ev.value_delta = (int16_t)(local_ev.value_delta - 1);
        }
        ev = &local_ev;
        if (ev->actions == 0 && ev->value_delta == 0) return;
    }

    /* Global MIDI Panic (Shift+F2) */
    if (ev->actions & OS_ACT_PANIC) {
        if (ui->engine) os_engine_panic(ui->engine);
        ui->active_voices = 0;
        copy_str(ui->status_msg, sizeof(ui->status_msg), "MIDI Panic: All Off");
        os_gfx_invalidate(gfx, 0, 0, OS_GFX_WIDTH, 18U);
        os_gfx_invalidate(gfx, 0, (uint16_t)(h - 20U), OS_GFX_WIDTH, 20U);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    /* Hidden Service / Diagnostic Self-Test (Shift+MODE) */
    if (ev->actions & OS_ACT_SERVICE) {
        if (ui->editor) {
            (void)os_editor_run_service_diag(ui->editor, ui->storage, ui->engine);
        }
        ui->screen = OS_SCR_SYSTEM;
        ui->subpage = 0U;
        copy_str(ui->status_msg, sizeof(ui->status_msg), "Service Diag: OK");
        os_gfx_invalidate_all(gfx);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    /* Patch Quick-Sampling Shortcut (Shift+F1) */
    if (ev->actions & OS_ACT_QUICK_SAMP) {
        ui->screen = OS_SCR_SAMPLE;
        ui->subpage = 0U;
        ui->focus_idx = 3U; /* REC */
        if (ui->storage && os_storage_record_sample(ui->storage, "QSAMP", 256U) == S760_OK) {
            uint8_t nidx = (uint8_t)(ui->storage->loaded_count - 1U);
            if (ui->engine) {
                ui->engine->parts[ui->engine->selected_part].sample_slot = nidx;
            }
            if (ui->editor) {
                (void)os_editor_build_waveform(ui->editor, ui->storage, nidx);
                (void)os_editor_auto_slice(ui->editor, ui->storage, nidx);
            }
            ui->ram_used_kb = (uint16_t)((ui->storage->next_wave_word - OS_WAVE_USER_BASE) >> 9);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Quick-Sample OK");
        } else {
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Quick-Sample Ready");
        }
        os_gfx_invalidate_all(gfx);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    /* Global Theme Toggle (Shift+F3) */
    if (ev->actions & OS_ACT_THEME) {
        ui->theme = (uint8_t)((ui->theme + 1U) % OS_THEME_COUNT);
        gfx->bg_color = os_ui_palette(ui->theme)->bg;
        copy_str(ui->status_msg, sizeof(ui->status_msg),
                 ui->theme == OS_THEME_DARK ? "Theme: Dark" : "Theme: Light");
        os_gfx_invalidate_all(gfx);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    /* Quick-Jump Overlay toggle */
    if (ev->actions & OS_ACT_JUMP) {
        ui->jump_open = ui->jump_open ? 0U : 1U;
        ui->jump_sel = ui->screen;
        os_gfx_invalidate(gfx, 44U, 34U, 232U, 126U);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    if (ui->jump_open) {
        int delta = ev->value_delta;
        if (ev->actions & (OS_ACT_DOWN | OS_ACT_RIGHT)) delta += 1;
        if (ev->actions & (OS_ACT_UP | OS_ACT_LEFT)) delta -= 1;
        if (delta != 0) {
            int next = (int)ui->jump_sel + delta;
            while (next < 0) next += OS_SCR_COUNT;
            ui->jump_sel = (uint8_t)(next % OS_SCR_COUNT);
            os_gfx_invalidate(gfx, 44U, 62U, 232U, 86U);
        }
        if (ev->actions & OS_ACT_CONFIRM) {
            ui->screen = ui->jump_sel;
            ui->subpage = 0U;
            ui->jump_open = 0;
            ui->focus_idx = 0;
            os_gfx_invalidate_all(gfx);
            os_ui_sync_lcd(ui, lcd);
        } else if (ev->actions & OS_ACT_CANCEL) {
            ui->jump_open = 0;
            os_gfx_invalidate(gfx, 44U, 34U, 232U, 126U);
            os_ui_sync_lcd(ui, lcd);
        }
        return;
    }

    /* Value Dial / Left(-1) / Right(+1) / Drag edits focused parameter on parameter screens */
    if (ev->value_delta != 0 && ui->screen != OS_SCR_BROWSER) {
        adjust_focused_param(ui, ev->value_delta);
        if (ui->screen == OS_SCR_MIXER) {
            uint8_t ch = (uint8_t)(ui->focus_idx % OS_MAX_PARTS);
            os_gfx_invalidate(gfx, (uint16_t)(16U + ch * 36U), 52U, 24U, 84U);
        } else if ((ui->screen == OS_SCR_PERFORM && ui->subpage > 0U) ||
                   (ui->screen == OS_SCR_PATCH && ui->subpage > 0U) ||
                   ui->screen == OS_SCR_SYSTEM) {
            os_gfx_invalidate(gfx, 8U, (uint16_t)(48U + ui->focus_idx * 15U), 304U, 13U);
        } else if (ui->screen == OS_SCR_PERFORM && ui->subpage == 0U) {
            uint8_t p = (uint8_t)(ui->focus_idx % OS_MAX_PARTS);
            if (p < 6U) os_gfx_invalidate(gfx, 8U, (uint16_t)(48U + p * 19U), 304U, 15U);
        } else {
            os_gfx_invalidate(gfx, 0, work_y, OS_GFX_WIDTH, work_h);
        }
        os_gfx_invalidate(gfx, 184U, (uint16_t)(h - 15U), 136U, 9U);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    /* Focus navigation (UP / DOWN, or Value Dial on Browser) */
    int max_focus = current_max_focus(ui);
    int step = (ui->screen == OS_SCR_BROWSER) ? ev->value_delta : 0;
    if (ev->actions & OS_ACT_DOWN) step += 1;
    if (ev->actions & OS_ACT_UP) step -= 1;
    if (step != 0) {
        int next = (int)ui->focus_idx + step;
        if (next < 0) next = max_focus;
        if (next > max_focus) next = 0;
        uint16_t old_focus = ui->focus_idx;
        uint16_t old_win = (ui->storage) ? ui->storage->window_start : 0U;
        ui->focus_idx = (uint16_t)next;
        if (ui->screen == OS_SCR_BROWSER && ui->storage && ui->storage->item_count > 0U) {
            if (ui->focus_idx < ui->storage->window_start) {
                os_storage_load_window(ui->storage, ui->focus_idx);
            } else if (ui->focus_idx >= (uint16_t)(ui->storage->window_start + 6U)) {
                os_storage_load_window(ui->storage, (uint16_t)(ui->focus_idx - 5U));
            }
            if (ui->storage->window_start == old_win) {
                uint16_t r_old = (old_focus >= old_win) ? (uint16_t)(old_focus - old_win) : 6U;
                uint16_t r_new = (ui->focus_idx >= old_win) ? (uint16_t)(ui->focus_idx - old_win) : 6U;
                if (r_old < 6U) os_gfx_invalidate(gfx, 8U, (uint16_t)(52U + r_old * 15U), 304U, 13U);
                if (r_new < 6U) os_gfx_invalidate(gfx, 8U, (uint16_t)(52U + r_new * 15U), 304U, 13U);
                os_gfx_invalidate(gfx, 240U, (uint16_t)(h - 46U), 76U, 22U);
            } else {
                os_gfx_invalidate(gfx, 8U, 52U, 304U, 92U);
                os_gfx_invalidate(gfx, 240U, (uint16_t)(h - 46U), 76U, 22U);
            }
        } else {
            os_gfx_invalidate(gfx, 0, work_y, OS_GFX_WIDTH, work_h);
        }
    }

    if (ui->screen == OS_SCR_BROWSER && ui->storage) {
        if (ev->actions & (OS_ACT_LEFT | OS_ACT_RIGHT)) {
            uint8_t next_dev = (ev->actions & OS_ACT_RIGHT)
                ? (uint8_t)((ui->storage->active_dev + 1U) % OS_DEV_COUNT)
                : (uint8_t)((ui->storage->active_dev + OS_DEV_COUNT - 1U) % OS_DEV_COUNT);
            ui_notify_busy(ui, " >>> SCANNING DEVICE... <<< ");
            (void)os_storage_select_device(ui->storage, next_dev);
            ui->focus_idx = 0;
            copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->summary);
            os_gfx_invalidate(gfx, 0, work_y, OS_GFX_WIDTH, work_h);
            os_gfx_invalidate(gfx, 0, (uint16_t)(h - 20U), OS_GFX_WIDTH, 20U);
            os_ui_sync_lcd(ui, lcd);
            return;
        }
        if (ev->actions & OS_ACT_AUDITION) {
            ui_notify_busy(ui, " >>> AUDITIONING SAMPLE... <<< ");
            (void)os_storage_audition_item(ui->storage, ui->focus_idx);
            copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->summary);
            os_gfx_invalidate(gfx, 0, (uint16_t)(h - 20U), OS_GFX_WIDTH, 20U);
            os_ui_sync_lcd(ui, lcd);
            return;
        }
        if (ev->actions & OS_ACT_CONFIRM) {
            uint8_t prev_loaded = ui->storage->loaded_count;
            uint8_t prev_level = ui->storage->browse_level;
            ui_notify_busy(ui, prev_level == OS_BROWSE_IMAGES
                               ? " >>> MOUNTING IMAGE... <<< "
                               : (prev_level == OS_BROWSE_VOLUMES
                                  ? " >>> OPENING VOLUME... <<< "
                                  : " >>> LOADING SAMPLE... <<< "));
            (void)os_storage_open_item(ui->storage, ui->focus_idx);
            if (ui->storage->browse_level != prev_level) {
                ui->focus_idx = 0;
            }
            ui->ram_used_kb = (uint16_t)((ui->storage->next_wave_word - OS_WAVE_USER_BASE) >> 9);
            if (ui->storage->loaded_count > prev_loaded) {
                uint8_t sidx = (uint8_t)(ui->storage->loaded_count - 1U);
                if (ui->engine) {
                    os_part_config *pt = &ui->engine->parts[ui->engine->selected_part];
                    pt->sample_slot = sidx;
                    if (ui->storage->roland_patch_valid) {
                        pt->coarse_tune   = ui->storage->roland_coarse_tune;
                        pt->tvf_mode      = ui->storage->roland_tvf_mode;
                        pt->tvf_cutoff    = ui->storage->roland_tvf_cutoff;
                        pt->tvf_resonance = ui->storage->roland_tvf_reso;
                        pt->tvf_env_depth = ui->storage->roland_tvf_env;
                        ui->storage->roland_patch_valid = 0U;
                    }
                }
                if (ui->editor) {
                    ui->editor->active_sample = sidx;
                    (void)os_editor_build_waveform(ui->editor, ui->storage, sidx);
                    (void)os_editor_auto_slice(ui->editor, ui->storage, sidx);
                }
            }
            copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->summary);
            os_gfx_invalidate(gfx, 0, 0, OS_GFX_WIDTH, h);
            os_ui_sync_lcd(ui, lcd);
            return;
        }
        if (ev->actions & OS_ACT_CANCEL) {
            ui_notify_busy(ui, " >>> READING FOLDER... <<< ");
            (void)os_storage_back(ui->storage);
            ui->focus_idx = 0;
            copy_str(ui->status_msg, sizeof(ui->status_msg), ui->storage->summary);
            os_gfx_invalidate(gfx, 0, work_y, OS_GFX_WIDTH, work_h);
            os_gfx_invalidate(gfx, 0, (uint16_t)(h - 20U), OS_GFX_WIDTH, 20U);
            os_ui_sync_lcd(ui, lcd);
            return;
        }
        return;
    }

    /* F3 on non-Browser screens: Solo on Mixer, or Cycle Sub-Page on multi-page screens */
    if (ev->actions & OS_ACT_AUDITION) {
        if (ui->screen == OS_SCR_MIXER && ui->engine) {
            uint8_t p = (uint8_t)(ui->focus_idx % OS_MAX_PARTS);
            ui->engine->parts[p].solo = ui->engine->parts[p].solo ? 0U : 1U;
            copy_str(ui->status_msg, sizeof(ui->status_msg),
                     ui->engine->parts[p].solo ? "Part Soloed" : "Part Unsoloed");
        } else if (screen_subpages[ui->screen] > 1U) {
            ui->subpage = (uint8_t)((ui->subpage + 1U) % screen_subpages[ui->screen]);
            ui->focus_idx = 0U;
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Switched sub-page");
        }
        os_gfx_invalidate(gfx, 0, work_y, OS_GFX_WIDTH, work_h);
        os_gfx_invalidate(gfx, 0, (uint16_t)(h - 20U), OS_GFX_WIDTH, 20U);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    if (ev->actions & OS_ACT_RIGHT) {
        ui->screen = (uint8_t)((ui->screen + 1U) % OS_SCR_COUNT);
        ui->subpage = 0U;
        ui->focus_idx = 0U;
        os_gfx_invalidate_all(gfx);
        os_ui_sync_lcd(ui, lcd);
        return;
    }
    if (ev->actions & OS_ACT_LEFT) {
        ui->screen = (uint8_t)((ui->screen + OS_SCR_COUNT - 1U) % OS_SCR_COUNT);
        ui->subpage = 0U;
        ui->focus_idx = 0U;
        os_gfx_invalidate_all(gfx);
        os_ui_sync_lcd(ui, lcd);
        return;
    }

    if (ev->actions & OS_ACT_CONFIRM) {
        handle_confirm_action(ui, gfx);
        os_gfx_invalidate(gfx, 0, work_y, OS_GFX_WIDTH, work_h);
        os_gfx_invalidate(gfx, 0, (uint16_t)(h - 20U), OS_GFX_WIDTH, 20U);
        os_ui_sync_lcd(ui, lcd);
    }
}

static void draw_top_bar(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    os_gfx_fill_rect(gfx, 0, 0, OS_GFX_WIDTH, 17U, pal->surface);
    os_gfx_hline(gfx, 0, 17U, OS_GFX_WIDTH, pal->border);

    os_gfx_pill(gfx, 4U, 2U, 60U, 13U, pal->accent, os_ui_screen_name(ui->screen), pal->accent_text);
    os_gfx_text(gfx, 70U, 5U, "S760 NEXT", pal->text);

    const char *dev_tag = (ui->storage && ui->storage->active_dev < OS_DEV_COUNT)
                        ? dev_labels[ui->storage->active_dev] : "HD0";
    os_gfx_pill(gfx, 134U, 2U, 30U, 13U, pal->bg, dev_tag, pal->accent);

    os_gfx_text(gfx, 170U, 5U, "RAM", pal->text);
    os_gfx_meter(gfx, 192U, 4U, 56U, 9U, ui->ram_used_kb, ui->ram_total_kb,
                 pal->ok, pal->bg, pal->border);

    const char *ctrl = (ui->controller_mode == 1U) ? "GB6" :
                       (ui->controller_mode == 0U) ? "MSE" : "PNL";
    os_gfx_pill(gfx, 254U, 2U, 28U, 13U, pal->bg, ctrl, pal->text);

    uint8_t v = ui->engine ? ui->engine->active_voices : ui->active_voices;
    char vbuf[6];
    vbuf[0] = (char)('0' + ((v / 10U) % 10U));
    vbuf[1] = (char)('0' + (v % 10U));
    vbuf[2] = '/';
    vbuf[3] = '1';
    vbuf[4] = '6';
    vbuf[5] = '\0';
    os_gfx_pill(gfx, 286U, 2U, 32U, 13U, pal->bg, vbuf, v > 0U ? pal->ok : pal->accent);
}

static void draw_bottom_bar(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    uint16_t y = (uint16_t)(gfx->height - 20U);
    os_gfx_hline(gfx, 0, y, OS_GFX_WIDTH, pal->border);
    os_gfx_fill_rect(gfx, 0, (uint16_t)(y + 1U), OS_GFX_WIDTH, 19U, pal->surface);

    const char *f3_lbl = (ui->screen == OS_SCR_BROWSER) ? "AUD" :
                         (ui->screen == OS_SCR_MIXER)   ? "SOLO" : "PAGE";
    os_gfx_pill(gfx, 4U,   (uint16_t)(y + 4U), 42U, 12U, pal->accent, "OK",   pal->accent_text);
    os_gfx_pill(gfx, 50U,  (uint16_t)(y + 4U), 42U, 12U, pal->bg,     "BACK", pal->text);
    os_gfx_pill(gfx, 96U,  (uint16_t)(y + 4U), 42U, 12U, pal->bg,     f3_lbl, pal->accent);
    os_gfx_pill(gfx, 142U, (uint16_t)(y + 4U), 42U, 12U, pal->bg,     "JUMP", pal->text);

    os_gfx_text_fit(gfx, 190U, (uint16_t)(y + 6U), 126U, ui->status_msg, pal->text);
}

static void draw_browser_screen(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    const os_storage_ctx *st = ui->storage;
    uint16_t ay = gfx->active_y;
    uint16_t list_h = (uint16_t)(gfx->height - 96U);
    uint16_t info_y = (uint16_t)(gfx->height - 46U);

    if (ay >= 22U && ay < 42U) {
        uint8_t active_dev = st ? st->active_dev : 0U;
        os_gfx_card(gfx, 4U, 22U, 312U, 20U, pal->surface, pal->border);
        if (ay >= 25U && ay < 39U) {
            for (uint8_t d = 0; d < OS_DEV_COUNT; ++d) {
                uint16_t px = (uint16_t)(8U + d * 34U);
                uint8_t fill = (d == active_dev) ? pal->accent : pal->bg;
                uint8_t fg   = (d == active_dev) ? pal->accent_text : pal->text;
                os_gfx_pill(gfx, px, 25U, 31U, 14U, fill, dev_labels[d], fg);
            }
            if (ay >= 28U && ay < 35U) {
                const char *badge = "No Media";
                uint8_t badge_col = pal->text_dim;
                if (st && st->bluescsi_active && st->browse_level == OS_BROWSE_IMAGES) {
                    badge = "BlueSCSI"; badge_col = pal->ok;
                } else if (st && st->mounted_fs == OS_FS_ROLAND) {
                    badge = "Roland Vol"; badge_col = pal->ok;
                } else if (st && st->mounted_fs == OS_FS_AKAI) {
                    badge = (st->browse_level == OS_BROWSE_VOLUMES) ? "Akai Vols" : "Akai S1000";
                    badge_col = pal->accent;
                } else if (st && st->mounted_fs == OS_FS_FAT16) {
                    badge = "FAT16 WAV"; badge_col = pal->warn;
                }
                os_gfx_text_fit(gfx, 216U, 28U, 98U, badge, badge_col);
            }
        }
        return;
    }

    if (ay >= 46U && ay < (uint16_t)(46U + list_h)) {
        os_gfx_card(gfx, 4U, 46U, 312U, list_h, pal->surface, pal->border);
        if (st && st->window_count > 0U) {
            if (ay >= 52U) {
                uint8_t row = (uint8_t)((ay - 52U) / 15U);
                uint16_t ry = (uint16_t)(52U + row * 15U);
                if (row < st->window_count && ay < (uint16_t)(ry + 13U) && (uint16_t)(ry + 13U) < (uint16_t)(46U + list_h)) {
                    uint16_t abs_idx = (uint16_t)(st->window_start + row);
                    const os_browse_item *it = &st->window_items[row];
                    if (abs_idx == ui->focus_idx) {
                        os_gfx_fill_rect(gfx, 8U, ry, 304U, 13U, pal->accent);
                        os_gfx_pill(gfx, 10U, (uint16_t)(ry + 1U), 28U, 11U, pal->bg, it->tag, pal->accent);
                        os_gfx_text_fit(gfx, 44U, (uint16_t)(ry + 3U), 266U, it->name, pal->accent_text);
                    } else {
                        os_gfx_pill(gfx, 10U, (uint16_t)(ry + 1U), 28U, 11U, pal->bg, it->tag, pal->text_dim);
                        os_gfx_text_fit(gfx, 44U, (uint16_t)(ry + 3U), 266U, it->name, pal->text);
                    }
                }
            }
        } else if (ay >= 60U && ay < 83U) {
            os_gfx_text_fit(gfx, 14U, 60U, 296U, "Insert Roland/Akai/WAV or BlueSCSI", pal->text_dim);
            os_gfx_text_fit(gfx, 14U, 76U, 296U, "L/R: Switch HD0/HD1/CD2-4/FDD", pal->text_dim);
        }
        return;
    }

    if (ay >= info_y && ay < (uint16_t)(info_y + 22U)) {
        os_gfx_card(gfx, 4U, info_y, 312U, 22U, pal->surface, pal->border);
        if (ay >= (uint16_t)(info_y + 7U) && ay < (uint16_t)(info_y + 14U)) {
            os_gfx_text_fit(gfx, 10U, (uint16_t)(info_y + 7U), 246U,
                            (st && st->summary[0]) ? st->summary : "Roland/Akai/WAV [F3 Audition]",
                            pal->text_dim);
        }
        if (st && st->item_count > 0U && ay >= (uint16_t)(info_y + 4U) && ay < (uint16_t)(info_y + 18U)) {
            char cur[6], tot[6], ctr[14];
            fmt_u16(cur, (uint16_t)(ui->focus_idx + 1U));
            fmt_u16(tot, st->item_count);
            unsigned p = 0;
            for (unsigned i = 0; cur[i]; ++i) ctr[p++] = cur[i];
            ctr[p++] = '/';
            for (unsigned i = 0; tot[i]; ++i) ctr[p++] = tot[i];
            ctr[p] = '\0';
            os_gfx_pill(gfx, 260U, (uint16_t)(info_y + 4U), 50U, 14U, pal->bg, ctr, pal->accent);
        }
    }
}

static void draw_row_item(os_gfx_ctx *gfx, const os_palette *pal, uint16_t row, uint8_t selected, const char *text) {
    uint16_t ry = (uint16_t)(48U + row * 15U);
    if (gfx->active_y < ry || gfx->active_y >= (uint16_t)(ry + 13U)) return;
    if (selected) {
        os_gfx_fill_rect(gfx, 8U, ry, 304U, 13U, pal->accent);
        os_gfx_text_fit(gfx, 12U, (uint16_t)(ry + 3U), 296U, text, pal->accent_text);
    } else {
        os_gfx_text_fit(gfx, 12U, (uint16_t)(ry + 3U), 296U, text, pal->text);
    }
}

static OS_NOINLINE void draw_perform_body(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    char line[44], num[10];
    uint16_t ay = gfx->active_y;
    const os_part_config *pt = &ui->engine->parts[ui->engine->selected_part];
    if (ui->subpage == 0U) {
        for (uint8_t p = 0; p < 6U; ++p) {
            uint16_t ry = (uint16_t)(48U + p * 19U);
            if (ay < ry || ay >= (uint16_t)(ry + 15U)) continue;
            const os_part_config *rp = &ui->engine->parts[p];
            uint8_t sel = (p == (ui->focus_idx % OS_MAX_PARTS));
            uint8_t ch1 = (uint8_t)(rp->midi_ch + 1U);
            char ch_lbl[5] = { 'C', 'H', (char)('0' + (ch1 / 10U)), (char)('0' + (ch1 % 10U)), '\0' };
            if (sel) os_gfx_fill_rect(gfx, 8U, ry, 304U, 15U, pal->accent);
            os_gfx_text_fit(gfx, 12U, (uint16_t)(ry + 4U), 88U, rp->name, sel ? pal->accent_text : pal->text);
            os_gfx_meter(gfx, 104U, (uint16_t)(ry + 3U), 110U, 9U, rp->level, 127U,
                         rp->mute ? pal->warn : pal->ok, pal->bg, pal->border);
            os_gfx_pill(gfx, 224U, (uint16_t)(ry + 2U), 36U, 11U,
                        rp->mute ? pal->warn : pal->bg,
                        rp->mute ? "MUTE" : "ACTV",
                        rp->mute ? pal->accent_text : pal->ok);
            os_gfx_pill(gfx, 266U, (uint16_t)(ry + 2U), 40U, 11U, pal->bg,
                        rp->solo ? "SOLO" : ch_lbl, rp->solo ? pal->warn : pal->accent);
            break;
        }
    } else if (ui->subpage == 1U) {
        fmt_u16(num, (uint16_t)(pt->midi_ch + 1U)); fmt_kv(line, sizeof(line), "MIDI Channel", num);
        draw_row_item(gfx, pal, 0, ui->focus_idx == 0U, line);
        fmt_i16(num, pt->pan); fmt_kv(line, sizeof(line), "Stereo Pan", num);
        draw_row_item(gfx, pal, 1, ui->focus_idx == 1U, line);
        fmt_u16(num, (uint16_t)(pt->out_bus + 1U)); fmt_kv(line, sizeof(line), "Output Bus", num);
        draw_row_item(gfx, pal, 2, ui->focus_idx == 2U, line);
        fmt_kv(line, sizeof(line), "Solo Mode", pt->solo ? "ON" : "OFF");
        draw_row_item(gfx, pal, 3, ui->focus_idx == 3U, line);
        draw_row_item(gfx, pal, 4, ui->focus_idx == 4U, "Init Performance [F1]");
        draw_row_item(gfx, pal, 5, ui->focus_idx == 5U, "Delete Part [F1]");
        draw_row_item(gfx, pal, 6, ui->focus_idx == 6U, "Save Setlist 1 [F1]");
        draw_row_item(gfx, pal, 7, ui->focus_idx == 7U, "Recall Setlist 1 [F1]");
    } else if (ui->subpage == 2U) {
        static const char *const rx_names[6] = {
            "RX Program Chg", "RX Pitch Bend", "RX Mod Wheel",
            "RX Aftertouch", "RX Hold Pedal", "RX Volume"
        };
        for (uint8_t i = 0; i < 6U; ++i) {
            fmt_kv(line, sizeof(line), rx_names[i], (pt->rx_flags & (1U << i)) ? "ON" : "OFF");
            draw_row_item(gfx, pal, i, ui->focus_idx == i, line);
        }
        fmt_i16(num, pt->transpose); fmt_kv(line, sizeof(line), "Transpose", num);
        draw_row_item(gfx, pal, 6, ui->focus_idx == 6U, line);
        static const char *const curves[3] = { "LINEAR", "SOFT", "HARD" };
        fmt_kv(line, sizeof(line), "Vel Curve", curves[pt->vel_curve % 3U]);
        draw_row_item(gfx, pal, 7, ui->focus_idx == 7U, line);
    } else {
        const os_eq_band *eq = &ui->engine->out_eq[ui->eq_bus % OS_MAX_EQ_BUSES];
        fmt_u16(num, (uint16_t)(ui->eq_bus + 1U)); fmt_kv(line, sizeof(line), "EQ Output Bus", num);
        draw_row_item(gfx, pal, 0, ui->focus_idx == 0U, line);
        fmt_u16(num, eq->low_freq_hz); fmt_kv(line, sizeof(line), "Low Freq (Hz)", num);
        draw_row_item(gfx, pal, 1, ui->focus_idx == 1U, line);
        fmt_i16(num, eq->low_gain_db); fmt_kv(line, sizeof(line), "Low Gain (dB)", num);
        draw_row_item(gfx, pal, 2, ui->focus_idx == 2U, line);
        fmt_u16(num, eq->high_freq_hz); fmt_kv(line, sizeof(line), "High Freq (Hz)", num);
        draw_row_item(gfx, pal, 3, ui->focus_idx == 3U, line);
        fmt_i16(num, eq->high_gain_db); fmt_kv(line, sizeof(line), "High Gain (dB)", num);
        draw_row_item(gfx, pal, 4, ui->focus_idx == 4U, line);
        fmt_u16(num, eq->q_factor); fmt_kv(line, sizeof(line), "EQ Q Factor", num);
        draw_row_item(gfx, pal, 5, ui->focus_idx == 5U, line);
        fmt_kv(line, sizeof(line), "EQ Bypass", eq->bypass ? "BYPASS" : "ACTIVE");
        draw_row_item(gfx, pal, 6, ui->focus_idx == 6U, line);
    }
}

static OS_NOINLINE void draw_patch_body(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    char line[44], num[10];
    uint16_t ay = gfx->active_y;
    const os_part_config *pt = &ui->engine->parts[ui->engine->selected_part];
    if (ui->subpage == 0U) {
      if (ay >= 48U && ay < 120U) {
        os_gfx_card(gfx, 12U, 48U, 144U, 72U, pal->bg, pal->border);
        const char *mstr = (pt->tvf_mode == S760_TVF_HPF) ? "TVF HPF CURVE" :
                           (pt->tvf_mode == S760_TVF_BPF) ? "TVF BPF CURVE" :
                           (pt->tvf_mode == S760_TVF_BYPASS) ? "TVF BYPASS" : "TVF LPF CURVE";
        os_gfx_text_fit(gfx, 18U, 52U, 132U, mstr, pal->accent);
        {
            uint16_t x_min = 18U, x_max = 148U;
            uint16_t pass_y = 84U, bot = 112U;
            uint16_t res_h = (uint16_t)(4U + (pt->tvf_resonance >> 3));
            uint16_t peak_y = (pass_y > res_h + 66U) ? (uint16_t)(pass_y - res_h) : 66U;
            uint16_t cut_x = (uint16_t)(34U + (((uint32_t)pt->tvf_cutoff * 96U) / 127U));
            if (ay == 66U || ay == 84U || ay == 98U) {
                for (uint16_t gx = x_min; gx < x_max; gx += 6U) os_gfx_hline(gfx, gx, ay, 2U, pal->surface);
            }
            if (ay == bot) {
                os_gfx_hline(gfx, x_min, bot, (uint16_t)(x_max - x_min), pal->border);
            }
            if (pt->tvf_mode == S760_TVF_BYPASS) {
                if (ay == pass_y) os_gfx_hline(gfx, x_min, pass_y, (uint16_t)(x_max - x_min), pal->accent);
            } else if (pt->tvf_mode == S760_TVF_BPF) {
                if (ay >= peak_y && ay <= bot) {
                    uint16_t dx = (uint16_t)(((uint32_t)(ay - peak_y) * 24U) / (bot - peak_y));
                    uint16_t lx = (cut_x > x_min + dx) ? (uint16_t)(cut_x - dx) : x_min;
                    uint16_t rx = (cut_x + dx < x_max) ? (uint16_t)(cut_x + dx) : x_max;
                    os_gfx_hline(gfx, lx, ay, 2U, (ay < pass_y) ? pal->warn : pal->ok);
                    os_gfx_hline(gfx, rx, ay, 2U, (ay < pass_y) ? pal->warn : pal->accent);
                }
            } else if (pt->tvf_mode == S760_TVF_HPF) {
                uint16_t p_start = (cut_x + 8U < x_max) ? (uint16_t)(cut_x + 8U) : x_max;
                if (ay == pass_y && x_max > p_start) {
                    os_gfx_hline(gfx, p_start, pass_y, (uint16_t)(x_max - p_start), pal->ok);
                }
                if (ay >= peak_y && ay <= bot) {
                    uint16_t dx = (uint16_t)(((uint32_t)(ay - peak_y) * 22U) / (bot - peak_y));
                    uint16_t lx = (cut_x > x_min + dx) ? (uint16_t)(cut_x - dx) : x_min;
                    os_gfx_hline(gfx, lx, ay, 2U, pal->warn);
                }
                if (ay >= peak_y && ay <= pass_y && pass_y > peak_y) {
                    uint16_t rx = (uint16_t)(cut_x + (((uint32_t)(ay - peak_y) * 8U) / (pass_y - peak_y)));
                    if (rx > x_max) rx = x_max;
                    os_gfx_hline(gfx, rx, ay, 2U, pal->warn);
                }
            } else { /* LPF */
                uint16_t p_end = (cut_x > x_min + 8U) ? (uint16_t)(cut_x - 8U) : x_min;
                if (ay == pass_y && p_end > x_min) {
                    os_gfx_hline(gfx, x_min, pass_y, (uint16_t)(p_end - x_min), pal->ok);
                }
                if (ay >= peak_y && ay <= pass_y && pass_y > peak_y) {
                    uint16_t lx = (uint16_t)(p_end + (((uint32_t)(pass_y - ay) * (cut_x - p_end)) / (pass_y - peak_y)));
                    os_gfx_hline(gfx, lx, ay, 2U, pal->warn);
                }
                if (ay >= peak_y && ay <= bot) {
                    uint16_t dx = (uint16_t)(((uint32_t)(ay - peak_y) * 22U) / (bot - peak_y));
                    uint16_t rx = (cut_x + dx < x_max) ? (uint16_t)(cut_x + dx) : x_max;
                    os_gfx_hline(gfx, rx, ay, 2U, pal->warn);
                }
            }
        }

        os_gfx_card(gfx, 164U, 48U, 144U, 72U, pal->bg, pal->border);
        os_gfx_text_fit(gfx, 170U, 52U, 132U, "TVA ADSR ENV", pal->accent);
        {
            uint16_t ay = gfx->active_y;
            uint16_t top = 68U, bot = 112U;
            uint16_t x0 = 172U;
            uint16_t ax = (uint16_t)(x0 + 4U + (((uint16_t)pt->tva_attack * 28U) >> 7));
            uint16_t dx = (uint16_t)(ax + 6U + (((uint16_t)pt->tva_decay * 28U) >> 7));
            uint16_t sx = (uint16_t)(dx + 32U);
            uint16_t rx = (uint16_t)(sx + 6U + (((uint16_t)pt->tva_release * 28U) >> 7));
            if (rx > 298U) rx = 298U;
            uint16_t sus_y = (uint16_t)(bot - (((uint16_t)pt->tva_sustain * (bot - top)) >> 7));
            if (sus_y < top) sus_y = top;
            if (sus_y > bot) sus_y = bot;

            if (ay == bot) {
                os_gfx_hline(gfx, 170U, bot, 130U, pal->border);
            }
            if (ay >= top && ay <= bot) {
                /* Attack ramp (x0,bot -> ax,top) */
                uint16_t px = (uint16_t)(x0 + (((uint32_t)(bot - ay) * (ax - x0)) / (bot - top)));
                os_gfx_hline(gfx, px, ay, 2U, pal->ok);
                /* Decay ramp (ax,top -> dx,sus_y) */
                if (sus_y > top && ay <= sus_y) {
                    uint16_t px_d = (uint16_t)(ax + (((uint32_t)(ay - top) * (dx - ax)) / (sus_y - top)));
                    os_gfx_hline(gfx, px_d, ay, 2U, pal->warn);
                }
                /* Sustain plateau (dx..sx at sus_y) */
                if (ay == sus_y) {
                    os_gfx_hline(gfx, dx, sus_y, (uint16_t)(sx - dx + 2U), pal->accent);
                    if (sus_y == top) os_gfx_hline(gfx, ax, top, (uint16_t)(dx - ax + 1U), pal->warn);
                }
                /* Release ramp (sx,sus_y -> rx,bot) */
                if (ay >= sus_y && bot > sus_y) {
                    uint16_t px_r = (uint16_t)(sx + (((uint32_t)(ay - sus_y) * (rx - sx)) / (bot - sus_y)));
                    os_gfx_hline(gfx, px_r, ay, 2U, pal->accent);
                }
            }
        }
      } else if (ay >= 126U && ay < 140U) {
        static const char *const pnames[6] = { "MODE", "CUT", "RES", "ENV", "ATK", "REL" };
        for (uint8_t t = 0; t < 6U; ++t) {
            uint8_t sel = (t == (ui->focus_idx % 6U));
            os_gfx_pill(gfx, (uint16_t)(12U + t * 50U), 126U, 46U, 14U,
                        sel ? pal->accent : pal->bg, pnames[t],
                        sel ? pal->accent_text : pal->text);
        }
      } else if (ay >= 146U && ay < 153U) {
        os_gfx_text_fit(gfx, 14U, 146U, 294U, "CC74=Cutoff CC71=Reso [VAL/F1]", pal->text);
      }
    } else if (ui->subpage == 1U) {
        fmt_u16(num, pt->key_low); fmt_kv(line, sizeof(line), "Key Split Low", num);
        draw_row_item(gfx, pal, 0, ui->focus_idx == 0U, line);
        fmt_u16(num, pt->key_high); fmt_kv(line, sizeof(line), "Key Split High", num);
        draw_row_item(gfx, pal, 1, ui->focus_idx == 1U, line);
        fmt_u16(num, pt->vel_low); fmt_kv(line, sizeof(line), "Vel Split Low", num);
        draw_row_item(gfx, pal, 2, ui->focus_idx == 2U, line);
        fmt_u16(num, pt->vel_high); fmt_kv(line, sizeof(line), "Vel Split High", num);
        draw_row_item(gfx, pal, 3, ui->focus_idx == 3U, line);
        static const char *const kmodes[3] = { "POLY", "MONO", "LEGATO" };
        fmt_kv(line, sizeof(line), "Key Assign", kmodes[pt->key_assign % 3U]);
        draw_row_item(gfx, pal, 4, ui->focus_idx == 4U, line);
        fmt_i16(num, pt->coarse_tune); fmt_kv(line, sizeof(line), "Coarse Tune", num);
        draw_row_item(gfx, pal, 5, ui->focus_idx == 5U, line);
        fmt_u16(num, pt->bend_range); fmt_kv(line, sizeof(line), "Bend Range", num);
        draw_row_item(gfx, pal, 6, ui->focus_idx == 6U, line);
    } else {
        fmt_u16(num, pt->smt_slots[0]); fmt_kv(line, sizeof(line), "SMT Layer 1", num);
        draw_row_item(gfx, pal, 0, ui->focus_idx == 0U, line);
        fmt_u16(num, pt->smt_slots[1]); fmt_kv(line, sizeof(line), "SMT Layer 2", num);
        draw_row_item(gfx, pal, 1, ui->focus_idx == 1U, line);
        static const char *const waves[5] = { "TRI", "SAW+", "SAW-", "SQR", "RND" };
        fmt_kv(line, sizeof(line), "LFO Waveform", waves[pt->lfo_waveform % 5U]);
        draw_row_item(gfx, pal, 2, ui->focus_idx == 2U, line);
        fmt_u16(num, pt->lfo_rate); fmt_kv(line, sizeof(line), "LFO Rate", num);
        draw_row_item(gfx, pal, 3, ui->focus_idx == 3U, line);
        fmt_i16(num, pt->lfo_tvf_depth); fmt_kv(line, sizeof(line), "LFO TVF Depth", num);
        draw_row_item(gfx, pal, 4, ui->focus_idx == 4U, line);
        fmt_u16(num, pt->at_target); fmt_kv(line, sizeof(line), "Aftertouch Tgt", num);
        draw_row_item(gfx, pal, 5, ui->focus_idx == 5U, line);
        fmt_u16(num, ui->audition_note); fmt_kv(line, sizeof(line), "88-Key Play [F1]", num);
        draw_row_item(gfx, pal, 6, ui->focus_idx == 6U, line);
    }
}

static void draw_sample_body(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    os_gfx_card(gfx, 12U, 48U, 296U, 72U, pal->bg, pal->border);
    os_gfx_hline(gfx, 16U, 84U, 288U, pal->surface);
    if (ui->editor && ui->editor->wave_valid && ui->storage &&
        ui->editor->active_sample < ui->storage->loaded_count) {
        const os_editor_ctx *ed = ui->editor;
        const os_loaded_sample *ls = &ui->storage->loaded[ed->active_sample];
        for (uint16_t c = 0; c < OS_WAVE_COLS; ++c) {
            int16_t y_hi = (int16_t)(84 - (int16_t)ed->wave_max[c]);
            int16_t y_lo = (int16_t)(84 - (int16_t)ed->wave_min[c]);
            if (y_hi < 52) y_hi = 52;
            if (y_lo > 116) y_lo = 116;
            if (y_lo < y_hi) y_lo = y_hi;
            os_gfx_vline(gfx, (uint16_t)(16U + c * 2U), (uint16_t)y_hi,
                         (uint16_t)(y_lo - y_hi + 1), pal->accent);
        }
        if (ls->frame_count > 0U) {
            for (uint8_t s = 1U; s < ed->slice_count; ++s) {
                uint16_t sx = (uint16_t)(16U + (uint32_t)((ed->slices[s] * 287UL) / ls->frame_count));
                os_gfx_vline(gfx, sx, 52U, 64U, OS_COL_RED);
            }
            uint16_t lx0 = (uint16_t)(16U + (uint32_t)((ls->loop_start * 287UL) / ls->frame_count));
            uint16_t lx1 = (uint16_t)(16U + (uint32_t)((ls->loop_end * 287UL) / ls->frame_count));
            os_gfx_vline(gfx, lx0, 50U, 68U, pal->ok);
            os_gfx_vline(gfx, lx1, 50U, 68U, pal->warn);
        }
    } else {
        os_gfx_text_fit(gfx, 36U, 80U, 260U, "Append/Record a sample to edit", pal->text_dim);
    }
    static const char *const tools_p0[6] = { "SNAP", "SLICE", "NORM", "REC", "SAVE", "UNDO" };
    static const char *const tools_p1[6] = { "XFADE", "TRIM", "8BIT", "RATE", "STRCH", "COMP" };
    static const char *const tools_p2[6] = { "CUT", "ERASE", "REV", "MIX", "SCRUB", "DFRAG" };
    const char *const *tset = (ui->subpage == 0U) ? tools_p0 :
                              (ui->subpage == 1U) ? tools_p1 : tools_p2;
    for (uint8_t t = 0; t < 6U; ++t) {
        uint8_t sel = (t == (ui->focus_idx % 6U));
        os_gfx_pill(gfx, (uint16_t)(12U + t * 50U), 126U, 46U, 14U,
                    sel ? pal->accent : pal->bg,
                    tset[t],
                    sel ? pal->accent_text : ((ui->subpage == 0U && t == 3U) ? OS_COL_RED : pal->text));
    }
    const char *hint = (ui->subpage == 0U) ? "Green=LoopS Yel=LoopE Red=Slice" :
                       (ui->subpage == 1U) ? "DSP: XFade Trim 8Bit Rate Strch" :
                                             "Splice + Live Loop Scrub [VAL]";
    os_gfx_text_fit(gfx, 14U, 146U, 294U, hint, pal->text);
}

static void draw_system_body(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    char line[44], num[10];
    if (ui->subpage == 0U) {
        os_gfx_text_fit(gfx, 14U, 46U, 145U, ui->focus_idx == 0U ? "> Theme [F1]" : "  Theme", pal->text);
        os_gfx_text_fit(gfx, 162U, 46U, 145U, ui->focus_idx == 1U ? "> CC Learn [F1]" : "  CC Learn", pal->accent);
        if (ui->engine) {
            fmt_u16(num, ui->engine->master_tune_tenths_hz); fmt_kv(line, sizeof(line), "Tune", num);
            os_gfx_text_fit(gfx, 14U, 60U, 145U, line, ui->focus_idx == 2U ? pal->accent : pal->text);
            fmt_u16(num, ui->engine->master_out_level); fmt_kv(line, sizeof(line), "OutLvl", num);
            os_gfx_text_fit(gfx, 162U, 60U, 145U, line, ui->focus_idx == 3U ? pal->accent : pal->text);
        }
        os_gfx_card(gfx, 12U, 78U, 296U, 82U, pal->bg, pal->border);
        os_gfx_text_fit(gfx, 18U, 82U, 280U, "LIVE MIDI MONITOR", pal->ok);
        if (ui->engine && ui->engine->log_count > 0U) {
            for (uint8_t i = 0; i < ui->engine->log_count && i < 4U; ++i) {
                char mline[32];
                os_engine_format_log(&ui->engine->log[i], mline);
                os_gfx_text_fit(gfx, 18U, (uint16_t)(96U + i * 14U), 280U, mline, pal->text);
            }
        } else {
            os_gfx_text_fit(gfx, 18U, 100U, 280U, "Waiting for MIDI (31250 baud)...", pal->text_dim);
        }
    } else {
        fmt_u16(num, (uint16_t)(ui->mark_slot + 1U)); fmt_kv(line, sizeof(line), "Mark Slot [F1/VAL]", num);
        draw_row_item(gfx, pal, 0, ui->focus_idx == 0U, line);
        draw_row_item(gfx, pal, 1, ui->focus_idx == 1U, "Jump To Mark [F1]");
        draw_row_item(gfx, pal, 2, ui->focus_idx == 2U, "1: Init Performance");
        draw_row_item(gfx, pal, 3, ui->focus_idx == 3U, "2: Defrag Wave RAM");
        draw_row_item(gfx, pal, 4, ui->focus_idx == 4U, "3: Format Roland Disk");
        fmt_kv(line, sizeof(line), "4: Write Protect",
               (ui->storage && ui->storage->write_protect) ? "ON" : "OFF");
        draw_row_item(gfx, pal, 5, ui->focus_idx == 5U, line);
        draw_row_item(gfx, pal, 6, ui->focus_idx == 6U, "5: Delete Last Sample");
        draw_row_item(gfx, pal, 7, ui->focus_idx == 7U, "6: Service Self-Test");
    }
}

static OS_NOINLINE void draw_generic_screen(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    uint16_t card_h = (uint16_t)(gfx->height - 48U);
    if (gfx->active_y < 48U) {
        os_gfx_card(gfx, 4U, 22U, 312U, card_h, pal->surface, pal->border);
        os_gfx_text_fit(gfx, 12U, 29U, 200U, os_ui_screen_name(ui->screen), pal->accent);
        if (screen_subpages[ui->screen] > 1U) {
            char ptag[12];
            ptag[0] = 'P'; ptag[1] = (char)('1' + ui->subpage);
            ptag[2] = '/'; ptag[3] = (char)('0' + screen_subpages[ui->screen]);
            ptag[4] = ' '; ptag[5] = '['; ptag[6] = 'F'; ptag[7] = '3'; ptag[8] = ']'; ptag[9] = '\0';
            os_gfx_pill(gfx, 240U, 25U, 70U, 14U, pal->bg, ptag, pal->accent);
        }
        os_gfx_hline(gfx, 10U, 42U, 300U, pal->border);
        return;
    }

    if (ui->screen == OS_SCR_PERFORM && ui->engine) {
        draw_perform_body(gfx, ui, pal);
    } else if (ui->screen == OS_SCR_PATCH && ui->engine) {
        draw_patch_body(gfx, ui, pal);
    } else if (ui->screen == OS_SCR_MIXER && ui->engine) {
        uint16_t ay = gfx->active_y;
        if (ay >= 52U && ay < 134U) {
            for (uint8_t ch = 0; ch < OS_MAX_PARTS; ++ch) {
                const os_part_config *pt = &ui->engine->parts[ch];
                uint16_t bx = (uint16_t)(16U + ch * 36U);
                if (ay < 116U) {
                    os_gfx_meter(gfx, bx, 52U, 22U, 64U, pt->mute ? 0U : pt->level, 127U,
                                 pt->solo ? pal->warn : pal->ok, pal->bg, pal->border);
                } else if (ay >= 122U) {
                    uint8_t sel = (ch == (ui->focus_idx % OS_MAX_PARTS));
                    os_gfx_pill(gfx, bx, 122U, 22U, 12U,
                                pt->mute ? pal->warn : (sel ? pal->accent : pal->bg),
                                pt->mute ? "M" : (pt->solo ? "S" : "ON"),
                                (pt->mute || sel) ? pal->accent_text : pal->text);
                }
            }
        }
    } else if (ui->screen == OS_SCR_SAMPLE) {
        draw_sample_body(gfx, ui, pal);
    } else if (ui->screen == OS_SCR_SYSTEM) {
        draw_system_body(gfx, ui, pal);
    } else {
        os_gfx_text_fit(gfx, 14U, 54U, 294U, "Use GB-6, Mouse, or Panel.", pal->text);
    }
}

static void draw_jump_overlay(os_gfx_ctx *gfx, const os_ui_state *ui, const os_palette *pal) {
    uint16_t ay = gfx->active_y;
    os_gfx_card(gfx, 44U, 34U, 232U, 126U, pal->bg, pal->accent);
    if (ay >= 42U && ay < 49U) {
        os_gfx_text(gfx, 114U, 42U, "QUICK JUMP", pal->accent);
    } else if (ay == 53U) {
        os_gfx_hline(gfx, 52U, 53U, 216U, pal->border);
    } else if (ay >= 62U) {
        uint8_t row = (uint8_t)((ay - 62U) / 28U);
        uint16_t py = (uint16_t)(62U + row * 28U);
        if (row < 3U && ay < (uint16_t)(py + 20U)) {
            for (uint8_t col = 0; col < 2U; ++col) {
                uint8_t i = (uint8_t)(row * 2U + col);
                if (i >= OS_SCR_COUNT) break;
                uint16_t px = (uint16_t)(56U + col * 108U);
                uint8_t fill = (i == ui->jump_sel) ? pal->accent : pal->surface;
                uint8_t fg   = (i == ui->jump_sel) ? pal->accent_text : pal->text;
                os_gfx_pill(gfx, px, py, 98U, 20U, fill, screen_names[i], fg);
            }
        }
    }
}

void os_ui_draw(os_gfx_ctx *gfx, void *user) {
    const os_ui_state *ui = (const os_ui_state *)user;
    if (!gfx || !ui) return;
    const os_palette *pal = os_ui_palette(ui->theme);
    uint16_t ay = gfx->active_y;
    uint16_t bot_y = (uint16_t)(gfx->height - 20U);

    if (ay < 18U) {
        draw_top_bar(gfx, ui, pal);
        return;
    }
    if (ay >= bot_y) {
        draw_bottom_bar(gfx, ui, pal);
        return;
    }
    if (ay < 22U || ay >= (uint16_t)(bot_y - 4U)) return;

    if (ui->jump_open && ay >= 34U && ay < 160U && gfx->clip_x0 >= 44U && gfx->clip_x1 <= 276U) {
        draw_jump_overlay(gfx, ui, pal);
        return;
    }

    if (ui->screen == OS_SCR_BROWSER) {
        draw_browser_screen(gfx, ui, pal);
    } else {
        draw_generic_screen(gfx, ui, pal);
    }

    if (ui->jump_open && ay >= 34U && ay < 160U) {
        draw_jump_overlay(gfx, ui, pal);
    }
}
