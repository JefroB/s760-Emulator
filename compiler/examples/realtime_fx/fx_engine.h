#ifndef S760_FX_ENGINE_H
#define S760_FX_ENGINE_H
#include <s760/midi.h>
#include <s760/synth.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

#define S760_FX_FACTORY_COUNT 4U
#define S760_FX_USER_SLOTS    16U
#define S760_FX_TOTAL_SLOTS   (S760_FX_FACTORY_COUNT + S760_FX_USER_SLOTS)
#define S760_FX_PRESET_COUNT  S760_FX_FACTORY_COUNT
#define S760_FX_PARAM_COUNT   32U

enum s760_fx_page_id {
 FX_PAGE_FILTER = 0,
 FX_PAGE_MOD    = 1,
 FX_PAGE_FX     = 2,
 FX_PAGE_SYS    = 3,
 FX_PAGE_COUNT  = 4
};

enum s760_fx_gate_mode {
 S760_FX_GATE_THRU = 0, /* Always open: live audio passes continuously */
 S760_FX_GATE_MIDI = 1  /* VCA gated by MIDI Note-On/Off TVA envelope */
};

enum s760_fx_lfo_sync {
 S760_FX_SYNC_FREE = 0,
 S760_FX_SYNC_1_1  = 1, /* 96 clocks / cycle */
 S760_FX_SYNC_1_2  = 2, /* 48 clocks / cycle */
 S760_FX_SYNC_1_4  = 3, /* 24 clocks / cycle */
 S760_FX_SYNC_1_8  = 4, /* 12 clocks / cycle */
 S760_FX_SYNC_1_16 = 5  /*  6 clocks / cycle */
};

enum s760_fx_storage_dest {
 S760_FX_STORE_FLOPPY = 0,
 S760_FX_STORE_SCSI1  = 1
};

enum s760_fx_hw_clock {
 S760_FX_CLK_44K = 0, /* 16.9344 MHz crystal -> 44.1 kHz (PORT1[7:6] = 0x00) */
 S760_FX_CLK_48K = 1, /* 18.432  MHz crystal -> 48.0 kHz (PORT1[7:6] = 0x80) */
 S760_FX_CLK_32K = 2  /* 12.288  MHz crystal -> 32.0 kHz (PORT1[7:6] = 0xC0) */
};

enum s760_fx_param_id {
 /* Page 1: FILTER */
 FX_P_MODE     = 0,
 FX_P_CUTOFF   = 1,
 FX_P_RESO     = 2,
 FX_P_LEVEL    = 3,
 FX_P_GATE     = 4,
 FX_P_AWAH     = 5,
 /* Page 2: MOD */
 FX_P_LFO_WAVE = 6,
 FX_P_LFO_RATE = 7,
 FX_P_LFO_SYNC = 8,
 FX_P_LFO_CUT  = 9,
 FX_P_LFO_RES  = 10,
 FX_P_LFO_LVL  = 11,
 FX_P_ENV_ATK  = 12,
 FX_P_ENV_DEC  = 13,
 FX_P_ENV_SUS  = 14,
 FX_P_ENV_REL  = 15,
 FX_P_ENV_CUT  = 16,
 FX_P_ENV_RES  = 17,
 /* Page 3: FX / LO-FI */
 FX_P_DLY_MS   = 18,
 FX_P_DLY_MIX  = 19,
 FX_P_CHR_DEP  = 20,
 FX_P_CHR_RTE  = 21,
 FX_P_FREEZE   = 22, /* 0=OFF, 1..6 -> 16/32/64/128/256/512 frames */
 FX_P_SR_DEC   = 23, /* 1..16x sample-rate decimation */
 FX_P_BITS     = 24, /* 4..16 bit depth */
 FX_P_DRIVE    = 25, /* 0..127 overdrive / soft-hard clip */
 /* Page 4: PRESETS / SYS */
 FX_P_MIDI_CH  = 26, /* 0..15, 16=OMNI */
 FX_P_KEYTRK   = 27, /* 0..127 */
 /* Page 3 hardware converter clock */
 FX_P_HW_CLK   = 28, /* 0=44.1K, 1=48.0K, 2=32.0K */
 /* Page 4 IC30 hardware 2-band shelving EQ & 4-Bus Multi-Out */
 FX_P_OUT_BUS  = 29, /* 0=1/2, 1=3/4, 2=5/6, 3=7/8 */
 FX_P_EQ_LOW   = 30, /* -12..+12 dB */
 FX_P_EQ_HIGH  = 31, /* -12..+12 dB */
 /* Independent Filter ADSR + Gate Env Amount + CS-30 Initial Level */
 FX_P_FENV_ATK = 32, /* 0..127 */
 FX_P_FENV_DEC = 33, /* 0..127 */
 FX_P_FENV_SUS = 34, /* 0..127 */
 FX_P_FENV_REL = 35, /* 0..127 */
 FX_P_ENV_GATE = 36, /* 0..127 VCA/Gate envelope amount */
 FX_P_INIT_LVL = 37, /* 0..127 CS-30 style initial pass-through level */
 FX_P_FENV_INV = 38, /* 0=NORM, 1=INV (Filter envelope invert) */
 FX_P_AENV_INV = 39  /* 0=NORM, 1=INV (Amp/Gate envelope invert -> sidechain duck!) */
};

