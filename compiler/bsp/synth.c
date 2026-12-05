#include <s760/synth.h>

/* 12-TET semitone ratios in Q12 (4096 = 1.000000, 8192 = 2.000000). */
static const uint16_t semi_q12[13] = {
 4096U, 4340U, 4598U, 4871U, 5161U, 5468U,
 5793U, 6137U, 6502U, 6889U, 7298U, 7732U, 8192U
};

uint16_t s760_synth_pitch_ratio_q12(int16_t total_cents) {
 /* Clamp to +/- 4 octaves (-4800..+4800 cents). */
 if (total_cents < -4800) total_cents = -4800;
 if (total_cents > 4800) total_cents = 4800;
 int16_t oct = 0;
 int16_t c = total_cents;
 while (c < 0) { c += 1200; --oct; }
 while (c >= 1200) { c -= 1200; ++oct; }
 uint8_t semi = (uint8_t)(c / 100);
 uint8_t frac = (uint8_t)(c % 100);
 uint32_t lo = semi_q12[semi];
 uint32_t hi = semi_q12[semi + 1U];
 uint32_t r = lo + ((hi - lo) * (uint32_t)frac + 50UL) / 100UL;
 if (oct > 0) {
  r <<= (unsigned)oct;
  if (r > 65535UL) r = 65535UL;
 } else if (oct < 0) {
  r >>= (unsigned)(-oct);
  if (r == 0UL) r = 1UL;
 }
 return (uint16_t)r;
}

static uint16_t env_rate_step(uint8_t time_param) {
 /* 0 -> instant (32767), 127 -> slowest (~64 ticks to full scale). */
 if (time_param == 0U) return 32767U;
 uint32_t denom = (uint32_t)time_param * 2UL + 1UL;
 uint32_t s = 32767UL / denom;
 return (uint16_t)(s ? s : 1UL);
}

void s760_env_trigger(s760_env_state *st, const s760_env_params *p) {
 if (!st || !p) return;
 if (p->attack == 0U) {
  st->level = 32767U;
  st->stage = S760_ENV_DECAY;
 } else {
  st->level = 0U;
  st->stage = S760_ENV_ATTACK;
 }
}

void s760_env_release(s760_env_state *st) {
 if (!st) return;
 if (st->stage != S760_ENV_IDLE) st->stage = S760_ENV_RELEASE;
}

uint16_t s760_env_step(s760_env_state *st, const s760_env_params *p) {
 if (!st || !p) return 0U;
 if (st->stage == S760_ENV_IDLE) return 0U;
 if (st->stage == S760_ENV_ATTACK) {
  uint32_t next = (uint32_t)st->level + (uint32_t)env_rate_step(p->attack);
  if (next >= 32767UL) {
   st->level = 32767U;
   st->stage = S760_ENV_DECAY;
  } else {
   st->level = (uint16_t)next;
  }
 } else if (st->stage == S760_ENV_DECAY) {
  uint16_t sus = (uint16_t)(((uint32_t)(p->sustain & 0x7FU) * 32767UL) / 127UL);
  uint16_t dec = env_rate_step(p->decay);
  if (st->level <= sus || st->level - sus <= dec) {
   st->level = sus;
   st->stage = S760_ENV_SUSTAIN;
  } else {
   st->level = (uint16_t)(st->level - dec);
  }
 } else if (st->stage == S760_ENV_RELEASE) {
  uint16_t rel = env_rate_step(p->release);
  if (st->level <= rel) {
   st->level = 0U;
   st->stage = S760_ENV_IDLE;
  } else {
   st->level = (uint16_t)(st->level - rel);
  }
 }
 return st->level;
}

int16_t s760_lfo_step(s760_lfo_state *st, const s760_lfo_params *p) {
 if (!st || !p) return 0;
 uint16_t prev = st->phase;
 uint16_t rate = p->rate ? (uint16_t)p->rate : 1U;
 uint16_t inc = (uint16_t)(rate * 32U);
 st->phase = (uint16_t)(st->phase + inc);
 uint16_t ph = st->phase;
 int16_t out = 0;
 if (p->waveform == S760_LFO_TRIANGLE) {
  if (ph < 16384U) out = (int16_t)(ph * 2U);
  else if (ph < 49152U) out = (int16_t)(32767L - (int32_t)(ph - 16384U) * 2L);
  else out = (int16_t)(-32767L + (int32_t)(ph - 49152U) * 2L);
 } else if (p->waveform == S760_LFO_SAW_UP) {
  out = (int16_t)((int32_t)ph - 32768L);
 } else if (p->waveform == S760_LFO_SAW_DOWN) {
  out = (int16_t)(32767L - (int32_t)ph);
 } else if (p->waveform == S760_LFO_SQUARE) {
  out = (ph < 32768U) ? 32767 : -32767;
 } else {
  if (ph < prev || st->lfsr == 0U) {
   uint16_t x = st->lfsr ? st->lfsr : 0xACE1U;
   x ^= (uint16_t)(x << 7);
   x ^= (uint16_t)(x >> 9);
   x ^= (uint16_t)(x << 8);
   st->lfsr = x;
  }
  out = (int16_t)st->lfsr;
 }
 st->output = out;
 return out;
}

