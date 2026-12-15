#include "os_engine.h"
#include <string.h>

static os_engine_ctx s_engine_instance;

os_engine_ctx *os_engine_global(void) {
    return &s_engine_instance;
}

static void init_default_part(os_part_config *p, uint8_t idx) {
    memset(p, 0, sizeof(*p));
    p->midi_ch = idx;
    p->level = 100U;
    p->pan = 0;
    p->out_bus = 0U;
    p->voice_reserve = 2U;
    p->key_assign = OS_KEY_POLY;
    p->rx_flags = OS_MIDI_RX_ALL;
    p->transpose = 0;
    p->vel_curve = 0U;
    p->coarse_tune = 0;
    p->fine_tune = 0;
    p->bend_range = 2U;
    p->key_low = 0U;
    p->key_high = 127U;
    p->vel_low = 1U;
    p->vel_high = 127U;
    p->vel_xfade = 0U;
    p->tvf_mode = S760_TVF_LPF;
    p->tvf_cutoff = 110U;
    p->tvf_resonance = 16U;
    p->tvf_attack = 8U;
    p->tvf_decay = 48U;
    p->tvf_sustain = 80U;
    p->tvf_release = 32U;
    p->tvf_env_depth = 16;
    p->tvf_key_follow = 0;
    p->tva_attack = 4U;
    p->tva_decay = 40U;
    p->tva_sustain = 105U;
    p->tva_release = 28U;
    p->tva_vel_sens = 32;
    p->lfo_waveform = S760_LFO_TRIANGLE;
    p->lfo_rate = 32U;
    p->lfo_pitch_depth = 0;
    p->lfo_tvf_depth = 0;
    p->lfo_tva_depth = 0;
    p->at_target = OS_CC_TGT_CUTOFF;
    p->mod_depth = 32U;
}

uint8_t os_engine_smt_vel_lo(const os_part_config *part, uint8_t layer) {
    if (!part || layer >= 4U || part->smt_vel_hi[layer] == 0U) return 0U;
    uint8_t prev_hi = 0U;
    for (uint8_t i = 0U; i < layer; ++i) {
        if (part->smt_vel_hi[i] > prev_hi) prev_hi = part->smt_vel_hi[i];
    }
    return (uint8_t)((prev_hi < 127U) ? (prev_hi + 1U) : 127U);
}

static uint8_t select_smt_sample_slot(const os_part_config *part, uint8_t velocity) {
    if (!part) return 0U;
    for (uint8_t i = 0; i < 4U; ++i) {
        if (part->smt_vel_hi[i] > 0U) {
            uint8_t lo = os_engine_smt_vel_lo(part, i);
            if (velocity >= lo && velocity <= part->smt_vel_hi[i]) {
                return part->smt_slots[i];
            }
        }
    }
    return part->sample_slot;
}

uint8_t os_engine_resolve_note_slot(const os_part_config *part, const os_storage_ctx *st,
                                    uint8_t note, uint8_t velocity) {
    uint8_t slot = select_smt_sample_slot(part, velocity);
    /* Multisample / chop key-zone lookup when the assigned slot belongs to a zone_group */
    if (st && slot < st->loaded_count && st->loaded[slot].in_use && st->loaded[slot].zone_group > 0U) {
        uint8_t grp = st->loaded[slot].zone_group;
        for (uint8_t i = 0; i < st->loaded_count; ++i) {
            if (st->loaded[i].in_use && st->loaded[i].zone_group == grp &&
                note >= st->loaded[i].low_key && note <= st->loaded[i].high_key) {
                slot = i;
                break;
            }
        }
    }
    return slot;
}

static uint8_t shape_velocity(uint8_t vel, uint8_t curve) {
    if (curve == 1U) { /* Soft */
        uint16_t v = (uint16_t)vel + ((uint16_t)(127U - vel) >> 1);
        return (v > 127U) ? 127U : (uint8_t)v;
    }
    if (curve == 2U) { /* Hard */
        uint16_t v = ((uint16_t)vel * (uint16_t)vel) / 127U;
        return (v == 0U) ? 1U : (uint8_t)v;
    }
    return vel;
}

static inline int8_t signed_depth63(uint8_t v) {
    int d = (int)(v & 0x7FU) - 64;
    return (int8_t)(d < -63 ? -63 : d);
}

static inline int8_t clamp_depth63(int8_t d) {
    return (d < -63) ? -63 : (d > 63 ? 63 : d);
}

static uint8_t build_voice_patch(const os_part_config *part, const os_storage_ctx *st,
                                 uint8_t note, uint8_t velocity, s760_voice_patch *out) {
    memset(out, 0, sizeof(*out));
    out->wave_start = OS_WAVE_USER_BASE;
    out->start_frame = 0;
    out->loop_start_frame = 0;
    out->loop_end_frame = 256U;
    out->loop_mode = 2U;
    out->root_key = 60U;

    uint8_t slot = os_engine_resolve_note_slot(part, st, note, velocity);
    if (st) {
        if (slot >= st->loaded_count || !st->loaded[slot].in_use || st->loaded[slot].frame_count == 0U) {
            return 0U;
        }
        const os_loaded_sample *s = &st->loaded[slot];
        out->wave_start = s->wave_word_addr;
        out->loop_end_frame = s->loop_end ? s->loop_end : (s->frame_count ? s->frame_count : 256U);
        out->start_frame = (s->sample_start < out->loop_end_frame) ? s->sample_start : 0U;
        out->loop_start_frame = (s->loop_start < out->loop_end_frame) ? s->loop_start : out->start_frame;
        out->loop_mode = s->loop_mode;
        out->root_key = s->root_key ? s->root_key : 60U;
    }

    out->gain = part->mute ? 0U : part->level;
    out->pan = part->pan;
    out->bend_range = part->bend_range ? part->bend_range : 2U;

    out->tva_env.attack = part->tva_attack;
    out->tva_env.decay = part->tva_decay;
    out->tva_env.sustain = part->tva_sustain;
    out->tva_env.release = part->tva_release;

    out->tvf_env.attack = part->tvf_attack;
    out->tvf_env.decay = part->tvf_decay;
    out->tvf_env.sustain = part->tvf_sustain;
    out->tvf_env.release = part->tvf_release;

    out->tvf.mode = part->tvf_mode;
    out->tvf.cutoff = part->tvf_cutoff;
    out->tvf.resonance = part->tvf_resonance;
    out->tvf.env_depth = clamp_depth63(part->tvf_env_depth);
    out->tvf.lfo_depth = clamp_depth63(part->lfo_tvf_depth);

    out->lfo.waveform = part->lfo_waveform;
    out->lfo.rate = part->lfo_rate ? part->lfo_rate : 1U;
    out->lfo.pitch_depth = clamp_depth63(part->lfo_pitch_depth);
    out->lfo.tvf_depth = clamp_depth63(part->lfo_tvf_depth);
    out->lfo.tva_depth = clamp_depth63(part->lfo_tva_depth);
    return 1U;
}

