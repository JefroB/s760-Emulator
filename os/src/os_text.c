#include "os_text.h"
#include <string.h>

#if defined(__clang__) || defined(__GNUC__)
#define OS_TXT_NOINLINE __attribute__((noinline))
#else
#define OS_TXT_NOINLINE
#endif

/* Ultra-compact 80-byte single-row staging buffer (saves 1,920 B of near RAM). */
static uint16_t s_row_buf[OS_TXT_COLS];
static uint8_t  s_active_row;

static const char *txt_loaded_name(const os_storage_ctx *st, uint8_t idx, char out[17]) {
    if (os_storage_get_loaded_name(st, idx, out) != S760_OK) out[0] = '\0';
    return out;
}

static void txt_window_transparent(os_text_ctx *txt, uint8_t r0, uint8_t r1, uint8_t c0, uint8_t c1) {
    (void)txt;
    if (s_active_row < r0 || s_active_row > r1) return;
    for (uint8_t c = c0; c <= c1 && c < OS_TXT_COLS; ++c) {
        s_row_buf[c] = 0x0020U; /* transparent: shows 320x200 graphics behind */
    }
}

static OS_TXT_NOINLINE void txt_put(os_text_ctx *txt, uint8_t row, uint8_t col, uint8_t attr, const char *s) {
    (void)txt;
    if (!s || row != s_active_row) return;
    uint16_t hi = (uint16_t)attr << 8;
    while (*s && col < OS_TXT_COLS) {
        uint8_t ch = (uint8_t)*s++;
        if (ch < 0x20U || ch > 0x7EU) ch = '?';
        s_row_buf[col++] = hi | ch;
    }
}

static OS_TXT_NOINLINE void txt_put_fit(os_text_ctx *txt, uint8_t row, uint8_t col, uint8_t max_w, uint8_t attr, const char *s) {
    (void)txt;
    if (!s || row != s_active_row || !max_w) return;
    uint16_t hi = (uint16_t)attr << 8;
    for (uint8_t i = 0; i < max_w && s[i] && (uint8_t)(col + i) < OS_TXT_COLS; ++i) {
        uint8_t ch = (uint8_t)s[i];
        if (ch < 0x20U || ch > 0x7EU) ch = '?';
        s_row_buf[col + i] = hi | ch;
    }
}

static OS_TXT_NOINLINE void txt_fill_row(os_text_ctx *txt, uint8_t row, uint8_t c0, uint8_t c1, uint8_t attr, char ch) {
    (void)txt;
    if (row != s_active_row) return;
    uint16_t cell = ((uint16_t)attr << 8) | (uint8_t)ch;
    for (uint8_t c = c0; c <= c1 && c < OS_TXT_COLS; ++c) {
        s_row_buf[c] = cell;
    }
}

static void fmt_u(char *dst, uint16_t val) {
    char tmp[6];
    unsigned n = 0;
    if (val == 0U) { dst[0] = '0'; dst[1] = '\0'; return; }
    while (val > 0U && n < 5U) { tmp[n++] = (char)('0' + (val % 10U)); val /= 10U; }
    for (unsigned i = 0; i < n; ++i) dst[i] = tmp[n - 1U - i];
    dst[n] = '\0';
}

static void fmt_i(char *dst, int16_t val) {
    if (val < 0) { *dst++ = '-'; fmt_u(dst, (uint16_t)(-val)); }
    else { fmt_u(dst, (uint16_t)val); }
}

static void fmt_u2(char *dst, uint8_t v) {
    dst[0] = (char)('0' + ((v / 10U) % 10U));
    dst[1] = (char)('0' + (v % 10U));
    dst[2] = '\0';
}

static OS_TXT_NOINLINE void txt_kv_row(os_text_ctx *txt, uint8_t row, uint8_t sel, const char *k, const char *v) {
    uint8_t a = sel ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE;
    uint8_t va = sel ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN;
    txt_fill_row(txt, row, 1U, 38U, a, ' ');
    txt_put(txt, row, 2U, a, sel ? ">" : " ");
    txt_put_fit(txt, row, 4U, 20U, a, k);
    txt_put(txt, row, 24U, a, ":");
    txt_put_fit(txt, row, 26U, 12U, va, v);
}

void os_text_init(os_text_ctx *txt, os_text_row_fn flush_row, void *flush_user) {
    if (!txt) return;
    memset(txt, 0, sizeof(*txt));
    txt->flush_row = flush_row;
    txt->flush_user = flush_user;
}

uint8_t os_text_screen_has_gfx(const os_ui_state *ui) {
    if (!ui || ui->jump_open) return 0U;
    if (ui->screen == OS_SCR_PATCH && ui->subpage == 0U) return 1U;
    if (ui->screen == OS_SCR_SAMPLE && ui->subpage == 0U) return 1U;
    return 0U;
}