static int validate_patch(uint32_t wave_words, const s760_voice_patch *p) {
 if (!p) return S760_INVALID;
 if (p->loop_end_frame <= p->start_frame) return S760_INVALID;
 if (p->loop_mode == 0U && p->loop_start_frame >= p->loop_end_frame) return S760_INVALID;
 if (p->wave_start >= wave_words || p->loop_end_frame > wave_words - p->wave_start) return S760_INVALID;
 if (p->root_key > 127U || p->gain > 127U || p->pan < -64 || p->pan > 63) return S760_INVALID;
 if (p->tvf.cutoff > 127U || p->tvf.resonance > 127U) return S760_INVALID;
 if (p->tvf.env_depth < -63 || p->tvf.env_depth > 63 || p->tvf.lfo_depth < -63 || p->tvf.lfo_depth > 63) return S760_INVALID;
 return S760_OK;
}

int s760_synth_init(s760_synth *synth, uint32_t wave_words, uint8_t max_voices,
 uint8_t steal_policy, uint8_t midi_channel, s760_synth_dsp_sink sink, void *sink_context) {
 if (!synth || !wave_words || wave_words > 0x1000000UL || !max_voices || max_voices > S760_SYNTH_MAX_VOICES)
  return S760_INVALID;
 if (steal_policy > S760_STEAL_REJECT) return S760_INVALID;
 if (s760_midi_channel_init(&synth->midi_ch, midi_channel) != S760_OK) return S760_INVALID;
 synth->wave_words = wave_words;
 synth->max_voices = max_voices;
 synth->steal_policy = steal_policy;
 synth->next_serial = 1U;
 synth->tick_counter = 0UL;
 synth->dsp_sink = sink;
 synth->dsp_context = sink_context;
 for (unsigned i = 0; i < S760_SYNTH_MAX_VOICES; ++i) {
  synth->voices[i].handle = 0U;
  synth->voices[i].active = 0U;
  synth->voices[i].tva.stage = S760_ENV_IDLE;
  synth->voices[i].tva.level = 0U;
  synth->voices[i].tvf.stage = S760_ENV_IDLE;
  synth->voices[i].tvf.level = 0U;
  synth->voices[i].lfo.phase = 0U;
  synth->voices[i].lfo.output = 0;
  synth->voices[i].lfo.lfsr = (uint16_t)(0xACE1U + i * 17U);
 }
 /* Safe default patch (caller should configure via s760_synth_set_patch). */
 synth->default_patch.wave_start = 0UL;
 synth->default_patch.start_frame = 0UL;
 synth->default_patch.loop_start_frame = 0UL;
 synth->default_patch.loop_end_frame = wave_words > 256UL ? 256UL : wave_words;
 synth->default_patch.loop_mode = 2U;
 synth->default_patch.root_key = 60U;
 synth->default_patch.coarse_tune = 0;
 synth->default_patch.fine_tune = 0;
 synth->default_patch.gain = 127U;
 synth->default_patch.pan = 0;
 synth->default_patch.bend_range = 2U;
 synth->default_patch.tva_env.attack = 0U;
 synth->default_patch.tva_env.decay = 0U;
 synth->default_patch.tva_env.sustain = 127U;
 synth->default_patch.tva_env.release = 8U;
 synth->default_patch.tvf_env = synth->default_patch.tva_env;
 synth->default_patch.tvf.mode = S760_TVF_LPF;
 synth->default_patch.tvf.cutoff = 127U;
 synth->default_patch.tvf.resonance = 0U;
 synth->default_patch.tvf.env_depth = 0;
 synth->default_patch.tvf.lfo_depth = 0;
 synth->default_patch.lfo.waveform = S760_LFO_TRIANGLE;
 synth->default_patch.lfo.rate = 16U;
 synth->default_patch.lfo.pitch_depth = 0;
 synth->default_patch.lfo.tvf_depth = 0;
 synth->default_patch.lfo.tva_depth = 0;
 return S760_OK;
}

int s760_synth_set_patch(s760_synth *synth, const s760_voice_patch *patch) {
 if (!synth) return S760_INVALID;
 int e = validate_patch(synth->wave_words, patch);
 if (e) return e;
 synth->default_patch = *patch;
 return S760_OK;
}