static void push_midi_log(os_engine_ctx *eng, const s760_midi_message *msg) {
    if (msg->type == S760_MIDI_CLOCK || msg->type == S760_MIDI_ACTIVE_SENSING) return;
    if (eng->log_count == OS_MIDI_LOG_CAP) {
        for (uint8_t i = 0; i + 1U < OS_MIDI_LOG_CAP; ++i) {
            eng->log[i] = eng->log[i + 1U];
        }
        eng->log_count = OS_MIDI_LOG_CAP - 1U;
    }
    os_midi_log_entry *e = &eng->log[eng->log_count++];
    e->type = msg->type;
    e->ch = msg->channel;
    e->d1 = msg->data1;
    e->d2 = msg->data2;
}

static uint8_t count_active_voices(const s760_synth *synth) {
    uint8_t n = 0;
    for (uint8_t i = 0; i < synth->max_voices; ++i) {
        if (synth->voices[i].active) n++;
    }
    return n;
}

/* Current 0..127 value of a binding's target parameter (EQ gains keep the binding's own value). */
static int16_t cc_binding_current(const os_engine_ctx *eng, const os_cc_binding *b) {
    if (b->part_idx >= OS_MAX_PARTS) return b->smooth_val;
    const os_part_config *p = &eng->parts[b->part_idx];
    if (b->target_param == OS_CC_TGT_CUTOFF) return (int16_t)p->tvf_cutoff;
    if (b->target_param == OS_CC_TGT_RESO)   return (int16_t)p->tvf_resonance;
    if (b->target_param == OS_CC_TGT_LEVEL)  return (int16_t)p->level;
    if (b->target_param == OS_CC_TGT_PAN)    return (int16_t)((int)p->pan + 64);
    return b->smooth_val;
}

static void apply_cc_binding_value(os_engine_ctx *eng, const os_cc_binding *b) {
    if (!b->active || b->part_idx >= OS_MAX_PARTS) return;
    os_part_config *p = &eng->parts[b->part_idx];
    uint8_t v = (b->smooth_val < 0) ? 0U : (b->smooth_val > 127 ? 127U : (uint8_t)b->smooth_val);
    if (b->target_param == OS_CC_TGT_CUTOFF) p->tvf_cutoff = v;
    else if (b->target_param == OS_CC_TGT_RESO) p->tvf_resonance = v;
    else if (b->target_param == OS_CC_TGT_LEVEL) p->level = v;
    else if (b->target_param == OS_CC_TGT_LFO_DEP) p->lfo_tvf_depth = signed_depth63(v);
    else if (b->target_param == OS_CC_TGT_PAN) p->pan = (int8_t)((int)v - 64);
    else if (b->target_param == OS_CC_TGT_EQ_LOW_GAIN) {
        uint8_t bus = p->out_bus % OS_MAX_EQ_BUSES;
        eng->out_eq[bus].low_gain_db = (int8_t)(((int)v * 24) / 127 - 12);
    } else if (b->target_param == OS_CC_TGT_EQ_HIGH_GAIN) {
        uint8_t bus = p->out_bus % OS_MAX_EQ_BUSES;
        eng->out_eq[bus].high_gain_db = (int8_t)(((int)v * 24) / 127 - 12);
    }

    /* Push live TVF updates to active voices on this part's MIDI channel (supports LPF/BPF/HPF) */
    if (b->target_param == OS_CC_TGT_CUTOFF || b->target_param == OS_CC_TGT_RESO) {
        s760_tvf_params tvf;
        tvf.mode = p->tvf_mode;
        tvf.cutoff = p->tvf_cutoff;
        tvf.resonance = p->tvf_resonance;
        tvf.env_depth = p->tvf_env_depth;
        tvf.lfo_depth = p->lfo_tvf_depth;
        for (uint8_t i = 0; i < eng->synth.max_voices; ++i) {
            if (eng->synth.voices[i].active && eng->synth.voices[i].channel == p->midi_ch) {
                (void)s760_synth_voice_set_tvf(&eng->synth, eng->synth.voices[i].handle, &tvf);
            }
        }
    }
}

void os_engine_init_performance(os_engine_ctx *eng) {
    if (!eng) return;
    for (uint8_t i = 0; i < OS_MAX_PARTS; ++i) {
        init_default_part(&eng->parts[i], i);
    }
    for (uint8_t b = 0; b < OS_MAX_EQ_BUSES; ++b) {
        eng->out_eq[b].low_freq_hz = 120U;
        eng->out_eq[b].low_gain_db = 0;
        eng->out_eq[b].high_freq_hz = 6000U;
        eng->out_eq[b].high_gain_db = 0;
        eng->out_eq[b].q_factor = 4U;
        eng->out_eq[b].bypass = 0U;
    }
}

void os_engine_delete_part(os_engine_ctx *eng, uint8_t part_idx) {
    if (!eng || part_idx >= OS_MAX_PARTS) return;
    init_default_part(&eng->parts[part_idx], part_idx);
    eng->parts[part_idx].mute = 1U;
    eng->parts[part_idx].level = 0U;
}

void os_engine_set_eq(os_engine_ctx *eng, uint8_t bus, uint16_t low_hz, int8_t low_db,
                      uint16_t high_hz, int8_t high_db, uint8_t q) {
    if (!eng || bus >= OS_MAX_EQ_BUSES) return;
    if (low_db < -12) low_db = -12;
    if (low_db > 12) low_db = 12;
    if (high_db < -12) high_db = -12;
    if (high_db > 12) high_db = 12;
    eng->out_eq[bus].low_freq_hz = low_hz ? low_hz : 120U;
    eng->out_eq[bus].low_gain_db = low_db;
    eng->out_eq[bus].high_freq_hz = high_hz ? high_hz : 6000U;
    eng->out_eq[bus].high_gain_db = high_db;
    eng->out_eq[bus].q_factor = q ? q : 1U;
    eng->out_eq[bus].bypass = 0U;
}

