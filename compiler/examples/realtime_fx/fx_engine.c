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
 fx->params.name[16] = '\0';
 if (fx->params.tvf_mode > 2U && fx->params.tvf_mode != S760_TVF_BYPASS) fx->params.tvf_mode = S760_TVF_LPF;
 if (fx->params.cutoff > 127U) fx->params.cutoff = 127U;
 if (fx->params.resonance > 127U) fx->params.resonance = 127U;
 if (fx->params.level > 127U) fx->params.level = 127U;
 if (fx->params.gate_mode > S760_FX_GATE_MIDI) fx->params.gate_mode = S760_FX_GATE_THRU;
 fx->params.pan = (int8_t)clamp_i32(fx->params.pan, -64L, 63L);
 fx->params.autowah_depth = (int8_t)clamp_i32(fx->params.autowah_depth, -63L, 63L);
 if (fx->params.lfo_wave > 4U) fx->params.lfo_wave = 0U;
 if (fx->params.lfo_rate < 1U || fx->params.lfo_rate > 127U) fx->params.lfo_rate = 16U;
 if (fx->params.lfo_sync > S760_FX_SYNC_1_16) fx->params.lfo_sync = S760_FX_SYNC_FREE;
 fx->params.lfo_cut_depth = (int8_t)clamp_i32(fx->params.lfo_cut_depth, -63L, 63L);
 fx->params.lfo_res_depth = (int8_t)clamp_i32(fx->params.lfo_res_depth, -63L, 63L);
 fx->params.lfo_lvl_depth = (int8_t)clamp_i32(fx->params.lfo_lvl_depth, -63L, 63L);
 if (fx->params.env.attack > 127U) fx->params.env.attack = 127U;
 if (fx->params.env.decay > 127U) fx->params.env.decay = 127U;
 if (fx->params.env.sustain > 127U) fx->params.env.sustain = 127U;
 if (fx->params.env.release > 127U) fx->params.env.release = 127U;
 fx->params.env_cut_depth = (int8_t)clamp_i32(fx->params.env_cut_depth, -63L, 63L);
 fx->params.env_res_depth = (int8_t)clamp_i32(fx->params.env_res_depth, -63L, 63L);
 if (fx->params.delay_ms < 2U || fx->params.delay_ms > 44U) fx->params.delay_ms = 18U;
 if (fx->params.delay_mix > 127U) fx->params.delay_mix = 127U;
 if (fx->params.chorus_depth > 63U) fx->params.chorus_depth = 63U;
 if (fx->params.chorus_rate < 1U || fx->params.chorus_rate > 127U) fx->params.chorus_rate = 16U;
 if (fx->params.freeze_mode > 6U) fx->params.freeze_mode = 0U;
 if (fx->params.sr_decimate < 1U || fx->params.sr_decimate > 16U) fx->params.sr_decimate = 1U;
 if (fx->params.bit_depth < 4U || fx->params.bit_depth > 16U) fx->params.bit_depth = 16U;
 if (fx->params.drive > 127U) fx->params.drive = 127U;
 if (fx->params.midi_channel > 16U) fx->params.midi_channel = 0U;
 if (fx->params.key_track > 127U) fx->params.key_track = 0U;
 if (fx->params.hw_clock > S760_FX_CLK_32K) fx->params.hw_clock = S760_FX_CLK_44K;
 fx->params.out_bus &= 3U;
 fx->params.eq_low_db  = (int8_t)clamp_i32(fx->params.eq_low_db, -12L, 12L);
 fx->params.eq_high_db = (int8_t)clamp_i32(fx->params.eq_high_db, -12L, 12L);
 if (fx->params.fenv.attack == 0U && fx->params.fenv.decay == 0U &&
     fx->params.fenv.sustain == 0U && fx->params.fenv.release == 0U) {
  fx->params.fenv = fx->params.env;
 }
 if (fx->params.fenv.attack > 127U) fx->params.fenv.attack = 127U;
 if (fx->params.fenv.decay > 127U) fx->params.fenv.decay = 127U;
 if (fx->params.fenv.sustain > 127U) fx->params.fenv.sustain = 127U;
 if (fx->params.fenv.release > 127U) fx->params.fenv.release = 127U;
 if (fx->params.env_gate_depth == 0U && fx->params.init_level == 0U) {
  fx->params.env_gate_depth = 127U;
 }
 if (fx->params.env_gate_depth > 127U) fx->params.env_gate_depth = 127U;
 if (fx->params.init_level > 127U) fx->params.init_level = 127U;
 fx->params.fenv_invert &= 1U;
 fx->params.aenv_invert &= 1U;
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
 fx->sysex_device_id = 17U;
 fx->sysex_tx_echo = 1U;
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
  case FX_P_OUT_BUS:  return (int16_t)fx->params.out_bus;
  case FX_P_EQ_LOW:   return (int16_t)fx->params.eq_low_db;
  case FX_P_EQ_HIGH:  return (int16_t)fx->params.eq_high_db;
  case FX_P_FENV_ATK: return (int16_t)fx->params.fenv.attack;
  case FX_P_FENV_DEC: return (int16_t)fx->params.fenv.decay;
  case FX_P_FENV_SUS: return (int16_t)fx->params.fenv.sustain;
  case FX_P_FENV_REL: return (int16_t)fx->params.fenv.release;
  case FX_P_ENV_GATE: return (int16_t)fx->params.env_gate_depth;
  case FX_P_INIT_LVL: return (int16_t)fx->params.init_level;
  case FX_P_FENV_INV: return (int16_t)fx->params.fenv_invert;
  case FX_P_AENV_INV: return (int16_t)fx->params.aenv_invert;
  default: return 0;
 }
}

