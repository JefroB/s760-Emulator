#ifndef S760_APP_H
#define S760_APP_H
#include <s760/media.h>
#include <s760/roland_fs.h>
#include <s760/synth.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define S760_APP_NX noexcept
#else
#define S760_APP_NX
#endif

#define S760_APP_VERSION 1
#define S760_WORK_QUEUE_CAP 32U
#define S760_PERSIST_MAX_PAYLOAD 492U

enum s760_app_error {
 S760_APP_CORRUPT = 30,
 S760_APP_NO_DATA = 31,
 S760_APP_OVERFLOW = 32
};

enum s760_confirm_result {
 S760_CONFIRM_NO = -1,
 S760_CONFIRM_PENDING = 0,
 S760_CONFIRM_YES = 1
};

/* Release-gated button edge detector: prevents held-button double-confirm
 * across screen/dialog transitions by requiring a button to be observed low
 * before its rising edge is accepted. */
typedef struct {
 uint16_t prev_mask;
 uint16_t armed_mask;
} s760_input_gate;

typedef struct {
 s760_input_gate gate;
 uint16_t ok_mask;
 uint16_t cancel_mask;
 int8_t result;
} s760_confirm_dialog;

void s760_input_gate_init(s760_input_gate *g, uint16_t initial_raw_mask) S760_APP_NX;
void s760_input_gate_require_release(s760_input_gate *g, uint16_t mask) S760_APP_NX;
uint16_t s760_input_gate_update(s760_input_gate *g, uint16_t raw_mask) S760_APP_NX;

void s760_confirm_init(s760_confirm_dialog *d, uint16_t initial_raw_mask,
 uint16_t ok_mask, uint16_t cancel_mask) S760_APP_NX;
int s760_confirm_step(s760_confirm_dialog *d, uint16_t raw_mask) S760_APP_NX;

/* Bounded IRQ-to-foreground work ring with observable overflow count. */
typedef struct {
 uint16_t type;
 uint16_t arg0;
 uint32_t arg1;
} s760_work_item;

typedef struct {
 s760_work_item items[S760_WORK_QUEUE_CAP];
 volatile uint8_t head;
 volatile uint8_t tail;
 volatile uint16_t overflows;
} s760_work_queue;

void s760_work_queue_init(s760_work_queue *q) S760_APP_NX;
int s760_work_push_isr(s760_work_queue *q, uint16_t type, uint16_t arg0, uint32_t arg1) S760_APP_NX;
int s760_work_pop(s760_work_queue *q, s760_work_item *out) S760_APP_NX;
uint16_t s760_work_pending(const s760_work_queue *q) S760_APP_NX;
uint16_t s760_work_overflows(const s760_work_queue *q) S760_APP_NX;

/* CRC32-checked owned-sector persistence (ping-pong when sector_count >= 2).
 * Never writes implicitly: writable must be explicitly enabled by caller and
 * writes are strictly confined to [base_sector, base_sector + sector_count). */
typedef struct {
 s760_sector512_read read_fn;
 s760_sector512_write write_fn;
 void *io_ctx;
 uint32_t base_sector;
 uint16_t sector_count;
 uint8_t writable;
 uint32_t last_seq;
 uint16_t last_slot;
} s760_persist_store;

uint32_t s760_persist_crc32(const uint8_t *data, uint16_t len) S760_APP_NX;
int s760_persist_init(s760_persist_store *store, s760_sector512_read read_fn,
 s760_sector512_write write_fn, void *io_ctx, uint32_t base_sector,
 uint16_t sector_count, uint8_t writable) S760_APP_NX;
int s760_persist_save(s760_persist_store *store, uint16_t schema_id,
 const void *payload, uint16_t len) S760_APP_NX;
int s760_persist_load(s760_persist_store *store, uint16_t schema_id,
 void *out_payload, uint16_t cap, uint16_t *out_len, uint32_t *out_seq) S760_APP_NX;

/* Record -> Save as Roland sample -> Reload -> Prepare playable synth patch.
 * Streams PCM from src_pcm (frame_count 16-bit samples) into Roland storage,
 * reloads the sample metadata and PCM into verify_pcm_buf, and populates
 * out_patch ready for s760_synth_note_on. Preserves original error codes. */
int s760_app_save_and_reload_sample(s760_roland_fs *fs, uint16_t sample_idx,
 const s760_roland_sample_info *meta, const int16_t *src_pcm, uint32_t frame_count,
 uint16_t *cluster_scratch, uint16_t cluster_scratch_cap,
 int16_t *verify_pcm_buf, uint32_t verify_pcm_cap,
 uint32_t target_wave_start, s760_voice_patch *out_patch) S760_APP_NX;

#undef S760_APP_NX
#ifdef __cplusplus
}
#endif
#endif
