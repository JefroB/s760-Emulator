#include <s760/midi.h>
#include <s760/runtime.h>
#include <s760/startup.h>

static uint8_t expected_data_bytes(uint8_t status) {
 if (status >= 0x80U && status <= 0xEFU) {
  uint8_t kind = status & 0xF0U;
  return (kind == 0xC0U || kind == 0xD0U) ? 1U : 2U;
 }
 if (status == 0xF1U || status == 0xF3U) return 1U;
 if (status == 0xF2U) return 2U;
 return 0U;
}

int16_t s760_midi_pitch_bend_value(uint8_t lsb, uint8_t msb) {
 int32_t raw = ((int32_t)(msb & 0x7FU) << 7) | (int32_t)(lsb & 0x7FU);
 return (int16_t)(raw - 8192);
}

int s760_midi_parser_init(s760_midi_parser *parser, uint8_t *sysex_buffer, uint16_t sysex_capacity) {
 if (!parser) return S760_INVALID;
 if (sysex_capacity && !sysex_buffer) return S760_INVALID;
 parser->running_status = 0;
 parser->active_status = 0;
 parser->expected = 0;
 parser->count = 0;
 parser->data[0] = 0;
 parser->data[1] = 0;
 parser->in_sysex = 0;
 parser->sysex_overflow = 0;
 parser->sysex_buffer = sysex_buffer;
 parser->sysex_capacity = sysex_capacity;
 parser->sysex_length = 0;
 parser->dropped_incomplete = 0;
 parser->dropped_orphan = 0;
 parser->sysex_overflows = 0;
 parser->resync_count = 0;
 return S760_OK;
}

void s760_midi_parser_resync(s760_midi_parser *parser) {
 if (!parser) return;
 if (parser->in_sysex || parser->count) ++parser->dropped_incomplete;
 parser->running_status = 0;
 parser->active_status = 0;
 parser->expected = 0;
 parser->count = 0;
 parser->in_sysex = 0;
 parser->sysex_overflow = 0;
 parser->sysex_length = 0;
 ++parser->resync_count;
}

static void emit_message(s760_midi_message *out, uint8_t type, uint8_t channel,
 uint8_t d1, uint8_t d2, const uint8_t *sysex, uint16_t sysex_len) {
 out->type = type;
 out->channel = channel;
 out->data1 = d1;
 out->data2 = d2;
 out->sysex = sysex;
 out->sysex_length = sysex_len;
}