static void emit_voice_frame(s760_synth *synth, unsigned slot) {
 s760_voice *v = &synth->voices[slot];
 s760_voice_dsp_frame *f = &v->last_frame;
 f->slot = (uint8_t)slot;
 f->active = v->active;
 if (!v->active) {
  f->pitch_ratio_q12 = 4096U;
  f->gain_left = 0U;
  f->gain_right = 0U;
  f->tvf_mode = S760_TVF_BYPASS;
  f->tvf_cutoff_15 = 32767U;
  f->tvf_resonance = 0U;
  if (synth->dsp_sink) synth->dsp_sink(synth->dsp_context, f);
  return;
 }

 /* Pitch: note delta + coarse + fine + pitch bend + LFO pitch depth. */
 int32_t cents = ((int32_t)v->note - (int32_t)v->patch.root_key + (int32_t)v->patch.coarse_tune) * 100L
  + (int32_t)v->patch.fine_tune;
 if (v->patch.bend_range) {
  cents += ((int32_t)synth->midi_ch.pitch_bend * (int32_t)v->patch.bend_range * 100L) / 8192L;
 }
 if (v->patch.lfo.pitch_depth) {
  cents += ((int32_t)v->lfo.output * (int32_t)v->patch.lfo.pitch_depth * 2L) / 32767L;
 }
 if (cents < -4800L) cents = -4800L;
 if (cents > 4800L) cents = 4800L;
 f->pitch_ratio_q12 = s760_synth_pitch_ratio_q12((int16_t)cents);

 /* Gain & stereo pan: velocity * gain * TVA env * (1 + LFO TVA) -> 0..0x7FF. */
 uint32_t amp = ((uint32_t)v->tva.level * (uint32_t)v->velocity) / 127UL;
 amp = (amp * (uint32_t)v->patch.gain) / 127UL;
 if (v->patch.lfo.tva_depth) {
  int32_t mod = ((int32_t)v->lfo.output * (int32_t)v->patch.lfo.tva_depth) / 63L; /* -32767..+32767 */
  int32_t adj = (int32_t)amp + (((int32_t)amp * mod) / 65536L);
  if (adj < 0L) adj = 0L;
  if (adj > 32767L) adj = 32767L;
  amp = (uint32_t)adj;
 }
 uint32_t gain11 = (amp * 0x7FFUL) / 32767UL;
 /* Pan -64 (full L) .. 0 (center) .. +63 (full R). */
 int16_t p = v->patch.pan;
 uint32_t l_scale = (p <= 0) ? 64UL : (uint32_t)(64 - p);
 uint32_t r_scale = (p >= 0) ? 64UL : (uint32_t)(64 + p);
 f->gain_left = (uint16_t)((gain11 * l_scale) / 64UL);
 f->gain_right = (uint16_t)((gain11 * r_scale) / 64UL);

 /* TVF cutoff (OS 8516 domain 0..32767): base + env_depth*tvf_env + lfo_depth*lfo. */
 int32_t cut = ((int32_t)v->patch.tvf.cutoff * 32767L) / 127L;
 if (v->patch.tvf.env_depth) {
  cut += ((int32_t)v->tvf.level * (int32_t)v->patch.tvf.env_depth) / 63L;
 }
 int8_t lfo_d = v->patch.tvf.lfo_depth ? v->patch.tvf.lfo_depth : v->patch.lfo.tvf_depth;
 if (lfo_d) {
  cut += ((int32_t)v->lfo.output * (int32_t)lfo_d) / 63L;
 }
 if (cut < 0L) cut = 0L;
 if (cut > 32767L) cut = 32767L;
 f->tvf_mode = v->patch.tvf.mode;
 f->tvf_cutoff_15 = (uint16_t)cut;
 f->tvf_resonance = v->patch.tvf.resonance;

 if (synth->dsp_sink) synth->dsp_sink(synth->dsp_context, f);
}

