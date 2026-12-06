#include "fx_engine.h"
#include <string.h>

static const s760_fx_preset FACTORY_PRESETS[S760_FX_FACTORY_COUNT] = {
 {
  "WARM LPF SWEEP  ",
  S760_TVF_LPF, 72, 48, 118, S760_FX_GATE_THRU, 0,
  S760_LFO_TRIANGLE, 28, S760_FX_SYNC_FREE, 34, 0, 0,
  { 8, 42, 64, 30 }, 40, 12, 16, 32, 16,
  18, 40, 16, 20, 0, 1, 16, 0, S760_FX_CLK_44K
 },
 {
  "ACID RESO GATE  ",
  S760_TVF_LPF, 36, 98, 124, S760_FX_GATE_MIDI, 0,
  S760_LFO_SAW_DOWN, 44, S760_FX_SYNC_1_8, 18, 16, 0,
  { 2, 26, 20, 18 }, 60, 24, 0, 64, 16,
  28, 64, 8, 32, 0, 1, 16, 24, S760_FX_CLK_44K
 },
 {
  "AUTO-WAH FUNK   ",
  S760_TVF_BPF, 42, 76, 120, S760_FX_GATE_THRU, 0,
  S760_LFO_TRIANGLE, 18, S760_FX_SYNC_FREE, 10, 0, 0,
  { 4, 20, 40, 20 }, 24, 0, 58, 0, 16,
  12, 24, 24, 18, 0, 2, 12, 16, S760_FX_CLK_44K
 },
 {
  "LO-FI CRUSH DLY ",
  S760_TVF_LPF, 88, 36, 120, S760_FX_GATE_THRU, 0,
  S760_LFO_SQUARE, 48, S760_FX_SYNC_1_16, 20, 0, 24,
  { 6, 32, 80, 24 }, 28, 0, 0, 0, 16,
  34, 72, 32, 26, 0, 4, 8, 48, S760_FX_CLK_32K
 }
};

static int32_t clamp_i32(int32_t v, int32_t lo, int32_t hi) {
 if (v < lo) return lo;
 if (v > hi) return hi;
 return v;
}

void s760_fx_apply_loaded_preset(s760_fx_engine *fx, const s760_fx_preset *p) {
 if (!fx || !p) return;
 fx->params = *p;
 if (fx->params.sr_decimate < 1U || fx->params.sr_decimate > 16U) fx->params.sr_decimate = 1U;
 if (fx->params.bit_depth < 4U || fx->params.bit_depth > 16U) fx->params.bit_depth = 16U;
 if (fx->params.hw_clock > S760_FX_CLK_32K) fx->params.hw_clock = S760_FX_CLK_44K;
 fx->midi_ch.channel = (fx->params.midi_channel < 16U) ? fx->params.midi_channel : 0U;
 fx->smooth_cut15 = (uint16_t)(((uint32_t)fx->params.cutoff * 32767UL) / 127UL);
 fx->smooth_res15 = (uint16_t)(((uint32_t)fx->params.resonance * 32767UL) / 127UL);
 fx->smooth_lvl15 = (uint16_t)(((uint32_t)fx->params.level * 32767UL) / 127UL);
 fx->smooth_dly_mix15 = (uint16_t)(((uint32_t)fx->params.delay_mix * 32767UL) / 127UL);
}

void s760_fx_load_preset(s760_fx_engine *fx, uint8_t preset_index) {
 if (!fx) return;
 if (preset_index >= S760_FX_FACTORY_COUNT) preset_index = 0U;
 fx->preset_index = preset_index;
 s760_fx_apply_loaded_preset(fx, &FACTORY_PRESETS[preset_index]);
}

void s760_fx_init(s760_fx_engine *fx, uint8_t preset_index) {
 if (!fx) return;
 memset(fx, 0, sizeof(*fx));
 fx->lfo.lfsr = 0xACE1U;
 fx->last_note = 60U;
 fx->last_velocity = 100U;
 fx->clock_period_ticks = 6U;
 s760_midi_channel_init(&fx->midi_ch, 0U);
 s760_fx_load_preset(fx, preset_index);
 s760_fx_tick(fx, 0);
}

