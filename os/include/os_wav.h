#ifndef S760_OS_WAV_H
#define S760_OS_WAV_H

#include <s760/roland_fs.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    s760_sector512_read read_sector;
    void *read_context;
    uint8_t *scratch512;
    uint32_t total_sectors;
    uint32_t part_lba;
    uint32_t fat_lba;
    uint32_t root_lba;
    uint32_t data_lba;
    uint16_t sectors_per_cluster;
    uint16_t root_entries;
    uint16_t fat_sectors;
    uint16_t wav_count;
    uint8_t  fat_type;      /* 12 = FAT12, 16 = FAT16 */
    uint8_t  num_fats;      /* Number of FAT copies (typically 2) */
    uint32_t cluster_count; /* Valid data clusters (clusters 2 .. cluster_count+1) */
} os_fat16_fs;

typedef struct {
    char name[13];          /* "FILENAME.WAV" */
    uint16_t first_cluster;
    uint32_t file_size;
} os_fat16_file;

typedef struct {
    uint16_t channels;      /* 1 = mono, 2 = stereo */
    uint16_t bits_per_sample;
    uint32_t sample_rate_hz;
    uint32_t data_offset;   /* Byte offset of PCM payload in file */
    uint32_t data_bytes;
    uint32_t frame_count;
    uint8_t  has_smpl;
    uint8_t  root_key;      /* MIDI note 0..127 (default 60) */
    uint8_t  loop_mode;     /* 0 = forward loop, 2 = one-shot */
    uint32_t loop_start;
    uint32_t loop_end;
} os_wav_info;

/* Detect and mount a FAT16 partition (MBR or superfloppy) via sector callback. */
int os_fat16_open(os_fat16_fs *fs, s760_sector512_read reader, void *context,
                  uint32_t total_sectors, uint8_t *scratch512);

/* Read the N-th .WAV file entry in the FAT16 root directory. */
int os_fat16_read_wav_entry(os_fat16_fs *fs, uint16_t wav_index, os_fat16_file *out);

/* Parse RIFF/WAVE header (fmt, data, optional smpl chunk) from a FAT16 file. */
int os_wav_inspect(os_fat16_fs *fs, const os_fat16_file *file, os_wav_info *out);

/* Stream mono 16-bit signed PCM frames (stereo downmixed to mono L) via callback. */
typedef int (*os_wav_pcm_sink)(void *context, const int16_t *samples, uint16_t count);
int os_wav_stream_pcm(os_fat16_fs *fs, const os_fat16_file *file, const os_wav_info *info,
                      os_wav_pcm_sink sink, void *sink_context, uint32_t *frames_streamed);

/* Read / write a single FAT12 or FAT16 cluster entry (updates all FAT copies on write). */
int os_fat_get_entry(os_fat16_fs *fs, uint16_t cluster, uint16_t *val_out);
int os_fat_set_entry(os_fat16_fs *fs, s760_sector512_write writer, void *write_ctx,
                     uint16_t cluster, uint16_t val);

/* Parse MIDI note number from filename token (e.g. "PIANO_C3.WAV" -> 48, "F#4" -> 66).
 * Returns 0..127 on match, or default_key if no note token is found. */
#ifndef __clang__
uint8_t os_wav_parse_note_name(const char *filename, uint8_t default_key);
#endif

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_WAV_H */
