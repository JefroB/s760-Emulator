#include "os_ui.h"
#include "os_ota.h"
#include <string.h>

#if defined(__clang__) || defined(__GNUC__)
#define OS_NOINLINE __attribute__((noinline))
#else
#define OS_NOINLINE
#endif

static void ui_notify_busy(const os_ui_state *ui, const char *msg) {
    if (ui && ui->on_busy && msg) ui->on_busy(ui->busy_user, msg);
}

static int wrap_mod(int v, int m) {
    int r = v % m;
    return (r < 0) ? (r + m) : r;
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
    5U, /* PATCH:   TVF/TVA, Splits/Tuning, SMT/LFO/88-Key, Env/Mod/Drift, SMT Velocity */
    4U, /* SAMPLE:  Waveform/Core, DSP+REC, Splice/Scrub/Rename, Keymap/Slice-to-Keys */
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

static void ui_copy_loaded_name(char *out, const os_storage_ctx *st, uint8_t idx) {
    if (os_storage_get_loaded_name(st, idx, out) != S760_OK) out[0] = '\0';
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

static void ui_select_loaded_sample(os_ui_state *ui, uint8_t sidx) {
    if (ui->engine)
        ui->engine->parts[ui->engine->selected_part].sample_slot = sidx;
    if (ui->editor) {
        ui->editor->active_sample = sidx;
        (void)os_editor_build_waveform(ui->editor, ui->storage, sidx);
        (void)os_editor_auto_slice(ui->editor, ui->storage, sidx);
    }
}

static uint8_t ui_sysex_host_cb(void *user, uint8_t is_write, uint8_t ah, uint8_t al, uint8_t val) {
    os_ui_state *ui = (os_ui_state *)user;
    if (!ui) return 0U;
    os_storage_ctx *st = ui->storage;
    os_engine_ctx *eng = ui->engine;
    os_editor_ctx *ed  = ui->editor;

    if (!is_write && ah == 0x00U) {
        switch (al) {
            case 0x0EU: return (uint8_t)(ui->focus_idx & 0x7FU);
            case 0x0FU: return ed ? ed->active_sample : 0U;
            case 0x10U: return ed ? ed->slice_sens : 50U;
            case 0x11U: return ed ? ed->slice_count : 0U;
            case 0x12U: return st ? st->active_dev : 0U;
            case 0x13U: return st ? st->mounted_fs : 0U;
            case 0x14U: return st ? (uint8_t)(st->item_count & 0x7FU) : 0U;
            case 0x15U: return ed ? (uint8_t)(ed->service_diag_mask & 0x7FU) : 0U;
            default:    return 0U;
        }
    }
    if (!is_write) return 0U;

    /* Writable Sample / Keymap slots (ah = 0x30..0x3F -> 0..15, 0x50..0x5F -> 16..31) */
    if (st && ((ah >= 0x30U && ah <= 0x3FU) || (ah >= 0x50U && ah <= 0x5FU))) {
        uint8_t si = (ah < 0x50U) ? (uint8_t)(ah - 0x30U) : (uint8_t)(16U + (ah - 0x50U));
        if (si < st->loaded_count && st->loaded[si].in_use) {
            os_loaded_sample *ls = &st->loaded[si];
            switch (al) {
                case 0x00U: ls->root_key = (uint8_t)clamp_int(val, 21, 108); break;
                case 0x01U: ls->low_key = (uint8_t)clamp_int(val, 0, ls->high_key); break;
                case 0x02U: ls->high_key = (uint8_t)clamp_int(val, ls->low_key, 127); break;
                case 0x03U: ls->zone_group = (uint8_t)(val <= OS_MAX_LOADED_SAMPLES ? val : OS_MAX_LOADED_SAMPLES); break;
                case 0x04U: ls->loop_mode = (uint8_t)(val % 7U); break;
                case 0x05U: ls->is_stereo = val ? 1U : 0U; break;
                default: break;
            }
        }
        return 0U;
    }

    /* Remote Automation & Action Commands (ah = 0x40) */
    if (ah == 0x40U) {
        switch (al) {
            case 0x00U:
                if (val < OS_SCR_COUNT) {
                    ui->screen = val; ui->subpage = 0U; ui->focus_idx = 0U;
                    if (eng) { eng->ui_screen = ui->screen; eng->ui_subpage = 0U; }
                }
                break;
            case 0x01U:
                if (val < screen_subpages[ui->screen]) {
                    ui->subpage = val; ui->focus_idx = 0U;
                    if (eng) eng->ui_subpage = val;
                }
                break;
            case 0x02U: ui->focus_idx = val; break;
            case 0x03U: if (eng && val < OS_MAX_PARTS) eng->selected_part = val; break;
            case 0x04U: if (ed && val < OS_MAX_LOADED_SAMPLES) ed->active_sample = val; break;
            case 0x05U:
                if (ed) {
                    ed->slice_sens = (uint8_t)clamp_int(val, 1, 100);
                    if (st && ed->active_sample < st->loaded_count && st->loaded[ed->active_sample].in_use) {
                        (void)os_editor_auto_slice(ed, st, ed->active_sample);
                    }
                }
                break;
            case 0x06U:
                if (ed && st) {
                    uint8_t sk = (uint8_t)clamp_int(val, 21, 108);
                    uint8_t grp = 0U;
                    ui->slice_start_key = sk;
                    if (os_editor_slice_to_keys(ed, st, ed->active_sample, sk, &grp) == S760_OK && eng) {
                        eng->parts[eng->selected_part].sample_slot = ed->active_sample;
                    }
                }
                break;
            case 0x07U:
                if (val == 1U && ed && st) (void)os_editor_auto_slice(ed, st, ed->active_sample);
                else if (val == 2U && ed && st) (void)os_editor_snap_zero_crossing(ed, st, ed->active_sample);
                else if (val == 3U && ed && st) (void)os_editor_normalize(ed, st, ed->active_sample);
                else if (val == 4U && ed && st) (void)os_editor_auto_trim(ed, st, ed->active_sample, 256U);
                else if (val == 5U && st) {
                    if (eng) os_engine_panic(eng);
                    (void)os_editor_defrag_wave_ram(st);
                    ui->ram_used_kb = (st->next_wave_word > OS_WAVE_USER_BASE)
                        ? (uint16_t)((st->next_wave_word - OS_WAVE_USER_BASE) >> 9) : 0U;
                }
                else if (val == 6U && ed && st && eng) (void)os_editor_run_service_diag(ed, st, eng);
                else if (val == 7U && eng) os_engine_init_performance(eng);
                else if (val == 8U && eng) os_engine_panic(eng);
                else if (val == 9U) ui->theme = (ui->theme == OS_THEME_DARK) ? OS_THEME_LIGHT : OS_THEME_DARK;
                else if (val == 10U && st) {
                    if (eng) os_engine_panic(eng);
                    if (os_storage_record_sample(st, "SYSEX_REC", 4096U) == S760_OK) {
                        uint8_t nidx = (uint8_t)(st->loaded_count - 1U);
                        if (eng) eng->parts[eng->selected_part].sample_slot = nidx;
                        if (ed) {
                            ed->active_sample = nidx;
                            (void)os_editor_build_waveform(ed, st, nidx);
                        }
                    }
                }
                else if (val == 11U && st) {
                    if (eng) os_engine_panic(eng);
                    (void)os_ota_run(st, eng);
                }
                else if (val == 12U) {
                    os_ota_soft_reboot();
                }
                break;
            case 0x08U:
                if (st && val < OS_DEV_COUNT) (void)os_storage_select_device(st, val);
                break;
            case 0x09U:
                if (st) {
                    if (val == 127U) (void)os_storage_back(st);
                    else {
                        uint8_t prev_loaded = st->loaded_count;
                        (void)os_storage_open_item(st, val);
                        if (st->loaded_count > prev_loaded) {
                            uint8_t sidx = (uint8_t)(st->loaded_count - 1U);
                            ui_select_loaded_sample(ui, sidx);
                        }
                    }
                }
                break;
            default: break;
        }
    }
    return 0U;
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
    ui->slice_start_key = 36U;
    ui->slice_choke_grp = 1U;
    ui->storage = storage;
    ui->engine = engine;
    ui->editor = editor;
    if (engine) {
        engine->sysex_host = ui_sysex_host_cb;
        engine->sysex_host_user = ui;
        engine->ui_screen = ui->screen;
        engine->ui_subpage = ui->subpage;
    }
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
        return 7; /* P2..P5: 0..7 rows each */
    }
    if (ui->screen == OS_SCR_SAMPLE) {
        if (ui->subpage == 0U) return 9; /* 0..5 Actions + 6 RootKey + 7 LoopMode + 8 LP + 9 LE */
        if (ui->subpage == 1U) return 8; /* 0..5 DSP + 6 REC Rate + 7 REC Mode/Len + 8 REC Trig */
        if (ui->subpage == 2U) return 8; /* 0..5 Edit/RAM + 6 Stereo/Mono + 7 Start Trim + 8 Rename */
        return 8; /* P4/4: 0 Slice->Keys + 1 Sens + 2 StartKey + 3..5 KeyLo/Hi/Root + 6 Grp + 7 Choke + 8 Assign */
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
            if (f == 0U) pt->midi_ch = (uint8_t)wrap_mod((int)pt->midi_ch + delta, 16);
            else if (f == 1U) pt->pan = (int8_t)clamp_int((int)pt->pan + delta, -64, 63);
            else if (f == 2U) pt->out_bus = (uint8_t)wrap_mod((int)pt->out_bus + delta, 4);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Part setup updated");
        } else if (ui->subpage == 2U) {
            if (f == 6U) pt->transpose = (int8_t)clamp_int((int)pt->transpose + delta, -24, 24);
            else if (f == 7U) pt->vel_curve = (uint8_t)wrap_mod((int)pt->vel_curve + delta, 3);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "MIDI filter updated");
        } else if (ui->subpage == 3U) {
            os_eq_band *eq = &eng->out_eq[ui->eq_bus % OS_MAX_EQ_BUSES];
            if (f == 0U) ui->eq_bus = (uint8_t)wrap_mod((int)ui->eq_bus + delta, (int)OS_MAX_EQ_BUSES);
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
        uint8_t pah = (uint8_t)(0x01U + eng->selected_part);
        if (ui->subpage == 0U) {
            if (f == 0U) {
                static const uint8_t modes[4] = { S760_TVF_LPF, S760_TVF_BPF, S760_TVF_HPF, S760_TVF_BYPASS };
                int cur = 0;
                for (int i = 0; i < 4; ++i) if (modes[i] == pt->tvf_mode) cur = i;
                pt->tvf_mode = modes[wrap_mod(cur + delta, 4)];
                (void)os_engine_emit_sysex_param(eng, pah, 0x02U, pt->tvf_mode);
            } else if (f == 1U) { pt->tvf_cutoff = (uint8_t)clamp_int((int)pt->tvf_cutoff + delta, 0, 127); (void)os_engine_emit_sysex_param(eng, pah, 0x00U, pt->tvf_cutoff); }
            else if (f == 2U) { pt->tvf_resonance = (uint8_t)clamp_int((int)pt->tvf_resonance + delta, 0, 127); (void)os_engine_emit_sysex_param(eng, pah, 0x01U, pt->tvf_resonance); }
            else if (f == 3U) { pt->tvf_env_depth = (int8_t)clamp_int((int)pt->tvf_env_depth + delta, -63, 63); (void)os_engine_emit_sysex_param(eng, pah, 0x03U, (uint8_t)(pt->tvf_env_depth + 64)); }
            else if (f == 4U) { pt->tva_attack = (uint8_t)clamp_int((int)pt->tva_attack + delta, 0, 127); (void)os_engine_emit_sysex_param(eng, pah, 0x06U, pt->tva_attack); }
            else if (f == 5U) { pt->tva_release = (uint8_t)clamp_int((int)pt->tva_release + delta, 0, 127); (void)os_engine_emit_sysex_param(eng, pah, 0x09U, pt->tva_release); }
            else if (f == 6U) {
                /* Roland S-760 Manual 7-21 Factory Templates A..J */
                static uint8_t s_tmpl = 0U;
                static const uint8_t t_mode[10] = { 255,255,255,255,255,255,255,255,0,0 };
                static const uint8_t t_cut[10]  = { 110,100,90,115,120,127,85,105,64,72 };
                static const uint8_t t_res[10]  = { 16,16,24,16,16,16,20,24,40,48 };
                static const uint8_t t_atk[10]  = { 0,0,12,0,0,0,40,15,48,0 };
                static const uint8_t t_rel[10]  = { 8,16,20,12,64,24,40,32,40,40 };
                s_tmpl = (uint8_t)wrap_mod((int)s_tmpl + delta, 10);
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
            else if (f == 2U) pt->key_assign = (uint8_t)wrap_mod((int)pt->key_assign + delta, 3);
            else if (f == 3U) pt->coarse_tune = (int8_t)clamp_int((int)pt->coarse_tune + delta, -24, 24);
            else if (f == 4U) pt->fine_tune = (int8_t)clamp_int((int)pt->fine_tune + delta, -50, 50);
            else if (f == 5U) pt->octave_shift = (int8_t)clamp_int((int)pt->octave_shift + delta, -2, 2);
            else if (f == 6U) pt->tva_decay = (uint8_t)clamp_int((int)pt->tva_decay + delta, 0, 127);
            else if (f == 7U) pt->choke_group = (uint8_t)wrap_mod((int)pt->choke_group + delta, 17);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Patch tune/split OK");
        } else if (ui->subpage == 2U) {
            if (f < 4U) {
                pt->smt_slots[f] = (uint8_t)clamp_int((int)pt->smt_slots[f] + delta, 0, (int)OS_MAX_LOADED_SAMPLES - 1);
                if (pt->smt_vel_hi[f] == 0U) {
                    pt->smt_vel_hi[f] = (uint8_t)((f + 1U) * 32U - 1U);
                    if (f == 3U) pt->smt_vel_hi[3] = 127U;
                }
            } else if (f == 4U) pt->lfo_waveform = (uint8_t)wrap_mod((int)pt->lfo_waveform + delta, 8);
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
            else if (f == 5U) pt->at_target = (uint8_t)wrap_mod((int)pt->at_target + delta, 5);
            else if (f == 6U) pt->lfo_pitch_depth = (int8_t)clamp_int((int)pt->lfo_pitch_depth + delta, -63, 63);
            else if (f == 7U) pt->vel_xfade = (uint8_t)clamp_int((int)pt->vel_xfade + delta, 0, 64);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Env/Mod updated");
        } else if (ui->subpage == 4U) {
            if (f < 4U) {
                pt->smt_slots[f] = (uint8_t)clamp_int((int)pt->smt_slots[f] + delta, 0, (int)OS_MAX_LOADED_SAMPLES - 1);
                if (pt->smt_vel_hi[f] == 0U) {
                    pt->smt_vel_hi[f] = (uint8_t)((f == 3U) ? 127U : ((f + 1U) * 32U - 1U));
                }
                (void)os_engine_emit_sysex_param(eng, pah, (uint8_t)(0x20U + f), pt->smt_slots[f]);
            } else if (f < 8U) {
                uint8_t li = (uint8_t)(f - 4U);
                pt->smt_vel_hi[li] = (uint8_t)clamp_int((int)pt->smt_vel_hi[li] + delta, 0, 127);
                (void)os_engine_emit_sysex_param(eng, pah, (uint8_t)(0x24U + li), pt->smt_vel_hi[li]);
            }
            /* Keep enabled SMT layer upper bounds monotonically ordered */
            uint8_t prev_hi = 0U;
            for (uint8_t li = 0U; li < 4U; ++li) {
                if (pt->smt_vel_hi[li] > 0U) {
                    uint8_t lo = (uint8_t)((prev_hi < 127U) ? (prev_hi + 1U) : 127U);
                    if (pt->smt_vel_hi[li] < lo) pt->smt_vel_hi[li] = lo;
                    prev_hi = pt->smt_vel_hi[li];
                }
            }
            copy_str(ui->status_msg, sizeof(ui->status_msg), "SMT Vel OK");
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
                ls->loop_mode = (uint8_t)wrap_mod((int)ls->loop_mode + delta, 7);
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
                st->rec_rate_idx = (uint8_t)wrap_mod((int)st->rec_rate_idx + delta, 5);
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
                uint32_t max_start = ls->loop_end ? ls->loop_end : ls->frame_count;
                if ((uint32_t)ns < max_start) ls->sample_start = (uint32_t)ns;
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Start Trim updated");
                return;
            }
            if (f == 8U) {
                static const char k_abc[39] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_ ";
                uint8_t pos = ui->rename_pos % 12U;
                char name[17];
                if (os_storage_get_loaded_name(st, sidx, name) != S760_OK) return;
                unsigned len = 0; while (name[len] && len < 12U) ++len;
                while (len <= pos) { name[len++] = ' '; name[len] = '\0'; }
                int cur = 0;
                for (int i = 0; i < 39; ++i) if (k_abc[i] == name[pos]) { cur = i; break; }
                name[pos] = k_abc[wrap_mod(cur + delta, 39)];
                if (os_storage_set_loaded_name(st, sidx, name) != S760_OK) return;
                copy_str(ui->status_msg, sizeof(ui->status_msg), name);
                return;
            }
        } else if (ui->subpage == 3U) {
            if (f == 1U) {
                ui->editor->slice_sens = (uint8_t)clamp_int((int)ui->editor->slice_sens + delta, 1, 100);
                if (sidx < st->loaded_count && st->loaded[sidx].in_use) {
                    (void)os_editor_auto_slice(ui->editor, st, sidx);
                }
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Keymap updated");
                return;
            }
            if (f == 2U) {
                ui->slice_start_key = (uint8_t)clamp_int((int)ui->slice_start_key + delta, 21, 108);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Keymap updated");
                return;
            }
            if (f == 7U) {
                ui->slice_choke_grp = (uint8_t)wrap_mod((int)ui->slice_choke_grp + delta, 17);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Keymap updated");
                return;
            }
            if (sidx < st->loaded_count && st->loaded[sidx].in_use) {
                os_loaded_sample *ls = &st->loaded[sidx];
                if (f == 3U) {
                    ls->low_key = (uint8_t)clamp_int((int)ls->low_key + delta, 0, ls->high_key);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Keymap updated");
                    return;
                }
                if (f == 4U) {
                    ls->high_key = (uint8_t)clamp_int((int)ls->high_key + delta, ls->low_key, 127);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Keymap updated");
                    return;
                }
                if (f == 5U) {
                    ls->root_key = (uint8_t)clamp_int((int)ls->root_key + delta, 21, 108);
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Keymap updated");
                    return;
                }
                if (f == 6U) {
                    ls->zone_group = (uint8_t)wrap_mod((int)ls->zone_group + delta, (int)(OS_MAX_LOADED_SAMPLES + 1U));
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Keymap updated");
                    return;
                }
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
            else if (f == 5U) eng->control_ch = (uint8_t)wrap_mod((int)eng->control_ch + delta, 16);
            else if (f == 6U) eng->sysex_device_id = (uint8_t)clamp_int((int)eng->sysex_device_id + delta, 17, 32);
            else if (f == 7U) eng->lcd_contrast = (uint8_t)clamp_int((int)eng->lcd_contrast + delta, 0, 15);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "System cfg updated");
        } else if (ui->subpage == 1U && f == 0U) {
            ui->mark_slot = (uint8_t)wrap_mod((int)ui->mark_slot + delta, (int)OS_MARK_SLOTS);
            copy_str(ui->status_msg, sizeof(ui->status_msg), "Mark slot selected");
        } else if (ui->subpage == 2U) {
            if (f == 0U) eng->master_freq_idx = (uint8_t)wrap_mod((int)eng->master_freq_idx + delta, 3);
            else if (f == 1U) eng->digital_booster = (uint8_t)clamp_int((int)eng->digital_booster + delta, 0, 3);
            else if (f == 2U) eng->init_drive = (uint8_t)wrap_mod((int)eng->init_drive + delta, 6);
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
                ui->confirm_action = 0U;
                (void)os_editor_mark(ed, ui->mark_slot, ui->screen, ui->focus_idx,
                                     eng ? eng->selected_part : 0U);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Bookmark Marked");
            } else if (f == 1U && ed) {
                ui->confirm_action = 0U;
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
                ui->confirm_action = 0U;
                os_engine_init_performance(eng);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Perf Initialized");
            } else if (f == 3U && st) {
                ui->confirm_action = 0U;
                if (eng) os_engine_panic(eng);
                (void)os_editor_defrag_wave_ram(st);
                ui->ram_used_kb = (st->next_wave_word > OS_WAVE_USER_BASE)
                    ? (uint16_t)((st->next_wave_word - OS_WAVE_USER_BASE) >> 9) : 0U;
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Wave RAM Defragged");
            } else if (f == 4U && st) {
                if (ui->confirm_action == 1U) {
                    ui->confirm_action = 0U;
                    (void)os_storage_format_roland(st, "S760 NEXT VOL   ");
                    copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
                } else {
                    ui->confirm_action = 1U;
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Confirm FORMAT: F1");
                }
            } else if (f == 5U && st) {
                ui->confirm_action = 0U;
                st->write_protect = st->write_protect ? 0U : 1U;
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         st->write_protect ? "Write Protect: ON" : "Write Protect: OFF");
            } else if (f == 6U && st && st->loaded_count > 0U) {
                if (ui->confirm_action == 2U) {
                    ui->confirm_action = 0U;
                    uint8_t del_idx = (uint8_t)(st->loaded_count - 1U);
                    if (eng) os_engine_panic(eng);
                    (void)os_storage_delete_loaded(st, del_idx);
                    if (ed) {
                        if (st->loaded_count == 0U) ed->active_sample = 0U;
                        else if (ed->active_sample >= st->loaded_count) ed->active_sample = (uint8_t)(st->loaded_count - 1U);
                        ed->wave_valid = 0U;
                    }
                    if (eng) {
                        for (uint8_t p = 0U; p < OS_MAX_PARTS; ++p) {
                            if (eng->parts[p].sample_slot >= st->loaded_count) eng->parts[p].sample_slot = 0U;
                            for (uint8_t l = 0U; l < 4U; ++l) {
                                if (eng->parts[p].smt_slots[l] >= st->loaded_count) eng->parts[p].smt_slots[l] = 0U;
                            }
                        }
                    }
                    copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
                } else {
                    ui->confirm_action = 2U;
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Confirm DEL RAM: F1");
                }
            } else if (f == 7U && ed) {
                ui->confirm_action = 0U;
                (void)os_editor_run_service_diag(ed, st, eng);
                copy_str(ui->status_msg, sizeof(ui->status_msg), "Service Diag: OK");
            } else if (f == 8U && eng && ui->on_midi_tx) {
                ui->confirm_action = 0U;
                int r = os_engine_send_sysex_dump(eng, ui->on_midi_tx, ui->midi_tx_user);
                copy_str(ui->status_msg, sizeof(ui->status_msg),
                         r == S760_OK ? "Sent SysEx Dump!" : "SysEx TX fail");
            }
        } else if (ui->subpage == 2U) {
            if (f == 6U && st && eng) {
                ui->confirm_action = 0U;
                const os_part_config *pt = &eng->parts[eng->selected_part];
                (void)os_storage_save_roland_partial(st, 0U, pt->coarse_tune, pt->tvf_mode,
                                                     pt->tvf_cutoff, pt->tvf_resonance, pt->tvf_env_depth);
                copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
            } else if (f == 7U && st && st->roland_fs.sample_count > 0U) {
                if (ui->confirm_action == 3U) {
                    ui->confirm_action = 0U;
                    (void)os_storage_delete_roland_sample(st, (uint16_t)(st->roland_fs.sample_count - 1U));
                    copy_str(ui->status_msg, sizeof(ui->status_msg), st->summary);
                } else {
                    ui->confirm_action = 3U;
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Confirm DEL DISK:F1");
                }
            } else {
                ui->confirm_action = 0U;
                adjust_focused_param(ui, 1);
            }
        }
    } else if (ui->screen == OS_SCR_SAMPLE && ed && st) {
        if (ui->subpage == 3U) {
            uint8_t sidx = ed->active_sample;
            if (f == 0U) {
                uint8_t grp = 0U;
                if (os_editor_slice_to_keys(ed, st, sidx, ui->slice_start_key, &grp) == S760_OK) {
                    if (eng) {
                        eng->parts[eng->selected_part].sample_slot = sidx;
                        if (ui->slice_choke_grp > 0U) {
                            eng->parts[eng->selected_part].choke_group = ui->slice_choke_grp;
                        }
                    }
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Chops mapped to keys");
                } else {
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Slice->Keys failed");
                }
                return;
            }
            if (f == 8U) {
                if (eng && sidx < st->loaded_count && st->loaded[sidx].in_use) {
                    eng->parts[eng->selected_part].sample_slot = sidx;
                    copy_str(ui->status_msg, sizeof(ui->status_msg), "Assigned to Part");
                }
                return;
            }
            adjust_focused_param(ui, 1);
            return;
        }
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
                if (eng) os_engine_panic(eng);
                (void)os_editor_defrag_wave_ram(st);
                ui->ram_used_kb = (st->next_wave_word > OS_WAVE_USER_BASE)
                    ? (uint16_t)((st->next_wave_word - OS_WAVE_USER_BASE) >> 9) : 0U;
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
            /* Release any previously held audition preview notes before triggering new ones */
            if (ui->audition_rel_ticks > 0U) {
                for (uint8_t ni = 0U; ni < ui->audition_cnt && ni < 3U; ++ni) {
                    os_engine_feed_midi_byte(eng, (uint8_t)(0x80U | (ui->audition_ch & 0x0FU)), st);
                    os_engine_feed_midi_byte(eng, ui->audition_notes[ni], st);
                    os_engine_feed_midi_byte(eng, 0U, st);
                }
                ui->audition_rel_ticks = 0U;
            }
            uint8_t ch = eng->parts[eng->selected_part].midi_ch & 0x0FU;
            uint8_t notes[3] = { ui->audition_note, (uint8_t)(ui->audition_note + 4U), (uint8_t)(ui->audition_note + 7U) };
            uint8_t cnt = eng->preview_chord ? 3U : 1U;
            uint8_t sent = 0U;
            for (uint8_t ni = 0U; ni < cnt; ++ni) {
                if (notes[ni] > 127U) break;
                os_engine_feed_midi_byte(eng, (uint8_t)(0x90U | ch), st);
                os_engine_feed_midi_byte(eng, notes[ni], st);
                os_engine_feed_midi_byte(eng, 100U, st);
                ui->audition_notes[sent++] = notes[ni];
            }
            ui->audition_ch = ch;
            ui->audition_cnt = sent;
            ui->audition_rel_ticks = sent ? 30U : 0U; /* ~240ms hold so attack/sustain sounds cleanly */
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

static void ui_handle_input_core(os_ui_state *ui, const os_input_event *ev,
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
                row >= 6U && row <= 13U) {
                uint8_t p = (uint8_t)(row - 6U);
                if (p < 8U) {
                    uint8_t pidx = (uint8_t)((ui->part_bank & 1U) * 8U + p);
                    os_part_config *rp = &ui->engine->parts[pidx];
                    ui->focus_idx = pidx;
                    ui->engine->selected_part = pidx;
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
                    ui_copy_loaded_name(ui->status_msg, ui->storage, pt->sample_slot);
                    os_ui_sync_lcd(ui, lcd);
                    return;
                }
            }
            if (!ui->jump_open && ui->screen != OS_SCR_BROWSER && row >= 2U && row < 23U) {
                uint8_t add_plus1 = 1U;
                if (ui->screen == OS_SCR_PATCH && ui->subpage == 0U && row >= 16U && row <= 19U && col >= 2U) {
                    uint8_t t = (uint8_t)((col - 2U) / 6U);
                    if (t < 6U) ui->focus_idx = t;
                } else if (ui->screen == OS_SCR_MIXER && col >= 6U && col < 38U) {
                    uint8_t ch = (uint8_t)((col - 6U) / 4U);
                    if (ch < 8U) {
                        uint8_t pidx = (uint8_t)((ui->part_bank & 1U) * 8U + ch);
                        if (row >= 14U && row <= 16U) ui->focus_idx = (uint16_t)(OS_MAX_PARTS * 2U + pidx);
                        else if (row >= 11U && row <= 13U) ui->focus_idx = (uint16_t)(OS_MAX_PARTS + pidx);
                        else ui->focus_idx = pidx;
                    }
                } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 1U && row == 22U && col >= 2U && col <= 14U) {
                    ui->focus_idx = 8U;
                    local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
                    add_plus1 = 0U;
                } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 2U && row == 22U && col >= 2U && col <= 24U) {
                    ui->focus_idx = 8U;
                    if (col <= 9U) local_ev.actions |= OS_ACT_CONFIRM;
                    else local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
                    add_plus1 = 0U;
                } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 3U && row == 22U && col >= 2U && col <= 20U) {
                    ui->focus_idx = 8U;
                    local_ev.actions |= OS_ACT_CONFIRM;
                    add_plus1 = 0U;
                } else if (row >= 6U && row <= 20U &&
                           ((ui->screen == OS_SCR_PERFORM && ui->subpage > 0U) ||
                            (ui->screen == OS_SCR_PATCH && ui->subpage > 0U) ||
                            ui->screen == OS_SCR_SYSTEM)) {
                    uint8_t r = (uint8_t)((row - 6U) >> 1);
                    if ((int)r <= current_max_focus(ui)) ui->focus_idx = r;
                }
                if (add_plus1) local_ev.value_delta = (int16_t)(local_ev.value_delta + 1);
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
                   row >= 6U && row <= 13U) {
            uint8_t p = (uint8_t)(row - 6U);
            if (p < 8U) {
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
                    ui_copy_loaded_name(ui->status_msg, ui->storage, rp->sample_slot);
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
                ui_copy_loaded_name(ui->status_msg, ui->storage, pt->sample_slot);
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
            ui_copy_loaded_name(ui->status_msg, ui->storage, ui->editor->active_sample);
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
        } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 3U && row == 22U && col >= 2U && col <= 20U) {
            ui->focus_idx = 8U;
            local_ev.actions |= OS_ACT_CONFIRM;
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
                if ((ui->screen == OS_SCR_SAMPLE && ((ui->subpage < 3U && r < 6U) || (ui->subpage == 3U && r == 0U))) ||
                    (ui->screen == OS_SCR_SYSTEM && (ui->subpage == 1U || (ui->subpage == 2U && (r == 6U || r == 7U))))) {
                    local_ev.actions |= OS_ACT_CONFIRM;
                } else {
                    ui->confirm_action = 0U;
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
        if ((ui->screen == OS_SCR_PERFORM && ui->subpage == 0U) || ui->screen == OS_SCR_MIXER) {
            uint8_t pidx = (uint8_t)(ui->focus_idx % OS_MAX_PARTS);
            ui->part_bank = (pidx >= 8U) ? 1U : 0U;
            if (ui->engine) ui->engine->selected_part = pidx;
        }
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
                ui_select_loaded_sample(ui, sidx);
                if (ui->engine) {
                    os_part_config *pt = &ui->engine->parts[ui->engine->selected_part];
                    if (ui->storage->roland_patch_valid) {
                        pt->coarse_tune   = ui->storage->roland_coarse_tune;
                        pt->tvf_mode      = ui->storage->roland_tvf_mode;
                        pt->tvf_cutoff    = ui->storage->roland_tvf_cutoff;
                        pt->tvf_resonance = ui->storage->roland_tvf_reso;
                        pt->tvf_env_depth = ui->storage->roland_tvf_env;
                        ui->storage->roland_patch_valid = 0U;
                    }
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

void os_ui_handle_input(os_ui_state *ui, const os_input_event *ev,
                        os_gfx_ctx *gfx, os_lcd_ctx *lcd) {
    if (!ui || !ev) return;
    uint8_t prev_scr_c = ui->screen;
    uint8_t prev_sub_c = ui->subpage;
    uint16_t prev_foc_c = ui->focus_idx;
    uint8_t prev_conf_c = ui->confirm_action;
    uint8_t prev_theme = ui->theme;
    if (ui->confirm_action && !(ev->actions & (OS_ACT_CONFIRM | OS_ACT_PTR_CLICK))) {
        ui->confirm_action = 0U;
    }
    os_engine_ctx *eng = ui->engine;
    uint8_t prev_scr  = ui->screen;
    uint8_t prev_sub  = ui->subpage;
    uint8_t prev_part = eng ? eng->selected_part : 0U;

    ui_handle_input_core(ui, ev, gfx, lcd);
    /* Only clear a previously armed confirmation on focus/screen change (never wipe one just armed by click!) */
    if (prev_conf_c && (ui->screen != prev_scr_c || ui->subpage != prev_sub_c || ui->focus_idx != prev_foc_c)) {
        ui->confirm_action = 0U;
    }
    if (gfx && ui->theme != prev_theme) {
        gfx->bg_color = os_ui_palette(ui->theme)->bg;
    }

    if (eng) {
        eng->ui_screen  = ui->screen;
        eng->ui_subpage = ui->subpage;
        if (ui->screen != prev_scr) {
            (void)os_engine_emit_sysex_param(eng, 0x00U, 0x0AU, ui->screen);
        }
        if (ui->subpage != prev_sub || ui->screen != prev_scr) {
            (void)os_engine_emit_sysex_param(eng, 0x00U, 0x0BU, ui->subpage);
        }
        if (eng->selected_part != prev_part) {
            (void)os_engine_emit_sysex_param(eng, 0x00U, 0x00U, eng->selected_part);
        }
    }
}

/* Pre-hardware-text 320x200 software renderers (top/bottom bars, browser, perform,
 * mixer, system, jump overlay) were superseded by the 40x25 hardware text plane
 * in os_text.c; only PATCH P1 (TVF/TVA curves) and SAMPLE P1 (waveform) use os_ui_draw. */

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
    }
    /* Subpages P2..P5 are rendered on the hardware 40x25 text plane (os_text.c). */
    (void)line; (void)num;
}

typedef struct {
    const os_ui_state *ui;
    const uint16_t *wave_rows;
    uint16_t slices[OS_MAX_SLICES];
    uint16_t loop_start_x;
    uint16_t loop_end_x;
    uint8_t slice_count;
    uint8_t has_loop_markers;
} os_ui_render;

extern void (*os_render_yield_hook)(void);

static void prepare_sample_body(os_ui_render *render, const os_loaded_sample *sample) {
    const os_editor_ctx *ed = render->ui->editor;
    os_storage_ctx *st = render->ui->storage;
    /* This foreground render borrows the CD/DSP buffer until the last scanline.
     * Nested MIDI service defers storage and OTA writes until the render returns. */
    uint16_t *rows = os_cd_scratch_words;
    st->cached_cd_valid = 0U;
    uint8_t cache_ok = OS_SOURCE_WAVE_CACHE_HAS(sample);
    if (cache_ok) {
        uint32_t base = OS_WAVE_CACHE_BASE +
            (uint32_t)OS_SOURCE_WAVE_CACHE_SLOT(sample) * OS_WAVE_CACHE_WORDS;
        for (uint16_t c = 0U; c < OS_WAVE_COLS; c += 8U) {
            if (s760_wave_transfer(st->media, 0U, base + c, &rows[c], 16U, 30000U) != S760_OK) {
                cache_ok = 0U;
                break;
            }
            if (os_render_yield_hook) os_render_yield_hook();
        }
    }
    for (uint16_t c = 0U; c < OS_WAVE_COLS; ++c) {
        int8_t hi = cache_ok ? (int8_t)(rows[c] >> 8) : ed->wave_max[c / 2U];
        int8_t lo = cache_ok ? (int8_t)(rows[c] & 0xFFU) : ed->wave_min[c / 2U];
        int16_t top = (int16_t)(84 - ((int16_t)hi * 32) / 128);
        int16_t bottom = (int16_t)(84 - ((int16_t)lo * 32) / 128);
        if (top < 52) top = 52;
        if (bottom > 116) bottom = 116;
        if (bottom < top) bottom = top;
        rows[c] = (uint16_t)(((uint16_t)top << 8) | (uint16_t)bottom);
    }
    render->wave_rows = rows;
    if (sample->frame_count > 0U) {
        for (uint8_t s = 1U; s < ed->slice_count; ++s) {
            render->slices[render->slice_count++] =
                (uint16_t)(16U + (ed->slices[s] * 287UL) / sample->frame_count);
        }
        render->loop_start_x = (uint16_t)(16U + (sample->loop_start * 287UL) / sample->frame_count);
        render->loop_end_x = (uint16_t)(16U + (sample->loop_end * 287UL) / sample->frame_count);
        render->has_loop_markers = 1U;
    }
}

static void draw_sample_body(os_gfx_ctx *gfx, const os_ui_render *render, const os_palette *pal) {
    os_gfx_card(gfx, 12U, 48U, 296U, 72U, pal->bg, pal->border);
    os_gfx_hline(gfx, 16U, 84U, 288U, pal->surface);
    if (render->wave_rows) {
        uint16_t y = gfx->active_y;
        if (y >= 52U && y <= 116U) {
            for (uint16_t c = 0U; c < OS_WAVE_COLS; ++c) {
                uint16_t span = render->wave_rows[c];
                if (y >= (span >> 8) && y <= (span & 0xFFU)) {
                    os_gfx_pixel(gfx, (uint16_t)(16U + c), y, pal->text);
                }
            }
        }
        if (render->has_loop_markers) {
            for (uint8_t s = 0U; s < render->slice_count; ++s) {
                os_gfx_vline(gfx, render->slices[s], 52U, 64U, OS_COL_RED);
            }
            os_gfx_vline(gfx, render->loop_start_x, 50U, 68U, pal->ok);
            os_gfx_vline(gfx, render->loop_end_x, 50U, 68U, pal->warn);
        }
    } else {
        os_gfx_text_fit(gfx, 36U, 80U, 260U, "Append/Record a sample to edit", pal->text_dim);
    }
}

static void os_ui_draw(os_gfx_ctx *gfx, void *user) {
    const os_ui_render *render = (const os_ui_render *)user;
    const os_ui_state *ui = render->ui;
    if (ui->jump_open) return;
    const os_palette *pal = os_ui_palette(ui->theme);
    if (ui->screen == OS_SCR_PATCH && ui->subpage == 0U && ui->engine) {
        draw_patch_body(gfx, ui, pal);
    } else if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 0U) {
        draw_sample_body(gfx, render, pal);
    }
}

int os_ui_present_gfx(os_gfx_ctx *gfx, const os_ui_state *ui) {
    if (!gfx || !ui || (!gfx->dirty_count && !gfx->full_dirty)) return 0;
    os_ui_render render = { 0 };
    render.ui = ui;
    if (!ui->jump_open && ui->screen == OS_SCR_SAMPLE && ui->subpage == 0U &&
        ui->editor && ui->editor->wave_valid && ui->storage &&
        ui->editor->active_sample < ui->storage->loaded_count) {
        prepare_sample_body(&render, &ui->storage->loaded[ui->editor->active_sample]);
    }
    return os_gfx_present(gfx, os_ui_draw, &render);
}