static uint8_t next_tvf_mode(uint8_t mode, int16_t delta) {
 static const uint8_t order[4] = { S760_TVF_LPF, S760_TVF_BPF, S760_TVF_HPF, S760_TVF_BYPASS };
 int idx = 0;
 for (int i = 0; i < 4; ++i) if (order[i] == mode) { idx = i; break; }
 idx = (idx + (delta >= 0 ? 1 : 3)) & 3;
 return order[idx];
}

int16_t s760_fx_get_param(const s760_fx_engine *fx, uint8_t id) {
 if (!fx) return 0;
 switch (id) {
  case FX_P_MODE:     return (int16_t)fx->params.tvf_mode;
  case FX_P_CUTOFF:   return (int16_t)fx->params.cutoff;
  case FX_P_RESO:     return (int16_t)fx->params.resonance;
  case FX_P_LEVEL:    return (int16_t)fx->params.level;
  case FX_P_GATE:     return (int16_t)fx->params.gate_mode;
  case FX_P_AWAH:     return (int16_t)fx->params.autowah_depth;
  case FX_P_LFO_WAVE: return (int16_t)fx->params.lfo_wave;
  case FX_P_LFO_RATE: return (int16_t)fx->params.lfo_rate;
  case FX_P_LFO_SYNC: return (int16_t)fx->params.lfo_sync;
  case FX_P_LFO_CUT:  return (int16_t)fx->params.lfo_cut_depth;
  case FX_P_LFO_RES:  return (int16_t)fx->params.lfo_res_depth;
  case FX_P_LFO_LVL:  return (int16_t)fx->params.lfo_lvl_depth;
  case FX_P_ENV_ATK:  return (int16_t)fx->params.env.attack;
  case FX_P_ENV_DEC:  return (int16_t)fx->params.env.decay;
  case FX_P_ENV_SUS:  return (int16_t)fx->params.env.sustain;
  case FX_P_ENV_REL:  return (int16_t)fx->params.env.release;
  case FX_P_ENV_CUT:  return (int16_t)fx->params.env_cut_depth;
  case FX_P_ENV_RES:  return (int16_t)fx->params.env_res_depth;
  case FX_P_DLY_MS:   return (int16_t)fx->params.delay_ms;
  case FX_P_DLY_MIX:  return (int16_t)fx->params.delay_mix;
  case FX_P_CHR_DEP:  return (int16_t)fx->params.chorus_depth;
  case FX_P_CHR_RTE:  return (int16_t)fx->params.chorus_rate;
  case FX_P_FREEZE:   return (int16_t)fx->params.freeze_mode;
  case FX_P_SR_DEC:   return (int16_t)fx->params.sr_decimate;
  case FX_P_BITS:     return (int16_t)fx->params.bit_depth;
  case FX_P_DRIVE:    return (int16_t)fx->params.drive;
  case FX_P_MIDI_CH:  return (int16_t)fx->params.midi_channel;
  case FX_P_KEYTRK:   return (int16_t)fx->params.key_track;
  case FX_P_HW_CLK:   return (int16_t)fx->params.hw_clock;
  default: return 0;
 }
}