uint8_t s760_fx_get_param_7bit(const s760_fx_engine *fx, uint8_t id) {
 if (!fx) return 0U;
 switch (id) {
  case FX_P_MODE:     return (fx->params.tvf_mode < 3U) ? fx->params.tvf_mode : 3U;
  case FX_P_AWAH:     return (uint8_t)clamp_i32((int32_t)fx->params.autowah_depth + 64L, 1L, 127L);
  case FX_P_LFO_CUT:  return (uint8_t)clamp_i32((int32_t)fx->params.lfo_cut_depth + 64L, 1L, 127L);
  case FX_P_LFO_RES:  return (uint8_t)clamp_i32((int32_t)fx->params.lfo_res_depth + 64L, 1L, 127L);
  case FX_P_LFO_LVL:  return (uint8_t)clamp_i32((int32_t)fx->params.lfo_lvl_depth + 64L, 1L, 127L);
  case FX_P_ENV_CUT:  return (uint8_t)clamp_i32((int32_t)fx->params.env_cut_depth + 64L, 1L, 127L);
  case FX_P_ENV_RES:  return (uint8_t)clamp_i32((int32_t)fx->params.env_res_depth + 64L, 1L, 127L);
  case FX_P_EQ_LOW:   return (uint8_t)clamp_i32((int32_t)fx->params.eq_low_db + 12L, 0L, 24L);
  case FX_P_EQ_HIGH:  return (uint8_t)clamp_i32((int32_t)fx->params.eq_high_db + 12L, 0L, 24L);
  default:            return (uint8_t)(s760_fx_get_param(fx, id) & 0x7F);
 }
}