int s760_midi_parser_feed(s760_midi_parser *parser, uint8_t byte, s760_midi_message *out) {
 if (!parser || !out) return S760_INVALID;

 /* System Real-Time (0xF8..0xFF): interleave anywhere without touching state. */
 if (byte >= 0xF8U) {
  if (byte == 0xF9U || byte == 0xFDU) return 0; /* undefined real-time */
  emit_message(out, byte, 0, 0, 0, 0, 0);
  return 1;
 }

 /* Status byte (0x80..0xF7). */
 if (byte & 0x80U) {
  /* End of SysEx (0xF7). */
  if (byte == 0xF7U) {
   parser->running_status = 0;
   parser->active_status = 0;
   parser->expected = 0;
   parser->count = 0;
   if (!parser->in_sysex) {
    ++parser->dropped_orphan;
    return 0;
   }
   parser->in_sysex = 0;
   if (parser->sysex_overflow) {
    parser->sysex_overflow = 0;
    parser->sysex_length = 0;
    return 0;
   }
   if (!parser->sysex_capacity) {
    parser->sysex_length = 0;
    return 0;
   }
   uint16_t len = parser->sysex_length;
   parser->sysex_length = 0;
   emit_message(out, S760_MIDI_SYSEX, 0, 0, 0, parser->sysex_buffer, len);
   return 1;
  }

  /* Any other status byte aborts an incomplete message or unterminated SysEx. */
  if (parser->in_sysex) {
   if (!parser->sysex_overflow) ++parser->dropped_incomplete;
   parser->in_sysex = 0;
   parser->sysex_overflow = 0;
   parser->sysex_length = 0;
  } else if (parser->count) {
   ++parser->dropped_incomplete;
   parser->count = 0;
  }

  /* Start of SysEx (0xF0). */
  if (byte == 0xF0U) {
   parser->running_status = 0;
   parser->active_status = 0;
   parser->expected = 0;
   parser->in_sysex = 1;
   parser->sysex_overflow = 0;
   parser->sysex_length = 0;
   return 0;
  }

  /* System Common (0xF1..0xF6) clears running status. */
  if (byte >= 0xF1U) {
   parser->running_status = 0;
   if (byte == 0xF6U) {
    parser->active_status = 0;
    parser->expected = 0;
    emit_message(out, S760_MIDI_TUNE_REQUEST, 0, 0, 0, 0, 0);
    return 1;
   }
   uint8_t exp = expected_data_bytes(byte);
   if (!exp) {
    /* Undefined 0xF4 / 0xF5. */
    parser->active_status = 0;
    parser->expected = 0;
    ++parser->dropped_orphan;
    return 0;
   }
   parser->active_status = byte;
   parser->expected = exp;
   parser->count = 0;
   return 0;
  }

  /* Channel Voice (0x80..0xEF). */
  parser->running_status = byte;
  parser->active_status = byte;
  parser->expected = expected_data_bytes(byte);
  parser->count = 0;
  return 0;
 }

 /* Data byte (0x00..0x7F). */
 if (parser->in_sysex) {
  if (!parser->sysex_capacity) return 0; /* caller opted out of SysEx capture */
  if (parser->sysex_overflow) return 0;
  if (parser->sysex_length >= parser->sysex_capacity) {
   parser->sysex_overflow = 1;
   ++parser->sysex_overflows;
   return 0;
  }
  parser->sysex_buffer[parser->sysex_length++] = byte;
  return 0;
 }

 if (!parser->active_status) {
  if (!parser->running_status) {
   ++parser->dropped_orphan;
   return 0;
  }
  parser->active_status = parser->running_status;
  parser->expected = expected_data_bytes(parser->running_status);
  parser->count = 0;
 }

 parser->data[parser->count++] = byte;
 if (parser->count < parser->expected) return 0;

 uint8_t status = parser->active_status;
 uint8_t d1 = parser->data[0];
 uint8_t d2 = parser->expected == 2U ? parser->data[1] : 0U;
 parser->count = 0;
 if (status >= 0xF0U) {
  parser->active_status = 0;
  parser->expected = 0;
  emit_message(out, status, 0, d1, d2, 0, 0);
 } else {
  emit_message(out, status & 0xF0U, status & 0x0FU, d1, d2, 0, 0);
 }
 return 1;
}

int s760_midi_rx_queue_init(s760_midi_rx_queue *queue, uint8_t *storage, uint16_t capacity) {
 if (!queue || !storage || capacity < 2U) return S760_INVALID;
 queue->storage = storage;
 queue->capacity = capacity;
 queue->head = 0;
 queue->tail = 0;
 queue->overflows = 0;
 queue->overflow_latched = 0;
 return S760_OK;
}

int s760_midi_rx_queue_push(s760_midi_rx_queue *queue, uint8_t byte) {
 if (!queue || !queue->storage || queue->capacity < 2U) return S760_INVALID;
 uint16_t head = queue->head;
 uint16_t next = (uint16_t)(head + 1U);
 if (next >= queue->capacity) next = 0;
 if (next == queue->tail) {
  ++queue->overflows;
  queue->overflow_latched = 1;
  return S760_CAPACITY;
 }
 queue->storage[head] = byte;
 queue->head = next;
 return S760_OK;
}

int s760_midi_rx_queue_poll(s760_midi_rx_queue *queue, s760_midi_parser *parser, s760_midi_message *out) {
 if (!queue || !parser || !out || !queue->storage || queue->capacity < 2U) return S760_INVALID;
 for (;;) {
  if (queue->overflow_latched) {
   uint32_t irq = __s760_irq_save();
   queue->tail = queue->head;
   queue->overflow_latched = 0;
   __s760_irq_restore(irq);
   s760_midi_parser_resync(parser);
   return 0;
  }
  uint16_t tail = queue->tail;
  if (tail == queue->head) return 0;
  uint8_t byte = queue->storage[tail];
  uint16_t next = (uint16_t)(tail + 1U);
  if (next >= queue->capacity) next = 0;
  queue->tail = next;
  int got = s760_midi_parser_feed(parser, byte, out);
  if (got) return got;
 }
}