int os_engine_scrub_loop(os_engine_ctx *eng, os_storage_ctx *st, uint8_t sample_idx,
                         uint32_t new_loop_start, uint32_t new_loop_end) {
    if (!eng || !st || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count < 4U) return S760_INVALID;
    if (new_loop_end > s->frame_count) new_loop_end = s->frame_count;
    if (new_loop_start >= new_loop_end) return S760_INVALID;
    s->loop_start = new_loop_start;
    s->loop_end = new_loop_end;
    s->loop_mode = 0U; /* Forward loop */
    /* Live-update any active voice playing this sample without re-triggering */
    for (uint8_t i = 0; i < eng->synth.max_voices; ++i) {
        if (eng->synth.voices[i].active &&
            eng->synth.voices[i].patch.wave_start == s->wave_word_addr) {
            eng->synth.voices[i].patch.loop_start_frame = new_loop_start;
            eng->synth.voices[i].patch.loop_end_frame = new_loop_end;
            eng->synth.voices[i].patch.loop_mode = 0U;
        }
    }
    return S760_OK;
}

int os_engine_init(os_engine_ctx *eng, uint32_t wave_words) {
    if (!eng) return S760_INVALID;
    memset(eng, 0, sizeof(*eng));
    os_engine_init_performance(eng);

    /* Default System parameters (S-760 Manual Section 7) */
    eng->master_tune_tenths_hz = 4400U; /* 440.0 Hz */
    eng->master_out_level = 127U;
    eng->input_preamp_gain = 64U;
    eng->control_ch = 15U;              /* MIDI Ch 16 */
    eng->sysex_device_id = 17U;
    eng->sysex_rx_enable = 1U;
    eng->sysex_tx_echo   = 1U;
    eng->lcd_contrast = 8U;
    eng->mouse_sensitivity = 4U;
    eng->digital_booster = 1U; /* 0 dB unity */

    /* Default modern CC bindings: CC74 -> Cutoff, CC71 -> Resonance,
     * CC16 -> EQ Low Gain, CC17 -> EQ High Gain */
    eng->bindings[0].active = 1;
    eng->bindings[0].target_param = OS_CC_TGT_CUTOFF;
    eng->bindings[0].cc_number = 74U;
    eng->bindings[0].part_idx = 0U;
    eng->bindings[0].target_val = 110;
    eng->bindings[0].smooth_val = 110;

    eng->bindings[1].active = 1;
    eng->bindings[1].target_param = OS_CC_TGT_RESO;
    eng->bindings[1].cc_number = 71U;
    eng->bindings[1].part_idx = 0U;
    eng->bindings[1].target_val = 16;
    eng->bindings[1].smooth_val = 16;

    eng->bindings[2].active = 1;
    eng->bindings[2].target_param = OS_CC_TGT_EQ_LOW_GAIN;
    eng->bindings[2].cc_number = 16U;
    eng->bindings[2].part_idx = 0U;
    eng->bindings[2].target_val = 64;
    eng->bindings[2].smooth_val = 64;

    eng->bindings[3].active = 1;
    eng->bindings[3].target_param = OS_CC_TGT_EQ_HIGH_GAIN;
    eng->bindings[3].cc_number = 17U;
    eng->bindings[3].part_idx = 0U;
    eng->bindings[3].target_val = 64;
    eng->bindings[3].smooth_val = 64;

    int err = s760_midi_parser_init(&eng->parser, (uint8_t *)0, 0U);
    if (err != S760_OK) return err;

    err = s760_synth_init(&eng->synth, wave_words ? wave_words : OS_WAVE_MAX_WORDS,
                          S760_SYNTH_MAX_VOICES, S760_STEAL_OLDEST_RELEASING,
                          S760_MIDI_CHANNEL_OMNI, (s760_synth_dsp_sink)0, (void *)0);
    if (err != S760_OK) return err;

    s760_voice_patch def;
    build_voice_patch(&eng->parts[0], (const os_storage_ctx *)0, 60U, 100U, &def);
    return s760_synth_set_patch(&eng->synth, &def);
}

void os_engine_set_dsp_sink(os_engine_ctx *eng, s760_synth_dsp_sink sink, void *ctx) {
    if (!eng) return;
    eng->synth.dsp_sink = sink;
    eng->synth.dsp_context = ctx;
}

void os_engine_start_cc_learn(os_engine_ctx *eng, uint8_t target_param) {
    if (!eng || target_param == OS_CC_TGT_NONE) return;
    eng->learn_armed = 1;
    eng->learn_target = target_param;
}

void os_engine_set_midi_tx(os_engine_ctx *eng, os_midi_tx_fn tx_cb, void *user) {
    if (!eng) return;
    eng->midi_tx = tx_cb;
    eng->midi_tx_user = user;
}

static int sysex_tx_dt1_block(os_engine_ctx *eng, os_midi_tx_fn tx_cb, void *user,
                              uint8_t ah, uint8_t al, const uint8_t *vals, uint8_t count) {
    if (!eng || !tx_cb || !vals || count == 0U) return S760_INVALID;
    uint8_t hdr[7];
    hdr[0] = 0xF0U;
    hdr[1] = 0x41U;
    hdr[2] = (uint8_t)(eng->sysex_device_id & 0x7FU);
    hdr[3] = 0x57U;
    hdr[4] = 0x12U;
    hdr[5] = (uint8_t)(ah & 0x7FU);
    hdr[6] = (uint8_t)(al & 0x7FU);
    uint8_t sum = (uint8_t)((hdr[5] + hdr[6]) & 0x7FU);
    for (uint8_t i = 0U; i < 7U; ++i) {
        int err = tx_cb(user, hdr[i]);
        if (err != S760_OK) return err;
    }
    for (uint8_t i = 0U; i < count; ++i) {
        uint8_t v = (uint8_t)(vals[i] & 0x7FU);
        sum = (uint8_t)((sum + v) & 0x7FU);
        int err = tx_cb(user, v);
        if (err != S760_OK) return err;
    }
    int err = tx_cb(user, (uint8_t)((128U - sum) & 0x7FU));
    if (err != S760_OK) return err;
    err = tx_cb(user, 0xF7U);
    if (err != S760_OK) return err;
    eng->sysex_tx_count++;
    return S760_OK;
}

int os_engine_emit_sysex_param(os_engine_ctx *eng, uint8_t ah, uint8_t al, uint8_t val) {
    if (!eng || !eng->sysex_tx_echo || !eng->midi_tx) return S760_OK;
    return sysex_tx_dt1_block(eng, eng->midi_tx, eng->midi_tx_user, ah, al, &val, 1U);
}