void s760_fx_set_param_7bit(s760_fx_engine *fx, uint8_t id, uint8_t val7) {
 if (!fx) return;
 val7 &= 0x7FU;
 switch (id) {
  case FX_P_MODE:     fx->params.tvf_mode = (val7 < 3U) ? val7 : S760_TVF_BYPASS; break;
  case FX_P_CUTOFF:   fx->params.cutoff = val7; break;
  case FX_P_RESO:     fx->params.resonance = val7; break;
  case FX_P_LEVEL:    fx->params.level = val7; break;
  case FX_P_GATE:     fx->params.gate_mode = val7 ? S760_FX_GATE_MIDI : S760_FX_GATE_THRU; break;
  case FX_P_AWAH:     fx->params.autowah_depth = (int8_t)clamp_i32((int32_t)val7 - 64L, -63L, 63L); break;
  case FX_P_LFO_WAVE: fx->params.lfo_wave = (uint8_t)(val7 % 5U); break;
  case FX_P_LFO_RATE: fx->params.lfo_rate = val7 ? val7 : 1U; break;
  case FX_P_LFO_SYNC: fx->params.lfo_sync = (uint8_t)(val7 % 6U); break;
  case FX_P_LFO_CUT:  fx->params.lfo_cut_depth = (int8_t)clamp_i32((int32_t)val7 - 64L, -63L, 63L); break;
  case FX_P_LFO_RES:  fx->params.lfo_res_depth = (int8_t)clamp_i32((int32_t)val7 - 64L, -63L, 63L); break;
  case FX_P_LFO_LVL:  fx->params.lfo_lvl_depth = (int8_t)clamp_i32((int32_t)val7 - 64L, -63L, 63L); break;
  case FX_P_ENV_ATK:  fx->params.env.attack = val7; break;
  case FX_P_ENV_DEC:  fx->params.env.decay = val7; break;
  case FX_P_ENV_SUS:  fx->params.env.sustain = val7; break;
  case FX_P_ENV_REL:  fx->params.env.release = val7; break;
  case FX_P_ENV_CUT:  fx->params.env_cut_depth = (int8_t)clamp_i32((int32_t)val7 - 64L, -63L, 63L); break;
  case FX_P_ENV_RES:  fx->params.env_res_depth = (int8_t)clamp_i32((int32_t)val7 - 64L, -63L, 63L); break;
  case FX_P_DLY_MS:   fx->params.delay_ms = (uint8_t)clamp_i32((int32_t)val7, 2L, 127L); break;
  case FX_P_DLY_MIX:  fx->params.delay_mix = val7; break;
  case FX_P_CHR_DEP:  fx->params.chorus_depth = (uint8_t)clamp_i32((int32_t)val7, 0L, 63L); break;
  case FX_P_CHR_RTE:  fx->params.chorus_rate = val7 ? val7 : 1U; break;
  case FX_P_FREEZE:   fx->params.freeze_mode = (uint8_t)clamp_i32((int32_t)val7, 0L, 6L); break;
  case FX_P_SR_DEC:   fx->params.sr_decimate = (uint8_t)clamp_i32((int32_t)val7, 1L, 16L); break;
  case FX_P_BITS:     fx->params.bit_depth = (uint8_t)clamp_i32((int32_t)val7, 4L, 16L); break;
  case FX_P_DRIVE:    fx->params.drive = val7; break;
  case FX_P_MIDI_CH:  fx->params.midi_channel = (uint8_t)(val7 % 17U); break;
  case FX_P_KEYTRK:   fx->params.key_track = val7; break;
  case FX_P_HW_CLK:   fx->params.hw_clock = (uint8_t)(val7 % 3U); break;
  case FX_P_OUT_BUS:  fx->params.out_bus = (uint8_t)(val7 & 3U); break;
  case FX_P_EQ_LOW:   fx->params.eq_low_db = (int8_t)clamp_i32((int32_t)val7 - 12L, -12L, 12L); break;
  case FX_P_EQ_HIGH:  fx->params.eq_high_db = (int8_t)clamp_i32((int32_t)val7 - 12L, -12L, 12L); break;
  case FX_P_FENV_ATK: fx->params.fenv.attack = val7; break;
  case FX_P_FENV_DEC: fx->params.fenv.decay = val7; break;
  case FX_P_FENV_SUS: fx->params.fenv.sustain = val7; break;
  case FX_P_FENV_REL: fx->params.fenv.release = val7; break;
  case FX_P_ENV_GATE: fx->params.env_gate_depth = val7; break;
  case FX_P_INIT_LVL: fx->params.init_level = val7; break;
  case FX_P_FENV_INV: fx->params.fenv_invert = val7 ? 1U : 0U; break;
  case FX_P_AENV_INV: fx->params.aenv_invert = val7 ? 1U : 0U; break;
  default: break;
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
  case FX_P_FENV_ATK: fx->params.fenv.attack = (uint8_t)clamp_i32((int32_t)fx->params.fenv.attack + delta, 0, 127); break;
  case FX_P_FENV_DEC: fx->params.fenv.decay = (uint8_t)clamp_i32((int32_t)fx->params.fenv.decay + delta, 0, 127); break;
  case FX_P_FENV_SUS: fx->params.fenv.sustain = (uint8_t)clamp_i32((int32_t)fx->params.fenv.sustain + delta, 0, 127); break;
  case FX_P_FENV_REL: fx->params.fenv.release = (uint8_t)clamp_i32((int32_t)fx->params.fenv.release + delta, 0, 127); break;
  case FX_P_ENV_GATE: fx->params.env_gate_depth = (uint8_t)clamp_i32((int32_t)fx->params.env_gate_depth + delta, 0, 127); break;
  case FX_P_INIT_LVL: fx->params.init_level = (uint8_t)clamp_i32((int32_t)fx->params.init_level + delta, 0, 127); break;
  case FX_P_FENV_INV: fx->params.fenv_invert = fx->params.fenv_invert ? 0U : 1U; break;
  case FX_P_AENV_INV: fx->params.aenv_invert = fx->params.aenv_invert ? 0U : 1U; break;
  default: break;
 }
}

void s760_fx_feed_audio_peak(s760_fx_engine *fx, uint16_t peak_abs_15) {
 if (!fx) return;
 if (peak_abs_15 > 32767U) peak_abs_15 = 32767U;
 if (peak_abs_15 > fx->audio_env) {
  fx->audio_env = (uint16_t)(fx->audio_env + ((peak_abs_15 - fx->audio_env + 1U) >> 1));
 } else {
  fx->audio_env = (uint16_t)(fx->audio_env - ((fx->audio_env - peak_abs_15 + 3U) >> 2));
 }
}

