#ifndef S760_OS_ENGINE_H
#define S760_OS_ENGINE_H

#include <s760/midi.h>
#include <s760/synth.h>
#include "os_storage.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define OS_MAX_PARTS       16U
#define OS_MAX_CC_BINDINGS 6U
#define OS_MIDI_LOG_CAP    6U
#define OS_MAX_EQ_BUSES    4U

/* Per-part MIDI Filter receive bitmask (S-760 MIDI Filters 1-3) */
#define OS_MIDI_RX_PROG    (1U << 0)
#define OS_MIDI_RX_BEND    (1U << 1)
#define OS_MIDI_RX_MOD     (1U << 2)
#define OS_MIDI_RX_AT      (1U << 3)
#define OS_MIDI_RX_HOLD    (1U << 4)
#define OS_MIDI_RX_VOL     (1U << 5)
#define OS_MIDI_RX_ALL     0x3FU

enum os_key_assign {
    OS_KEY_POLY   = 0,
    OS_KEY_MONO   = 1,
    OS_KEY_LEGATO = 2
};

enum os_cc_target {
    OS_CC_TGT_NONE         = 0,
    OS_CC_TGT_CUTOFF       = 1,
    OS_CC_TGT_RESO         = 2,
    OS_CC_TGT_LEVEL        = 3,
    OS_CC_TGT_LFO_DEP      = 4,
    OS_CC_TGT_EQ_LOW_GAIN  = 5,
    OS_CC_TGT_EQ_HIGH_GAIN = 6,
    OS_CC_TGT_PAN          = 7
};

typedef int (*os_midi_tx_fn)(void *user, uint8_t byte);
typedef uint8_t (*os_sysex_host_fn)(void *user, uint8_t is_write, uint8_t ah, uint8_t al, uint8_t val);

typedef struct {
    uint16_t low_freq_hz;  /* 50..800 Hz */
    int8_t   low_gain_db;  /* -12..+12 dB */
    uint16_t high_freq_hz; /* 1000..12000 Hz */
    int8_t   high_gain_db; /* -12..+12 dB */
    uint8_t  q_factor;     /* 1..16 */
    uint8_t  bypass;       /* 1 = bypassed */
} os_eq_band;

typedef struct {
    uint8_t midi_ch;       /* 0..15 */
    uint8_t level;         /* 0..127 */
    int8_t  pan;           /* -64..+63 */
    uint8_t mute;
    uint8_t solo;
    uint8_t out_bus;       /* 0=1/2, 1=3/4, 2=5/6, 3=7/8 */
    uint8_t voice_reserve; /* 0..16 */
    uint8_t key_assign;    /* enum os_key_assign */
    uint8_t rx_flags;      /* OS_MIDI_RX_* */
    int8_t  transpose;     /* -24..+24 semitones */
    uint8_t vel_curve;     /* 0=Linear, 1=Soft, 2=Hard */
    int8_t  coarse_tune;   /* -24..+24 semitones */
    int8_t  fine_tune;     /* -50..+50 cents */
    int8_t  octave_shift;  /* -2..+2 octaves */
    uint8_t choke_group;   /* 0=OFF, 1..16 = Exc1..Exc16 */
    uint8_t bend_range;    /* 0..12 semitones */
    uint8_t key_low;       /* 0..127 key split low */
    uint8_t key_high;      /* 0..127 key split high */
    uint8_t vel_low;       /* 1..127 velocity split low */
    uint8_t vel_high;      /* 1..127 velocity split high */
    uint8_t vel_xfade;     /* 0..64 velocity crossfade */
    uint8_t sample_slot;   /* Primary index into os_storage_ctx.loaded[] */
    uint8_t smt_slots[4];  /* 4-layer Sample Mix Table (SMT) sample indices */
    uint8_t smt_vel_hi[4]; /* Upper velocity boundary per SMT layer (0 = unused) */
    uint8_t tvf_mode;      /* S760_TVF_LPF / BPF / HPF / BYPASS */
    uint8_t tvf_cutoff;    /* 0..127 */
    uint8_t tvf_resonance; /* 0..127 */
    uint8_t tvf_attack;    /* 0..127 */
    uint8_t tvf_decay;     /* 0..127 */
    uint8_t tvf_sustain;   /* 0..127 */
    uint8_t tvf_release;   /* 0..127 */
    int8_t  tvf_env_depth; /* -63..+63 */
    int8_t  tvf_key_follow;/* -100..+100 */
    uint8_t tva_attack;    /* 0..127 */
    uint8_t tva_decay;     /* 0..127 */
    uint8_t tva_sustain;   /* 0..127 */
    uint8_t tva_release;   /* 0..127 */
    int8_t  tva_vel_sens;  /* -63..+63 */
    uint8_t lfo_waveform;  /* enum s760_lfo_wave */
    uint8_t lfo_rate;      /* 1..127 */
    int8_t  lfo_pitch_depth;/* -63..+63 */
    int8_t  lfo_tvf_depth; /* -63..+63 */
    int8_t  lfo_tva_depth; /* -63..+63 */
    uint8_t at_target;     /* enum os_cc_target for Aftertouch */
    uint8_t mod_depth;     /* 0..127 Mod-Wheel depth */
    uint8_t analog_feel;   /* 0..127 subtle pitch drift */
    uint8_t clock_sync;    /* 1 = sync LFO to MIDI Clock */
} os_part_config;