static uint8_t sysex_get_param(const os_engine_ctx *eng, const os_storage_ctx *st, uint8_t ah, uint8_t al) {
    if (ah == 0x00U) {
        switch (al) {
            case 0x00U: return eng->selected_part;
            case 0x01U: return eng->master_out_level;
            case 0x02U: return (uint8_t)((eng->master_tune_tenths_hz >> 7) & 0x7FU);
            case 0x03U: return (uint8_t)(eng->master_tune_tenths_hz & 0x7FU);
            case 0x04U: return eng->input_preamp_gain;
            case 0x05U: return eng->lcd_contrast;
            case 0x06U: return eng->master_freq_idx;
            case 0x07U: return eng->digital_booster;
            case 0x08U: return eng->midi_thru_en;
            case 0x09U: return eng->sysex_tx_echo;
            case 0x0AU: return eng->ui_screen;
            case 0x0BU: return eng->ui_subpage;
            case 0x0CU: return eng->active_voices;
            case 0x0DU: return st ? st->loaded_count : 0U;
            default:
                if (al >= 0x0EU && eng->sysex_host) {
                    return eng->sysex_host(eng->sysex_host_user, 0U, ah, al, 0U);
                }
                return 0U;
        }
    }
    if (ah >= 0x01U && ah <= 0x10U) {
        const os_part_config *p = &eng->parts[ah - 1U];
        switch (al) {
            case 0x00U: return p->tvf_cutoff;
            case 0x01U: return p->tvf_resonance;
            case 0x02U: return (p->tvf_mode <= 2U) ? p->tvf_mode : 3U; /* S760_TVF_BYPASS (255) reads as 3 */
            case 0x03U: return (uint8_t)(p->tvf_env_depth + 64);
            case 0x04U: return p->tvf_attack;
            case 0x05U: return (uint8_t)((p->tvf_key_follow + 100) >> 1);
            case 0x06U: return p->tva_attack;
            case 0x07U: return p->tva_decay;
            case 0x08U: return p->tva_sustain;
            case 0x09U: return p->tva_release;
            case 0x0AU: return p->level;
            case 0x0BU: return (uint8_t)(p->pan + 64);
            case 0x0CU: return p->mute;
            case 0x0DU: return p->solo;
            case 0x0EU: return p->out_bus;
            case 0x0FU: return p->midi_ch;
            case 0x10U: return p->key_low;
            case 0x11U: return p->key_high;
            case 0x12U: return p->key_assign;
            case 0x13U: return (uint8_t)(p->coarse_tune + 24);
            case 0x14U: return (uint8_t)(p->fine_tune + 50);
            case 0x15U: return (uint8_t)(p->octave_shift + 2);
            case 0x16U: return p->choke_group;
            case 0x17U: return p->bend_range;
            case 0x18U: return p->lfo_waveform;
            case 0x19U: return p->lfo_rate;
            case 0x1AU: return (uint8_t)(p->lfo_tvf_depth + 64);
            case 0x1BU: return (uint8_t)(p->lfo_pitch_depth + 64);
            case 0x1CU: return p->analog_feel;
            case 0x1DU: return p->vel_xfade;
            case 0x1EU: return p->vel_curve;
            case 0x1FU: return p->sample_slot;
            case 0x20U: case 0x21U: case 0x22U: case 0x23U: return p->smt_slots[al - 0x20U];
            case 0x24U: case 0x25U: case 0x26U: case 0x27U: return p->smt_vel_hi[al - 0x24U];
            default:    return 0U;
        }
    }
    if (ah >= 0x20U && ah <= 0x23U) {
        const os_eq_band *eq = &eng->out_eq[ah - 0x20U];
        switch (al) {
            case 0x00U: return (uint8_t)(eq->low_gain_db + 12);
            case 0x01U: return (uint8_t)(eq->high_gain_db + 12);
            case 0x02U: return eq->bypass;
            case 0x03U: return eq->q_factor;
            default:    return 0U;
        }
    }
    if (st && ((ah >= 0x30U && ah <= 0x3FU) || (ah >= 0x50U && ah <= 0x5FU))) {
        uint8_t si = (ah < 0x50U) ? (uint8_t)(ah - 0x30U) : (uint8_t)(16U + (ah - 0x50U));
        if (si < st->loaded_count && st->loaded[si].in_use) {
            const os_loaded_sample *ls = &st->loaded[si];
            switch (al) {
                case 0x00U: return ls->root_key;
                case 0x01U: return ls->low_key;
                case 0x02U: return ls->high_key;
                case 0x03U: return ls->zone_group;
                case 0x04U: return ls->loop_mode;
                case 0x05U: return ls->is_stereo;
                default:    return 0U;
            }
        }
    }
    return 0U;
}