void s760_fx_adjust_param(s760_fx_engine *fx, uint8_t id, int16_t delta) {
 if (!fx || delta == 0) return;
 switch (id) {
  case FX_P_MODE:     fx->params.tvf_mode = next_tvf_mode(fx->params.tvf_mode, delta); break;
  case FX_P_CUTOFF:   fx->params.cutoff = (uint8_t)clamp_i32((int32_t)fx->params.cutoff + delta, 0, 127); break;
  case FX_P_RESO:     fx->params.resonance = (uint8_t)clamp_i32((int32_t)fx->params.resonance + delta, 0, 127); break;
  case FX_P_LEVEL:    fx->params.level = (uint8_t)clamp_i32((int32_t)fx->params.level + delta, 0, 127); break;
  case FX_P_GATE:     fx->params.gate_mode = (uint8_t)(fx->params.gate_mode ^ 1U); break;
  case FX_P_AWAH:     fx->params.autowah_depth = (int8_t)clamp_i32((int32_t)fx->params.autowah_depth + delta, -63, 63); break;
  case FX_P_LFO_WAVE: fx->params.lfo_wave = (uint8_t)((fx->params.lfo_wave + (delta > 0 ? 1 : 4)) % 5); break;
  case FX_P_LFO_RATE: fx->params.lfo_rate = (uint8_t)clamp_i32((int32_t)fx->params.lfo_rate + delta, 1, 127); break;
  case FX_P_LFO_SYNC: fx->params.lfo_sync = (uint8_t)((fx->params.lfo_sync + (delta > 0 ? 1 : 5)) % 6); break;
  case FX_P_LFO_CUT:  fx->params.lfo_cut_depth = (int8_t)clamp_i32((int32_t)fx->params.lfo_cut_depth + delta, -63, 63); break;
  case FX_P_LFO_RES:  fx->params.lfo_res_depth = (int8_t)clamp_i32((int32_t)fx->params.lfo_res_depth + delta, -63, 63); break;
  case FX_P_LFO_LVL:  fx->params.lfo_lvl_depth = (int8_t)clamp_i32((int32_t)fx->params.lfo_lvl_depth + delta, -63, 63); break;
  case FX_P_ENV_ATK:  fx->params.env.attack = (uint8_t)clamp_i32((int32_t)fx->params.env.attack + delta, 0, 127); break;
  case FX_P_ENV_DEC:  fx->params.env.decay = (uint8_t)clamp_i32((int32_t)fx->params.env.decay + delta, 0, 127); break;
  case FX_P_ENV_SUS:  fx->params.env.sustain = (uint8_t)clamp_i32((int32_t)fx->params.env.sustain + delta, 0, 127); break;
  case FX_P_ENV_REL:  fx->params.env.release = (uint8_t)clamp_i32((int32_t)fx->params.env.release + delta, 0, 127); break;
  case FX_P_ENV_CUT:  fx->params.env_cut_depth = (int8_t)clamp_i32((int32_t)fx->params.env_cut_depth + delta, -63, 63); break;
  case FX_P_ENV_RES:  fx->params.env_res_depth = (int8_t)clamp_i32((int32_t)fx->params.env_res_depth + delta, -63, 63); break;
  case FX_P_DLY_MS:   fx->params.delay_ms = (uint8_t)clamp_i32((int32_t)fx->params.delay_ms + delta, 2, 44); break;
  case FX_P_DLY_MIX:  fx->params.delay_mix = (uint8_t)clamp_i32((int32_t)fx->params.delay_mix + delta, 0, 127); break;
  case FX_P_CHR_DEP:  fx->params.chorus_depth = (uint8_t)clamp_i32((int32_t)fx->params.chorus_depth + delta, 0, 63); break;
  case FX_P_CHR_RTE:  fx->params.chorus_rate = (uint8_t)clamp_i32((int32_t)fx->params.chorus_rate + delta, 1, 127); break;
  case FX_P_FREEZE:   fx->params.freeze_mode = (uint8_t)clamp_i32((int32_t)fx->params.freeze_mode + (delta > 0 ? 1 : -1), 0, 6); break;
  case FX_P_SR_DEC:   fx->params.sr_decimate = (uint8_t)clamp_i32((int32_t)fx->params.sr_decimate + (delta > 0 ? 1 : -1), 1, 16); break;
  case FX_P_BITS:     fx->params.bit_depth = (uint8_t)clamp_i32((int32_t)fx->params.bit_depth + (delta > 0 ? 1 : -1), 4, 16); break;
  case FX_P_DRIVE:    fx->params.drive = (uint8_t)clamp_i32((int32_t)fx->params.drive + delta, 0, 127); break;
  case FX_P_MIDI_CH:  fx->params.midi_channel = (uint8_t)((fx->params.midi_channel + (delta > 0 ? 1 : 16)) % 17); break;
  case FX_P_KEYTRK:   fx->params.key_track = (uint8_t)clamp_i32((int32_t)fx->params.key_track + delta, 0, 127); break;
  case FX_P_HW_CLK:   fx->params.hw_clock = (uint8_t)((fx->params.hw_clock + (delta > 0 ? 1 : 2)) % 3); break;
  case FX_P_OUT_BUS:  fx->params.out_bus = (uint8_t)((fx->params.out_bus + (delta > 0 ? 1 : 3)) & 3U); break;
  case FX_P_EQ_LOW:   fx->params.eq_low_db = (int8_t)clamp_i32((int32_t)fx->params.eq_low_db + delta, -12, 12); break;
  case FX_P_EQ_HIGH:  fx->params.eq_high_db = (int8_t)clamp_i32((int32_t)fx->params.eq_high_db + delta, -12, 12); break;
  default: break;
 }
}