int s760_midi_encode(const s760_midi_message *msg, uint8_t *out, uint16_t capacity, uint16_t *written) {
 if (written) *written = 0;
 if (!msg || !out || !written) return S760_INVALID;
 uint8_t t = msg->type;
 if (t >= 0x80U && t <= 0xEFU && (t & 0x0FU) == 0U) {
  if (msg->channel > 15U) return S760_INVALID;
  uint8_t exp = expected_data_bytes(t);
  if ((msg->data1 & 0x80U) || (exp == 2U && (msg->data2 & 0x80U))) return S760_INVALID;
  uint16_t need = (uint16_t)(1U + exp);
  if (capacity < need) return S760_CAPACITY;
  out[0] = (uint8_t)(t | msg->channel);
  out[1] = msg->data1;
  if (exp == 2U) out[2] = msg->data2;
  *written = need;
  return S760_OK;
 }
 if (t == S760_MIDI_SYSEX) {
  if (msg->sysex_length && !msg->sysex) return S760_INVALID;
  if (msg->sysex_length > 0xFFFDUL) return S760_CAPACITY;
  uint16_t need = (uint16_t)(msg->sysex_length + 2U);
  if (capacity < need) return S760_CAPACITY;
  for (uint16_t i = 0; i < msg->sysex_length; ++i) {
   if (msg->sysex[i] & 0x80U) return S760_INVALID;
  }
  out[0] = 0xF0U;
  for (uint16_t i = 0; i < msg->sysex_length; ++i) out[1U + i] = msg->sysex[i];
  out[1U + msg->sysex_length] = 0xF7U;
  *written = need;
  return S760_OK;
 }
 if (t == S760_MIDI_MTC_QUARTER || t == S760_MIDI_SONG_SELECT) {
  if (msg->data1 & 0x80U) return S760_INVALID;
  if (capacity < 2U) return S760_CAPACITY;
  out[0] = t;
  out[1] = msg->data1;
  *written = 2U;
  return S760_OK;
 }
 if (t == S760_MIDI_SONG_POSITION) {
  if ((msg->data1 & 0x80U) || (msg->data2 & 0x80U)) return S760_INVALID;
  if (capacity < 3U) return S760_CAPACITY;
  out[0] = t;
  out[1] = msg->data1;
  out[2] = msg->data2;
  *written = 3U;
  return S760_OK;
 }
 if (t == S760_MIDI_TUNE_REQUEST || t == S760_MIDI_CLOCK || t == S760_MIDI_START
  || t == S760_MIDI_CONTINUE || t == S760_MIDI_STOP
  || t == S760_MIDI_ACTIVE_SENSING || t == S760_MIDI_SYSTEM_RESET) {
  if (capacity < 1U) return S760_CAPACITY;
  out[0] = t;
  *written = 1U;
  return S760_OK;
 }
 return S760_INVALID;
}

int s760_midi_send(s760_device handle, const s760_midi_message *msg, unsigned timeout_ticks) {
 if (!msg) return S760_INVALID;
 if (msg->type == S760_MIDI_SYSEX) {
  if (msg->sysex_length && !msg->sysex) return S760_INVALID;
  for (uint16_t i = 0; i < msg->sysex_length; ++i) {
   if (msg->sysex[i] & 0x80U) return S760_INVALID;
  }
  int e = s760_midi_write(handle, 0xF0U, timeout_ticks);
  if (e) return e;
  for (uint16_t i = 0; i < msg->sysex_length; ++i) {
   e = s760_midi_write(handle, msg->sysex[i], timeout_ticks);
   if (e) return e;
  }
  return s760_midi_write(handle, 0xF7U, timeout_ticks);
 }
 uint8_t buf[3];
 uint16_t written = 0;
 int e = s760_midi_encode(msg, buf, sizeof(buf), &written);
 if (e) return e;
 for (uint16_t i = 0; i < written; ++i) {
  e = s760_midi_write(handle, buf[i], timeout_ticks);
  if (e) return e;
 }
 return S760_OK;
}