typedef struct {
 char name[17];
 uint8_t tvf_mode;      /* S760_TVF_LPF / BPF / HPF / BYPASS */
 uint8_t cutoff;        /* 0..127 */
 uint8_t resonance;     /* 0..127 */
 uint8_t level;         /* 0..127 */
 uint8_t gate_mode;     /* S760_FX_GATE_THRU / MIDI */
 int8_t pan;            /* -64..+63 */
 uint8_t lfo_wave;      /* S760_LFO_* */
 uint8_t lfo_rate;      /* 1..127 */
 uint8_t lfo_sync;      /* enum s760_fx_lfo_sync */
 int8_t lfo_cut_depth;  /* -63..+63 */
 int8_t lfo_res_depth;  /* -63..+63 */
 int8_t lfo_lvl_depth;  /* -63..+63 */
 s760_env_params env;   /* MIDI-triggered ADSR */
 int8_t env_cut_depth;  /* -63..+63 */
 int8_t env_res_depth;  /* -63..+63 */
 int8_t autowah_depth;  /* -63..+63 */
 uint8_t key_track;     /* 0..127 */
 uint8_t midi_channel;  /* 0..15, or 16 = OMNI */
 uint8_t delay_ms;      /* 2..44 ms */
 uint8_t delay_mix;     /* 0..127 */
 uint8_t chorus_depth;  /* 0..63 hardware delay-tap pitch mod */
 uint8_t chorus_rate;   /* 1..127 */
 uint8_t freeze_mode;   /* 0=OFF, 1..6 = 16/32/64/128/256/512 frames */
 uint8_t sr_decimate;   /* 1..16x hardware IC20 rate decimation */
 uint8_t bit_depth;     /* 4..16 bits continuous Wave-RAM quantizer */
 uint8_t drive;         /* 0..127 */
 uint8_t hw_clock;      /* enum s760_fx_hw_clock (0=44.1K, 1=48K, 2=32K) */
 uint8_t out_bus;       /* 0=Mix 1/2, 1=Multi 3/4, 2=Multi 5/6, 3=Multi 7/8 */
 int8_t  eq_low_db;     /* -12..+12 dB IC30 low shelf */
 int8_t  eq_high_db;    /* -12..+12 dB IC30 high shelf */
 s760_env_params fenv;  /* Independent MIDI-triggered Filter ADSR */
 uint8_t env_gate_depth;/* 0..127 VCA/Gate envelope amount */
 uint8_t init_level;    /* 0..127 CS-30 style initial pass-through level */
 uint8_t fenv_invert;   /* 0=NORM, 1=INV */
 uint8_t aenv_invert;   /* 0=NORM, 1=INV */
} s760_fx_preset;

/* Hardware control snapshot emitted on every ~833 Hz (1200 us) tick. */
typedef struct {
 uint8_t tvf_mode;
 uint16_t tvf_cutoff_15;     /* 0..32767 for IC29 0xD030 */
 uint16_t tvf_resonance_15;  /* 0..32767 for IC29 0xD02C */
 uint8_t tvf_resonance_7;    /* 0..127 */
 uint16_t tva_atten_15;      /* 0 (loudest)..32767 (silent) for IC29 0xD034 */
 uint16_t gain_left;         /* 0..0x7FF */
 uint16_t gain_right;        /* 0..0x7FF */
 uint16_t delay_lag_frames;  /* 64..1940 samples */
 uint16_t delay_atten_15;    /* 0..32767 */
 int16_t chorus_pitch_delta; /* signed pitch offset around ic20_base_pitch */
 uint16_t freeze_frames;     /* 0 = live ring, else 16..512 frame granular loop */
 uint8_t hw_clock_bits;      /* PORT1[7:6]: 0x00=44.1K, 0x80=48K, 0xC0=32K */
 uint16_t ic20_base_pitch;   /* 0x4000 / sr_decimate for hardware IC20 decimation */
 /* Live UI telemetry */
 uint16_t eff_level_15;
 uint8_t eff_cutoff_7;
 uint8_t eff_reso_7;
 uint8_t eff_level_7;
 int16_t lfo_out_15;
 int8_t lfo_vis;
 uint8_t env_vis;
 uint8_t audio_vis;
} s760_fx_hw_frame;

