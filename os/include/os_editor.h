#ifndef S760_OS_EDITOR_H
#define S760_OS_EDITOR_H

#include "os_config.h"
#include "os_storage.h"
#include "os_engine.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define OS_MAX_SLICES      16U
#define OS_UNDO_DEPTH      4U
#define OS_SETLIST_SLOTS   4U
#define OS_MARK_SLOTS      10U

typedef struct {
    uint16_t focus_idx;
    uint8_t  screen; /* High bit marks a populated bookmark. */
    uint8_t  part_idx;
} os_mark_bookmark;

typedef struct {
    uint32_t frame_count;
    uint32_t loop_start;
    uint32_t loop_end;
    uint16_t sample_rate_hz;
    uint8_t  sample_idx;
    uint8_t  loop_mode;
    uint8_t  valid;
} os_undo_entry;

typedef struct {
    uint8_t used;
    char name[13];
    uint8_t part_level[OS_MAX_PARTS];
    uint16_t part_mute_mask; /* One Boolean mute bit per part. */
    uint8_t part_cutoff[OS_MAX_PARTS];
} os_setlist_slot;

typedef struct {
    uint8_t active_sample;               /* Index in os_storage_ctx.loaded[] */
    uint8_t wave_valid;
    int8_t  wave_min[OS_WAVE_LCD_COLS];  /* 144 combined signed-8-bit minima. */
    int8_t  wave_max[OS_WAVE_LCD_COLS];
    uint16_t peak_abs;                   /* Measured peak |PCM16| */

    /* Transient auto-slice markers (frame offsets) */
    uint32_t slices[OS_MAX_SLICES];
    uint8_t  slice_count;
    uint8_t  slice_sens;                 /* Auto-slice sensitivity 1..100 (default 50) */

    /* Non-destructive Undo ring for sample parameters */
    os_undo_entry undo[OS_UNDO_DEPTH];
    uint8_t undo_count;

    /* Instant Setlist snapshots */
    os_setlist_slot setlist[OS_SETLIST_SLOTS];

    /* S-760 Mark/Jump rapid navigation bookmarks (01..10) */
    os_mark_bookmark marks[OS_MARK_SLOTS];

    /* Service / Diagnostic self-test result mask */
    uint16_t service_diag_mask;

    /* Auto-boot workspace preference (persisted outside OS 2.24 Roland records) */
    uint8_t autoboot_dev;
    uint16_t autoboot_image_idx;
} os_editor_ctx;

os_editor_ctx *os_editor_global(void);
void os_editor_init(os_editor_ctx *ed);

/* Read an exact cached envelope or a bounded distributed fallback. */
int os_editor_build_waveform(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx);

/* Snap loop_start and loop_end to nearest rising zero-crossings in Wave RAM. */
int os_editor_snap_zero_crossing(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx);

/* Detect transient onsets across the sample and populate ed->slices[]. */
int os_editor_auto_slice(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx);

/* Map detected transient slices of sample_idx to consecutive MIDI keys
 * starting at start_key, sharing wave_word_addr (zero extra Wave RAM). */
int os_editor_slice_to_keys(os_editor_ctx *ed, os_storage_ctx *st,
                            uint8_t sample_idx, uint8_t start_key,
                            uint8_t *out_group);

/* Non-destructive auto-trim silence + in-place peak normalize + DC removal. */
int os_editor_auto_trim(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t threshold);
int os_editor_normalize(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx);
int os_editor_undo(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx);

/* Compact fragmented Wave RAM across active loaded samples without rebooting. */
int os_editor_defrag_wave_ram(os_storage_ctx *st);

/* Save/Recall instant Performance setlist snapshot. */
void os_editor_save_setlist(os_editor_ctx *ed, uint8_t slot, const char *name, const os_engine_ctx *eng);
void os_editor_recall_setlist(const os_editor_ctx *ed, uint8_t slot, os_engine_ctx *eng);

/* S-760 Sample DSP Manipulation Suite (Manual Section 5) */
int os_editor_crossfade_loop(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t xfade_frames);
int os_editor_bit_reduce(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint8_t target_bits);
int os_editor_rate_convert(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint8_t factor);
int os_editor_time_stretch(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t percent);
int os_editor_compress(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t threshold, uint8_t ratio);
int os_editor_splice_cut(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint32_t start_f, uint32_t end_f);
int os_editor_splice_erase(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint32_t start_f, uint32_t end_f);
int os_editor_reverse(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx);
int os_editor_mix(os_editor_ctx *ed, os_storage_ctx *st, uint8_t dst_idx, uint8_t src_idx);

/* S-760 Mark/Jump Bookmarks (01..10) & Hidden Service Diagnostic Self-Test */
int os_editor_mark(os_editor_ctx *ed, uint8_t slot, uint8_t screen, uint16_t focus_idx, uint8_t part_idx);
int os_editor_jump(const os_editor_ctx *ed, uint8_t slot, uint8_t *screen, uint16_t *focus_idx, uint8_t *part_idx);
uint16_t os_editor_run_service_diag(os_editor_ctx *ed, const os_storage_ctx *st, const os_engine_ctx *eng);

#ifdef __cplusplus
}
#endif

#endif /* S760_OS_EDITOR_H */
