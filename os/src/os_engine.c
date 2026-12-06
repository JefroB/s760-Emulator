#include "os_engine.h"
#include <string.h>

static os_engine_ctx s_engine_instance;

os_engine_ctx *os_engine_global(void) {
    return &s_engine_instance;
}

static void copy_str(char *dst, unsigned cap, const char *src) {
    unsigned i = 0;
    if (!dst || !cap) return;
    if (src) {
        for (; i + 1U < cap && src[i]; ++i) dst[i] = src[i];
    }
    dst[i] = '\0';
}

static void init_default_part(os_part_config *p, uint8_t idx) {
    static const char *const names[OS_MAX_PARTS] = {
        "P1:Lead",  "P2:Bass",  "P3:Pad",   "P4:Keys",
        "P5:Brass", "P6:Strng", "P7:Drums", "P8:FX",
        "P9:Org",   "P10:Perc", "P11:Gtr",  "P12:Flut",
        "P13:Syn1", "P14:Syn2", "P15:Vox",  "P16:Aux"
    };
    memset(p, 0, sizeof(*p));
    copy_str(p->name, sizeof(p->name), names[idx % OS_MAX_PARTS]);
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

static uint8_t select_smt_sample_slot(const os_part_config *part, uint8_t velocity) {
    for (uint8_t i = 0; i < 4U; ++i) {
        if (part->smt_vel_hi[i] > 0U && velocity <= part->smt_vel_hi[i]) {
            return part->smt_slots[i];
        }
    }
    return part->sample_slot;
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

static void build_voice_patch(const os_part_config *part, const os_storage_ctx *st,
                              uint8_t note, uint8_t velocity, s760_voice_patch *out) {
    memset(out, 0, sizeof(*out));
    out->wave_start = OS_WAVE_USER_BASE;
    out->start_frame = 0;
    out->loop_start_frame = 0;
    out->loop_end_frame = 256U;
    out->loop_mode = 2U;
    out->root_key = 60U;

    uint8_t slot = select_smt_sample_slot(part, velocity);
    /* Multisample key-zone lookup when the assigned slot belongs to a Program zone_group */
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
    if (st && slot < st->loaded_count && st->loaded[slot].in_use) {
        const os_loaded_sample *s = &st->loaded[slot];
        out->wave_start = s->wave_word_addr;
        out->start_frame = s->sample_start;
        out->loop_start_frame = s->loop_start;
        out->loop_end_frame = s->loop_end ? s->loop_end : (s->frame_count ? s->frame_count : 256U);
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
    out->tvf.env_depth = part->tvf_env_depth;
    out->tvf.lfo_depth = part->lfo_tvf_depth;

    out->lfo.waveform = part->lfo_waveform;
    out->lfo.rate = part->lfo_rate ? part->lfo_rate : 1U;
    out->lfo.pitch_depth = part->lfo_pitch_depth;
    out->lfo.tvf_depth = part->lfo_tvf_depth;
    out->lfo.tva_depth = part->lfo_tva_depth;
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

static void apply_cc_binding_value(os_engine_ctx *eng, const os_cc_binding *b) {
    if (!b->active || b->part_idx >= OS_MAX_PARTS) return;
    os_part_config *p = &eng->parts[b->part_idx];
    uint8_t v = (b->smooth_val < 0) ? 0U : (b->smooth_val > 127 ? 127U : (uint8_t)b->smooth_val);
    if (b->target_param == OS_CC_TGT_CUTOFF) p->tvf_cutoff = v;
    else if (b->target_param == OS_CC_TGT_RESO) p->tvf_resonance = v;
    else if (b->target_param == OS_CC_TGT_LEVEL) p->level = v;
    else if (b->target_param == OS_CC_TGT_LFO_DEP) p->lfo_tvf_depth = (int8_t)((int)v - 64);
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

static void process_sysex_frame(os_engine_ctx *eng) {
    if (!eng || !eng->sysex_rx_enable || eng->sysex_len < 5U) return;
    /* Roland S-760 DT1: 41 <dev_id> 57 12 <addr_hi> <addr_lo> <val> */
    if (eng->sysex_buf[0] == 0x41U && eng->sysex_buf[2] == 0x57U &&
        eng->sysex_buf[3] == 0x12U && eng->sysex_len >= 7U) {
        uint8_t dev = eng->sysex_buf[1];
        if (dev == (uint8_t)(eng->sysex_device_id - 1U) || dev == eng->sysex_device_id || dev == 0x7FU) {
            uint8_t ah = eng->sysex_buf[4];
            uint8_t al = eng->sysex_buf[5];
            uint8_t val = (uint8_t)(eng->sysex_buf[6] & 0x7FU);
            if (ah == 0x00U && al == 0x01U) eng->master_out_level = val;
            else if (ah == 0x01U && al == 0x00U) eng->parts[0].tvf_cutoff = val;
            else if (ah == 0x01U && al == 0x01U) eng->parts[0].tvf_resonance = val;
            eng->sysex_rx_count++;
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
    uint8_t msg[14];
    msg[0]  = 0xF0U;
    msg[1]  = 0x41U; /* Roland */
    msg[2]  = (uint8_t)(eng->sysex_device_id & 0x7FU);
    msg[3]  = 0x57U; /* S-760 model ID */
    msg[4]  = 0x12U; /* DT1 Data Set 1 */
    msg[5]  = 0x00U; /* System/Perf base */
    msg[6]  = 0x00U;
    msg[7]  = (uint8_t)(eng->master_out_level & 0x7FU);
    msg[8]  = (uint8_t)((eng->master_tune_tenths_hz >> 7) & 0x7FU);
    msg[9]  = (uint8_t)(eng->master_tune_tenths_hz & 0x7FU);
    msg[10] = (uint8_t)(eng->parts[0].tvf_cutoff & 0x7FU);
    msg[11] = (uint8_t)(eng->parts[0].tvf_resonance & 0x7FU);
    uint8_t sum = 0U;
    for (uint8_t i = 5U; i <= 11U; ++i) sum = (uint8_t)((sum + msg[i]) & 0x7FU);
    msg[12] = (uint8_t)((128U - sum) & 0x7FU);
    msg[13] = 0xF7U;
    for (uint8_t i = 0U; i < 14U; ++i) {
        int err = tx_cb(user, msg[i]);
        if (err != S760_OK) return err;
    }
    eng->sysex_tx_count++;
    return S760_OK;
}

void os_engine_feed_midi_byte(os_engine_ctx *eng, uint8_t byte, const os_storage_ctx *st) {
    if (!eng) return;
    if (byte == 0xF0U) {
        eng->sysex_active = 1U;
        eng->sysex_len = 0U;
        return;
    }
    if (eng->sysex_active) {
        if (byte == 0xF7U) {
            eng->sysex_active = 0U;
            eng->midi_rx_msgs++;
            process_sysex_frame(eng);
            return;
        }
        if (byte < 0x80U) {
            if (eng->sysex_len < sizeof(eng->sysex_buf)) {
                eng->sysex_buf[eng->sysex_len++] = byte;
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
                build_voice_patch(pt, st, (uint8_t)note, vel, &vp);
                s760_voice_handle vh = 0;
                if (s760_synth_note_on(&eng->synth, msg.channel, (uint8_t)note, vel, &vp, &vh) == S760_OK) {
                    for (uint8_t vi = 0; vi < eng->synth.max_voices && vi < 16U; ++vi) {
                        if (eng->synth.voices[vi].active && eng->synth.voices[vi].handle == vh) {
                            eng->voice_choke[vi] = pt->choke_group;
                            break;
                        }
                    }
                    uint8_t slot = select_smt_sample_slot(pt, vel);
                    if (st && st->media_open && slot < st->loaded_count) {
                        const os_loaded_sample *ls = &st->loaded[slot];
                        if (ls->in_use && ls->frame_count > 0U) {
                            unsigned pf = (ls->frame_count > 2048U) ? 2048U : (unsigned)ls->frame_count;
                            (void)s760_audio_stop(st->media);
                            (void)s760_audio_play(st->media, ls->wave_word_addr,
                                                  OS_WAVE_AUDITION_BASE + 2048UL, pf);
                        }
                    }
                }
            }
        }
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
