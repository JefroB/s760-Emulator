#ifndef S760_ROLAND_FS_H
#define S760_ROLAND_FS_H
#include <s760/media.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define S760_RFS_NX noexcept
#else
#define S760_RFS_NX
#endif

#define S760_ROLAND_FS_VERSION 1
#define S760_ROLAND_CLUSTER_SECTORS 18U
#define S760_ROLAND_CLUSTER_BYTES 9216U

enum s760_roland_media_kind {
 S760_ROLAND_MEDIA_UNKNOWN = 0,
 S760_ROLAND_MEDIA_FLOPPY_DD = 1, /* 720 KB ('3') */
 S760_ROLAND_MEDIA_FLOPPY_HD = 2, /* 1.44 MB ('2') */
 S760_ROLAND_MEDIA_SCSI = 3       /* HDD / CD-ROM (0x00) */
};

/* Generic 512-byte logical sector reader/writer callbacks. Return S760_OK or error. */
typedef int (*s760_sector512_read)(void *context, uint32_t sector, uint8_t *out512);
typedef int (*s760_sector512_write)(void *context, uint32_t sector, const uint8_t *in512);

/* Caller-owned Roland filesystem handle (no heap allocation).
 * scratch512 must point to a 512-byte word-aligned buffer retained for the
 * lifetime of the mounted fs handle. */
typedef struct {
 s760_sector512_read read_sector;
 void *read_context;
 s760_sector512_write write_sector;
 void *write_context;
 uint8_t *scratch512;
 uint32_t total_sectors;
 uint16_t media_kind;
 uint16_t volume_count;
 uint16_t perf_count;
 uint16_t patch_count;
 uint16_t partial_count;
 uint16_t sample_count;
 uint16_t used_clusters;
 uint8_t read_only;
 char label[17];
} s760_roland_fs;

typedef struct {
 char name[17];
 uint16_t index;
} s760_roland_name_entry;

typedef struct {
 char name[17];
 uint16_t index;
 uint8_t key_to_partial[88]; /* MIDI notes 21..108 */
} s760_roland_patch_info;

typedef struct {
 char name[17];
 uint16_t index;
 int8_t coarse_tune;
 uint8_t tvf_mode;      /* 0=LPF, 1=BPF, 2=HPF, 255=bypass */
 uint8_t tvf_cutoff;    /* 0..127 */
 uint8_t tvf_resonance; /* 0..127 */
 uint8_t tvf_env_level[4];
 uint8_t tvf_env_time[4];
 uint8_t tvf_env_depth;
} s760_roland_partial_info;

typedef struct {
 char name[17];
 uint16_t index;
 uint32_t start_frame;
 uint32_t loop_start_frame;
 uint32_t loop_end_frame;
 uint32_t release_start_frame;
 uint32_t release_end_frame;
 uint8_t loop_mode;     /* 0=forward, 2=one_shot */
 uint8_t rate_code;     /* 0..7 */
 uint8_t root_key;      /* MIDI 0..127 */
 uint16_t first_cluster;
 uint16_t cluster_count;
 uint32_t sample_rate_hz;
} s760_roland_sample_info;

/* Detect and validate a genuine Roland S-760/S-770 sample volume via sector 0.
 * Rejects system disks ('P'), synthetic offset-0 headers, and out-of-bounds
 * counts. total_sectors bounds all subsequent sector reads. */
int s760_roland_open(s760_roland_fs *fs, s760_sector512_read reader, void *context,
 uint32_t total_sectors, uint8_t *scratch512) S760_RFS_NX;

/* Lookup helpers (bounded single-sector reads, validated index). */
int s760_roland_read_volume_name(s760_roland_fs *fs, uint16_t index, s760_roland_name_entry *out) S760_RFS_NX;
int s760_roland_read_patch(s760_roland_fs *fs, uint16_t index, s760_roland_patch_info *out) S760_RFS_NX;
int s760_roland_read_partial(s760_roland_fs *fs, uint16_t index, s760_roland_partial_info *out) S760_RFS_NX;
int s760_roland_read_sample(s760_roland_fs *fs, uint16_t index, s760_roland_sample_info *out) S760_RFS_NX;

/* Decode sample rate code (0..7) into Hz, or 0 if unsupported. */
uint32_t s760_roland_rate_hz(uint8_t rate_code) S760_RFS_NX;

/* Stream callback invoked for each 512-byte PCM sector (256 little-endian
 * int16 samples) in allocation order. Return S760_OK to continue or error to abort. */
typedef int (*s760_roland_pcm_sink)(void *context, const uint8_t *sector512, uint32_t sector_index);

/* Validate the complete allocation chain (bounds, cycles, exact cluster count,
 * FAT termination) and stream every allocated 512-byte PCM sector to sink. */
int s760_roland_stream_sample(s760_roland_fs *fs, const s760_roland_sample_info *sample,
 s760_roland_pcm_sink sink, void *sink_context, uint32_t *sectors_streamed) S760_RFS_NX;

/* Convenience helper: stream sample PCM directly into owned S-760 wave RAM
 * using bounded 512-byte transfers via s760_wave_transfer(). */
int s760_roland_load_sample_to_wave(s760_roland_fs *fs, const s760_roland_sample_info *sample,
 s760_media media, uint32_t wave_word_address, uint32_t max_words, unsigned ticks,
 uint32_t *words_loaded) S760_RFS_NX;

/* Explicit writable session attachment (Task 26.4). Read-only targets (e.g. CD-ROM)
 * must pass is_read_only_target=1 and return S760_READ_ONLY without mutation. */
int s760_roland_enable_write(s760_roland_fs *fs, s760_sector512_write writer,
 void *write_context, uint8_t is_read_only_target) S760_RFS_NX;

/* Provider callback supplying each 512-byte PCM sector to write. */
typedef int (*s760_roland_pcm_source)(void *context, uint32_t sector_index, uint8_t *out512);

/* Create a new sample (index == sample_count) or replace an existing sample
 * (index < sample_count) on writable Roland floppy/HDD media. Uses failure-safe
 * ordering (PCM -> FAT -> parameter record -> directory -> header count) and
 * preserves all unrelated objects and unknown fields of untouched records.
 * On SCSI, caller supplies cluster_scratch[cluster_count] for bounded allocation. */
int s760_roland_write_sample(s760_roland_fs *fs, uint16_t index,
 const s760_roland_sample_info *meta, s760_roland_pcm_source source,
 void *source_context, uint16_t *cluster_scratch, uint16_t cluster_scratch_cap,
 s760_roland_sample_info *written_out) S760_RFS_NX;

/* Delete a sample on writable SCSI HDD media and reclaim its FAT clusters.
 * Preserves all other entries and clusters. */
int s760_roland_delete_sample(s760_roland_fs *fs, uint16_t index) S760_RFS_NX;

/* Update decoded fields of an existing partial/patch record while preserving
 * all untouched/unknown bytes in the record and adjacent records in the sector. */
int s760_roland_update_partial(s760_roland_fs *fs, uint16_t index, const s760_roland_partial_info *info) S760_RFS_NX;
int s760_roland_update_patch(s760_roland_fs *fs, uint16_t index, const s760_roland_patch_info *info) S760_RFS_NX;

#undef S760_RFS_NX
#ifdef __cplusplus
}
#endif
#endif
