#ifndef S760_OS_STORAGE_H
#define S760_OS_STORAGE_H

#include <s760/media.h>
#include <s760/roland_fs.h>
#include <s760/akai_fs.h>
#include "os_wav.h"
#include "os_waveform.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* BlueSCSI Toolbox collection limit. The BSP rejects a folder with more images
 * than the row buffer (S760_CAPACITY) and lists every row in one transfer, so
 * the buffer holds the full 100 x 40 B. See os_scsi_rows_words in os_storage.c. */
#define OS_MAX_BROWSE_IMAGES  100U
#define OS_MAX_LOADED_SAMPLES 32U
#define OS_WAVE_MAX_WORDS     0x1000000UL /* Full 32 MB Wave RAM (16M x 16-bit words) */
#define OS_WAVE_AUDITION_BASE 0x001000UL  /* Low 64 KB audition scratch (safe on 2MB..32MB SIMMs) */
#define OS_WAVE_AUDITION_MAX  32768UL
#define OS_WAVE_USER_BASE     0x010000UL  /* User sample pool: 128 KB .. 32 MB */

enum os_device_slot {
    OS_DEV_HD0 = 0, /* Target 0: Fixed SCSI HDD */
    OS_DEV_HD1 = 1, /* Target 1: BlueSCSI HD10/ folder (up to 100 .img files) */
    OS_DEV_CD2 = 2, /* Target 2: BlueSCSI CD20/ folder (up to 100 .iso files) */
    OS_DEV_CD3 = 3, /* Target 3: BlueSCSI CD30/ folder (up to 100 .iso files) */
    OS_DEV_CD4 = 4, /* Target 4: BlueSCSI CD40/ folder (up to 100 .iso files) */
    OS_DEV_FDD = 5, /* Floppy drive */
    OS_DEV_COUNT = 6
};

enum os_fs_format {
    OS_FS_NONE   = 0,
    OS_FS_ROLAND = 1,
    OS_FS_AKAI   = 2,
    OS_FS_FAT16  = 3
};

enum os_browse_level {
    OS_BROWSE_IMAGES  = 0, /* BlueSCSI .img/.iso collection list (up to 100 images) */
    OS_BROWSE_VOLUMES = 1, /* Akai S1000/S3000 multi-volume list inside an ISO/HDD */
    OS_BROWSE_ENTRIES = 2  /* Mounted Roland / Akai volume / FAT16 WAV sample list */
};

typedef struct {
    char name[34];     /* Full 33-byte BlueSCSI image name or Roland/Akai/WAV name */
    char tag[4];       /* "IMG", "VOL", "ROL", "AKA", "WAV" */
    uint16_t index;
    uint32_t size_info;
} os_browse_item;

typedef struct {
    uint32_t wave_word_addr;
    uint32_t sample_start; /* Direct trim start offset in frames */
    uint32_t frame_count;
    uint32_t loop_start;
    uint32_t loop_end;
    uint16_t sample_rate_hz;
    uint8_t  loop_mode;    /* 0=FWD,1=FWD+R,2=1SH,3=FWD+1,4=ALT,5=REV1,6=REV */
    uint8_t  root_key;
    uint8_t  low_key;
    uint8_t  high_key;
    uint8_t  zone_group;   /* 0 = single sample, >0 = multisample program group */
    uint8_t  is_stereo;    /* 0 = Mono, 1 = Stereo */
    uint8_t  source_fs;  /* Low 2 bits FS, bits 2..6 cache slot, bit 7 valid. */
    uint8_t  in_use;
} os_loaded_sample;

#define OS_SOURCE_FS_MASK 0x03U
#define OS_SOURCE_WAVE_CACHE_VALID 0x80U
#define OS_SOURCE_WAVE_CACHE_SLOT(s) (((s)->source_fs >> 2) & 0x1FU)
#define OS_SOURCE_WAVE_CACHE_HAS(s) (((s)->source_fs & OS_SOURCE_WAVE_CACHE_VALID) != 0U)