void s760_fx_feed_audio_peak(s760_fx_engine *fx, uint16_t peak_abs_15) {
 if (!fx) return;
 if (peak_abs_15 > 32767U) peak_abs_15 = 32767U;
 if (peak_abs_15 > fx->audio_env) {
  fx->audio_env = (uint16_t)(fx->audio_env + ((peak_abs_15 - fx->audio_env + 1U) >> 1));
 } else {
  fx->audio_env = (uint16_t)(fx->audio_env - ((fx->audio_env - peak_abs_15 + 7U) >> 3));
 }
}

static void fx_note_cb(void *ctx, uint8_t ch, uint8_t note, uint8_t vel, uint8_t is_on) {
 s760_fx_engine *fx = (s760_fx_engine *)ctx;
 (void)ch;
 if (is_on) {
  fx->last_note = note;
  fx->last_velocity = vel;
  if (fx->held_notes < 16U) fx->held_notes++;
  s760_env_trigger(&fx->tvf_env, &fx->params.env);
  s760_env_trigger(&fx->tva_env, &fx->params.env);
 } else {
  if (fx->held_notes > 0U) fx->held_notes--;
  if (fx->held_notes == 0U) {
   s760_env_release(&fx->tvf_env);
   s760_env_release(&fx->tva_env);
  }
 }
}

static uint16_t clock_phase_step(uint8_t sync_mode) {
 static const uint16_t steps[6] = { 0U, 683U, 1365U, 2731U, 5461U, 10923U };
 return (sync_mode < 6U) ? steps[sync_mode] : 0U;
}

int s760_fx_process_midi(s760_fx_engine *fx, const s760_midi_message *msg) {
 if (!fx || !msg) return 0;
 if (msg->type == S760_MIDI_START) {
  fx->lfo.phase = 0U;
  fx->clock_target_phase = 0U;
  fx->clock_ticks = 0U;
  fx->ticks_since_clock = 0U;
  return 1;
 }
 if (msg->type == S760_MIDI_CLOCK) {
  fx->clock_ticks++;
  if (fx->ticks_since_clock >= 1U && fx->ticks_since_clock <= 128U) {
   fx->clock_period_ticks = (uint16_t)((fx->clock_period_ticks * 3U + fx->ticks_since_clock) >> 2);
   if (fx->clock_period_ticks < 1U) fx->clock_period_ticks = 1U;
  }
  fx->ticks_since_clock = 0U;
  if (fx->params.lfo_sync != S760_FX_SYNC_FREE) {
   fx->clock_target_phase = (uint16_t)(fx->clock_target_phase + clock_phase_step(fx->params.lfo_sync));
   if ((int16_t)(fx->clock_target_phase - fx->lfo.phase) > 0) {
    fx->lfo.phase = fx->clock_target_phase;
   }
  }
  return 1;
 }
 if (fx->params.midi_channel < 16U && msg->channel != fx->params.midi_channel) {
  return 0;
 }
 fx->midi_ch.channel = msg->channel;
 fx->midi_blink = 12U;

 if (msg->type == S760_MIDI_CONTROL_CHANGE) {
  switch (msg->data1) {
   case 74: fx->params.cutoff = msg->data2; break;
   case 71: fx->params.resonance = msg->data2; break;
   case 1:  fx->params.lfo_cut_depth = (int8_t)((int16_t)msg->data2 / 2); break;
   case 7:  fx->params.level = msg->data2; break;
   case 10: fx->params.pan = (int8_t)((int16_t)msg->data2 - 64); break;
   case 91: fx->params.delay_mix = msg->data2; break;
   case 93: fx->params.chorus_depth = (uint8_t)(msg->data2 >> 1); break;
   case 16: fx->params.eq_low_db = (int8_t)(((int16_t)msg->data2 * 24) / 127 - 12); break;
   case 17: fx->params.eq_high_db = (int8_t)(((int16_t)msg->data2 * 24) / 127 - 12); break;
   case 18: fx->params.out_bus = (uint8_t)((msg->data2 >> 5) & 3U); break;
   default: break;
  }
 }
 return s760_midi_channel_process(&fx->midi_ch, msg, fx_note_cb, fx);
}