static OS_TXT_NOINLINE void render_browser(os_text_ctx *txt, const os_ui_state *ui) {
    static const char *const devs[OS_DEV_COUNT] = { "HD0", "HD1", "CD2", "CD3", "CD4", "FDD" };
    const os_storage_ctx *st = ui->storage;
    uint8_t active_dev = st ? st->active_dev : 0U;

    /* Row 3: Device pills HD0..FDD + volume badge */
    for (uint8_t d = 0; d < OS_DEV_COUNT; ++d) {
        uint8_t col = (uint8_t)(1U + d * 4U);
        uint8_t attr = (d == active_dev) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN;
        txt_put(txt, 3U, col, attr, devs[d]);
    }
    const char *badge = "No Media";
    uint8_t bcol = OS_TA_CYAN;
    if (st && st->bluescsi_active && st->browse_level == OS_BROWSE_IMAGES) { badge = "BlueSCSI"; bcol = OS_TA_GREEN; }
    else if (st && st->mounted_fs == OS_FS_ROLAND) { badge = "Roland Vol"; bcol = OS_TA_GREEN; }
    else if (st && st->mounted_fs == OS_FS_AKAI) { badge = (st->browse_level == OS_BROWSE_VOLUMES) ? "Akai Vols" : "Akai S1000"; bcol = OS_TA_YELLOW; }
    else if (st && st->mounted_fs == OS_FS_FAT16) { badge = "FAT16 WAV"; bcol = OS_TA_YELLOW; }
    txt_put_fit(txt, 3U, 27U, 12U, bcol, badge);

    /* Rows 6..17: 6 visible items (2 rows apart for easy click/readability) */
    if (st && st->window_count > 0U) {
        for (uint8_t row = 0; row < st->window_count && row < 6U; ++row) {
            uint8_t ry = (uint8_t)(6U + row * 2U);
            uint16_t abs_idx = (uint16_t)(st->window_start + row);
            const os_browse_item *it = &st->window_items[row];
            uint8_t sel = (abs_idx == ui->focus_idx);
            uint8_t attr = sel ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE;
            uint8_t tattr = sel ? (OS_TA_CYAN | OS_TA_INV) : OS_TA_CYAN;
            txt_fill_row(txt, ry, 1U, 38U, attr, ' ');
            txt_put(txt, ry, 2U, tattr, it->tag);
            txt_put_fit(txt, ry, 7U, 31U, attr, it->name);
        }
    } else {
        txt_put(txt, 7U, 2U, OS_TA_CYAN, "Insert Roland/Akai/WAV or BlueSCSI");
        txt_put(txt, 9U, 2U, OS_TA_CYAN, "Click HD0..FDD or press L/R arrows");
    }

    txt_put_fit(txt, 20U, 2U, 36U, OS_TA_CYAN,
                (st && st->summary[0]) ? st->summary : "Roland/Akai/WAV [F3 Audition]");
    if (st && st->item_count > 0U) {
        char cur[6], tot[6], ctr[13];
        fmt_u(cur, (uint16_t)(ui->focus_idx + 1U));
        fmt_u(tot, st->item_count);
        unsigned p = 0;
        for (unsigned i = 0; cur[i] && p < 5U; ++i) ctr[p++] = cur[i];
        ctr[p++] = '/';
        for (unsigned i = 0; tot[i] && p < 12U; ++i) ctr[p++] = tot[i];
        ctr[p] = '\0';
        txt_put_fit(txt, 21U, 2U, 12U, OS_TA_YELLOW, ctr);
        if (st->item_count > 6U) {
            txt_put(txt, 21U, 27U, OS_TA_CYAN | OS_TA_INV, " PG- ");
            txt_put(txt, 21U, 33U, OS_TA_CYAN | OS_TA_INV, " PG+ ");
        }
    }
}

static OS_TXT_NOINLINE void render_perform(os_text_ctx *txt, const os_ui_state *ui) {
    char num[8];
    const os_engine_ctx *eng = ui->engine;
    if (!eng) return;
    const os_part_config *pt = &eng->parts[eng->selected_part];
    txt_put(txt, 3U, 2U, OS_TA_YELLOW,
            ui->subpage == 0U ? "PERFORM P1/4: PARTS & MIDI" :
            ui->subpage == 1U ? "PERFORM P2/4: PART SETUP & SETLIST" :
            ui->subpage == 2U ? "PERFORM P3/4: MIDI RX FILTERS" :
                                "PERFORM P4/4: OUTPUT EQ");
    if (ui->subpage == 0U) {
        txt_put(txt, 3U, 30U, OS_TA_CYAN | OS_TA_INV, (ui->part_bank & 1U) ? " BNK:9-16" : " BNK:1-8 ");
    }
    txt_fill_row(txt, 4U, 1U, 38U, OS_TA_CYAN, '-');

    if (ui->subpage == 0U) {
        uint8_t base_p = (uint8_t)((ui->part_bank & 1U) * 8U);
        for (uint8_t p = 0; p < 8U; ++p) {
            uint8_t pidx = (uint8_t)(base_p + p);
            uint8_t ry = (uint8_t)(6U + p);
            const os_part_config *rp = &eng->parts[pidx];
            uint8_t sel = (pidx == (ui->focus_idx % OS_MAX_PARTS));
            uint8_t attr = sel ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE;
            txt_fill_row(txt, ry, 1U, 38U, attr, ' ');
            char pname[11];
            uint8_t pnum = (uint8_t)(pidx + 1U);
            unsigned po = 0;
            pname[po++] = 'P';
            if (pnum >= 10U) pname[po++] = (char)('0' + (pnum / 10U));
            pname[po++] = (char)('0' + (pnum % 10U));
            pname[po++] = ':';
            char loaded_name[17];
            const char *sn = (s_active_row == ry && ui->storage && ui->storage->loaded_count > 0U && rp->sample_slot < ui->storage->loaded_count)
                           ? txt_loaded_name(ui->storage, rp->sample_slot, loaded_name) : "(Empty)";
            for (unsigned k = 0; po < 10U && sn[k]; ++k) pname[po++] = sn[k];
            pname[po] = '\0';
            txt_put_fit(txt, ry, 2U, 10U, attr, pname);
            /* Solid colored block level meter (no ASCII brackets/equals) */
            uint8_t filled = (uint8_t)(((uint16_t)rp->level * 12U) / 127U);
            uint8_t battr = rp->mute ? (OS_TA_RED | OS_TA_INV) : (OS_TA_GREEN | OS_TA_INV);
            if (filled > 0U) txt_fill_row(txt, ry, 12U, (uint8_t)(11U + filled), battr, ' ');
            if (filled < 12U) txt_fill_row(txt, ry, (uint8_t)(12U + filled), 23U, OS_TA_BLUE | OS_TA_INV, ' ');
            fmt_u(num, rp->level);
            txt_put_fit(txt, ry, 25U, 3U, attr, num);
            txt_put(txt, ry, 29U, rp->mute ? (OS_TA_RED | OS_TA_INV) : OS_TA_GREEN,
                    rp->mute ? "MUTE" : "ACTV");
            char ch_lbl[5];
            ch_lbl[0] = 'C'; ch_lbl[1] = 'H';
            fmt_u2(ch_lbl + 2, (uint8_t)(rp->midi_ch + 1U));
            txt_put(txt, ry, 34U, rp->solo ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN,
                    rp->solo ? "SOLO" : ch_lbl);
        }
    } else if (ui->subpage == 1U) {
        fmt_u(num, (uint16_t)(pt->midi_ch + 1U)); txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "MIDI Channel", num);
        fmt_i(num, pt->pan);                      txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "Stereo Pan", num);
        fmt_u(num, (uint16_t)(pt->out_bus + 1U)); txt_kv_row(txt, 10U, ui->focus_idx == 2U, "Output Bus", num);
        txt_kv_row(txt, 12U, ui->focus_idx == 3U, "Solo Mode", pt->solo ? "ON" : "OFF");
        txt_kv_row(txt, 14U, ui->focus_idx == 4U, "Init Performance", "[OK]");
        txt_kv_row(txt, 16U, ui->focus_idx == 5U, "Delete Part", "[OK]");
        txt_kv_row(txt, 18U, ui->focus_idx == 6U, "Save Setlist 1", "[OK]");
        txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Recall Setlist 1", "[OK]");
    } else if (ui->subpage == 2U) {
        static const char *const rxn[6] = { "RX Prog Chg", "RX Pitch Bend", "RX Mod Wheel", "RX Aftertouch", "RX Hold Pedal", "RX Volume" };
        for (uint8_t i = 0; i < 6U; ++i) {
            txt_kv_row(txt, (uint8_t)(6U + i * 2U), ui->focus_idx == i, rxn[i], (pt->rx_flags & (1U << i)) ? "ON" : "OFF");
        }
        fmt_i(num, pt->transpose); txt_kv_row(txt, 18U, ui->focus_idx == 6U, "Transpose", num);
        static const char *const cv[3] = { "LINEAR", "SOFT", "HARD" };
        txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Vel Curve", cv[pt->vel_curve % 3U]);
    } else {
        const os_eq_band *eq = &eng->out_eq[ui->eq_bus % OS_MAX_EQ_BUSES];
        fmt_u(num, (uint16_t)(ui->eq_bus + 1U)); txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "EQ Output Bus", num);
        fmt_u(num, eq->low_freq_hz);             txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "Low Freq (Hz)", num);
        fmt_i(num, eq->low_gain_db);             txt_kv_row(txt, 10U, ui->focus_idx == 2U, "Low Gain (dB)", num);
        fmt_u(num, eq->high_freq_hz);            txt_kv_row(txt, 12U, ui->focus_idx == 3U, "High Freq (Hz)", num);
        fmt_i(num, eq->high_gain_db);            txt_kv_row(txt, 14U, ui->focus_idx == 4U, "High Gain (dB)", num);
        fmt_u(num, eq->q_factor);                txt_kv_row(txt, 16U, ui->focus_idx == 5U, "EQ Q Factor", num);
        txt_kv_row(txt, 18U, ui->focus_idx == 6U, "EQ Bypass", eq->bypass ? "BYPASS" : "ACTIVE");
    }
}