static int16_t clamp_range(int16_t value, int16_t a, int16_t b) {
 int16_t lo = a < b ? a : b;
 int16_t hi = a < b ? b : a;
 if (value < lo) return lo;
 if (value > hi) return hi;
 return value;
}

static int16_t scale_linear(uint16_t raw, uint16_t raw_max, int16_t min_val, int16_t max_val) {
 if (raw == 0U) return min_val;
 if (raw >= raw_max) return max_val;
 int32_t span = (int32_t)max_val - (int32_t)min_val;
 int32_t num = span * (int32_t)raw;
 int32_t half = (int32_t)(raw_max / 2U);
 int32_t scaled = (num >= 0 ? (num + half) : (num - half)) / (int32_t)raw_max;
 return clamp_range((int16_t)((int32_t)min_val + scaled), min_val, max_val);
}

int s760_midi_binding_init(s760_midi_binding *binding, uint8_t channel, uint8_t source,
 uint8_t cc, int16_t min_value, int16_t max_value, uint8_t smoothing_shift, int16_t initial_value) {
 if (!binding) return S760_INVALID;
 if (channel > 15U && channel != S760_MIDI_CHANNEL_OMNI) return S760_INVALID;
 if (source < S760_MIDI_SRC_CC || source > S760_MIDI_SRC_NOTE_VELOCITY) return S760_INVALID;
 if (source == S760_MIDI_SRC_CC && cc > 127U) return S760_INVALID;
 if (smoothing_shift > 6U) return S760_INVALID;
 int16_t clamped = clamp_range(initial_value, min_value, max_value);
 binding->channel = channel;
 binding->source = source;
 binding->cc = cc;
 binding->smoothing_shift = smoothing_shift;
 binding->min_value = min_value;
 binding->max_value = max_value;
 binding->target = clamped;
 binding->current = clamped;
 binding->initialized = 1;
 return S760_OK;
}

int s760_midi_binding_apply(s760_midi_binding *binding, const s760_midi_message *msg) {
 if (!binding || !msg || !binding->initialized) return 0;
 if (binding->channel != S760_MIDI_CHANNEL_OMNI && msg->channel != binding->channel) return 0;
 int16_t mapped;
 if (binding->source == S760_MIDI_SRC_CC) {
  if (msg->type != S760_MIDI_CONTROL_CHANGE || msg->data1 != binding->cc) return 0;
  mapped = scale_linear(msg->data2 & 0x7FU, 127U, binding->min_value, binding->max_value);
 } else if (binding->source == S760_MIDI_SRC_PITCH_BEND) {
  if (msg->type != S760_MIDI_PITCH_BEND) return 0;
  uint16_t raw = (uint16_t)(((uint16_t)(msg->data2 & 0x7FU) << 7) | (uint16_t)(msg->data1 & 0x7FU));
  mapped = scale_linear(raw, 16383U, binding->min_value, binding->max_value);
 } else if (binding->source == S760_MIDI_SRC_CHANNEL_PRESSURE) {
  if (msg->type != S760_MIDI_CHANNEL_PRESSURE) return 0;
  mapped = scale_linear(msg->data1 & 0x7FU, 127U, binding->min_value, binding->max_value);
 } else if (binding->source == S760_MIDI_SRC_NOTE_VELOCITY) {
  if (msg->type != S760_MIDI_NOTE_ON || msg->data2 == 0U) return 0;
  mapped = scale_linear(msg->data2 & 0x7FU, 127U, binding->min_value, binding->max_value);
 } else {
  return 0;
 }
 binding->target = mapped;
 if (binding->smoothing_shift == 0U) binding->current = mapped;
 return 1;
}

int s760_midi_binding_step(s760_midi_binding *binding) {
 if (!binding || !binding->initialized) return 0;
 if (binding->current == binding->target) return 0;
 if (binding->smoothing_shift == 0U) {
  binding->current = binding->target;
  return 1;
 }
 int32_t diff = (int32_t)binding->target - (int32_t)binding->current;
 int32_t mag = diff < 0 ? -diff : diff;
 int32_t step = mag >> binding->smoothing_shift;
 if (step == 0) step = 1;
 binding->current = (int16_t)(binding->current + (diff > 0 ? step : -step));
 return 1;
}

