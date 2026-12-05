#include <s760/app.h>
#include <s760/runtime.h>
#include <string.h>

static uint16_t rd16_le(const uint8_t *p) {
 return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static uint32_t rd32_le(const uint8_t *p) {
 return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void wr16_le(uint8_t *p, uint16_t v) {
 p[0] = (uint8_t)(v & 0xFFU);
 p[1] = (uint8_t)((v >> 8) & 0xFFU);
}

static void wr32_le(uint8_t *p, uint32_t v) {
 p[0] = (uint8_t)(v & 0xFFU);
 p[1] = (uint8_t)((v >> 8) & 0xFFU);
 p[2] = (uint8_t)((v >> 16) & 0xFFU);
 p[3] = (uint8_t)((v >> 24) & 0xFFU);
}

/* --- Release-gated input & confirmation --- */

void s760_input_gate_init(s760_input_gate *g, uint16_t initial_raw_mask) {
 if (!g) return;
 g->prev_mask = initial_raw_mask;
 /* Only bits currently released (0) are armed; held bits must release first. */
 g->armed_mask = (uint16_t)(~initial_raw_mask);
}

void s760_input_gate_require_release(s760_input_gate *g, uint16_t mask) {
 if (!g) return;
 g->armed_mask = (uint16_t)(g->armed_mask & (uint16_t)(~mask));
}

uint16_t s760_input_gate_update(s760_input_gate *g, uint16_t raw_mask) {
 uint16_t rising;
 uint16_t accepted;
 if (!g) return 0;
 /* Any bit observed low becomes armed for a future rising edge. */
 g->armed_mask = (uint16_t)(g->armed_mask | (uint16_t)(~raw_mask));
 rising = (uint16_t)(raw_mask & (uint16_t)(~g->prev_mask));
 accepted = (uint16_t)(rising & g->armed_mask);
 /* Disarm accepted bits until observed low again. */
 g->armed_mask = (uint16_t)(g->armed_mask & (uint16_t)(~accepted));
 g->prev_mask = raw_mask;
 return accepted;
}

void s760_confirm_init(s760_confirm_dialog *d, uint16_t initial_raw_mask,
 uint16_t ok_mask, uint16_t cancel_mask) {
 if (!d) return;
 s760_input_gate_init(&d->gate, initial_raw_mask);
 d->ok_mask = ok_mask;
 d->cancel_mask = cancel_mask;
 d->result = S760_CONFIRM_PENDING;
}

int s760_confirm_step(s760_confirm_dialog *d, uint16_t raw_mask) {
 uint16_t edges;
 if (!d) return S760_CONFIRM_PENDING;
 if (d->result != S760_CONFIRM_PENDING) return d->result;
 edges = s760_input_gate_update(&d->gate, raw_mask);
 /* Cancel wins over OK if both pressed simultaneously. */
 if (edges & d->cancel_mask) {
  d->result = S760_CONFIRM_NO;
 } else if (edges & d->ok_mask) {
  d->result = S760_CONFIRM_YES;
 }
 return d->result;
}

/* --- Bounded IRQ-to-foreground work ring --- */

void s760_work_queue_init(s760_work_queue *q) {
 if (!q) return;
 memset(q, 0, sizeof(*q));
}

int s760_work_push_isr(s760_work_queue *q, uint16_t type, uint16_t arg0, uint32_t arg1) {
 uint8_t next;
 if (!q) return S760_INVALID;
 next = (uint8_t)((q->head + 1U) & (S760_WORK_QUEUE_CAP - 1U));
 if (next == q->tail) {
  if (q->overflows < 0xFFFFU) q->overflows++;
  return S760_APP_OVERFLOW;
 }
 q->items[q->head].type = type;
 q->items[q->head].arg0 = arg0;
 q->items[q->head].arg1 = arg1;
 q->head = next;
 return S760_OK;
}

int s760_work_pop(s760_work_queue *q, s760_work_item *out) {
 unsigned irq;
 if (!q || !out) return S760_INVALID;
 irq = __s760_irq_save();
 if (q->tail == q->head) {
  __s760_irq_restore(irq);
  return S760_AGAIN;
 }
 *out = q->items[q->tail];
 q->tail = (uint8_t)((q->tail + 1U) & (S760_WORK_QUEUE_CAP - 1U));
 __s760_irq_restore(irq);
 return S760_OK;
}

uint16_t s760_work_pending(const s760_work_queue *q) {
 if (!q) return 0;
 return (uint16_t)((q->head - q->tail) & (S760_WORK_QUEUE_CAP - 1U));
}

uint16_t s760_work_overflows(const s760_work_queue *q) {
 if (!q) return 0;
 return q->overflows;
}

/* --- CRC32-checked owned-sector persistence --- */

#define S760_PERSIST_MAGIC 0x50363753UL /* "S76P" LE */
#define S760_PERSIST_VER   1U

uint32_t s760_persist_crc32(const uint8_t *data, uint16_t len) {
 uint32_t crc = 0xFFFFFFFFUL;
 uint16_t i;
 if (!data && len > 0) return 0;
 for (i = 0; i < len; ++i) {
  uint8_t b = data[i];
  uint8_t bit;
  crc ^= (uint32_t)b;
  for (bit = 0; bit < 8; ++bit) {
   if (crc & 1UL) crc = (crc >> 1) ^ 0xEDB88320UL;
   else crc >>= 1;
  }
 }
 return ~crc;
}

int s760_persist_init(s760_persist_store *store, s760_sector512_read read_fn,
 s760_sector512_write write_fn, void *io_ctx, uint32_t base_sector,
 uint16_t sector_count, uint8_t writable) {
 if (!store || !read_fn || sector_count == 0) return S760_INVALID;
 if (writable && !write_fn) return S760_INVALID;
 memset(store, 0, sizeof(*store));
 store->read_fn = read_fn;
 store->write_fn = write_fn;
 store->io_ctx = io_ctx;
 store->base_sector = base_sector;
 store->sector_count = sector_count;
 store->writable = writable ? 1U : 0U;
 return S760_OK;
}

static int is_erased_sector(const uint8_t sec[512]) {
 uint16_t i;
 uint8_t first = sec[0];
 if (first != 0x00U && first != 0xFFU) return 0;
 for (i = 1; i < 512U; ++i) {
  if (sec[i] != first) return 0;
 }
 return 1;
}

int s760_persist_save(s760_persist_store *store, uint16_t schema_id,
 const void *payload, uint16_t len) {
 uint8_t sec[512];
 uint32_t seq;
 uint16_t slot;
 uint32_t crc;
 int rc;
 if (!store || !store->read_fn) return S760_INVALID;
 if (!store->writable || !store->write_fn) return S760_READ_ONLY;
 if (len > S760_PERSIST_MAX_PAYLOAD) return S760_INVALID;
 if (len > 0 && !payload) return S760_INVALID;

 seq = store->last_seq + 1UL;
 slot = (store->sector_count > 1U)
  ? (uint16_t)((store->last_seq == 0) ? 0U : ((store->last_slot + 1U) % store->sector_count))
  : 0U;

 memset(sec, 0, sizeof(sec));
 wr32_le(sec + 0, S760_PERSIST_MAGIC);
 wr16_le(sec + 4, S760_PERSIST_VER);
 wr16_le(sec + 6, schema_id);
 wr32_le(sec + 8, seq);
 wr16_le(sec + 12, len);
 wr16_le(sec + 14, 0U);
 if (len > 0) memcpy(sec + 16, payload, len);
 crc = s760_persist_crc32(sec, 508U);
 wr32_le(sec + 508, crc);

 rc = store->write_fn(store->io_ctx, store->base_sector + slot, sec);
 if (rc != S760_OK) return rc; /* preserve original I/O error */

 store->last_seq = seq;
 store->last_slot = slot;
 return S760_OK;
}

int s760_persist_load(s760_persist_store *store, uint16_t schema_id,
 void *out_payload, uint16_t cap, uint16_t *out_len, uint32_t *out_seq) {
 uint8_t sec[512];
 uint8_t best_payload[S760_PERSIST_MAX_PAYLOAD];
 uint16_t best_len = 0;
 uint32_t best_seq = 0;
 uint16_t best_slot = 0;
 int found = 0;
 int saw_non_erased = 0;
 uint16_t i;

 if (!store || !store->read_fn) return S760_INVALID;
 for (i = 0; i < store->sector_count; ++i) {
  int rc = store->read_fn(store->io_ctx, store->base_sector + i, sec);
  uint32_t magic, seq, crc, calc;
  uint16_t ver, sch, len;
  if (rc != S760_OK) return rc; /* preserve original I/O error */
  if (is_erased_sector(sec)) continue;
  saw_non_erased = 1;
  magic = rd32_le(sec + 0);
  ver = rd16_le(sec + 4);
  sch = rd16_le(sec + 6);
  seq = rd32_le(sec + 8);
  len = rd16_le(sec + 12);
  crc = rd32_le(sec + 508);
  if (magic != S760_PERSIST_MAGIC || ver != S760_PERSIST_VER || sch != schema_id) continue;
  if (len > S760_PERSIST_MAX_PAYLOAD || seq == 0UL) continue;
  calc = s760_persist_crc32(sec, 508U);
  if (calc != crc) continue;
  if (!found || seq > best_seq) {
   found = 1;
   best_seq = seq;
   best_len = len;
   best_slot = i;
   if (len > 0) memcpy(best_payload, sec + 16, len);
  }
 }
 if (!found) return saw_non_erased ? S760_APP_CORRUPT : S760_APP_NO_DATA;
 if (best_len > cap) return S760_CAPACITY;
 if (best_len > 0 && out_payload) memcpy(out_payload, best_payload, best_len);
 if (out_len) *out_len = best_len;
 if (out_seq) *out_seq = best_seq;
 store->last_seq = best_seq;
 store->last_slot = best_slot;
 return S760_OK;
}

/* --- Record -> Save -> Reload -> Replay bridge --- */

typedef struct {
 const int16_t *src;
 uint32_t frames;
} pcm_src_ctx;

static int app_pcm_source(void *ctx, uint32_t sector_index, uint8_t *out512) {
 pcm_src_ctx *s = (pcm_src_ctx *)ctx;
 uint32_t base = sector_index * 256UL;
 uint16_t i;
 memset(out512, 0, 512U);
 for (i = 0; i < 256U; ++i) {
  if (base + i < s->frames) {
   uint16_t u = (uint16_t)s->src[base + i];
   out512[i * 2U] = (uint8_t)(u & 0xFFU);
   out512[i * 2U + 1U] = (uint8_t)((u >> 8) & 0xFFU);
  }
 }
 return S760_OK;
}

typedef struct {
 int16_t *dst;
 uint32_t cap;
 uint32_t frames_wanted;
 uint32_t copied;
} pcm_reload_ctx;

static int reload_pcm_sink(void *ctx, const uint8_t *sector512, uint32_t sector_index) {
 pcm_reload_ctx *r = (pcm_reload_ctx *)ctx;
 uint32_t base = sector_index * 256UL;
 uint16_t i;
 for (i = 0; i < 256U; ++i) {
  uint32_t idx = base + i;
  if (idx < r->frames_wanted && idx < r->cap) {
   uint16_t u = (uint16_t)sector512[i * 2U] | ((uint16_t)sector512[i * 2U + 1U] << 8);
   r->dst[idx] = (int16_t)u;
   r->copied++;
  }
 }
 return S760_OK;
}

int s760_app_save_and_reload_sample(s760_roland_fs *fs, uint16_t sample_idx,
 const s760_roland_sample_info *meta, const int16_t *src_pcm, uint32_t frame_count,
 uint16_t *cluster_scratch, uint16_t cluster_scratch_cap,
 int16_t *verify_pcm_buf, uint32_t verify_pcm_cap,
 uint32_t target_wave_start, s760_voice_patch *out_patch) {
 s760_roland_sample_info written;
 s760_roland_sample_info reloaded;
 pcm_src_ctx sctx;
 pcm_reload_ctx rctx;
 uint32_t streamed = 0;
 int rc;

 if (!fs || !meta || !src_pcm || !verify_pcm_buf || !out_patch) return S760_INVALID;
 if (frame_count == 0 || frame_count > verify_pcm_cap) return S760_CAPACITY;

 sctx.src = src_pcm;
 sctx.frames = frame_count;
 memset(&written, 0, sizeof(written));
 rc = s760_roland_write_sample(fs, sample_idx, meta, app_pcm_source, &sctx,
  cluster_scratch, cluster_scratch_cap, &written);
 if (rc != S760_OK) return rc;

 memset(&reloaded, 0, sizeof(reloaded));
 rc = s760_roland_read_sample(fs, sample_idx, &reloaded);
 if (rc != S760_OK) return rc;

 rctx.dst = verify_pcm_buf;
 rctx.cap = verify_pcm_cap;
 rctx.frames_wanted = frame_count;
 rctx.copied = 0;
 rc = s760_roland_stream_sample(fs, &reloaded, reload_pcm_sink, &rctx, &streamed);
 if (rc != S760_OK) return rc;
 if (rctx.copied != frame_count) return S760_SHORT;

 memset(out_patch, 0, sizeof(*out_patch));
 out_patch->wave_start = target_wave_start;
 out_patch->start_frame = reloaded.start_frame;
 out_patch->loop_start_frame = reloaded.loop_start_frame;
 out_patch->loop_end_frame = reloaded.loop_end_frame;
 out_patch->loop_mode = reloaded.loop_mode;
 out_patch->root_key = reloaded.root_key;
 out_patch->coarse_tune = 0;
 out_patch->fine_tune = 0;
 out_patch->gain = 127;
 out_patch->pan = 0;
 out_patch->bend_range = 2;
 out_patch->tva_env.attack = 0;
 out_patch->tva_env.decay = 0;
 out_patch->tva_env.sustain = 127;
 out_patch->tva_env.release = 8;
 out_patch->tvf_env = out_patch->tva_env;
 out_patch->tvf.mode = S760_TVF_BYPASS;
 out_patch->tvf.cutoff = 127;
 out_patch->lfo.waveform = S760_LFO_TRIANGLE;
 out_patch->lfo.rate = 16;
 return S760_OK;
}
