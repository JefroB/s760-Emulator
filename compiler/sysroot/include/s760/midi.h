#ifndef S760_MIDI_H
#define S760_MIDI_H
#include <s760/bsp.h>
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define S760_MIDI_NX noexcept
#else
#define S760_MIDI_NX
#endif

#define S760_MIDI_VERSION 1
#define S760_MIDI_CHANNEL_OMNI 0xFFU

enum s760_midi_type {
 S760_MIDI_NONE = 0,
 S760_MIDI_NOTE_OFF = 0x80,
 S760_MIDI_NOTE_ON = 0x90,
 S760_MIDI_POLY_PRESSURE = 0xA0,
 S760_MIDI_CONTROL_CHANGE = 0xB0,
 S760_MIDI_PROGRAM_CHANGE = 0xC0,
 S760_MIDI_CHANNEL_PRESSURE = 0xD0,
 S760_MIDI_PITCH_BEND = 0xE0,
 S760_MIDI_SYSEX = 0xF0,
 S760_MIDI_MTC_QUARTER = 0xF1,
 S760_MIDI_SONG_POSITION = 0xF2,
 S760_MIDI_SONG_SELECT = 0xF3,
 S760_MIDI_TUNE_REQUEST = 0xF6,
 S760_MIDI_CLOCK = 0xF8,
 S760_MIDI_START = 0xFA,
 S760_MIDI_CONTINUE = 0xFB,
 S760_MIDI_STOP = 0xFC,
 S760_MIDI_ACTIVE_SENSING = 0xFE,
 S760_MIDI_SYSTEM_RESET = 0xFF
};

/* Decoded MIDI message. For S760_MIDI_SYSEX, sysex points to the caller's
 * parser buffer (payload without 0xF0/0xF7 framing) with sysex_length bytes.
 * For channel voice messages, channel is 0..15; otherwise 0. */
typedef struct {
 uint8_t type;
 uint8_t channel;
 uint8_t data1;
 uint8_t data2;
 const uint8_t *sysex;
 uint16_t sysex_length;
} s760_midi_message;

/* Signed 14-bit pitch bend helper: -8192..+8191 (center 0 at 0x00, 0x40). */
int16_t s760_midi_pitch_bend_value(uint8_t lsb, uint8_t msb) S760_MIDI_NX;

/* Caller-owned bounded streaming MIDI RX parser. No heap allocation.
 * Real-time bytes (0xF8..0xFF) are delivered immediately without disturbing
 * running status or an in-progress channel/SysEx message. */
typedef struct {
 uint8_t running_status;
 uint8_t active_status;
 uint8_t expected;
 uint8_t count;
 uint8_t data[2];
 uint8_t in_sysex;
 uint8_t sysex_overflow;
 uint8_t *sysex_buffer;
 uint16_t sysex_capacity;
 uint16_t sysex_length;
 uint16_t dropped_incomplete;
 uint16_t dropped_orphan;
 uint16_t sysex_overflows;
 uint16_t resync_count;
} s760_midi_parser;

/* Initialize parser with optional caller-owned SysEx buffer (NULL/0 ignores SysEx). */
int s760_midi_parser_init(s760_midi_parser *parser, uint8_t *sysex_buffer, uint16_t sysex_capacity) S760_MIDI_NX;
/* Explicit resynchronization: discards any in-progress message and clears running status. */
void s760_midi_parser_resync(s760_midi_parser *parser) S760_MIDI_NX;
/* Feed one raw MIDI byte. Returns 1 when *out contains a complete message, 0 otherwise,
 * or negative/error (S760_INVALID) if parser or out is NULL. */
int s760_midi_parser_feed(s760_midi_parser *parser, uint8_t byte, s760_midi_message *out) S760_MIDI_NX;

/* Bounded single-producer (IRQ) / single-consumer (foreground) raw byte queue.
 * Overflow latches a resync flag so the foreground consumer resynchronizes the
 * parser before resuming and never delivers a split/stale message. */
typedef struct {
 uint8_t *storage;
 uint16_t capacity;
 volatile uint16_t head;
 volatile uint16_t tail;
 volatile uint16_t overflows;
 volatile uint8_t overflow_latched;
} s760_midi_rx_queue;