static void fx_lfo_step_random(s760_fx_engine *fx) {
 uint16_t lfsr = fx->lfo.lfsr ? fx->lfo.lfsr : 0xACE1U;
 uint16_t bit = (uint16_t)(((lfsr >> 0) ^ (lfsr >> 2) ^ (lfsr >> 3) ^ (lfsr >> 5)) & 1U);
 fx->lfo.lfsr = (uint16_t)((lfsr >> 1) | (bit << 15));
 fx->lfo.output = (int16_t)fx->lfo.lfsr;
}

static void fx_note_cb(void *ctx, uint8_t ch, uint8_t note, uint8_t vel, uint8_t is_on) {
 s760_fx_engine *fx = (s760_fx_engine *)ctx;
 (void)ch;
 fx->held_notes = fx->midi_ch.active_notes;
 if (is_on) {
  fx->last_note = note;
  fx->last_velocity = vel;
  s760_env_trigger(&fx->tvf_env, &fx->params.fenv);
  s760_env_trigger(&fx->tva_env, &fx->params.env);
 } else {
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

static int fx_sysex_tx_dt1_block(const s760_fx_engine *fx, s760_fx_midi_tx_fn tx_cb, void *user,
                                 uint8_t ah, uint8_t al, const uint8_t *vals, uint8_t n) {
 uint8_t dev;
 unsigned sum;
 if (!fx || !tx_cb || !vals || n == 0U) return S760_INVALID;
 dev = (fx->sysex_device_id >= 1U) ? (uint8_t)((fx->sysex_device_id - 1U) & 0x7FU) : 0x10U;
 sum = (unsigned)(ah & 0x7FU) + (unsigned)(al & 0x7FU);
 if (tx_cb(user, 0xF0U) != S760_OK) return S760_IO;
 if (tx_cb(user, 0x41U) != S760_OK) return S760_IO;
 if (tx_cb(user, dev) != S760_OK) return S760_IO;
 if (tx_cb(user, 0x57U) != S760_OK) return S760_IO;
 if (tx_cb(user, 0x12U) != S760_OK) return S760_IO;
 if (tx_cb(user, (uint8_t)(ah & 0x7FU)) != S760_OK) return S760_IO;
 if (tx_cb(user, (uint8_t)(al & 0x7FU)) != S760_OK) return S760_IO;
 for (uint8_t i = 0U; i < n; ++i) {
  uint8_t v = (uint8_t)(vals[i] & 0x7FU);
  sum += v;
  if (tx_cb(user, v) != S760_OK) return S760_IO;
 }
 if (tx_cb(user, (uint8_t)((128U - (sum & 0x7FU)) & 0x7FU)) != S760_OK) return S760_IO;
 return tx_cb(user, 0xF7U);
}

void s760_fx_set_midi_tx(s760_fx_engine *fx, s760_fx_midi_tx_fn cb, void *user) {
 if (!fx) return;
 fx->midi_tx = cb;
 fx->midi_tx_user = user;
}

void s760_fx_set_sysex_host(s760_fx_engine *fx, s760_fx_sysex_host_fn cb, void *user) {
 if (!fx) return;
 fx->sysex_host = cb;
 fx->sysex_host_user = user;
}

int s760_fx_emit_sysex_param(const s760_fx_engine *fx, uint8_t ah, uint8_t al, uint8_t val) {
 uint8_t b = (uint8_t)(val & 0x7FU);
 if (!fx || !fx->sysex_tx_echo || !fx->midi_tx) return S760_OK;
 return fx_sysex_tx_dt1_block(fx, fx->midi_tx, fx->midi_tx_user, ah, al, &b, 1U);
}

static uint8_t fx_sysex_get_param(const s760_fx_engine *fx, uint8_t ah, uint8_t al) {
 if (ah == 0x00U) {
  switch (al) {
   case 0x00U: return fx->preset_index;
   case 0x01U: return fx->user_slot;
   case 0x02U: return fx->storage_dest;
   case 0x03U: return fx->master_bypass ? 1U : 0U;
   case 0x04U: return fx->params.midi_channel;
   case 0x05U: return fx->sysex_tx_echo ? 1U : 0U;
   case 0x06U: return fx->sysex_device_id;
   case 0x07U: return (uint8_t)clamp_i32((int32_t)fx->params.pan + 64L, 0L, 127L);
   case 0x08U: case 0x09U: case 0x0AU: case 0x17U:
    return fx->sysex_host ? fx->sysex_host(fx->sysex_host_user, 0U, ah, al, 0U) : 0U;
   case 0x0BU: return fx->params.hw_clock;
   case 0x0CU: return fx->last_hw.eff_cutoff_7;
   case 0x0DU: return fx->last_hw.eff_reso_7;
   case 0x0EU: return fx->last_hw.eff_level_7;
   case 0x0FU: return (uint8_t)clamp_i32((int32_t)fx->last_hw.lfo_vis + 64L, 0L, 127L);
   case 0x10U: return fx->last_hw.env_vis;
   case 0x11U: return fx->last_hw.audio_vis;
   case 0x12U: return fx->held_notes;
   case 0x13U: return fx->last_note;
   case 0x14U: return fx->last_velocity;
   case 0x15U: return fx->params.freeze_mode;
   case 0x16U: return 0x01U; /* OS Identity: 0x01 = S-760FX */
   default:    return 0U;
  }
 }
 if (ah == 0x01U && al < S760_FX_PARAM_COUNT) {
  return s760_fx_get_param_7bit(fx, al);
 }
 return 0U;
}

static void fx_sysex_set_param(s760_fx_engine *fx, uint8_t ah, uint8_t al, uint8_t val) {
 val &= 0x7FU;
 if (ah == 0x00U) {
  switch (al) {
   case 0x00U: s760_fx_load_preset(fx, (uint8_t)(val % S760_FX_FACTORY_COUNT)); break;
   case 0x01U: fx->user_slot = (uint8_t)(val % S760_FX_USER_SLOTS); break;
   case 0x02U: fx->storage_dest = val ? S760_FX_STORE_SCSI1 : S760_FX_STORE_FLOPPY; break;
   case 0x03U: fx->master_bypass = val ? 1U : 0U; break;
   case 0x04U: fx->params.midi_channel = (uint8_t)(val % 17U); break;
   case 0x05U: fx->sysex_tx_echo = val ? 1U : 0U; break;
   case 0x06U: if (val >= 17U && val <= 32U) fx->sysex_device_id = val; break;
   case 0x07U: fx->params.pan = (int8_t)((int16_t)val - 64); break;
   default: break;
  }
  return;
 }
 if (ah == 0x01U && al < S760_FX_PARAM_COUNT) {
  s760_fx_set_param_7bit(fx, al, val);
  return;
 }
 if (ah == 0x40U && fx->sysex_host) {
  (void)fx->sysex_host(fx->sysex_host_user, 1U, ah, al, val);
 }
}

static void fx_sysex_reply_block(s760_fx_engine *fx, uint8_t ah, uint8_t al, uint8_t len) {
 uint8_t buf[32];
 if (!fx || !fx->midi_tx || len == 0U) return;
 if (len > 32U) len = 32U;
 for (uint8_t i = 0U; i < len; ++i) {
  buf[i] = fx_sysex_get_param(fx, ah, (uint8_t)(al + i));
 }
 (void)fx_sysex_tx_dt1_block(fx, fx->midi_tx, fx->midi_tx_user, ah, al, buf, len);
}

static void fx_process_sysex(s760_fx_engine *fx, const uint8_t *data, uint16_t len) {
 uint8_t dev, cmd, ah, al;
 if (!fx || !data || len < 7U) return;
 if (data[0] != 0x41U || data[2] != 0x57U) return;
 dev = data[1];
 if (dev != (uint8_t)(fx->sysex_device_id - 1U) && dev != fx->sysex_device_id && dev != 0x7FU) return;
 cmd = data[3];
 ah = data[4];
 al = data[5];
 if (cmd == 0x12U) {
  /* Require Roland 7-bit checksum on all DT1 frames (pay_len >= 2) and reject
   * broadcast ID 0x7F for ah == 0x40 remote command triggers (FX-3). */
  uint16_t pay_len = (uint16_t)(len - 6U);
  if (pay_len < 2U) return;
  if (dev == 0x7FU && ah == 0x40U) return;
  {
   uint8_t sum = 0U;
   for (uint16_t i = 4U; i < (uint16_t)(len - 1U); ++i) sum = (uint8_t)(sum + data[i]);
   uint8_t expect_chk = (uint8_t)((128U - (sum & 0x7FU)) & 0x7FU);
   if (data[len - 1U] != expect_chk) return;
   pay_len--;
  }
  for (uint16_t i = 0U; i < pay_len; ++i) {
   fx_sysex_set_param(fx, ah, (uint8_t)(al + i), data[6U + i]);
  }
  fx->sysex_rx_count++;
 } else if (cmd == 0x11U) {
  uint8_t req_len = data[6];
  fx->sysex_rx_count++;
  if (ah == 0x7FU) {
   fx_sysex_reply_block(fx, 0x00U, 0x00U, 24U);
   fx_sysex_reply_block(fx, 0x01U, 0x00U, S760_FX_PARAM_COUNT);
  } else {
   fx_sysex_reply_block(fx, ah, al, req_len ? req_len : 1U);
  }
 }
}

int s760_fx_process_midi(s760_fx_engine *fx, const s760_midi_message *msg) {
 if (!fx || !msg) return 0;
 if (msg->type == S760_MIDI_SYSEX) {
  fx->midi_blink = 12U;
  fx_process_sysex(fx, msg->sysex, msg->sysex_length);
  return 1;
 }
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
   uint16_t prev_ph = fx->lfo.phase;
   fx->clock_target_phase = (uint16_t)(fx->clock_target_phase + clock_phase_step(fx->params.lfo_sync));
   if ((int16_t)(fx->clock_target_phase - fx->lfo.phase) > 0) {
    fx->lfo.phase = fx->clock_target_phase;
    if (fx->params.lfo_wave == S760_LFO_RANDOM && fx->lfo.phase < prev_ph) {
     fx_lfo_step_random(fx);
    }
   }
  }
  return 1;
 }
 if (fx->params.midi_channel < 16U && msg->channel != fx->params.midi_channel) {
  return 0;
 }
 fx->midi_ch.channel = msg->channel;
 fx->midi_blink = 12U;

 if (msg->type == S760_MIDI_PROGRAM_CHANGE) {
  if (msg->data1 < S760_FX_FACTORY_COUNT) {
   /* Preserve global hardware/routing settings across MIDI Program Change (FX-L3) */
   uint8_t saved_ch = fx->params.midi_channel;
   uint8_t saved_bus = fx->params.out_bus;
   int8_t saved_lo = fx->params.eq_low_db;
   int8_t saved_hi = fx->params.eq_high_db;
   uint8_t saved_clk = fx->params.hw_clock;
   s760_fx_load_preset(fx, msg->data1);
   fx->params.midi_channel = saved_ch;
   fx->params.out_bus = saved_bus;
   fx->params.eq_low_db = saved_lo;
   fx->params.eq_high_db = saved_hi;
   fx->params.hw_clock = saved_clk;
  } else if (msg->data1 < S760_FX_TOTAL_SLOTS) {
   uint8_t slot = (uint8_t)(msg->data1 - S760_FX_FACTORY_COUNT);
   fx->user_slot = slot;
   if (fx->sysex_host) (void)fx->sysex_host(fx->sysex_host_user, 1U, 0x40U, 0x04U, slot);
  }
  return 1;
 }

 if (msg->type == S760_MIDI_CONTROL_CHANGE) {
  uint8_t v = msg->data2;
  switch (msg->data1) {
   case 1:   fx->params.lfo_cut_depth = (int8_t)((int16_t)v / 2); break;
   case 7:   fx->params.level = v; break;
   case 10:  fx->params.pan = (int8_t)((int16_t)v - 64); break;
   case 16:  fx->params.eq_low_db = (int8_t)(((int16_t)v * 24) / 127 - 12); break;
   case 17:  fx->params.eq_high_db = (int8_t)(((int16_t)v * 24) / 127 - 12); break;
   case 18:  fx->params.out_bus = (uint8_t)((v >> 5) & 3U); break;
   case 20:  s760_fx_set_param_7bit(fx, FX_P_AWAH, v); break;
   case 21:  s760_fx_set_param_7bit(fx, FX_P_LFO_WAVE, v); break;
   case 22:  s760_fx_set_param_7bit(fx, FX_P_LFO_SYNC, v); break;
   case 23:  s760_fx_set_param_7bit(fx, FX_P_LFO_CUT, v); break;
   case 24:  s760_fx_set_param_7bit(fx, FX_P_LFO_RES, v); break;
   case 25:  s760_fx_set_param_7bit(fx, FX_P_LFO_LVL, v); break;
   case 26:  s760_fx_set_param_7bit(fx, FX_P_ENV_CUT, v); break;
   case 27:  s760_fx_set_param_7bit(fx, FX_P_ENV_RES, v); break;
   case 28:  s760_fx_set_param_7bit(fx, FX_P_DLY_MS, v); break;
   case 29:  s760_fx_set_param_7bit(fx, FX_P_CHR_RTE, v); break;
   case 30:  s760_fx_set_param_7bit(fx, FX_P_FREEZE, v); break;
   case 31:  s760_fx_set_param_7bit(fx, FX_P_SR_DEC, v); break;
   case 65:  fx->params.gate_mode = (v >= 64U) ? S760_FX_GATE_MIDI : S760_FX_GATE_THRU; break;
   case 70:  s760_fx_set_param_7bit(fx, FX_P_MODE, v); break;
   case 71:  fx->params.resonance = v; break;
   case 72:  fx->params.env.release = v; break;
   case 73:  fx->params.env.attack = v; break;
   case 74:  fx->params.cutoff = v; break;
   case 75:  fx->params.env.decay = v; break;
   case 76:  s760_fx_set_param_7bit(fx, FX_P_LFO_RATE, v); break;
   case 79:  fx->params.env.sustain = v; break;
   case 80:  s760_fx_set_param_7bit(fx, FX_P_BITS, v); break;
   case 81:  fx->params.drive = v; break;
   case 82:  s760_fx_set_param_7bit(fx, FX_P_HW_CLK, v); break;
   case 83:  fx->params.key_track = v; break;
   case 84:  fx->master_bypass = (v >= 64U) ? 1U : 0U; break;
   case 91:  fx->params.delay_mix = v; break;
   case 93:  fx->params.chorus_depth = (uint8_t)(v >> 1); break;
   case 120:
   case 123:
    fx->held_notes = 0U;
    s760_env_release(&fx->tvf_env);
    s760_env_release(&fx->tva_env);
    break;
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
   int32_t half = (int32_t)(1UL << (shift - 1U));
   int32_t rq = s + half;
   if (rq > 32767L) rq = 32767L;
   s = (int16_t)((uint16_t)(int16_t)rq & mask);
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

 if (fx->err_blink) fx->err_blink--;
 if (fx->audition_release_ticks > 0U && --fx->audition_release_ticks == 0U) {
  uint8_t ch = (fx->params.midi_channel < 16U) ? fx->params.midi_channel : 0U;
  s760_midi_message rel = { S760_MIDI_NOTE_OFF, ch, fx->audition_note, 0, 0, 0 };
  s760_fx_process_midi(fx, &rel);
 }
 lp.waveform = fx->params.lfo_wave;
 lp.rate = (fx->params.lfo_sync == S760_FX_SYNC_FREE) ? fx->params.lfo_rate : 0U;
 lp.pitch_depth = 0;
 lp.tvf_depth = fx->params.lfo_cut_depth;
 lp.tva_depth = fx->params.lfo_lvl_depth;
 {
  uint16_t prev_ph = fx->lfo.phase;
  uint16_t step;
  if (fx->params.lfo_sync == S760_FX_SYNC_FREE) {
   step = (uint16_t)(fx->params.lfo_rate * 48U);
  } else {
   uint16_t per = fx->clock_period_ticks ? fx->clock_period_ticks : 1U;
   step = (fx->ticks_since_clock <= per * 2U)
    ? (uint16_t)(clock_phase_step(fx->params.lfo_sync) / per)
    : 0U;
  }
  uint16_t saved = (uint16_t)(prev_ph + step);
  if (fx->params.lfo_wave == S760_LFO_RANDOM) {
   /* Advance S&H LFSR on every true phase wrap (fixes lockup at lfo_rate >= 8) */
   fx->lfo.phase = saved;
   if (saved < prev_ph) fx_lfo_step_random(fx);
  } else {
   lp.rate = 1U;
   fx->lfo.phase = (uint16_t)(saved - 32U);
   s760_lfo_step(&fx->lfo, &lp);
   fx->lfo.phase = saved;
  }
 }
 s760_env_step(&fx->tvf_env, &fx->params.fenv);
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
  fx->smooth_cut15     = (uint16_t)((int32_t)fx->smooth_cut15     + ((dc >= 0) ? ((dc + 1L) >> 1) : -(((-dc) + 1L) >> 1)));
  fx->smooth_res15     = (uint16_t)((int32_t)fx->smooth_res15     + ((dr >= 0) ? ((dr + 1L) >> 1) : -(((-dr) + 1L) >> 1)));
  fx->smooth_lvl15     = (uint16_t)((int32_t)fx->smooth_lvl15     + ((dl >= 0) ? ((dl + 1L) >> 1) : -(((-dl) + 1L) >> 1)));
  fx->smooth_dly_mix15 = (uint16_t)((int32_t)fx->smooth_dly_mix15 + ((dd >= 0) ? ((dd + 1L) >> 1) : -(((-dd) + 1L) >> 1)));
 }

 cut15 = (int32_t)fx->smooth_cut15;
 if (fx->params.lfo_cut_depth) cut15 += ((int32_t)fx->lfo.output * (int32_t)fx->params.lfo_cut_depth * 2L) / 63L;
 if (fx->params.env_cut_depth) {
  int32_t env_vel = ((int32_t)fx->tvf_env.level * (int32_t)fx->last_velocity) / 127L;
  int32_t mod = (env_vel * (int32_t)fx->params.env_cut_depth * 2L) / 63L;
  cut15 += fx->params.fenv_invert ? -mod : mod;
 }
 if (fx->params.autowah_depth) cut15 += ((int32_t)fx->audio_env * (int32_t)fx->params.autowah_depth) / 63L;
 if (fx->params.key_track) cut15 += (((int32_t)fx->last_note - 60L) * (int32_t)fx->params.key_track * 4L);
 cut15 = clamp_i32(cut15, 0L, 32767L);

 res15 = (int32_t)fx->smooth_res15;
 if (fx->params.lfo_res_depth) res15 += ((int32_t)fx->lfo.output * (int32_t)fx->params.lfo_res_depth) / 63L;
 if (fx->params.env_res_depth) {
  int32_t rmod = ((int32_t)fx->tvf_env.level * (int32_t)fx->params.env_res_depth) / 63L;
  res15 += fx->params.fenv_invert ? -rmod : rmod;
 }
 res15 = clamp_i32(res15, 0L, 32767L);

 lvl15 = (int32_t)fx->smooth_lvl15;
 if (!fx->master_bypass && fx->params.gate_mode == S760_FX_GATE_MIDI) {
  int32_t init_lvl = ((int32_t)fx->params.init_level * 32767L) / 127L;
  int32_t env_amp  = ((int32_t)fx->tva_env.level * (int32_t)fx->params.env_gate_depth) / 127L;
  int32_t vca = clamp_i32(fx->params.aenv_invert ? (init_lvl - env_amp) : (init_lvl + env_amp), 0L, 32767L);
  lvl15 = (lvl15 * vca) / 32767L;
 }
 if (!fx->master_bypass && fx->params.lfo_lvl_depth) {
  int32_t trem = ((int32_t)fx->lfo.output * (int32_t)fx->params.lfo_lvl_depth) / 126L;
  lvl15 = clamp_i32(lvl15 + trem, 0L, 32767L);
 }

 {
  /* IC30 mixer gains apply stereo pan + lvl15 (Output Level / MIDI Gate / LFO tremolo) directly in hardware. */
  int32_t pan = (int32_t)fx->params.pan;
  uint32_t left_w = (pan <= 0) ? 64UL : (uint32_t)(64L - pan);
  uint32_t right_w = (pan >= 0) ? 64UL : (uint32_t)(64L + pan);
  uint32_t lvl_w = (uint32_t)lvl15;
  hw.gain_left = (uint16_t)((((0x7FFUL * left_w) >> 6) * lvl_w) / 32767UL);
  hw.gain_right = (uint16_t)((((0x7FFUL * right_w) >> 6) * lvl_w) / 32767UL);
 }

 hw.tvf_mode = fx->master_bypass ? S760_TVF_BYPASS : fx->params.tvf_mode;
 hw.tvf_cutoff_15 = (uint16_t)cut15;
 hw.tvf_resonance_15 = (uint16_t)res15;
 hw.tvf_resonance_7 = (uint8_t)((res15 * 127L) / 32767L);
 hw.tva_atten_15 = (uint16_t)(32767L - lvl15);
 {
  static const uint32_t clk_spms[3] = { 44UL, 48UL, 32UL }; /* samples/ms for 44.1 / 48.0 / 32.0 kHz */
  uint8_t ci = (fx->params.hw_clock <= S760_FX_CLK_32K) ? fx->params.hw_clock : 0U;
  uint32_t lag = (uint32_t)fx->params.delay_ms * 4UL * clk_spms[ci];
  int32_t eff_mix15 = (int32_t)fx->smooth_dly_mix15;
  if (fx->params.chorus_depth > 0U && eff_mix15 == 0L) eff_mix15 = 32767L;
  int32_t dly_lvl = fx->master_bypass ? 0L : ((lvl15 * eff_mix15) / 32767L);
  if (lag < 64UL) lag = 64UL;
  if (lag > 31000UL) lag = 31000UL;
  hw.delay_lag_frames = (uint16_t)lag;
  hw.delay_atten_15 = (uint16_t)(32767L - dly_lvl);
 }
 {
  static const uint16_t fz_tbl[7] = { 0U, 16U, 32U, 64U, 128U, 256U, 512U };
  static const uint8_t clk_bits[3] = { 0x00U, 0x80U, 0xC0U }; /* 44.1K, 48.0K, 32.0K */
  uint8_t dec = (fx->master_bypass || fx->params.sr_decimate < 1U) ? 1U : fx->params.sr_decimate;
  hw.freeze_frames = (fx->master_bypass || fx->params.freeze_mode > 6U) ? 0U : fz_tbl[fx->params.freeze_mode];
  /* Keep physical converter crystal stable during Master Bypass (no clock-switch glitch) */
  hw.hw_clock_bits = (fx->params.hw_clock > S760_FX_CLK_32K) ? 0x00U : clk_bits[fx->params.hw_clock];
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