typedef int (*s760_fx_midi_tx_fn)(void *user, uint8_t byte);
typedef uint8_t (*s760_fx_sysex_host_fn)(void *user, uint8_t is_write, uint8_t ah, uint8_t al, uint8_t val);

typedef struct {
 uint8_t preset_index;       /* 0..3 factory */
 uint8_t user_slot;          /* 0..15 user bank slot (U01..U16) */
 uint8_t storage_dest;       /* 0=FLOPPY, 1=SCSI1 */
 uint8_t master_bypass;      /* 0=ACTIVE, 1=BYPASS */
 s760_fx_preset params;
 s760_lfo_state lfo;
 uint16_t chorus_phase;
 s760_env_state tvf_env;
 s760_env_state tva_env;
 s760_midi_channel_state midi_ch;
 uint8_t last_note;
 uint8_t last_velocity;
 uint8_t held_notes;
 uint8_t midi_blink;
 uint8_t save_blink;
 uint8_t load_blink;
 uint8_t err_blink;
 uint8_t audition_release_ticks;
 uint8_t audition_note;
 uint16_t audio_env;
 uint16_t smooth_cut15;
 uint16_t smooth_res15;
 uint16_t smooth_lvl15;
 uint16_t smooth_dly_mix15;
 uint16_t clock_ticks;
 uint16_t ticks_since_clock;
 uint16_t clock_period_ticks;
 uint16_t clock_target_phase;
 int16_t lofi_hold_sample;
 uint8_t lofi_hold_count;
 /* 2-Way Roland SysEx (DT1/RQ1 + Live Telemetry + 0x40 Remote Automation) */
 uint8_t sysex_device_id;    /* 17..32 (default 17 = 0x10) */
 uint8_t sysex_tx_echo;      /* 1 = emit live DT1 on front-panel/pointer edits */
 uint16_t sysex_rx_count;
 s760_fx_midi_tx_fn midi_tx;
 void *midi_tx_user;
 s760_fx_sysex_host_fn sysex_host;
 void *sysex_host_user;
 s760_fx_hw_frame last_hw;
} s760_fx_engine;

void s760_fx_init(s760_fx_engine *fx, uint8_t preset_index);
void s760_fx_load_preset(s760_fx_engine *fx, uint8_t preset_index);
void s760_fx_apply_loaded_preset(s760_fx_engine *fx, const s760_fx_preset *p);
void s760_fx_adjust_param(s760_fx_engine *fx, uint8_t param_id, int16_t delta);
int16_t s760_fx_get_param(const s760_fx_engine *fx, uint8_t param_id);
void s760_fx_set_param_7bit(s760_fx_engine *fx, uint8_t param_id, uint8_t val7);
uint8_t s760_fx_get_param_7bit(const s760_fx_engine *fx, uint8_t param_id);
void s760_fx_set_midi_tx(s760_fx_engine *fx, s760_fx_midi_tx_fn cb, void *user);
void s760_fx_set_sysex_host(s760_fx_engine *fx, s760_fx_sysex_host_fn cb, void *user);
int s760_fx_emit_sysex_param(const s760_fx_engine *fx, uint8_t ah, uint8_t al, uint8_t val);
void s760_fx_feed_audio_peak(s760_fx_engine *fx, uint16_t peak_abs_15);
int s760_fx_process_midi(s760_fx_engine *fx, const s760_midi_message *msg);
void s760_fx_tick(s760_fx_engine *fx, s760_fx_hw_frame *out_hw);

/* Bounded in-place Lo-Fi DSP: Sample-Rate Decimator + Bitcrusher + Overdrive. */
void s760_fx_process_lofi_block(s760_fx_engine *fx, int16_t *samples, unsigned count);

#ifdef __cplusplus
}
#endif
#endif