typedef struct {
    uint8_t active;
    uint8_t target_param;  /* enum os_cc_target */
    uint8_t cc_number;     /* 0..127 */
    uint8_t part_idx;      /* 0..OS_MAX_PARTS-1 */
    int16_t target_val;    /* 0..127 */
    int16_t smooth_val;    /* Smoothed 0..127 */
} os_cc_binding;

typedef struct {
    uint8_t type;
    uint8_t ch;
    uint8_t d1;
    uint8_t d2;
} os_midi_log_entry;

typedef struct {
    s760_synth synth;
    s760_midi_parser parser;
    os_part_config parts[OS_MAX_PARTS];
    uint8_t selected_part;

    /* Per-output Semi-Parametric EQ (2-band per bus, MIDI CC modulatable) */
    os_eq_band out_eq[OS_MAX_EQ_BUSES];

    /* Global System & MIDI configuration (S-760 Manual Section 7) */
    uint16_t master_tune_tenths_hz; /* 4400 = 440.0 Hz (4153..4662) */
    uint8_t  master_out_level;      /* 0..127 */
    uint8_t  input_preamp_gain;     /* 0..127 */
    uint8_t  control_ch;            /* 0..15 (MIDI Control Channel for EQ/System) */
    uint8_t  sysex_device_id;       /* 17..32 */
    uint8_t  sysex_rx_enable;       /* 1 = receive SysEx/SDS */
    uint8_t  lcd_contrast;          /* 0..15 */
    uint8_t  mouse_sensitivity;     /* 1..8 */
    uint8_t  master_freq_idx;       /* 0=44.1kHz, 1=48.0kHz, 2=32.0kHz */
    uint8_t  digital_booster;       /* 0=-6dB, 1=0dB, 2=+6dB, 3=+12dB */
    uint8_t  init_drive;            /* 0..5 initial boot drive */
    uint8_t  preview_chord;         /* 0=Single, 1=Chord (3-note triad) */
    uint8_t  output_focus;          /* 0=Perform multi-timbral, 1=Omni Solo active part */
    uint8_t  midi_thru_en;          /* 1=Forward incoming MIDI bytes to MIDI OUT */

    /* CC Learn & smoothing */
    os_cc_binding bindings[OS_MAX_CC_BINDINGS];
    uint8_t learn_armed;       /* 1 while waiting for next CC */
    uint8_t learn_target;      /* enum os_cc_target */
    uint8_t last_learned_cc;

    /* Live telemetry & MIDI monitor */
    uint8_t active_voices;
    uint8_t voice_choke[16];   /* Active choke group (1..16) per voice slot */
    uint8_t voice_part[16];    /* Originating Part index (0..15) per voice slot */
    uint8_t voice_sustained[16]; /* 1 if voice is held by CC64 Sustain pedal */
    uint16_t sustain_mask;     /* Per-MIDI-channel CC64 Sustain pedal state */
    uint8_t master_tune_msb_pending; /* Pending 7-bit MSB for split DT1 tune writes */
    uint16_t midi_ch_activity; /* Bitmask of channels with recent traffic */
    uint32_t midi_rx_msgs;
    uint32_t clock_pulses;
    os_midi_log_entry log[OS_MIDI_LOG_CAP];
    uint8_t log_count;

    /* Roland SysEx (DT1/RQ1) & MIDI Sample Dump Standard (SDS) state */
    uint8_t sysex_buf[48];
    uint8_t sysex_len;
    uint8_t sysex_active;
    uint8_t sysex_overflow;
    uint8_t sysex_tx_echo; /* 1 = emit live DT1 telemetry on UI edits */
    uint8_t ui_screen;     /* Last reported UI screen for RQ1 telemetry */
    uint8_t ui_subpage;    /* Last reported UI subpage for RQ1 telemetry */
    uint16_t sysex_rx_count;
    uint16_t sysex_tx_count;
    os_midi_tx_fn midi_tx;
    void *midi_tx_user;
    os_sysex_host_fn sysex_host;
    void *sysex_host_user;
} os_engine_ctx;