static OS_TXT_NOINLINE void render_patch(os_text_ctx *txt, const os_ui_state *ui) {
    char num[8];
    const os_engine_ctx *eng = ui->engine;
    if (!eng) return;
    const os_part_config *pt = &eng->parts[eng->selected_part];
    uint8_t pnum = (uint8_t)(eng->selected_part + 1U);
    char plbl[5];
    plbl[0] = 'P';
    if (pnum >= 10U) {
        plbl[1] = (char)('0' + (pnum / 10U));
        plbl[2] = (char)('0' + (pnum % 10U));
        plbl[3] = ' ';
    } else {
        plbl[1] = (char)('0' + pnum);
        plbl[2] = ' ';
        plbl[3] = ' ';
    }
    plbl[4] = '\0';
    txt_put(txt, 3U, 1U, OS_TA_YELLOW | OS_TA_INV, plbl);
    const char *sname = "(No Sample)";
    char loaded_name[17];
    if (s_active_row == 3U && ui->storage && ui->storage->loaded_count > 0U && pt->sample_slot < ui->storage->loaded_count) {
        sname = txt_loaded_name(ui->storage, pt->sample_slot, loaded_name);
    }
    txt_put_fit(txt, 3U, 6U, 18U, OS_TA_CYAN | OS_TA_INV, sname);
    txt_put(txt, 3U, 26U, OS_TA_YELLOW,
            ui->subpage == 0U ? "P1/5 TVF/TVA" :
            ui->subpage == 1U ? "P2/5 SPLITS " :
            ui->subpage == 2U ? "P3/5 LFO/SMT" :
            ui->subpage == 3U ? "P4/5 ENV/MOD" :
                                "P5/5 SMT VEL");

    if (ui->subpage == 0U) {
        /* Transparent window (rows 6..14) exposes real 320x200 TVF & TVA curves! */
        txt_window_transparent(txt, 6U, 14U, 1U, 38U);
        static const char *const pnames[6] = { "MODE", "CUT ", "RES ", "ENV ", "ATK ", "REL " };
        const char *mstr = (pt->tvf_mode == S760_TVF_HPF) ? "HPF" :
                           (pt->tvf_mode == S760_TVF_BPF) ? "BPF" :
                           (pt->tvf_mode == S760_TVF_BYPASS) ? "BYP" : "LPF";
        for (uint8_t t = 0; t < 6U; ++t) {
            uint8_t col = (uint8_t)(2U + t * 6U);
            uint8_t sel = (ui->focus_idx < 6U && t == ui->focus_idx);
            txt_put(txt, 16U, col, sel ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE, pnames[t]);
            if (t == 0U) txt_put(txt, 18U, col, OS_TA_CYAN, mstr);
            else {
                uint16_t v = (t == 1U) ? pt->tvf_cutoff : (t == 2U) ? pt->tvf_resonance :
                             (t == 3U) ? (uint16_t)(pt->tvf_env_depth + 64) :
                             (t == 4U) ? pt->tva_attack : pt->tva_release;
                fmt_u(num, v);
                txt_put_fit(txt, 18U, col, 4U, OS_TA_CYAN, num);
            }
        }
        txt_put(txt, 20U, 2U, OS_TA_CYAN, "L=-1 R=+1 Drag=Sweep");
        txt_put(txt, 20U, 24U, (ui->focus_idx == 6U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, " TMPL:A-J ");
    } else if (ui->subpage == 1U) {
        fmt_u(num, pt->key_low);       txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "Key Split Low", num);
        fmt_u(num, pt->key_high);      txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "Key Split High", num);
        static const char *const km[3] = { "POLY", "MONO", "LEGATO" };
        txt_kv_row(txt, 10U, ui->focus_idx == 2U, "Key Assign", km[pt->key_assign % 3U]);
        fmt_i(num, pt->coarse_tune);   txt_kv_row(txt, 12U, ui->focus_idx == 3U, "Coarse Tune", num);
        fmt_i(num, pt->fine_tune);     txt_kv_row(txt, 14U, ui->focus_idx == 4U, "Fine Tune (ct)", num);
        fmt_i(num, pt->octave_shift);  txt_kv_row(txt, 16U, ui->focus_idx == 5U, "Octave Shift", num);
        fmt_u(num, pt->tva_decay);     txt_kv_row(txt, 18U, ui->focus_idx == 6U, "TVA Decay", num);
        if (pt->choke_group == 0U) {
            txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Choke Group", "OFF");
        } else {
            char cg[5]; cg[0] = 'E'; cg[1] = 'X'; fmt_u2(cg + 2, pt->choke_group);
            txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Choke Group", cg);
        }
    } else if (ui->subpage == 2U) {
        fmt_u(num, pt->smt_slots[0]); txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "SMT Layer 1", num);
        fmt_u(num, pt->smt_slots[1]); txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "SMT Layer 2", num);
        fmt_u(num, pt->smt_slots[2]); txt_kv_row(txt, 10U, ui->focus_idx == 2U, "SMT Layer 3", num);
        fmt_u(num, pt->smt_slots[3]); txt_kv_row(txt, 12U, ui->focus_idx == 3U, "SMT Layer 4", num);
        static const char *const lwf[5] = { "TRI", "SUP", "SDW", "SQU", "RND" };
        txt_kv_row(txt, 14U, ui->focus_idx == 4U, "LFO Waveform", lwf[pt->lfo_waveform % 5U]);
        fmt_u(num, pt->lfo_rate);        txt_kv_row(txt, 16U, ui->focus_idx == 5U, "LFO Rate", num);
        fmt_i(num, pt->lfo_tvf_depth);   txt_kv_row(txt, 18U, ui->focus_idx == 6U, "LFO TVF Depth", num);
        fmt_u(num, ui->audition_note);   txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Audition Key", num);
    } else if (ui->subpage == 3U) {
        static const char *const att[5] = { "OFF", "CUT", "RES", "LVL", "LFO" };
        fmt_u(num, pt->tva_sustain);     txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "TVA Sustain", num);
        fmt_i(num, pt->tvf_key_follow);  txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "TVF KeyFollow", num);
        fmt_u(num, pt->tvf_attack);      txt_kv_row(txt, 10U, ui->focus_idx == 2U, "TVF Attack", num);
        fmt_u(num, pt->analog_feel);     txt_kv_row(txt, 12U, ui->focus_idx == 3U, "Analog Feel", num);
        fmt_u(num, pt->bend_range);      txt_kv_row(txt, 14U, ui->focus_idx == 4U, "Bend Range", num);
        txt_kv_row(txt, 16U, ui->focus_idx == 5U, "Aftertouch Tgt", att[pt->at_target % 5U]);
        fmt_i(num, pt->lfo_pitch_depth); txt_kv_row(txt, 18U, ui->focus_idx == 6U, "LFO Pitch Dep", num);
        fmt_u(num, pt->vel_xfade);       txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Vel Crossfade", num);
    } else {
        /* P5/5: 4-Layer SMT Source (Sample / Set) & Custom Velocity Upper Thresholds */
        const os_storage_ctx *st = ui->storage;
        for (uint8_t li = 0U; li < 4U; ++li) {
            char lbl[16], val[14];
            lbl[0]='S'; lbl[1]='M'; lbl[2]='T'; lbl[3]=' '; lbl[4]='L';
            lbl[5]=(char)('1' + li); lbl[6]=' '; lbl[7]='S'; lbl[8]='r'; lbl[9]='c'; lbl[10]='\0';
            uint8_t sl = pt->smt_slots[li];
            if (st && sl < st->loaded_count && st->loaded[sl].in_use && st->loaded[sl].zone_group > 0U) {
                val[0]='G'; fmt_u2(val + 1, st->loaded[sl].zone_group);
                val[3]='('; val[4]='S'; fmt_u2(val + 5, (uint8_t)(sl + 1U)); val[7]=')'; val[8]='\0';
            } else {
                val[0]='S'; fmt_u2(val + 1, (uint8_t)(sl + 1U)); val[3]='\0';
            }
            txt_kv_row(txt, (uint8_t)(6U + li * 2U), ui->focus_idx == li, lbl, val);
        }
        for (uint8_t li = 0U; li < 4U; ++li) {
            char lbl[16], val[14];
            lbl[0]='S'; lbl[1]='M'; lbl[2]='T'; lbl[3]=' '; lbl[4]='L';
            lbl[5]=(char)('1' + li); lbl[6]=' '; lbl[7]='V'; lbl[8]='e'; lbl[9]='l';
            lbl[10]='H'; lbl[11]='i'; lbl[12]='\0';
            if (pt->smt_vel_hi[li] == 0U) {
                txt_kv_row(txt, (uint8_t)(14U + li * 2U), ui->focus_idx == (uint16_t)(4U + li), lbl, "OFF");
            } else {
                uint8_t lo = os_engine_smt_vel_lo(pt, li);
                char b_lo[6], b_hi[6];
                fmt_u(b_lo, lo);
                fmt_u(b_hi, pt->smt_vel_hi[li]);
                unsigned p = 0U;
                for (unsigned k = 0U; b_lo[k] && p < 4U; ++k) val[p++] = b_lo[k];
                val[p++] = '-';
                for (unsigned k = 0U; b_hi[k] && p < 12U; ++k) val[p++] = b_hi[k];
                val[p] = '\0';
                txt_kv_row(txt, (uint8_t)(14U + li * 2U), ui->focus_idx == (uint16_t)(4U + li), lbl, val);
            }
        }
    }
}