/* Bounded in-place Lo-Fi DSP: Sample-Rate Decimator + Bitcrusher + Overdrive. */
void s760_fx_process_lofi_block(s760_fx_engine *fx, int16_t *samples, unsigned count) {
 uint8_t dec, shift, drv;
 uint16_t mask;
 if (!fx || !samples || !count || fx->master_bypass) return;
 dec = fx->params.sr_decimate;
 shift = (fx->params.bit_depth < 16U) ? (uint8_t)(16U - fx->params.bit_depth) : 0U;
 mask = (uint16_t)(0xFFFFU << shift);
 drv = fx->params.drive;
 if (dec <= 1U && shift == 0U && drv == 0U) return;

 for (unsigned i = 0U; i < count; ++i) {
  int32_t s;
  if (dec > 1U) {
   if (fx->lofi_hold_count == 0U) {
    fx->lofi_hold_sample = samples[i];
    fx->lofi_hold_count = dec;
   }
   fx->lofi_hold_count--;
   s = fx->lofi_hold_sample;
  } else {
   s = samples[i];
  }
  if (drv > 0U) {
   /* Pre-gain 1.0x .. 5.0x with symmetric saturation clip */
   s = (s * (int32_t)(32U + drv)) >> 5;
   if (s > 32767L) s = 32767L;
   if (s < -32768L) s = -32768L;
  }
  if (shift > 0U) {
   s = (int16_t)((uint16_t)(int16_t)s & mask);
  }
  samples[i] = (int16_t)s;
 }
}