static void sysex_set_param(os_engine_ctx *eng, uint8_t ah, uint8_t al, uint8_t val) {
    val &= 0x7FU;
    if (ah == 0x00U) {
        switch (al) {
            case 0x00U: if (val < OS_MAX_PARTS) eng->selected_part = val; break;
            case 0x01U: eng->master_out_level = val; break;
            case 0x02U: {
                /* Buffer MSB so split MSB/LSB writes across 4400->4200 don't reject intermediate values */
                eng->master_tune_msb_pending = (uint8_t)(val | 0x80U);
                uint16_t mt = (uint16_t)(((uint16_t)val << 7) | (eng->master_tune_tenths_hz & 0x7FU));
                if (mt >= 4153U && mt <= 4662U) eng->master_tune_tenths_hz = mt;
                break;
            }
            case 0x03U: {
                uint16_t msb = (eng->master_tune_msb_pending & 0x80U)
                    ? (uint16_t)(eng->master_tune_msb_pending & 0x7FU)
                    : (uint16_t)((eng->master_tune_tenths_hz >> 7) & 0x7FU);
                eng->master_tune_msb_pending = 0U;
                uint16_t mt = (uint16_t)((msb << 7) | val);
                if (mt < 4153U) mt = 4153U;
                if (mt > 4662U) mt = 4662U;
                eng->master_tune_tenths_hz = mt;
                break;
            }
            case 0x04U: eng->input_preamp_gain = val; break;
            case 0x05U: eng->lcd_contrast = (uint8_t)(val & 0x0FU); break;
            case 0x06U: eng->master_freq_idx = (uint8_t)(val % 3U); break;
            case 0x07U: eng->digital_booster = (uint8_t)(val & 3U); break;
            case 0x08U: eng->midi_thru_en = val ? 1U : 0U; break;
            case 0x09U: eng->sysex_tx_echo = val ? 1U : 0U; break;
            default: break;
        }
        return;
    }
    if (ah >= 0x01U && ah <= 0x10U) {
        os_part_config *p = &eng->parts[ah - 1U];
        switch (al) {
            case 0x00U: p->tvf_cutoff = val; break;
            case 0x01U: p->tvf_resonance = val; break;
            case 0x02U: p->tvf_mode = (val < 3U) ? val : S760_TVF_BYPASS; break;
            case 0x03U: p->tvf_env_depth = signed_depth63(val); break;
            case 0x04U: p->tvf_attack = val; break;
            case 0x05U: {
                int kf = (int)val * 2 - 100;
                if (kf < -100) kf = -100;
                if (kf > 100) kf = 100;
                p->tvf_key_follow = (int8_t)kf;
                break;
            }
            case 0x06U: p->tva_attack = val; break;
            case 0x07U: p->tva_decay = val; break;
            case 0x08U: p->tva_sustain = val; break;
            case 0x09U: p->tva_release = val; break;
            case 0x0AU: p->level = val; break;
            case 0x0BU: p->pan = (int8_t)((int)val - 64); break;
            case 0x0CU: p->mute = val ? 1U : 0U; break;
            case 0x0DU: p->solo = val ? 1U : 0U; break;
            case 0x0EU: p->out_bus = (uint8_t)(val & 3U); break;
            case 0x0FU: p->midi_ch = (uint8_t)(val & 15U); break;
            case 0x10U: p->key_low = val; break;
            case 0x11U: p->key_high = val; break;
            case 0x12U: p->key_assign = (uint8_t)(val % 3U); break;
            case 0x13U: {
                int ct = (int)val - 24;
                if (ct < -24) ct = -24;
                if (ct > 24) ct = 24;
                p->coarse_tune = (int8_t)ct;
                break;
            }
            case 0x14U: {
                int ft = (int)val - 50;
                if (ft < -50) ft = -50;
                if (ft > 50) ft = 50;
                p->fine_tune = (int8_t)ft;
                break;
            }
            case 0x15U: {
                int oc = (int)val - 2;
                if (oc < -2) oc = -2;
                if (oc > 2) oc = 2;
                p->octave_shift = (int8_t)oc;
                break;
            }
            case 0x16U: p->choke_group = (uint8_t)(val <= 16U ? val : 16U); break;
            case 0x17U: p->bend_range = (uint8_t)(val <= 12U ? val : 12U); break;
            case 0x18U: p->lfo_waveform = (uint8_t)(val & 7U); break;
            case 0x19U: p->lfo_rate = val ? val : 1U; break;
            case 0x1AU: p->lfo_tvf_depth = signed_depth63(val); break;
            case 0x1BU: p->lfo_pitch_depth = signed_depth63(val); break;
            case 0x1CU: p->analog_feel = val; break;
            case 0x1DU: p->vel_xfade = (uint8_t)(val <= 64U ? val : 64U); break;
            case 0x1EU: p->vel_curve = (uint8_t)(val % 3U); break;
            case 0x1FU: p->sample_slot = (uint8_t)(val & 31U); break;
            case 0x20U: case 0x21U: case 0x22U: case 0x23U: p->smt_slots[al - 0x20U] = (uint8_t)(val & 31U); break;
            case 0x24U: case 0x25U: case 0x26U: case 0x27U: p->smt_vel_hi[al - 0x24U] = val; break;
            default: break;
        }
        return;
    }
    if (ah >= 0x20U && ah <= 0x23U) {
        os_eq_band *eq = &eng->out_eq[ah - 0x20U];
        switch (al) {
            case 0x00U: {
                int lg = (int)val - 12;
                if (lg < -12) lg = -12;
                if (lg > 12) lg = 12;
                eq->low_gain_db = (int8_t)lg;
                break;
            }
            case 0x01U: {
                int hg = (int)val - 12;
                if (hg < -12) hg = -12;
                if (hg > 12) hg = 12;
                eq->high_gain_db = (int8_t)hg;
                break;
            }
            case 0x02U: eq->bypass = val ? 1U : 0U; break;
            case 0x03U: eq->q_factor = (val >= 1U && val <= 16U) ? val : 4U; break;
            default: break;
        }
        return;
    }
    if ((ah >= 0x30U && ah <= 0x3FU) || (ah >= 0x50U && ah <= 0x5FU) || ah == 0x40U) {
        if (eng->sysex_host) {
            (void)eng->sysex_host(eng->sysex_host_user, 1U, ah, al, val);
        }
    }
}

static void sysex_reply_block(os_engine_ctx *eng, const os_storage_ctx *st,
                              uint8_t ah, uint8_t al, uint8_t len) {
    if (!eng || !eng->midi_tx || len == 0U) return;
    if (len > 40U) len = 40U;
    uint8_t buf[40];
    for (uint8_t i = 0U; i < len; ++i) {
        buf[i] = sysex_get_param(eng, st, ah, (uint8_t)(al + i));
    }
    (void)sysex_tx_dt1_block(eng, eng->midi_tx, eng->midi_tx_user, ah, al, buf, len);
}

static void process_sysex_frame(os_engine_ctx *eng, const os_storage_ctx *st) {
    if (!eng || !eng->sysex_rx_enable || eng->sysex_overflow || eng->sysex_len < 5U) return;
    /* Roland S-760 DT1 (0x12) & RQ1 (0x11): 41 <dev_id> 57 <cmd> <ah> <al> ... */
    if (eng->sysex_buf[0] == 0x41U && eng->sysex_buf[2] == 0x57U && eng->sysex_len >= 7U) {
        uint8_t dev = eng->sysex_buf[1];
        if (dev == (uint8_t)(eng->sysex_device_id - 1U) || dev == eng->sysex_device_id || dev == 0x7FU) {
            uint8_t cmd = eng->sysex_buf[3];
            uint8_t ah = eng->sysex_buf[4];
            uint8_t al = eng->sysex_buf[5];
            if (cmd == 0x12U) {
                /* DT1: require Roland 7-bit checksum on all DT1 frames (pay_len >= 2)
                 * and reject broadcast ID 0x7F for ah == 0x40 remote command triggers (ON-4) */
                uint8_t pay_len = (uint8_t)(eng->sysex_len - 6U);
                if (pay_len < 2U) return;
                if (dev == 0x7FU && ah == 0x40U) return;
                uint8_t sum = 0U;
                for (uint8_t i = 4U; i < (uint8_t)(eng->sysex_len - 1U); ++i) {
                    sum = (uint8_t)(sum + eng->sysex_buf[i]);
                }
                uint8_t expect_chk = (uint8_t)((128U - (sum & 0x7FU)) & 0x7FU);
                if (eng->sysex_buf[eng->sysex_len - 1U] != expect_chk) return;
                pay_len--;
                for (uint8_t i = 0U; i < pay_len; ++i) {
                    sysex_set_param(eng, ah, (uint8_t)(al + i), eng->sysex_buf[6U + i]);
                }
                eng->sysex_rx_count++;
                return;
            }
            if (cmd == 0x11U) {
                /* RQ1: 2-way state query or 7F 00 Full Companion Sync */
                uint8_t req_len = eng->sysex_buf[6];
                eng->sysex_rx_count++;
                if (ah == 0x7FU) {
                    sysex_reply_block(eng, st, 0x00U, 0x00U, 22U);
                    sysex_reply_block(eng, st, (uint8_t)(0x01U + eng->selected_part), 0x00U, 40U);
                    for (uint8_t b = 0U; b < OS_MAX_EQ_BUSES; ++b) {
                        sysex_reply_block(eng, st, (uint8_t)(0x20U + b), 0x00U, 4U);
                    }
                    if (st) {
                        for (uint8_t si = 0U; si < st->loaded_count && si < OS_MAX_LOADED_SAMPLES; ++si) {
                            if (st->loaded[si].in_use) {
                                uint8_t sah = (si < 16U) ? (uint8_t)(0x30U + si) : (uint8_t)(0x50U + (si - 16U));
                                sysex_reply_block(eng, st, sah, 0x00U, 6U);
                            }
                        }
                    }
                } else {
                    sysex_reply_block(eng, st, ah, al, req_len ? req_len : 1U);
                }
                return;
            }
        }
        return;
    }
    /* MIDI Sample Dump Standard (Universal Non-Realtime): 7E <ch> 01/02/03 */
    if (eng->sysex_buf[0] == 0x7EU &&
        (eng->sysex_buf[2] == 0x01U || eng->sysex_buf[2] == 0x02U || eng->sysex_buf[2] == 0x03U)) {
        eng->sysex_rx_count++;
    }
}