void os_engine_set_midi_tx(os_engine_ctx *eng, os_midi_tx_fn tx_cb, void *user);
int  os_engine_emit_sysex_param(os_engine_ctx *eng, uint8_t ah, uint8_t al, uint8_t val);
int  os_engine_send_sysex_dump(os_engine_ctx *eng, os_midi_tx_fn tx_cb, void *user);

os_engine_ctx *os_engine_global(void);
int os_engine_init(os_engine_ctx *eng, uint32_t wave_words);
void os_engine_set_dsp_sink(os_engine_ctx *eng, s760_synth_dsp_sink sink, void *ctx);
void os_engine_feed_midi_byte(os_engine_ctx *eng, uint8_t byte, const os_storage_ctx *st);
void os_engine_tick(os_engine_ctx *eng);
void os_engine_panic(os_engine_ctx *eng);

void os_engine_start_cc_learn(os_engine_ctx *eng, uint8_t target_param);
#ifndef __clang__
void os_engine_format_log(const os_midi_log_entry *e, char out[32]);
#endif

/* Compute lower velocity bound (1..127, or 0 if disabled) for SMT layer 0..3. */
uint8_t os_engine_smt_vel_lo(const os_part_config *part, uint8_t layer);

/* Resolve active sample slot for (note, velocity) across 4-layer SMT + zone_group keymap. */
uint8_t os_engine_resolve_note_slot(const os_part_config *part, const os_storage_ctx *st,
                                    uint8_t note, uint8_t velocity);

/* S-760 Manual Performance/EQ/Patch & Undocumented Real-Time Loop Scrub APIs */
void os_engine_init_performance(os_engine_ctx *eng);
void os_engine_delete_part(os_engine_ctx *eng, uint8_t part_idx);
void os_engine_set_eq(os_engine_ctx *eng, uint8_t bus, uint16_t low_hz, int8_t low_db,
                      uint16_t high_hz, int8_t high_db, uint8_t q);
int  os_engine_scrub_loop(os_engine_ctx *eng, os_storage_ctx *st, uint8_t sample_idx,
                          uint32_t new_loop_start, uint32_t new_loop_end);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_ENGINE_H */
