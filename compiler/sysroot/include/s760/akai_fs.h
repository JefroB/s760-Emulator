#ifndef S760_AKAI_FS_H
#define S760_AKAI_FS_H
#include <s760/roland_fs.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define S760_AFS_NX noexcept
#else
#define S760_AFS_NX
#endif

#define S760_AKAI_FS_VERSION 1
#define S760_AKAI_BLOCK_BYTES 8192U
#define S760_AKAI_BLOCK_SECTORS 16U

/* Explicit lossy/unrepresentable conversion flags (Requirement 19.6). */
enum s760_akai_convert_flags {
 S760_AKAI_CONV_NONE = 0,
 S760_AKAI_CONV_RESAMPLED = 1U << 0,      /* source rate != 44100 Hz */
 S760_AKAI_CONV_MULTI_LOOP = 1U << 1,     /* >1 Akai loop; only loop 1 mapped */
 S760_AKAI_CONV_LOOP_FRAC = 1U << 2,      /* fractional loop length truncated */
 S760_AKAI_CONV_FINE_TUNE = 1U << 3,      /* sample fine-tune cents not in sample rec */
 S760_AKAI_CONV_MULTI_VEL_ZONE = 1U << 4, /* >1 velocity zone in keygroup */
 S760_AKAI_CONV_FILTER_SCALED = 1U << 5,  /* Akai 0..99 cutoff scaled to Roland 0..127 */
 S760_AKAI_CONV_ENV_SCALED = 1U << 6      /* Akai 0..99 ADSR scaled to Roland 0..127 */
};

typedef struct {
 uint16_t flags;
 uint32_t source_rate_hz;
 uint32_t target_rate_hz;
 uint32_t source_frames;
 uint32_t target_frames;
} s760_akai_convert_report;

/* Caller-owned Akai S1000 partition reader (no heap allocation). */
typedef struct {
 s760_sector512_read read_sector;
 void *read_context;
 uint8_t *scratch512;
 uint32_t total_sectors;
 uint32_t partition_base_sector;
 uint16_t partition_blocks;
 uint16_t volume_count;
} s760_akai_fs;

typedef struct {
 char name[13];
 uint16_t index;
 uint16_t type;        /* 1 = S1000, 3 = S3000 */
 uint16_t start_block; /* >= 3 */
} s760_akai_volume;

typedef struct {
 char name[13];
 uint16_t index;
 uint8_t type;         /* 's'/'S' sample, 'p'/'P' program */
 uint32_t size_bytes;
 uint16_t start_block;
} s760_akai_entry;

typedef struct {
 char name[13];
 uint8_t root_key;
 uint8_t num_loops;
 uint8_t playback_type; /* 0/1 loop, 2/3 one-shot */
 int8_t tune_cents;
 int8_t tune_semis;
 uint32_t sample_count;
 uint32_t start_offset;
 uint32_t end_offset;
 uint32_t loop_end;
 uint32_t loop_length;
 uint16_t loop_length_frac;
 uint16_t sample_rate_hz;
 uint16_t start_block;
 uint32_t file_size_bytes;
} s760_akai_sample;

typedef struct {
 char name[13];
 uint8_t midi_program;
 uint8_t midi_channel;
 uint8_t polyphony;
 uint8_t num_keygroups;
 uint16_t start_block;
 uint32_t file_size_bytes;
} s760_akai_program;

typedef struct {
 uint8_t low_key;
 uint8_t high_key;
 int8_t tune_cents;
 int8_t tune_semis;
 uint8_t filter_cutoff; /* 0..99 */
 uint8_t amp_env[4];    /* attack, decay, sustain, release (0..99) */
 char zone1_sample[13];
 uint8_t zone1_low_vel;
 uint8_t zone1_high_vel;
 uint8_t extra_zones_present;
} s760_akai_keygroup;

/* Decode 12-byte Akai S1000 charset into NUL-terminated trimmed ASCII string. */
void s760_akai_decode_name(const uint8_t src12[12], char out13[13]) S760_AFS_NX;

/* Detect and validate an Akai S1000 partition at partition_base_sector (usually 0). */
int s760_akai_open(s760_akai_fs *fs, s760_sector512_read reader, void *context,
 uint32_t total_sectors, uint32_t partition_base_sector, uint8_t *scratch512) S760_AFS_NX;

int s760_akai_read_volume(s760_akai_fs *fs, uint16_t volume_index, s760_akai_volume *out) S760_AFS_NX;
int s760_akai_read_entry(s760_akai_fs *fs, const s760_akai_volume *vol, uint16_t entry_index, s760_akai_entry *out) S760_AFS_NX;
int s760_akai_read_sample(s760_akai_fs *fs, const s760_akai_entry *entry, s760_akai_sample *out) S760_AFS_NX;
int s760_akai_read_program(s760_akai_fs *fs, const s760_akai_entry *entry, s760_akai_program *out) S760_AFS_NX;
int s760_akai_read_keygroup(s760_akai_fs *fs, const s760_akai_program *prog, uint8_t kg_index, s760_akai_keygroup *out) S760_AFS_NX;

/* Stream validated Akai S1000 sample PCM (16-bit signed LE, after 150-byte header)
 * as bounded chunks (up to 256 samples per callback). Validates full FAT chain
 * (bounds + Brent cycle detection) before emitting any audio samples. */
typedef int (*s760_akai_pcm_sink)(void *context, const int16_t *samples, uint16_t count);
int s760_akai_stream_sample_pcm(s760_akai_fs *fs, const s760_akai_sample *sample,
 s760_akai_pcm_sink sink, void *sink_context, uint32_t *frames_streamed) S760_AFS_NX;

/* Bounded linear-interpolation sample-rate converter for non-44.1 kHz Akai PCM.
 * Preserves pitch and duration within 1-frame rounding tolerance. */
int s760_akai_resample_linear(const int16_t *in_pcm, uint32_t in_frames, uint32_t in_rate_hz,
 int16_t *out_pcm, uint32_t out_capacity, uint32_t out_rate_hz, uint32_t *out_frames) S760_AFS_NX;

/* Convert Akai sample/keygroup metadata into Roland S-760 structures with an
 * explicit conversion/loss report (never silent dropping). */
int s760_akai_sample_to_roland(const s760_akai_sample *akai, uint32_t target_rate_hz,
 s760_roland_sample_info *roland_out, s760_akai_convert_report *report_out) S760_AFS_NX;
int s760_akai_keygroup_to_partial(const s760_akai_keygroup *kg, const char *name,
 s760_roland_partial_info *partial_out, s760_akai_convert_report *report_out) S760_AFS_NX;

#undef S760_AFS_NX
#ifdef __cplusplus
}
#endif
#endif
