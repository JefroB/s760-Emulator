#ifndef S760_SYNTH_H
#define S760_SYNTH_H
#include <s760/midi.h>
#include <s760/media.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define S760_SYNTH_NX noexcept
#else
#define S760_SYNTH_NX
#endif

#define S760_SYNTH_VERSION 1
#define S760_SYNTH_MAX_VOICES 16U

typedef uint16_t s760_voice_handle;

enum s760_steal_policy {
 S760_STEAL_OLDEST_RELEASING = 0, /* steal oldest releasing, else oldest active */
 S760_STEAL_REJECT = 1            /* return S760_CAPACITY when full */
};

enum s760_tvf_mode {
 S760_TVF_LPF = 0,
 S760_TVF_BPF = 1,
 S760_TVF_HPF = 2,
 S760_TVF_BYPASS = 255
};

enum s760_lfo_wave {
 S760_LFO_TRIANGLE = 0,
 S760_LFO_SAW_UP = 1,
 S760_LFO_SAW_DOWN = 2,
 S760_LFO_SQUARE = 3,
 S760_LFO_RANDOM = 4
};

enum s760_env_stage {
 S760_ENV_IDLE = 0,
 S760_ENV_ATTACK = 1,
 S760_ENV_DECAY = 2,
 S760_ENV_SUSTAIN = 3,
 S760_ENV_RELEASE = 4
};

typedef struct {
 uint8_t attack;  /* 0 (instant) .. 127 (slowest) */
 uint8_t decay;   /* 0 .. 127 */
 uint8_t sustain; /* 0 .. 127 */
 uint8_t release; /* 0 .. 127 */
} s760_env_params;

typedef struct {
 uint8_t stage;
 uint16_t level; /* 0 .. 32767 */
} s760_env_state;

typedef struct {
 uint8_t mode;       /* enum s760_tvf_mode */
 uint8_t cutoff;     /* 0 .. 127 */
 uint8_t resonance;  /* 0 .. 127 */
 int8_t env_depth;   /* -63 .. +63 */
 int8_t lfo_depth;   /* -63 .. +63 */
} s760_tvf_params;

typedef struct {
 uint8_t waveform;    /* enum s760_lfo_wave */
 uint8_t rate;        /* 1 .. 127 */
 int8_t pitch_depth;  /* -63 .. +63 */
 int8_t tvf_depth;    /* -63 .. +63 */
 int8_t tva_depth;    /* -63 .. +63 */
} s760_lfo_params;

typedef struct {
 uint16_t phase;  /* 0 .. 65535 */
 int16_t output;  /* -32767 .. +32767 */
 uint16_t lfsr;
} s760_lfo_state;

typedef struct {
 uint32_t wave_start;      /* word address in sample RAM */
 uint32_t start_frame;
 uint32_t loop_start_frame;
 uint32_t loop_end_frame;
 uint8_t loop_mode;        /* 0=forward, 2=one_shot */
 uint8_t root_key;         /* 0..127 */
 int8_t coarse_tune;       /* -64..+63 semitones */
 int8_t fine_tune;         /* -100..+100 cents */
 uint8_t gain;             /* 0..127 */
 int8_t pan;               /* -64 (L) .. 0 (C) .. +63 (R) */
 uint8_t bend_range;       /* semitones, default 2 */
 s760_env_params tva_env;
 s760_env_params tvf_env;
 s760_tvf_params tvf;
 s760_lfo_params lfo;
} s760_voice_patch;

/* Computed per-voice hardware control snapshot emitted on each control tick. */
typedef struct {
 uint8_t slot;
 uint8_t active;
 uint16_t pitch_ratio_q12; /* 4096 = 1.0x, 8192 = +1 oct, 2048 = -1 oct */
 uint16_t gain_left;       /* 0 .. 0x7FF */
 uint16_t gain_right;      /* 0 .. 0x7FF */
 uint8_t tvf_mode;
 uint16_t tvf_cutoff_15;   /* 0 .. 32767 (OS 8516 domain) */
 uint8_t tvf_resonance;    /* 0 .. 127 */
} s760_voice_dsp_frame;

typedef void (*s760_synth_dsp_sink)(void *context, const s760_voice_dsp_frame *frame);

typedef struct {
 s760_voice_handle handle;
 uint8_t active;
 uint8_t note;
 uint8_t velocity;
 uint8_t channel;
 uint32_t age;
 s760_voice_patch patch;
 s760_env_state tva;
 s760_env_state tvf;
 s760_lfo_state lfo;
 s760_voice_dsp_frame last_frame;
} s760_voice;

typedef struct {
 uint32_t wave_words;
 uint8_t max_voices;
 uint8_t steal_policy;
 uint16_t next_serial;
 uint32_t tick_counter;
 s760_midi_channel_state midi_ch;
 s760_voice_patch default_patch;
 s760_synth_dsp_sink dsp_sink;
 void *dsp_context;
 s760_voice voices[S760_SYNTH_MAX_VOICES];
} s760_synth;

/* Pure math helpers (independent-vector testable). */
uint16_t s760_synth_pitch_ratio_q12(int16_t total_cents) S760_SYNTH_NX;
void s760_env_trigger(s760_env_state *st, const s760_env_params *p) S760_SYNTH_NX;
void s760_env_release(s760_env_state *st) S760_SYNTH_NX;
uint16_t s760_env_step(s760_env_state *st, const s760_env_params *p) S760_SYNTH_NX;
int16_t s760_lfo_step(s760_lfo_state *st, const s760_lfo_params *p) S760_SYNTH_NX;

/* Initialize synth engine with declared wave RAM extent and polyphony (1..16). */
int s760_synth_init(s760_synth *synth, uint32_t wave_words, uint8_t max_voices,
 uint8_t steal_policy, uint8_t midi_channel, s760_synth_dsp_sink sink, void *sink_context) S760_SYNTH_NX;

/* Set default patch used for MIDI Note-On triggers. Validates wave bounds and ranges. */
int s760_synth_set_patch(s760_synth *synth, const s760_voice_patch *patch) S760_SYNTH_NX;

/* Direct voice lifecycle. Validates handle generation on release/stop/param edits. */
int s760_synth_note_on(s760_synth *synth, uint8_t channel, uint8_t note, uint8_t velocity,
 const s760_voice_patch *patch, s760_voice_handle *out_handle) S760_SYNTH_NX;
int s760_synth_voice_release(s760_synth *synth, s760_voice_handle handle) S760_SYNTH_NX;
int s760_synth_voice_stop(s760_synth *synth, s760_voice_handle handle) S760_SYNTH_NX;
int s760_synth_voice_set_tvf(s760_synth *synth, s760_voice_handle handle, const s760_tvf_params *tvf) S760_SYNTH_NX;
int s760_synth_all_notes_off(s760_synth *synth) S760_SYNTH_NX;

/* Advance all active voices (envelopes, LFO, pitch bend, TVF cutoff, stereo gains)
 * by one control tick and emit updated DSP frames to dsp_sink. */
void s760_synth_tick(s760_synth *synth) S760_SYNTH_NX;

/* Route a decoded MIDI message through sustain/all-notes-off and live voice control. */
int s760_synth_process_midi(s760_synth *synth, const s760_midi_message *msg) S760_SYNTH_NX;

#undef S760_SYNTH_NX
#ifdef __cplusplus
}
#endif
#endif