int s760_synth_note_on(s760_synth *synth, uint8_t channel, uint8_t note, uint8_t velocity,
 const s760_voice_patch *patch, s760_voice_handle *out_handle) {
 if (out_handle) *out_handle = 0U;
 if (!synth || note > 127U || velocity == 0U || velocity > 127U) return S760_INVALID;
 const s760_voice_patch *use = patch ? patch : &synth->default_patch;
 int e = validate_patch(synth->wave_words, use);
 if (e) return e;

 /* Find free slot, or apply voice-stealing policy. */
 int chosen = -1;
 for (unsigned i = 0; i < synth->max_voices; ++i) {
  if (!synth->voices[i].active) { chosen = (int)i; break; }
 }
 if (chosen < 0) {
  if (synth->steal_policy == S760_STEAL_REJECT) return S760_CAPACITY;
  uint32_t best_age = 0xFFFFFFFFUL;
  for (unsigned i = 0; i < synth->max_voices; ++i) {
   if (synth->voices[i].tva.stage == S760_ENV_RELEASE && synth->voices[i].age < best_age) {
    best_age = synth->voices[i].age;
    chosen = (int)i;
   }
  }
  if (chosen < 0) {
   best_age = 0xFFFFFFFFUL;
   for (unsigned i = 0; i < synth->max_voices; ++i) {
    if (synth->voices[i].age < best_age) {
     best_age = synth->voices[i].age;
     chosen = (int)i;
    }
   }
  }
 }

 s760_voice *v = &synth->voices[chosen];
 if (++synth->next_serial == 0U) synth->next_serial = 1U;
 v->handle = synth->next_serial;
 v->active = 1U;
 v->note = note;
 v->velocity = velocity;
 v->channel = channel;
 v->age = ++synth->tick_counter;
 v->patch = *use;
 s760_env_trigger(&v->tva, &v->patch.tva_env);
 s760_env_trigger(&v->tvf, &v->patch.tvf_env);
 v->lfo.phase = 0U;
 v->lfo.output = 0;
 emit_voice_frame(synth, (unsigned)chosen);
 if (out_handle) *out_handle = v->handle;
 return S760_OK;
}

static int find_handle(s760_synth *synth, s760_voice_handle handle) {
 if (!synth || !handle) return -1;
 for (unsigned i = 0; i < synth->max_voices; ++i) {
  if (synth->voices[i].active && synth->voices[i].handle == handle) return (int)i;
 }
 return -1;
}

int s760_synth_voice_release(s760_synth *synth, s760_voice_handle handle) {
 int slot = find_handle(synth, handle);
 if (slot < 0) return S760_BAD_HANDLE;
 s760_env_release(&synth->voices[slot].tva);
 s760_env_release(&synth->voices[slot].tvf);
 return S760_OK;
}

int s760_synth_voice_stop(s760_synth *synth, s760_voice_handle handle) {
 int slot = find_handle(synth, handle);
 if (slot < 0) return S760_BAD_HANDLE;
 synth->voices[slot].active = 0U;
 synth->voices[slot].handle = 0U;
 synth->voices[slot].tva.stage = S760_ENV_IDLE;
 synth->voices[slot].tva.level = 0U;
 emit_voice_frame(synth, (unsigned)slot);
 return S760_OK;
}

int s760_synth_voice_set_tvf(s760_synth *synth, s760_voice_handle handle, const s760_tvf_params *tvf) {
 int slot = find_handle(synth, handle);
 if (slot < 0) return S760_BAD_HANDLE;
 if (!tvf || tvf->cutoff > 127U || tvf->resonance > 127U) return S760_INVALID;
 if (tvf->env_depth < -63 || tvf->env_depth > 63 || tvf->lfo_depth < -63 || tvf->lfo_depth > 63) return S760_INVALID;
 synth->voices[slot].patch.tvf = *tvf;
 emit_voice_frame(synth, (unsigned)slot);
 return S760_OK;
}

int s760_synth_all_notes_off(s760_synth *synth) {
 if (!synth) return S760_INVALID;
 for (unsigned i = 0; i < synth->max_voices; ++i) {
  if (synth->voices[i].active) {
   s760_env_release(&synth->voices[i].tva);
   s760_env_release(&synth->voices[i].tvf);
  }
 }
 return S760_OK;
}

void s760_synth_tick(s760_synth *synth) {
 if (!synth) return;
 ++synth->tick_counter;
 for (unsigned i = 0; i < synth->max_voices; ++i) {
  s760_voice *v = &synth->voices[i];
  if (!v->active) continue;
  s760_env_step(&v->tva, &v->patch.tva_env);
  s760_env_step(&v->tvf, &v->patch.tvf_env);
  s760_lfo_step(&v->lfo, &v->patch.lfo);
  if (v->tva.stage == S760_ENV_IDLE) {
   v->active = 0U;
   v->handle = 0U;
  }
  emit_voice_frame(synth, i);
 }
}

static void midi_note_bridge(void *ctx, uint8_t ch, uint8_t note, uint8_t vel, uint8_t is_on) {
 s760_synth *synth = (s760_synth *)ctx;
 if (is_on) {
  s760_synth_note_on(synth, ch, note, vel, 0, 0);
 } else {
  for (unsigned i = 0; i < synth->max_voices; ++i) {
   if (synth->voices[i].active && synth->voices[i].note == note && synth->voices[i].channel == ch) {
    s760_env_release(&synth->voices[i].tva);
    s760_env_release(&synth->voices[i].tvf);
   }
  }
 }
}

int s760_synth_process_midi(s760_synth *synth, const s760_midi_message *msg) {
 if (!synth || !msg) return 0;
 return s760_midi_channel_process(&synth->midi_ch, msg, midi_note_bridge, synth);
}