int os_engine_send_sysex_dump(os_engine_ctx *eng, os_midi_tx_fn tx_cb, void *user) {
    if (!eng || !tx_cb) return S760_INVALID;
    /* Global block starting at al=0x01 matches sysex_set_param(0x00, 0x01..0x04) */
    uint8_t gvals[4];
    gvals[0] = (uint8_t)(eng->master_out_level & 0x7FU);
    gvals[1] = (uint8_t)((eng->master_tune_tenths_hz >> 7) & 0x7FU);
    gvals[2] = (uint8_t)(eng->master_tune_tenths_hz & 0x7FU);
    gvals[3] = (uint8_t)(eng->input_preamp_gain & 0x7FU);
    int err = sysex_tx_dt1_block(eng, tx_cb, user, 0x00U, 0x01U, gvals, 4U);
    if (err != S760_OK) return err;
    /* Part 1 TVF cutoff & resonance at ah=0x01, al=0x00..0x01 */
    uint8_t pvals[2];
    pvals[0] = (uint8_t)(eng->parts[0].tvf_cutoff & 0x7FU);
    pvals[1] = (uint8_t)(eng->parts[0].tvf_resonance & 0x7FU);
    return sysex_tx_dt1_block(eng, tx_cb, user, 0x01U, 0x00U, pvals, 2U);
}