void s760_fx_tick(s760_fx_engine *fx, s760_fx_hw_frame *out_hw) {
 s760_lfo_params lp;
 s760_fx_hw_frame hw;
 int32_t cut15, res15, lvl15;

 if (!fx) return;
 if (fx->midi_blink > 0U) fx->midi_blink--;
 if (fx->save_blink > 0U) fx->save_blink--;
 if (fx->load_blink > 0U) fx->load_blink--;
 if (fx->ticks_since_clock < 255U) fx->ticks_since_clock++;

 lp.waveform = fx->params.lfo_wave;
 lp.rate = (fx->params.lfo_sync == S760_FX_SYNC_FREE) ? fx->params.lfo_rate : 0U;
 lp.pitch_depth = 0;
 lp.tvf_depth = fx->params.lfo_cut_depth;
 lp.tva_depth = fx->params.lfo_lvl_depth;
 if (fx->params.lfo_sync == S760_FX_SYNC_FREE) {
  uint16_t saved = (uint16_t)(fx->lfo.phase + (uint16_t)(fx->params.lfo_rate * 4U));
  lp.rate = 1U;
  fx->lfo.phase = (uint16_t)(saved - 32U);
  s760_lfo_step(&fx->lfo, &lp);
  fx->lfo.phase = saved;
 } else {
  uint16_t per = fx->clock_period_ticks ? fx->clock_period_ticks : 1U;
  uint16_t step = (fx->ticks_since_clock <= per * 2U)
   ? (uint16_t)(clock_phase_step(fx->params.lfo_sync) / per)
   : 0U;
  uint16_t saved = (uint16_t)(fx->lfo.phase + step);
  lp.rate = 1U;
  fx->lfo.phase = (uint16_t)(saved - 32U);
  s760_lfo_step(&fx->lfo, &lp);
  fx->lfo.phase = saved;
 }
 s760_env_step(&fx->tvf_env, &fx->params.env);
 s760_env_step(&fx->tva_env, &fx->params.env);

 /* Chorus dedicated triangle LFO */
 fx->chorus_phase = (uint16_t)(fx->chorus_phase + (uint16_t)(fx->params.chorus_rate * 4U));
 {
  uint16_t ph = fx->chorus_phase;
  int16_t tri = (ph < 32768U) ? (int16_t)(ph - 16384) : (int16_t)(49151 - ph);
  hw.chorus_pitch_delta = (fx->master_bypass || !fx->params.chorus_depth)
   ? 0
   : (int16_t)(((int32_t)tri * (int32_t)fx->params.chorus_depth) >> 11);
 }

 /* 15-bit de-zipper smoothers on Cutoff, Resonance, Level, Delay Mix */
 {
  int32_t tgt_cut = ((int32_t)fx->params.cutoff * 32767L) / 127L;
  int32_t tgt_res = ((int32_t)fx->params.resonance * 32767L) / 127L;
  int32_t tgt_lvl = ((int32_t)fx->params.level * 32767L) / 127L;
  int32_t tgt_dly = ((int32_t)fx->params.delay_mix * 32767L) / 127L;
  int32_t dc = tgt_cut - (int32_t)fx->smooth_cut15;
  int32_t dr = tgt_res - (int32_t)fx->smooth_res15;
  int32_t dl = tgt_lvl - (int32_t)fx->smooth_lvl15;
  int32_t dd = tgt_dly - (int32_t)fx->smooth_dly_mix15;
  fx->smooth_cut15     = (uint16_t)((int32_t)fx->smooth_cut15     + ((dc >= 0) ? ((dc + 7L) >> 3) : -(((-dc) + 7L) >> 3)));
  fx->smooth_res15     = (uint16_t)((int32_t)fx->smooth_res15     + ((dr >= 0) ? ((dr + 7L) >> 3) : -(((-dr) + 7L) >> 3)));
  fx->smooth_lvl15     = (uint16_t)((int32_t)fx->smooth_lvl15     + ((dl >= 0) ? ((dl + 7L) >> 3) : -(((-dl) + 7L) >> 3)));
  fx->smooth_dly_mix15 = (uint16_t)((int32_t)fx->smooth_dly_mix15 + ((dd >= 0) ? ((dd + 7L) >> 3) : -(((-dd) + 7L) >> 3)));
 }

 cut15 = (int32_t)fx->smooth_cut15;
 if (fx->params.lfo_cut_depth) cut15 += ((int32_t)fx->lfo.output * (int32_t)fx->params.lfo_cut_depth) / 63L;
 if (fx->params.env_cut_depth) {
  int32_t env_vel = ((int32_t)fx->tvf_env.level * (int32_t)fx->last_velocity) / 127L;
  cut15 += (env_vel * (int32_t)fx->params.env_cut_depth) / 63L;
 }
 if (fx->params.autowah_depth) cut15 += ((int32_t)fx->audio_env * (int32_t)fx->params.autowah_depth) / 63L;
 if (fx->params.key_track) cut15 += (((int32_t)fx->last_note - 60L) * (int32_t)fx->params.key_track * 4L);
 cut15 = clamp_i32(cut15, 0L, 32767L);

 res15 = (int32_t)fx->smooth_res15;
 if (fx->params.lfo_res_depth) res15 += ((int32_t)fx->lfo.output * (int32_t)fx->params.lfo_res_depth) / 63L;
 if (fx->params.env_res_depth) res15 += ((int32_t)fx->tvf_env.level * (int32_t)fx->params.env_res_depth) / 63L;
 res15 = clamp_i32(res15, 0L, 32767L);

 lvl15 = (int32_t)fx->smooth_lvl15;
 if (!fx->master_bypass && fx->params.gate_mode == S760_FX_GATE_MIDI) {
  lvl15 = (lvl15 * (int32_t)fx->tva_env.level) / 32767L;
 }
 if (!fx->master_bypass && fx->params.lfo_lvl_depth) {
  int32_t trem = ((int32_t)fx->lfo.output * (int32_t)fx->params.lfo_lvl_depth) / 126L;
  lvl15 = clamp_i32(lvl15 + trem, 0L, 32767L);
 }

 {
  int32_t pan = (int32_t)fx->params.pan;
  int32_t left_w = (pan <= 0) ? 64L : (64L - pan);
  int32_t right_w = (pan >= 0) ? 64L : (64L + pan);
  uint32_t gain_mag = (uint32_t)((lvl15 * 0x7FFL) / 32767L);
  hw.gain_left = (uint16_t)((gain_mag * (uint32_t)left_w) >> 6);
  hw.gain_right = (uint16_t)((gain_mag * (uint32_t)right_w) >> 6);
 }

 hw.tvf_mode = fx->master_bypass ? S760_TVF_BYPASS : fx->params.tvf_mode;
 hw.tvf_cutoff_15 = (uint16_t)cut15;
 hw.tvf_resonance_15 = (uint16_t)res15;
 hw.tvf_resonance_7 = (uint8_t)((res15 * 127L) / 32767L);
 hw.tva_atten_15 = (uint16_t)(32767L - lvl15);
 {
  uint32_t lag = (uint32_t)fx->params.delay_ms * 44UL;
  int32_t dly_lvl = fx->master_bypass ? 0L : ((lvl15 * (int32_t)fx->smooth_dly_mix15) / 32767L);
  if (lag < 64UL) lag = 64UL;
  if (lag > 1940UL) lag = 1940UL;
  hw.delay_lag_frames = (uint16_t)lag;
  hw.delay_atten_15 = (uint16_t)(32767L - dly_lvl);
 }
 {
  static const uint16_t fz_tbl[7] = { 0U, 16U, 32U, 64U, 128U, 256U, 512U };
  static const uint8_t clk_bits[3] = { 0x00U, 0x80U, 0xC0U }; /* 44.1K, 48.0K, 32.0K */
  uint8_t dec = (fx->master_bypass || fx->params.sr_decimate < 1U) ? 1U : fx->params.sr_decimate;
  hw.freeze_frames = (fx->master_bypass || fx->params.freeze_mode > 6U) ? 0U : fz_tbl[fx->params.freeze_mode];
  hw.hw_clock_bits = (fx->master_bypass || fx->params.hw_clock > S760_FX_CLK_32K)
   ? 0x00U : clk_bits[fx->params.hw_clock];
  hw.ic20_base_pitch = (uint16_t)(0x4000U / (uint16_t)dec);
 }
 hw.eff_level_15 = (uint16_t)lvl15;
 hw.eff_cutoff_7 = (uint8_t)((cut15 * 127L) / 32767L);
 hw.eff_reso_7 = hw.tvf_resonance_7;
 hw.eff_level_7 = (uint8_t)((lvl15 * 127L) / 32767L);
 hw.lfo_out_15 = fx->lfo.output;
 hw.lfo_vis = (int8_t)(fx->lfo.output >> 9);
 hw.env_vis = (uint8_t)(((int32_t)fx->tvf_env.level * 127L) / 32767L);
 hw.audio_vis = (uint8_t)(((int32_t)fx->audio_env * 127L) / 32767L);

 fx->last_hw = hw;
 if (out_hw) *out_hw = hw;
}