static OS_TXT_NOINLINE void render_sample(os_text_ctx *txt, const os_ui_state *ui) {
    const os_storage_ctx *st = ui->storage;
    uint8_t sidx = ui->editor ? ui->editor->active_sample : 0U;
    if (st && st->loaded_count > 0U && sidx < st->loaded_count) {
        char tag[6];
        tag[0] = 'S'; fmt_u2(tag + 1, (uint8_t)(sidx + 1U)); tag[3] = '/';
        tag[4] = '\0';
        txt_put(txt, 3U, 1U, OS_TA_YELLOW | OS_TA_INV, tag);
        if (s_active_row == 3U) {
            char loaded_name[17];
            txt_put_fit(txt, 3U, 6U, 18U, OS_TA_CYAN | OS_TA_INV, txt_loaded_name(st, sidx, loaded_name));
        }
    } else {
        txt_put(txt, 3U, 1U, OS_TA_CYAN, "No Loaded Samples");
    }
    txt_put(txt, 3U, 26U, OS_TA_YELLOW,
            ui->subpage == 0U ? "P1/4 WAVE/CORE" :
            ui->subpage == 1U ? "P2/4 DSP SUITE" :
            ui->subpage == 2U ? "P3/4 EDIT/RAM " :
                                "P4/4 KEY/SLICE");

    if (ui->subpage == 0U) {
        /* Transparent window (rows 6..14) exposes real 320x200 Sample Waveform! */
        txt_window_transparent(txt, 6U, 14U, 1U, 38U);
        static const char *const acts[6] = { "SNAP ", "SLICE", "NORM ", "REC  ", "SAVE ", "UNDO " };
        for (uint8_t a = 0; a < 6U; ++a) {
            uint8_t sel = (a == ui->focus_idx);
            txt_put(txt, 16U, (uint8_t)(2U + a * 6U), sel ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE, acts[a]);
        }
        if (st && st->loaded_count > 0U && sidx < st->loaded_count) {
            const os_loaded_sample *ls = &st->loaded[sidx];
            static const char *const lms[7] = { "FWD  ", "FWD+R", "1SH  ", "FWD+1", "ALT  ", "REV1 ", "REV  " };
            char kb[8];
            fmt_u(kb, ls->root_key);
            txt_put(txt, 19U, 2U, (ui->focus_idx == 6U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, "KEY:");
            txt_put_fit(txt, 19U, 6U, 3U, OS_TA_WHITE, kb);
            txt_put(txt, 19U, 10U, (ui->focus_idx == 7U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, "LOOP:");
            txt_put(txt, 19U, 15U, OS_TA_WHITE, lms[ls->loop_mode % 7U]);
            fmt_u(kb, (uint16_t)(ls->loop_start >> 4));
            txt_put(txt, 19U, 21U, (ui->focus_idx == 8U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, "LP:");
            txt_put_fit(txt, 19U, 24U, 4U, OS_TA_WHITE, kb);
            fmt_u(kb, (uint16_t)((ls->loop_end ? ls->loop_end : ls->frame_count) >> 4));
            txt_put(txt, 19U, 29U, (ui->focus_idx == 9U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, "LE:");
            txt_put_fit(txt, 19U, 32U, 5U, OS_TA_WHITE, kb);
        } else {
            txt_put(txt, 19U, 2U, OS_TA_CYAN, "OK=Execute  AUD=Audition  PAGE=DSP");
        }
    } else if (ui->subpage == 1U) {
        static const char *const dsp[6] = { "Crossfade Loop", "Auto Trim", "Bit Reduce (8b)", "Rate Convert /2", "Time Stretch", "Compress 4:1" };
        for (uint8_t i = 0; i < 6U; ++i) txt_kv_row(txt, (uint8_t)(6U + i * 2U), ui->focus_idx == i, dsp[i], "[OK]");
        static const char *const rr[5] = { "44.1kHz", "48.0kHz", "32.0kHz", "22.0kHz", "24.0kHz" };
        static const char *const rl[4] = { "4K f", "16K f", "64K f", "128K f" };
        if (st) {
            char tb[6];
            txt_kv_row(txt, 18U, ui->focus_idx == 6U, "REC Sample Rate", rr[st->rec_rate_idx % 5U]);
            txt_kv_row(txt, 20U, ui->focus_idx == 7U, "REC Mode / Len",
                       st->rec_stereo ? (st->rec_len_idx ? "STEREO 16K+" : "STEREO 4K") : rl[st->rec_len_idx % 4U]);
            txt_put(txt, 22U, 2U, (ui->focus_idx == 8U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, "TRIG:");
            if (st->rec_thresh_7bit == 0U) txt_put(txt, 22U, 7U, OS_TA_WHITE, "OFF ");
            else { fmt_u(tb, st->rec_thresh_7bit); txt_put_fit(txt, 22U, 7U, 4U, OS_TA_WHITE, tb); }
            txt_put(txt, 22U, 13U, OS_TA_CYAN, "VU:");
            fmt_u(tb, st->rec_peak_level);
            txt_put_fit(txt, 22U, 16U, 4U, OS_TA_GREEN, tb);
        }
    } else if (ui->subpage == 2U) {
        static const char *const sp[6] = { "Splice Cut 16f", "Splice Erase", "Reverse Sample", "Mix 2 Samples", "Scrub Loop +8f", "Defrag Wave RAM" };
        for (uint8_t i = 0; i < 6U; ++i) txt_kv_row(txt, (uint8_t)(6U + i * 2U), ui->focus_idx == i, sp[i], "[OK]");
        if (st && st->loaded_count > 0U && sidx < st->loaded_count) {
            char sb[8];
            txt_kv_row(txt, 18U, ui->focus_idx == 6U, "Sample Format", st->loaded[sidx].is_stereo ? "STEREO" : "MONO");
            fmt_u(sb, (uint16_t)(st->loaded[sidx].sample_start));
            txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Start Trim (f)", sb);
            txt_put(txt, 22U, 2U, (ui->focus_idx == 8U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, "RENAME:");
            if (s_active_row == 22U) {
                char loaded_name[17];
                txt_put_fit(txt, 22U, 10U, 12U, OS_TA_WHITE, txt_loaded_name(st, sidx, loaded_name));
            }
            fmt_u(sb, (uint16_t)(ui->rename_pos + 1U));
            txt_put(txt, 22U, 24U, OS_TA_CYAN, "POS:");
            txt_put_fit(txt, 22U, 28U, 3U, OS_TA_YELLOW, sb);
        }
    } else {
        /* P4/4: Auto-Slice Sensitivity, Slice -> Keys, Per-Sample Keymap & Sample Set */
        char sb[10];
        uint8_t sc = ui->editor ? ui->editor->slice_count : 0U;
        sb[0]='['; fmt_u2(sb + 1, sc); sb[3]=']'; sb[4]=' '; sb[5]='O'; sb[6]='K'; sb[7]='\0';
        txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "Slice->Keys", sb);
        fmt_u(sb, ui->editor ? ui->editor->slice_sens : 50U);
        txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "Slice Sens", sb);
        fmt_u(sb, ui->slice_start_key);
        txt_kv_row(txt, 10U, ui->focus_idx == 2U, "Start Key", sb);
        if (st && st->loaded_count > 0U && sidx < st->loaded_count) {
            const os_loaded_sample *ls = &st->loaded[sidx];
            fmt_u(sb, ls->low_key);  txt_kv_row(txt, 12U, ui->focus_idx == 3U, "Key Low", sb);
            fmt_u(sb, ls->high_key); txt_kv_row(txt, 14U, ui->focus_idx == 4U, "Key High", sb);
            fmt_u(sb, ls->root_key); txt_kv_row(txt, 16U, ui->focus_idx == 5U, "Root Key", sb);
            if (ls->zone_group == 0U) {
                txt_kv_row(txt, 18U, ui->focus_idx == 6U, "Set Group", "OFF");
            } else {
                sb[0]='G'; fmt_u2(sb + 1, ls->zone_group); sb[3]='\0';
                txt_kv_row(txt, 18U, ui->focus_idx == 6U, "Set Group", sb);
            }
        } else {
            txt_kv_row(txt, 12U, ui->focus_idx == 3U, "Key Low", "---");
            txt_kv_row(txt, 14U, ui->focus_idx == 4U, "Key High", "---");
            txt_kv_row(txt, 16U, ui->focus_idx == 5U, "Root Key", "---");
            txt_kv_row(txt, 18U, ui->focus_idx == 6U, "Set Group", "OFF");
        }
        if (ui->slice_choke_grp == 0U) {
            txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Choke Grp", "OFF");
        } else {
            sb[0]='E'; sb[1]='X'; fmt_u2(sb + 2, ui->slice_choke_grp); sb[4]='\0';
            txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Choke Grp", sb);
        }
        txt_put(txt, 22U, 2U, (ui->focus_idx == 8U) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, " ASSIGN PART ");
    }
}

static void fmt_u3(char *dst, uint8_t v) {
    dst[0] = (v >= 100U) ? (char)('0' + (v / 100U) % 10U) : ' ';
    dst[1] = (v >= 10U)  ? (char)('0' + (v / 10U) % 10U)  : ' ';
    dst[2] = (char)('0' + (v % 10U));
    dst[3] = '\0';
}

static void fmt_pan3(char *dst, int8_t pan) {
    if (pan == 0) {
        dst[0] = ' '; dst[1] = 'C'; dst[2] = ' '; dst[3] = '\0';
        return;
    }
    uint8_t mag = (pan < 0) ? (uint8_t)(-pan) : (uint8_t)pan;
    if (mag > 64U) mag = 64U;
    dst[0] = (pan < 0) ? 'L' : 'R';
    dst[1] = (char)('0' + ((mag / 10U) % 10U));
    dst[2] = (char)('0' + (mag % 10U));
    dst[3] = '\0';
}

static OS_TXT_NOINLINE void render_mixer(os_text_ctx *txt, const os_ui_state *ui) {
    txt_put(txt, 3U, 2U, OS_TA_YELLOW, "MIXER: 16-CH LVL/PAN/BUS");
    txt_put(txt, 3U, 30U, OS_TA_CYAN | OS_TA_INV, (ui->part_bank & 1U) ? " BNK:9-16" : " BNK:1-8 ");
    txt_put(txt, 6U,  1U, OS_TA_CYAN, "CH");
    txt_put(txt, 9U,  1U, OS_TA_CYAN, "LVL");
    txt_put(txt, 12U, 1U, OS_TA_CYAN, "PAN");
    txt_put(txt, 15U, 1U, OS_TA_CYAN, "BUS");
    txt_put(txt, 18U, 1U, OS_TA_CYAN, "OUT");
    if (ui->engine) {
        char buf[4];
        uint8_t base_p = (uint8_t)((ui->part_bank & 1U) * 8U);
        for (uint8_t ch = 0; ch < 8U; ++ch) {
            uint8_t pidx = (uint8_t)(base_p + ch);
            uint8_t col = (uint8_t)(6U + ch * 4U);
            const os_part_config *pt = &ui->engine->parts[pidx];
            uint8_t sel_lvl = (ui->focus_idx == pidx);
            uint8_t sel_pan = (ui->focus_idx == (uint16_t)(OS_MAX_PARTS + pidx));
            uint8_t sel_bus = (ui->focus_idx == (uint16_t)(OS_MAX_PARTS * 2U + pidx));
            char lbl[4];
            uint8_t pnum = (uint8_t)(pidx + 1U);
            lbl[0] = 'P';
            if (pnum >= 10U) { lbl[1] = (char)('0' + (pnum / 10U)); lbl[2] = (char)('0' + (pnum % 10U)); }
            else { lbl[1] = (char)('0' + pnum); lbl[2] = ' '; }
            lbl[3] = '\0';
            txt_put(txt, 6U, col, (sel_lvl || sel_pan || sel_bus) ? OS_TA_YELLOW : OS_TA_WHITE, lbl);
            fmt_u3(buf, pt->level);
            txt_put(txt, 9U, col, sel_lvl ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE, buf);
            fmt_pan3(buf, pt->pan);
            txt_put(txt, 12U, col, sel_pan ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_CYAN, buf);
            char bstr[4] = { 'B', (char)('1' + (pt->out_bus & 3U)), ' ', '\0' };
            txt_put(txt, 15U, col, sel_bus ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE, bstr);
            txt_put(txt, 18U, col, pt->mute ? (OS_TA_RED | OS_TA_INV)
                                            : (pt->solo ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_GREEN),
                    pt->mute ? "MT " : (pt->solo ? "SL " : "ON "));
        }
    }
    txt_put(txt, 21U, 1U, OS_TA_CYAN, "L=-1 R=+1 Drag=Sweep Click OUT=Mute");
}

static OS_TXT_NOINLINE void render_system(os_text_ctx *txt, const os_ui_state *ui) {
    char num[8];
    const os_engine_ctx *eng = ui->engine;
    txt_put(txt, 3U, 2U, OS_TA_YELLOW,
            ui->subpage == 0U ? "SYSTEM P1/3: GLOBAL SETTINGS" :
            ui->subpage == 1U ? "SYSTEM P2/3: UTILITY & SYSEX" :
                                "SYSTEM P3/3: HW CLK / SCSI / DISK");
    if (ui->subpage == 0U) {
        txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "UI Theme", ui->theme == OS_THEME_DARK ? "DARK" : "LIGHT");
        txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "MIDI CC Learn", (eng && eng->learn_armed) ? "ARMED" : "OFF");
        if (eng) {
            uint16_t hz = eng->master_tune_tenths_hz;
            fmt_u(num, (uint16_t)(hz / 10U));
            unsigned len = 0; while (num[len]) ++len;
            num[len++] = '.'; num[len++] = (char)('0' + (hz % 10U)); num[len] = '\0';
            txt_kv_row(txt, 10U, ui->focus_idx == 2U, "Master Tune Hz", num);
            fmt_u(num, eng->master_out_level);  txt_kv_row(txt, 12U, ui->focus_idx == 3U, "Master Out Lvl", num);
            fmt_u(num, eng->input_preamp_gain); txt_kv_row(txt, 14U, ui->focus_idx == 4U, "Preamp Gain", num);
            fmt_u(num, (uint16_t)(eng->control_ch + 1U)); txt_kv_row(txt, 16U, ui->focus_idx == 5U, "Control MIDI Ch", num);
            fmt_u(num, eng->sysex_device_id);   txt_kv_row(txt, 18U, ui->focus_idx == 6U, "SysEx Device ID", num);
            fmt_u(num, eng->lcd_contrast);      txt_kv_row(txt, 20U, ui->focus_idx == 7U, "LCD Contrast", num);
        }
        txt_put(txt, 22U, 2U,  (ui->focus_idx == 8U) ? (OS_TA_YELLOW | OS_TA_INV) : (OS_TA_GREEN | OS_TA_INV), " SAVE EEPROM ");
        txt_put(txt, 22U, 16U, (ui->focus_idx == 9U) ? (OS_TA_YELLOW | OS_TA_INV) : (OS_TA_CYAN  | OS_TA_INV), " RELOAD ");
        if (eng) {
            txt_put(txt, 22U, 26U, OS_TA_CYAN, "MIDI:");
            fmt_u(num, (uint16_t)eng->midi_rx_msgs);
            txt_put_fit(txt, 22U, 31U, 6U, OS_TA_YELLOW, num);
        }
    } else if (ui->subpage == 1U) {
        static const char *const ut[8] = {
            "Bookmark Mark", "Bookmark Jump", "Init Performance", "Defrag Wave RAM",
            "Format Roland", "Write Protect", "Delete Last Sample", "Service Diag"
        };
        for (uint8_t i = 0; i < 8U; ++i) {
            const char *val = (i == 5U) ? ((ui->storage && ui->storage->write_protect) ? "ON" : "OFF") : "[OK]";
            txt_kv_row(txt, (uint8_t)(6U + i * 2U), ui->focus_idx == i, ut[i], val);
        }
        txt_put(txt, 22U, 2U, (ui->focus_idx == 8U) ? (OS_TA_YELLOW | OS_TA_INV) : (OS_TA_CYAN | OS_TA_INV), " SYSEX DUMP ");
        if (eng) {
            txt_put(txt, 22U, 16U, OS_TA_CYAN, "TX:");
            fmt_u(num, eng->sysex_tx_count);
            txt_put_fit(txt, 22U, 19U, 4U, OS_TA_YELLOW, num);
            txt_put(txt, 22U, 25U, OS_TA_CYAN, "RX:");
            fmt_u(num, eng->sysex_rx_count);
            txt_put_fit(txt, 22U, 28U, 4U, OS_TA_GREEN, num);
        }
    } else if (eng) {
        static const char *const mf[3] = { "44.1kHz", "48.0kHz", "32.0kHz" };
        static const char *const db[4] = { "-6 dB", "0 dB", "+6 dB", "+12 dB" };
        static const char *const dr[6] = { "HD0", "HD1", "CD2", "CD3", "CD4", "FDD" };
        txt_kv_row(txt, 6U,  ui->focus_idx == 0U, "Master Freq",     mf[eng->master_freq_idx % 3U]);
        txt_kv_row(txt, 8U,  ui->focus_idx == 1U, "Digital Boost",   db[eng->digital_booster & 3U]);
        txt_kv_row(txt, 10U, ui->focus_idx == 2U, "Initial Drive",   dr[eng->init_drive % 6U]);
        txt_kv_row(txt, 12U, ui->focus_idx == 3U, "Preview Mode",    eng->preview_chord ? "CHORD" : "SINGLE");
        txt_kv_row(txt, 14U, ui->focus_idx == 4U, "Output Focus",    eng->output_focus ? "OMNI SOLO" : "PERFORM");
        txt_kv_row(txt, 16U, ui->focus_idx == 5U, "MIDI Thru",       eng->midi_thru_en ? "ON" : "OFF");
        txt_kv_row(txt, 18U, ui->focus_idx == 6U, "Save Roland Ptch","[OK]");
        txt_kv_row(txt, 20U, ui->focus_idx == 7U, "Disk Del Sample", "[OK]");
    }
}

static OS_TXT_NOINLINE void render_jump_overlay(os_text_ctx *txt, const os_ui_state *ui) {
    static const char *const snames[OS_SCR_COUNT] = {
        " BROWSER ", " PERFORM ", "  PATCH  ", " SAMPLE  ", "  MIXER  ", " SYSTEM  "
    };
    /* Clear text cells 6..33 to transparent so the solid 320x200 royal-blue dialog shows cleanly */
    for (uint8_t r = 6U; r <= 18U; ++r) {
        txt_fill_row(txt, r, 6U, 33U, OS_TA_TRANSPARENT, ' ');
    }
    txt_put(txt, 6U, 15U, OS_TA_YELLOW, "QUICK JUMP");
    for (uint8_t row = 0; row < 3U; ++row) {
        uint8_t ry = (uint8_t)(9U + row * 3U);
        for (uint8_t col = 0; col < 2U; ++col) {
            uint8_t i = (uint8_t)(row * 2U + col);
            uint8_t cx = (uint8_t)(9U + col * 12U);
            uint8_t attr = (i == ui->jump_sel) ? (OS_TA_YELLOW | OS_TA_INV) : OS_TA_WHITE;
            txt_put(txt, ry, cx, attr, snames[i]);
        }
    }
}

static void render_active_row(os_text_ctx *txt, const os_ui_state *ui) {
    if (s_active_row == 0U) {
        txt_put(txt, 0U, 1U, OS_TA_YELLOW | OS_TA_INV, os_ui_screen_name(ui->screen));
        txt_put(txt, 0U, 10U, OS_TA_WHITE, "S760 v1.1");
        static const char *const dl[OS_DEV_COUNT] = { "HD0", "HD1", "CD2", "CD3", "CD4", "FDD" };
        if (ui->storage) txt_put(txt, 0U, 21U, OS_TA_WHITE, dl[ui->storage->active_dev % OS_DEV_COUNT]);
        txt_put(txt, 0U, 26U, OS_TA_GREEN,
                ui->controller_mode == S760_GB6 ? "GB6" :
                ui->controller_mode == S760_MOUSE ? "MSE" : "PNL");
        char sc[6];
        uint8_t lc = ui->storage ? ui->storage->loaded_count : 0U;
        fmt_u2(sc, lc); sc[2] = '/'; sc[3] = '3'; sc[4] = '2'; sc[5] = '\0';
        txt_put(txt, 0U, 34U, OS_TA_YELLOW, sc);
        return;
    }
    if (s_active_row == 1U || s_active_row == 4U || s_active_row == 23U) {
        /* 1px cyan pixel hairlines live in the 320x200 graphics chrome behind rows 1, 4, 23 */
        return;
    }
    if (s_active_row == 24U) {
        const char *f3_lbl = (ui->screen == OS_SCR_BROWSER || ui->screen == OS_SCR_SAMPLE) ? "AUD" :
                             (ui->screen == OS_SCR_MIXER) ? "SOLO" : "PAGE";
        txt_put(txt, 24U, 1U,  OS_TA_YELLOW | OS_TA_INV, " OK ");
        txt_put(txt, 24U, 6U,  OS_TA_WHITE  | OS_TA_INV, "BACK");
        txt_put(txt, 24U, 11U, OS_TA_CYAN   | OS_TA_INV, f3_lbl);
        txt_put(txt, 24U, 16U, OS_TA_WHITE  | OS_TA_INV, "JUMP");
        txt_put(txt, 24U, 21U, OS_TA_CYAN, "|");
        txt_put_fit(txt, 24U, 23U, 17U, OS_TA_WHITE, ui->status_msg);
        return;
    }

    if (ui->screen == OS_SCR_BROWSER)      render_browser(txt, ui);
    else if (ui->screen == OS_SCR_PERFORM) render_perform(txt, ui);
    else if (ui->screen == OS_SCR_PATCH)   render_patch(txt, ui);
    else if (ui->screen == OS_SCR_SAMPLE)  render_sample(txt, ui);
    else if (ui->screen == OS_SCR_MIXER)   render_mixer(txt, ui);
    else                                   render_system(txt, ui);

    if (ui->jump_open && s_active_row >= 6U && s_active_row <= 18U) {
        render_jump_overlay(txt, ui);
    }
}

/* Optional cooperative-yield hook (defined in os_lcd.c), called between rendered rows so
 * the firmware can service MIDI during a redraw (even when nothing is flushed). */
extern void (*os_render_yield_hook)(void);

int os_text_present(os_text_ctx *txt, const os_ui_state *ui) {
    if (!txt || !ui || !txt->flush_row) return 0;
    for (uint8_t r = 0; r < OS_TXT_ROWS; ++r) {
        if (os_render_yield_hook) os_render_yield_hook();
        s_active_row = r;
        for (uint8_t c = 0; c < OS_TXT_COLS; ++c) s_row_buf[c] = 0x0020U;
        render_active_row(txt, ui);
        uint16_t h = 0x5A3CU;
        for (uint8_t c = 0; c < OS_TXT_COLS; ++c) {
            uint16_t w = s_row_buf[c];
            h = (uint16_t)((h + w) ^ (h << 3));
        }
        if (!txt->prev_valid || txt->row_hash[r] != h) {
            int err = txt->flush_row(txt->flush_user, r, s_row_buf);
            if (err) return err;
            txt->row_hash[r] = h;
            txt->flushes_total++;
        }
    }
    txt->prev_valid = 1U;
    return 0;
}