void os_engine_feed_midi_byte(os_engine_ctx *eng, uint8_t byte, const os_storage_ctx *st) {
    if (!eng) return;
    if (byte == 0xF0U) {
        eng->parser.running_status = 0U;
        eng->sysex_active = 1U;
        eng->sysex_len = 0U;
        eng->sysex_overflow = 0U;
        return;
    }
    if (eng->sysex_active) {
        if (byte == 0xF7U) {
            eng->sysex_active = 0U;
            eng->midi_rx_msgs++;
            process_sysex_frame(eng, st);
            return;
        }
        if (byte < 0x80U) {
            if (eng->sysex_len < sizeof(eng->sysex_buf)) {
                eng->sysex_buf[eng->sysex_len++] = byte;
            } else {
                eng->sysex_overflow = 1U;
            }
            return;
        }
        if (byte < 0xF8U) eng->sysex_active = 0U;
    }
    s760_midi_message msg;
    if (s760_midi_parser_feed(&eng->parser, byte, &msg) != 1) return;

    eng->midi_rx_msgs++;
    if (msg.type == S760_MIDI_CLOCK) {
        eng->clock_pulses++;
        return;
    }

    if (msg.channel < 16U) {
        eng->midi_ch_activity |= (uint16_t)(1U << msg.channel);
    }
    push_midi_log(eng, &msg);

    if (msg.type == S760_MIDI_CONTROL_CHANGE) {
        /* Handle CC Learn capture */
        if (eng->learn_armed) {
            uint8_t slot = 0;
            for (uint8_t i = 0; i < OS_MAX_CC_BINDINGS; ++i) {
                if (!eng->bindings[i].active || eng->bindings[i].target_param == eng->learn_target) {
                    slot = i;
                    break;
                }
            }
            eng->bindings[slot].active = 1;
            eng->bindings[slot].target_param = eng->learn_target;
            eng->bindings[slot].cc_number = msg.data1;
            eng->bindings[slot].part_idx = eng->selected_part;
            eng->bindings[slot].target_val = (int16_t)msg.data2;
            eng->bindings[slot].smooth_val = (int16_t)msg.data2;
            eng->last_learned_cc = msg.data1;
            eng->learn_armed = 0;
            apply_cc_binding_value(eng, &eng->bindings[slot]);
            return;
        }
        /* Route CC to active bindings with smoothing */
        for (uint8_t i = 0; i < OS_MAX_CC_BINDINGS; ++i) {
            if (eng->bindings[i].active && eng->bindings[i].cc_number == msg.data1) {
                os_cc_binding *b = &eng->bindings[i];
                /* Resync from the live parameter: SysEx/UI edits change it behind the
                 * binding, and a stale smooth_val made a repeated CC value a no-op. */
                b->smooth_val = cc_binding_current(eng, b);
                b->target_val = (int16_t)msg.data2;
                int16_t diff = (int16_t)(b->target_val - b->smooth_val);
                if (diff != 0) {
                    int16_t mag = (diff > 0) ? diff : (int16_t)(-diff);
                    int16_t step = (int16_t)(mag >> 2);
                    if (step == 0) step = 1;
                    b->smooth_val = (int16_t)(b->smooth_val + ((diff > 0) ? step : -step));
                    apply_cc_binding_value(eng, b);
                }
            }
        }
        /* Full per-part MIDI CC control (CC 1..109, 120/123) */
        uint8_t cc = msg.data1;
        uint8_t cv = msg.data2;
        if (cc == 120U || cc == 123U) {
            for (uint8_t vi = 0U; vi < eng->synth.max_voices; ++vi) {
                if (eng->synth.voices[vi].active && eng->synth.voices[vi].channel == msg.channel) {
                    (void)s760_synth_voice_stop(&eng->synth, eng->synth.voices[vi].handle);
                }
            }
            eng->active_voices = count_active_voices(&eng->synth);
            return;
        }
        if (cc == 18U) {
            eng->out_eq[cv & 3U].bypass ^= 1U;
        } else if (cc == 19U) {
            eng->out_eq[0].bypass = (cv >= 64U) ? 1U : 0U;
        } else if (cc == 64U && msg.channel < 16U) {
            uint16_t cbit = (uint16_t)(1U << msg.channel);
            if (cv >= 64U) {
                eng->sustain_mask |= cbit;
            } else {
                eng->sustain_mask &= (uint16_t)(~cbit);
                for (uint8_t vi = 0U; vi < eng->synth.max_voices && vi < 16U; ++vi) {
                    if (eng->synth.voices[vi].active &&
                        eng->synth.voices[vi].channel == msg.channel &&
                        eng->voice_sustained[vi]) {
                        eng->voice_sustained[vi] = 0U;
                        (void)s760_synth_voice_release(&eng->synth, eng->synth.voices[vi].handle);
                    }
                }
            }
        }
        for (uint8_t p = 0U; p < OS_MAX_PARTS; ++p) {
            os_part_config *pt = &eng->parts[p];
            if (pt->midi_ch != msg.channel) continue;
            switch (cc) {
                case 1U:   if (pt->rx_flags & OS_MIDI_RX_MOD) pt->mod_depth = cv; break;
                case 7U:   if (pt->rx_flags & OS_MIDI_RX_VOL) pt->level = cv; break;
                case 10U:  pt->pan = (int8_t)((int)cv - 64); break;
                case 70U:  pt->tvf_mode = (cv < 32U) ? S760_TVF_LPF : (cv < 64U) ? S760_TVF_BPF : (cv < 96U) ? S760_TVF_HPF : S760_TVF_BYPASS; break;
                case 72U:  pt->tva_release = cv; break;
                case 73U:  pt->tva_attack = cv; break;
                case 75U:  pt->tva_decay = cv; break;
                case 76U:  pt->tva_sustain = cv; break;
                case 77U:  pt->lfo_rate = cv ? cv : 1U; break;
                case 78U:  pt->lfo_waveform = (uint8_t)(cv & 7U); break;
                case 79U:  pt->tvf_env_depth = signed_depth63(cv); break;
                case 80U:  pt->tvf_attack = cv; break;
                case 81U:  {
                    int kf = (int)cv * 2 - 128;
                    if (kf < -100) kf = -100;
                    if (kf > 100) kf = 100;
                    pt->tvf_key_follow = (int8_t)kf;
                    break;
                }
                case 82U:  pt->lfo_tvf_depth = signed_depth63(cv); break;
                case 83U:  pt->lfo_pitch_depth = signed_depth63(cv); break;
                case 84U:  pt->analog_feel = cv; break;
                case 85U:  pt->vel_xfade = (uint8_t)(cv <= 64U ? cv : 64U); break;
                case 86U:  pt->coarse_tune = (int8_t)((int)cv - 64); if (pt->coarse_tune < -24) pt->coarse_tune = -24; if (pt->coarse_tune > 24) pt->coarse_tune = 24; break;
                case 87U:  pt->fine_tune = (int8_t)((int)cv - 64); if (pt->fine_tune < -50) pt->fine_tune = -50; if (pt->fine_tune > 50) pt->fine_tune = 50; break;
                case 88U:  pt->choke_group = (uint8_t)(cv <= 16U ? cv : 16U); break;
                case 89U:  pt->key_assign = (uint8_t)(cv % 3U); break;
                case 90U:  pt->sample_slot = (uint8_t)(cv & 31U); break;
                case 91U:  pt->out_bus = (uint8_t)(cv & 3U); break;
                case 92U:  pt->mute = (cv >= 64U) ? 1U : 0U; break;
                case 93U:  pt->solo = (cv >= 64U) ? 1U : 0U; break;
                case 102U: case 103U: case 104U: case 105U:
                    pt->smt_vel_hi[cc - 102U] = cv; break;
                case 106U: case 107U: case 108U: case 109U:
                    pt->smt_slots[cc - 106U] = (uint8_t)(cv & 31U); break;
                default: break;
            }
        }
    }

    /* Per-part MIDI Filter gating for Program Change / Pitch Bend / Channel Aftertouch */
    if (msg.type == S760_MIDI_PROGRAM_CHANGE || msg.type == S760_MIDI_PITCH_BEND ||
        msg.type == S760_MIDI_CHANNEL_PRESSURE) {
        uint8_t allow = 0U;
        for (uint8_t p = 0; p < OS_MAX_PARTS; ++p) {
            if (eng->parts[p].midi_ch != msg.channel) continue;
            if (msg.type == S760_MIDI_PROGRAM_CHANGE && (eng->parts[p].rx_flags & OS_MIDI_RX_PROG)) allow = 1U;
            if (msg.type == S760_MIDI_PITCH_BEND && (eng->parts[p].rx_flags & OS_MIDI_RX_BEND)) allow = 1U;
            if (msg.type == S760_MIDI_CHANNEL_PRESSURE && (eng->parts[p].rx_flags & OS_MIDI_RX_AT)) {
                allow = 1U;
                if (eng->parts[p].at_target == OS_CC_TGT_CUTOFF) {
                    eng->parts[p].tvf_cutoff = msg.data1;
                }
            }
        }
        if (!allow) return;
    }

    /* Multi-timbral Note-On routing with Key Split, Velocity Split, SMT, Transpose & Mono/Legato */
    if (msg.type == S760_MIDI_NOTE_ON && msg.data2 > 0U) {
        uint8_t any_solo = 0;
        for (uint8_t p = 0; p < OS_MAX_PARTS; ++p) {
            if (eng->parts[p].solo) { any_solo = 1; break; }
        }
        for (uint8_t p = 0; p < OS_MAX_PARTS; ++p) {
            os_part_config *pt = &eng->parts[p];
            if (eng->output_focus ? (p == eng->selected_part) : (pt->midi_ch == msg.channel)) {
                if (pt->mute || (any_solo && !pt->solo)) continue;
                if (msg.data1 < pt->key_low || msg.data1 > pt->key_high) continue;
                if (msg.data2 < pt->vel_low || msg.data2 > pt->vel_high) continue;

                int note = (int)msg.data1 + (int)pt->transpose + (int)pt->coarse_tune + (int)pt->octave_shift * 12;
                if (note < 0) note = 0;
                if (note > 127) note = 127;
                uint8_t vel = shape_velocity(msg.data2, pt->vel_curve);

                /* Mono / Legato key assign: stop prior voice on same channel */
                if (pt->key_assign == OS_KEY_MONO || pt->key_assign == OS_KEY_LEGATO) {
                    for (uint8_t vi = 0; vi < eng->synth.max_voices; ++vi) {
                        if (eng->synth.voices[vi].active && eng->synth.voices[vi].channel == msg.channel) {
                            (void)s760_synth_voice_stop(&eng->synth, eng->synth.voices[vi].handle);
                            eng->voice_choke[vi] = 0U;
                        }
                    }
                }
                /* Exclusive Choke Groups (Exc1..Exc16): stop active voices in same group */
                if (pt->choke_group > 0U) {
                    for (uint8_t vi = 0; vi < eng->synth.max_voices && vi < 16U; ++vi) {
                        if (eng->synth.voices[vi].active && eng->voice_choke[vi] == pt->choke_group) {
                            (void)s760_synth_voice_stop(&eng->synth, eng->synth.voices[vi].handle);
                            eng->voice_choke[vi] = 0U;
                        }
                    }
                }

                s760_voice_patch vp;
                /* Use raw played key (msg.data1) for keyzone/chop lookup; transposed note sets pitch */
                if (!build_voice_patch(pt, st, msg.data1, vel, &vp)) continue;
                s760_voice_handle vh = 0;
                if (s760_synth_note_on(&eng->synth, msg.channel, (uint8_t)note, vel, &vp, &vh) == S760_OK) {
                    for (uint8_t vi = 0; vi < eng->synth.max_voices && vi < 16U; ++vi) {
                        if (eng->synth.voices[vi].active && eng->synth.voices[vi].handle == vh) {
                            eng->voice_choke[vi]     = pt->choke_group;
                            eng->voice_part[vi]      = p;
                            eng->voice_sustained[vi] = 0U;
                            break;
                        }
                    }
                }
            }
        }
        eng->active_voices = count_active_voices(&eng->synth);
        return;
    }

    /* Multi-timbral Note-Off (or Note-On vel 0): respect CC64 Sustain + per-part isolation + transpose */
    if (msg.type == S760_MIDI_NOTE_OFF || (msg.type == S760_MIDI_NOTE_ON && msg.data2 == 0U)) {
        uint8_t matched = 0U;
        uint8_t ch_sust = (msg.channel < 16U && (eng->sustain_mask & (uint16_t)(1U << msg.channel))) ? 1U : 0U;
        for (uint8_t p = 0; p < OS_MAX_PARTS; ++p) {
            const os_part_config *pt = &eng->parts[p];
            if (eng->output_focus ? (p == eng->selected_part) : (pt->midi_ch == msg.channel)) {
                int note = (int)msg.data1 + (int)pt->transpose + (int)pt->coarse_tune + (int)pt->octave_shift * 12;
                if (note < 0) note = 0;
                if (note > 127) note = 127;
                for (uint8_t vi = 0; vi < eng->synth.max_voices && vi < 16U; ++vi) {
                    if (eng->synth.voices[vi].active &&
                        eng->voice_part[vi] == p &&
                        eng->synth.voices[vi].channel == msg.channel &&
                        eng->synth.voices[vi].note == (uint8_t)note) {
                        if (ch_sust && (pt->rx_flags & OS_MIDI_RX_HOLD)) {
                            eng->voice_sustained[vi] = 1U;
                        } else {
                            eng->voice_sustained[vi] = 0U;
                            (void)s760_synth_voice_release(&eng->synth, eng->synth.voices[vi].handle);
                        }
                    }
                }
                matched = 1U;
            }
        }
        if (!matched) (void)s760_synth_process_midi(&eng->synth, &msg);
        eng->active_voices = count_active_voices(&eng->synth);
        return;
    }

    (void)s760_synth_process_midi(&eng->synth, &msg);
    eng->active_voices = count_active_voices(&eng->synth);
}