static uint8_t bit_get(const uint8_t *map, uint8_t note) {
 return (uint8_t)((map[note >> 3] >> (note & 7U)) & 1U);
}
static void bit_set(uint8_t *map, uint8_t note) {
 map[note >> 3] |= (uint8_t)(1U << (note & 7U));
}
static void bit_clr(uint8_t *map, uint8_t note) {
 map[note >> 3] &= (uint8_t)~(1U << (note & 7U));
}

int s760_midi_channel_init(s760_midi_channel_state *state, uint8_t channel) {
 if (!state) return S760_INVALID;
 if (channel > 15U && channel != S760_MIDI_CHANNEL_OMNI) return S760_INVALID;
 state->channel = channel;
 state->sustain = 0;
 for (unsigned i = 0; i < 16U; ++i) {
  state->held[i] = 0;
  state->sustained[i] = 0;
 }
 state->pitch_bend = 0;
 state->channel_pressure = 0;
 state->active_notes = 0;
 return S760_OK;
}

static void release_all(s760_midi_channel_state *state, uint8_t ch, uint8_t include_held,
 s760_midi_note_callback callback, void *context) {
 for (uint8_t n = 0; n < 128U; ++n) {
  uint8_t was_sustained = bit_get(state->sustained, n);
  uint8_t was_held = bit_get(state->held, n);
  if (was_sustained || (include_held && was_held)) {
   bit_clr(state->sustained, n);
   if (include_held) bit_clr(state->held, n);
   if (state->active_notes) --state->active_notes;
   if (callback) callback(context, ch, n, 0, 0);
  }
 }
}

int s760_midi_channel_process(s760_midi_channel_state *state, const s760_midi_message *msg,
 s760_midi_note_callback callback, void *context) {
 if (!state || !msg) return 0;
 if (msg->type < 0x80U || msg->type > 0xEFU) return 0;
 if (state->channel != S760_MIDI_CHANNEL_OMNI && msg->channel != state->channel) return 0;

 uint8_t ch = msg->channel;
 if (msg->type == S760_MIDI_NOTE_ON && msg->data2 > 0U) {
  uint8_t n = msg->data1 & 0x7FU;
  uint8_t already = (uint8_t)(bit_get(state->held, n) | bit_get(state->sustained, n));
  bit_set(state->held, n);
  bit_clr(state->sustained, n);
  if (!already) ++state->active_notes;
  if (callback) callback(context, ch, n, msg->data2 & 0x7FU, 1);
  return 1;
 }
 if (msg->type == S760_MIDI_NOTE_OFF || (msg->type == S760_MIDI_NOTE_ON && msg->data2 == 0U)) {
  uint8_t n = msg->data1 & 0x7FU;
  if (!bit_get(state->held, n)) return 1;
  bit_clr(state->held, n);
  if (state->sustain) {
   bit_set(state->sustained, n);
  } else {
   if (state->active_notes) --state->active_notes;
   if (callback) callback(context, ch, n, msg->data2 & 0x7FU, 0);
  }
  return 1;
 }
 if (msg->type == S760_MIDI_CONTROL_CHANGE) {
  uint8_t cc = msg->data1 & 0x7FU;
  uint8_t val = msg->data2 & 0x7FU;
  if (cc == 64U) {
   uint8_t down = val >= 64U ? 1U : 0U;
   if (state->sustain && !down) {
    state->sustain = 0;
    release_all(state, ch, 0, callback, context);
   } else {
    state->sustain = down;
   }
  } else if (cc == 120U || cc == 123U) {
   /* All Sound Off / All Notes Off */
   state->sustain = 0;
   release_all(state, ch, 1, callback, context);
  } else if (cc == 121U) {
   /* Reset All Controllers */
   state->pitch_bend = 0;
   state->channel_pressure = 0;
   if (state->sustain) {
    state->sustain = 0;
    release_all(state, ch, 0, callback, context);
   }
  }
  return 1;
 }
 if (msg->type == S760_MIDI_PITCH_BEND) {
  state->pitch_bend = s760_midi_pitch_bend_value(msg->data1, msg->data2);
  return 1;
 }
 if (msg->type == S760_MIDI_CHANNEL_PRESSURE) {
  state->channel_pressure = msg->data1 & 0x7FU;
  return 1;
 }
 return 1;
}