typedef struct {
    s760_media media;
    uint8_t media_open;
    uint8_t active_dev;       /* enum os_device_slot */
    uint8_t browse_level;     /* enum os_browse_level */
    uint8_t mounted_fs;       /* enum os_fs_format */
    uint8_t bluescsi_active;  /* 1 if current SCSI target uses BlueSCSI Toolbox */
    uint8_t audition_active;
    uint8_t scsi_block_is_cd; /* 1 for 2048-byte CD sectors */
    uint32_t total_sectors;

    /* BlueSCSI Toolbox browser (holds up to all 100 images in a folder) */
    s760_scsi_browser scsi_browser;
    /* Toolbox rows live in os_scsi_rows_words (4,000 B, fixed near address). */

    /* Active filesystem handles */
    s760_roland_fs roland_fs;
    s760_akai_fs   akai_fs;
    s760_akai_volume akai_vol;
    uint16_t akai_entry_count;
    os_fat16_fs    fat_fs;

    /* Aligned sector scratch buffers */
    uint16_t sector512_words[256];

    /* Total items at current browse_level (paginated on demand, no 16-item cap!) */
    uint16_t item_count;

    /* Cached 6-row visible window so rendering never does SCSI I/O per scanline */
    uint16_t window_start;
    uint8_t  window_count;
    os_browse_item window_items[6];

    /* Non-destructive Append/Merge loaded sample workspace */
    os_loaded_sample loaded[OS_MAX_LOADED_SAMPLES];
    uint8_t name_slot[OS_MAX_LOADED_SAMPLES]; /* Logical slot -> Wave RAM name slot. */
    uint8_t loaded_count;
    uint32_t next_wave_word;
    uint16_t rec_count;
    uint16_t save_count;
    int16_t  last_io_err;
    uint8_t  write_protect;   /* 1 = block destructive writes/saves */
    uint16_t rec_threshold;   /* Auto-trigger recording threshold (0 = immediate) */
    uint8_t  rec_rate_idx;    /* 0=44.1k, 1=48k, 2=32k, 3=22.05k, 4=24k */
    uint8_t  rec_stereo;      /* 0=Mono, 1=Stereo */
    uint8_t  rec_len_idx;     /* 0=4K, 1=16K, 2=64K, 3=128K frames */
    uint8_t  rec_thresh_7bit; /* 0..127 trigger threshold */
    uint8_t  rec_peak_level;  /* Live 0..127 ADC peak VU level */
    /* Parsed Roland on-disk Patch/Partial parameters from last Volume load */
    uint8_t  roland_patch_valid;
    int8_t   roland_coarse_tune;
    uint8_t  roland_tvf_mode;
    uint8_t  roland_tvf_cutoff;
    uint8_t  roland_tvf_reso;
    int8_t   roland_tvf_env;
    uint32_t cached_cd_lba;
    uint8_t  cached_cd_target;
    uint8_t  cached_cd_valid;
    uint8_t  floppy_spt;      /* Active FDC geometry: 18 (1.44MB HD) or 9 (720KB DD) */
    uint32_t wave_words_cap;

    char summary[40];
} os_storage_ctx;

extern os_storage_ctx g_storage;
extern uint16_t os_cd_scratch_words[1024];
int os_storage_init(os_storage_ctx *st, uint32_t wave_words);
/* Names live in fixed 9-word Wave RAM slots indexed by loaded-sample slot. */
int os_storage_get_loaded_name(const os_storage_ctx *st, uint8_t idx, char out[17]);
int os_storage_set_loaded_name(os_storage_ctx *st, uint8_t idx, const char *name);
#ifndef __clang__
void os_storage_close(os_storage_ctx *st);
#endif

/* Select device slot (HD0 / CD1 / HD2 / FDD), probe BlueSCSI or mount FS directly. */
int os_storage_select_device(os_storage_ctx *st, uint8_t dev_slot);

/* Populate the 6-row visible window starting at window_start (paged on demand). */
void os_storage_load_window(os_storage_ctx *st, uint16_t start_idx);

/* Open item at absolute index: mounts BlueSCSI ISO/IMG, enters Akai Volume, or appends sample. */
int os_storage_open_item(os_storage_ctx *st, uint16_t item_idx);

/* Step back: Entries -> Akai Volumes -> BlueSCSI Image List (and stop audition). */
int os_storage_back(os_storage_ctx *st);

/* Load selected sample into scratch Wave RAM slot and audition via s760_audio_play. */
int os_storage_audition_item(os_storage_ctx *st, uint16_t item_idx);
#ifndef __clang__
void os_storage_stop_audition(os_storage_ctx *st);
#endif

/* Save a loaded workspace sample back to a writable Roland OS 2.24 floppy/HDD or FAT16 .WAV. */
int os_storage_save_roland_sample(os_storage_ctx *st, uint8_t loaded_idx, uint16_t target_sample_idx);
int os_storage_save_roland_partial(os_storage_ctx *st, uint16_t partial_idx,
                                   int8_t coarse_tune, uint8_t tvf_mode, uint8_t tvf_cutoff,
                                   uint8_t tvf_reso, int8_t tvf_env);
int os_storage_delete_roland_sample(os_storage_ctx *st, uint16_t sample_idx);
int os_storage_save_wav(os_storage_ctx *st, uint8_t loaded_idx);

/* Capture external audio into a new workspace sample slot in Wave RAM. */
int os_storage_record_sample(os_storage_ctx *st, const char *name, uint16_t frames);

/* Unload/delete a loaded workspace sample and reclaim its slot. */
int os_storage_delete_loaded(os_storage_ctx *st, uint8_t loaded_idx);

/* Format a writable floppy/SCSI target with a clean Roland OS 2.24 header. */
int os_storage_format_roland(os_storage_ctx *st, const char *vol_label);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_STORAGE_H */