void os_engine_tick(os_engine_ctx *eng) {
    if (!eng) return;
    /* Step smoothed CC bindings (shift=2 -> smooth zipper-free convergence) */
    for (uint8_t i = 0; i < OS_MAX_CC_BINDINGS; ++i) {
        os_cc_binding *b = &eng->bindings[i];
        if (!b->active || b->smooth_val == b->target_val) continue;
        int16_t diff = (int16_t)(b->target_val - b->smooth_val);
        int16_t mag = (diff > 0) ? diff : (int16_t)(-diff);
        int16_t step = (int16_t)(mag >> 2);
        if (step == 0) step = 1;
        b->smooth_val = (int16_t)(b->smooth_val + ((diff > 0) ? step : -step));
        apply_cc_binding_value(eng, b);
    }
    s760_synth_tick(&eng->synth);
    eng->active_voices = count_active_voices(&eng->synth);
}

void os_engine_panic(os_engine_ctx *eng) {
    if (!eng) return;
    for (uint8_t i = 0; i < eng->synth.max_voices; ++i) {
        if (eng->synth.voices[i].active) {
            (void)s760_synth_voice_stop(&eng->synth, eng->synth.voices[i].handle);
        }
    }
    (void)s760_synth_all_notes_off(&eng->synth);
    eng->active_voices = 0;
}

static void put_u8_2d(char *dst, uint8_t v) {
    dst[0] = (char)('0' + ((v / 10U) % 10U));
    dst[1] = (char)('0' + (v % 10U));
}

static void put_u8_3d(char *dst, uint8_t v) {
    dst[0] = (char)('0' + ((v / 100U) % 10U));
    dst[1] = (char)('0' + ((v / 10U) % 10U));
    dst[2] = (char)('0' + (v % 10U));
}

#ifdef __clang__
static
#endif
void os_engine_format_log(const os_midi_log_entry *e, char out[32]) {
    if (!e || !out) return;
    const char *kind = "MSG ";
    if (e->type == S760_MIDI_NOTE_ON) kind = (e->d2 > 0U) ? "N-ON" : "NOFF";
    else if (e->type == S760_MIDI_NOTE_OFF) kind = "NOFF";
    else if (e->type == S760_MIDI_CONTROL_CHANGE) kind = "CC  ";
    else if (e->type == S760_MIDI_PITCH_BEND) kind = "BEND";
    else if (e->type == S760_MIDI_PROGRAM_CHANGE) kind = "PROG";

    out[0] = 'C'; out[1] = 'H';
    put_u8_2d(out + 2, (uint8_t)(e->ch + 1U));
    out[4] = ' ';
    memcpy(out + 5, kind, 4U);
    out[9] = ' ';
    put_u8_3d(out + 10, e->d1);
    out[13] = ' ';
    put_u8_3d(out + 14, e->d2);
    out[17] = '\0';
}