int s760_midi_rx_queue_init(s760_midi_rx_queue *queue, uint8_t *storage, uint16_t capacity) S760_MIDI_NX;
/* IRQ-safe push. Returns S760_OK or S760_CAPACITY (latching overflow). */
int s760_midi_rx_queue_push(s760_midi_rx_queue *queue, uint8_t byte) S760_MIDI_NX;
/* Foreground drain into parser: if overflow was latched, resyncs parser first.
 * Returns 1 if a complete message was decoded into *out, 0 if queue is empty,
 * or S760_INVALID on bad arguments. */
int s760_midi_rx_queue_poll(s760_midi_rx_queue *queue, s760_midi_parser *parser, s760_midi_message *out) S760_MIDI_NX;

/* Encode a MIDI message into caller-owned out[capacity]. Validates 7-bit data
 * bytes and writes exact encoded length to *written (0 on error). */
int s760_midi_encode(const s760_midi_message *msg, uint8_t *out, uint16_t capacity, uint16_t *written) S760_MIDI_NX;
/* Encode and transmit a MIDI message through the BSP UART handle. */
int s760_midi_send(s760_device handle, const s760_midi_message *msg, unsigned timeout_ticks) S760_MIDI_NX;

/* Configurable MIDI CC / pitch-bend / pressure -> parameter binding with
 * validated ranges, exact endpoint conversion/clamping, and bounded smoothing.
 * smoothing_shift=0 applies immediately; 1..6 steps toward target by
 * delta >> smoothing_shift (minimum +/-1) on each s760_midi_binding_step() call
 * so the smoothed value always converges cleanly to the exact target endpoint. */
enum s760_midi_source {
 S760_MIDI_SRC_CC = 1,
 S760_MIDI_SRC_PITCH_BEND = 2,
 S760_MIDI_SRC_CHANNEL_PRESSURE = 3,
 S760_MIDI_SRC_NOTE_VELOCITY = 4
};

typedef struct {
 uint8_t channel;         /* 0..15, or S760_MIDI_CHANNEL_OMNI */
 uint8_t source;          /* enum s760_midi_source */
 uint8_t cc;              /* 0..127 for S760_MIDI_SRC_CC */
 uint8_t smoothing_shift; /* 0 (immediate) .. 6 */
 int16_t min_value;
 int16_t max_value;
 int16_t target;
 int16_t current;
 uint8_t initialized;
} s760_midi_binding;

int s760_midi_binding_init(s760_midi_binding *binding, uint8_t channel, uint8_t source,
 uint8_t cc, int16_t min_value, int16_t max_value, uint8_t smoothing_shift, int16_t initial_value) S760_MIDI_NX;
/* Apply a decoded MIDI message to a binding. Returns 1 if matched & updated, 0 if ignored. */
int s760_midi_binding_apply(s760_midi_binding *binding, const s760_midi_message *msg) S760_MIDI_NX;
/* Advance smoothing by one documented cadence step. Returns 1 if current changed, 0 if settled. */
int s760_midi_binding_step(s760_midi_binding *binding) S760_MIDI_NX;

/* Per-channel note/sustain/all-notes-off state tracker (caller-owned, no heap).
 * Distinguishes physically held keys from sustain-pedal-held keys (CC 64),
 * handles Note-On velocity 0 as Note-Off, and emits explicit release callbacks
 * on sustain release, CC 123 (All Notes Off), CC 120 (All Sound Off), and
 * CC 121 (Reset All Controllers). */
typedef void (*s760_midi_note_callback)(void *context, uint8_t channel, uint8_t note, uint8_t velocity, uint8_t is_on);

typedef struct {
 uint8_t channel;       /* 0..15, or S760_MIDI_CHANNEL_OMNI */
 uint8_t sustain;       /* 0 or 1 */
 uint8_t held[16];      /* 128-bit bitmap of physically held notes */
 uint8_t sustained[16]; /* 128-bit bitmap of notes held only by sustain */
 int16_t pitch_bend;
 uint8_t channel_pressure;
 uint8_t active_notes;
} s760_midi_channel_state;

int s760_midi_channel_init(s760_midi_channel_state *state, uint8_t channel) S760_MIDI_NX;
/* Process a decoded message, invoking callback(ctx, ch, note, vel, is_on) for
 * effective note-on / note-off transitions. Returns 1 if channel matched, 0 if ignored. */
int s760_midi_channel_process(s760_midi_channel_state *state, const s760_midi_message *msg,
 s760_midi_note_callback callback, void *context) S760_MIDI_NX;

#undef S760_MIDI_NX
#ifdef __cplusplus
}
#endif
#endif
