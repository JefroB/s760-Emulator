#include "os_storage.h"
#include <string.h>

#ifdef __clang__
static void os_storage_stop_audition(os_storage_ctx *st);
#endif

#define OS_IO_TICKS 30000U

static void copy_str(char *dst, unsigned cap, const char *src) {
    unsigned i = 0;
    if (!dst || !cap) return;
    if (src) {
        for (; i + 1U < cap && src[i]; ++i) dst[i] = src[i];
    }
    dst[i] = '\0';
}

static uint32_t be32(const uint8_t *p) {
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

static uint8_t dev_to_scsi_target(uint8_t dev) {
    if (dev <= OS_DEV_CD4) return dev; /* HD0=0, HD1=1, CD2=2, CD3=3, CD4=4 */
    return 0U;
}

_Alignas(2) uint16_t os_cd_scratch_words[1024]; /* 2048B CD-ROM sector cache & DSP scratch */

static uint8_t  s_io_fail_src = 0U; /* 1=SCSI, 2=WaveRAM */
static uint32_t s_io_fail_val = 0U; /* LBA for SCSI, words_written for WaveRAM */

static void fmt_u32_str(char *dst, uint32_t v) {
    char tmp[11];
    unsigned n = 0;
    if (v == 0U) { dst[0] = '0'; dst[1] = '\0'; return; }
    while (v > 0U && n < 10U) { tmp[n++] = (char)('0' + (v % 10U)); v /= 10U; }
    for (unsigned i = 0; i < n; ++i) dst[i] = tmp[n - 1U - i];
    dst[n] = '\0';
}

/* Unified 512-byte sector reader callback for Roland / Akai / FAT16 parsers. */
static int storage_read_sector512(void *context, uint32_t sector, uint8_t *out512) {
    os_storage_ctx *st = (os_storage_ctx *)context;
    if (!st || !st->media_open || !out512) return S760_INVALID;

    if (st->active_dev == OS_DEV_FDD) {
        return s760_floppy_block(st->media, 0U, (unsigned)sector, out512, OS_IO_TICKS);
    }
    uint8_t target = dev_to_scsi_target(st->active_dev);
    if (st->scsi_block_is_cd) {
        uint32_t cd_lba = sector >> 2;
        unsigned quarter = (unsigned)(sector & 3U);
        if (!st->cached_cd_valid || st->cached_cd_target != target || st->cached_cd_lba != cd_lba) {
            int err = st->bluescsi_active
                ? s760_scsi_browser_block(&st->scsi_browser, 0U, cd_lba,
                                          os_cd_scratch_words, 2048U, OS_IO_TICKS)
                : s760_scsi_block(st->media, 0U, target, cd_lba,
                                  os_cd_scratch_words, 2048U, OS_IO_TICKS);
            if (err != S760_OK) {
                st->cached_cd_valid = 0U;
                s_io_fail_src = 1U;
                s_io_fail_val = cd_lba;
                return err;
            }
            st->cached_cd_lba = cd_lba;
            st->cached_cd_target = target;
            st->cached_cd_valid = 1U;
        }
        memcpy(out512, ((const uint8_t *)os_cd_scratch_words) + quarter * 512U, 512U);
        return S760_OK;
    }
    if (st->bluescsi_active) {
        return s760_scsi_browser_sector512(&st->scsi_browser, sector, out512,
                                           os_cd_scratch_words, OS_IO_TICKS);
    }
    return s760_scsi_block(st->media, 0U, target, sector, out512, 512U, OS_IO_TICKS);
}

static int storage_write_sector512(void *context, uint32_t sector, const uint8_t *in512) {
    os_storage_ctx *st = (os_storage_ctx *)context;
    if (!st || !st->media_open || !in512) return S760_INVALID;
    if (st->scsi_block_is_cd) return S760_READ_ONLY;

    if (in512 != (const uint8_t *)st->sector512_words) {
        memcpy(st->sector512_words, in512, 512U);
    }
    if (st->active_dev == OS_DEV_FDD) {
        return s760_floppy_block(st->media, 1U, (unsigned)sector, st->sector512_words, OS_IO_TICKS);
    }
    if (st->bluescsi_active) {
        return s760_scsi_browser_block(&st->scsi_browser, 1U, sector,
                                       st->sector512_words, 512U, OS_IO_TICKS);
    }
    uint8_t target = dev_to_scsi_target(st->active_dev);
    return s760_scsi_block(st->media, 1U, target, sector, st->sector512_words, 512U, OS_IO_TICKS);
}

typedef struct {
    s760_media media;
    uint32_t wave_cursor;
    uint32_t words_left;
    uint32_t words_written;
    os_waveform_builder waveform;
    uint8_t cache_enabled;
    uint8_t cache_slot;
} wave_stream_ctx;

#if OS_WAVE_CACHE_BASE < (OS_WAVE_AUDITION_BASE + OS_WAVE_AUDITION_MAX) || OS_WAVE_NAME_END > OS_WAVE_USER_BASE
#error Waveform cache overlaps audition or user PCM
#endif

int os_storage_get_loaded_name(const os_storage_ctx *st, uint8_t idx, char out[17]) {
    uint16_t words[OS_WAVE_NAME_WORDS];
    if (!st || !out || idx >= OS_MAX_LOADED_SAMPLES) return S760_INVALID;
    int err = s760_wave_transfer(st->media, 0U,
        OS_WAVE_NAME_BASE + (uint32_t)st->name_slot[idx] * OS_WAVE_NAME_WORDS,
        words, sizeof(words), OS_IO_TICKS);
    if (err != S760_OK) { out[0] = '\0'; return err; }
    memcpy(out, words, 16U);
    out[16] = '\0';
    return S760_OK;
}

int os_storage_set_loaded_name(os_storage_ctx *st, uint8_t idx, const char *name) {
    uint16_t words[OS_WAVE_NAME_WORDS] = {0};
    if (!st || idx >= OS_MAX_LOADED_SAMPLES) return S760_INVALID;
    copy_str((char *)words, 17U, name);
    return s760_wave_transfer(st->media, 1U,
        OS_WAVE_NAME_BASE + (uint32_t)st->name_slot[idx] * OS_WAVE_NAME_WORDS,
        words, sizeof(words), OS_IO_TICKS);
}

static uint8_t free_waveform_slot(const os_storage_ctx *st) {
    uint32_t used = 0UL;
    for (uint8_t i = 0U; i < st->loaded_count; ++i) {
        if (OS_SOURCE_WAVE_CACHE_HAS(&st->loaded[i]))
            used |= 1UL << OS_SOURCE_WAVE_CACHE_SLOT(&st->loaded[i]);
    }
    for (uint8_t slot = 0U; slot < OS_WAVE_CACHE_SLOTS; ++slot) {
        if (!(used & (1UL << slot))) return slot;
    }
    return OS_WAVE_CACHE_SLOTS;
}

static void wave_stream_init(wave_stream_ctx *w, os_storage_ctx *st,
                             uint32_t dest, uint32_t max_words, uint32_t expected,
                             uint8_t cache_slot);

static void emit_waveform_cache(void *context, uint16_t first,
                                const uint16_t *pairs, uint8_t count) {
    wave_stream_ctx *w = (wave_stream_ctx *)context;
    if (!w->cache_enabled) return;
    uint32_t addr = OS_WAVE_CACHE_BASE +
        (uint32_t)w->cache_slot * OS_WAVE_CACHE_WORDS + first;
    for (uint8_t offset = 0U; offset < count; offset += 4U) {
        uint8_t take = (uint8_t)(count - offset);
        if (take > 4U) take = 4U;
        if (s760_wave_transfer(w->media, 1U, addr + offset,
                               (void *)(pairs + offset), (unsigned)take * 2U,
                               OS_IO_TICKS) != S760_OK) {
            w->cache_enabled = 0U;
            return;
        }
    }
}

static void wave_stream_init(wave_stream_ctx *w, os_storage_ctx *st,
                             uint32_t dest, uint32_t max_words, uint32_t expected,
                             uint8_t cache_slot) {
    memset(w, 0, sizeof(*w));
    w->media = st->media;
    w->wave_cursor = dest;
    w->words_left = max_words;
    w->cache_enabled = cache_slot < OS_WAVE_CACHE_SLOTS;
    w->cache_slot = cache_slot;
    if (w->cache_enabled) os_waveform_begin(&w->waveform, expected,
                                           emit_waveform_cache, w);
}

static int pcm_to_wave_sink(void *context, const int16_t *samples, uint16_t count) {
    wave_stream_ctx *w = (wave_stream_ctx *)context;
    if (!count) return S760_OK;
    if ((uint32_t)count > w->words_left) return S760_CAPACITY;
    uint16_t done = 0U;
    while (done < count) {
        uint16_t take = (uint16_t)(count - done);
        if (take > 4U) take = 4U;
        int err = s760_wave_transfer(w->media, 1U, w->wave_cursor,
                                     (void *)(samples + done), (unsigned)(take * 2U), OS_IO_TICKS);
        if (err != S760_OK) {
            s_io_fail_src = 2U;
            s_io_fail_val = w->words_written;
            return err;
        }
        w->wave_cursor += take;
        w->words_left -= take;
        w->words_written += take;
        done = (uint16_t)(done + take);
    }
    if (w->cache_enabled) os_waveform_feed(&w->waveform, samples, count);
    return S760_OK;
}

static int roland_pcm_to_wave_sink(void *context, const uint8_t *sector512,
                                   uint32_t sector_index) {
    (void)sector_index;
    wave_stream_ctx *w = (wave_stream_ctx *)context;
    if (!w->words_left) return S760_OK;
    uint16_t count = (w->words_left < 256UL) ? (uint16_t)w->words_left : 256U;
    return pcm_to_wave_sink(context, (const int16_t *)sector512, count);
}

static int read_item_at(os_storage_ctx *st, uint16_t idx, os_browse_item *out) {
    if (!st || !out || idx >= st->item_count) return S760_INVALID;
    memset(out, 0, sizeof(*out));

    if (st->browse_level == OS_BROWSE_IMAGES && st->bluescsi_active) {
        s760_scsi_image_entry e;
        int err = s760_scsi_browser_entry(&st->scsi_browser, idx, &e);
        if (err != S760_OK) return err;
        copy_str(out->name, sizeof(out->name), e.name);
        copy_str(out->tag, sizeof(out->tag), "IMG");
        out->index = idx;
        out->size_info = e.size_low;
        return S760_OK;
    }

    if (st->browse_level == OS_BROWSE_VOLUMES && st->mounted_fs == OS_FS_AKAI) {
        s760_akai_volume vol;
        int err = s760_akai_read_volume(&st->akai_fs, idx, &vol);
        if (err != S760_OK) return err;
        copy_str(out->name, sizeof(out->name), vol.name);
        copy_str(out->tag, sizeof(out->tag), "VOL");
        out->index = idx;
        out->size_info = vol.type;
        return S760_OK;
    }

    if (st->mounted_fs == OS_FS_ROLAND) {
        if (st->roland_fs.sample_count > 1U && idx == st->roland_fs.sample_count) {
            copy_str(out->name, sizeof(out->name), "[LOAD ALL VOLUME]");
            copy_str(out->tag, sizeof(out->tag), "VOL");
            out->index = idx;
            out->size_info = st->roland_fs.sample_count;
            return S760_OK;
        }
        s760_roland_sample_info info;
        int err = s760_roland_read_sample(&st->roland_fs, idx, &info);
        if (err != S760_OK) return err;
        copy_str(out->name, sizeof(out->name), info.name);
        copy_str(out->tag, sizeof(out->tag), "ROL");
        out->index = idx;
        out->size_info = (uint32_t)info.cluster_count * S760_ROLAND_CLUSTER_BYTES;
        return S760_OK;
    }

    if (st->mounted_fs == OS_FS_AKAI) {
        s760_akai_entry ent;
        int err = s760_akai_read_entry(&st->akai_fs, &st->akai_vol, idx, &ent);
        if (err != S760_OK) return err;
        copy_str(out->name, sizeof(out->name), ent.name);
        copy_str(out->tag, sizeof(out->tag), (ent.type == 's' || ent.type == 'S') ? "AKA" : "PRG");
        out->index = idx;
        out->size_info = ent.size_bytes;
        return S760_OK;
    }

    if (st->mounted_fs == OS_FS_FAT16) {
        os_fat16_file f;
        int err = os_fat16_read_wav_entry(&st->fat_fs, idx, &f);
        if (err != S760_OK) return err;
        copy_str(out->name, sizeof(out->name), f.name);
        copy_str(out->tag, sizeof(out->tag), "WAV");
        out->index = idx;
        out->size_info = f.file_size;
        return S760_OK;
    }

    return S760_NOT_READY;
}

void os_storage_load_window(os_storage_ctx *st, uint16_t start_idx) {
    if (!st) return;
    st->window_start = start_idx;
    st->window_count = 0;
    for (uint8_t row = 0; row < 6U && (start_idx + row) < st->item_count; ++row) {
        uint16_t idx = (uint16_t)(start_idx + row);
        if (read_item_at(st, idx, &st->window_items[row]) == S760_OK) {
            st->window_count++;
        } else if (st->mounted_fs == OS_FS_ROLAND) {
            /* Tombstoned/deleted Roland sample slot: show placeholder instead of hiding all later samples */
            os_browse_item *it = &st->window_items[row];
            memset(it, 0, sizeof(*it));
            copy_str(it->name, sizeof(it->name), "[DELETED]");
            copy_str(it->tag, sizeof(it->tag), "---");
            it->index = idx;
            st->window_count++;
        } else {
            break;
        }
    }
}

static uint16_t count_akai_vol_entries(os_storage_ctx *st) {
    uint16_t count = 0;
    for (uint16_t i = 0; i < 128U; ++i) {
        s760_akai_entry ent;
        if (s760_akai_read_entry(&st->akai_fs, &st->akai_vol, i, &ent) != S760_OK) break;
        count++;
    }
    return count;
}

static int mount_current_volume(os_storage_ctx *st) {
    st->mounted_fs = OS_FS_NONE;
    st->item_count = 0;
    st->window_count = 0;
    uint8_t *scratch = (uint8_t *)st->sector512_words;

    /* 1. Try canonical Roland S-760 / S-770 filesystem (100% OS 2.24 compatible) */
    if (s760_roland_open(&st->roland_fs, storage_read_sector512, st,
                         st->total_sectors, scratch) == S760_OK) {
        st->mounted_fs = OS_FS_ROLAND;
        st->browse_level = OS_BROWSE_ENTRIES;
        st->item_count = (st->roland_fs.sample_count > 1U)
                       ? (uint16_t)(st->roland_fs.sample_count + 1U)
                       : st->roland_fs.sample_count;
        os_storage_load_window(st, 0U);
        copy_str(st->summary, sizeof(st->summary), "Roland S-760 Volume");
        return S760_OK;
    }

    /* 2. Try Akai S1000 / S3000 partition (supports multi-volume ISOs!) */
    if (s760_akai_open(&st->akai_fs, storage_read_sector512, st,
                       st->total_sectors, 0U, scratch) == S760_OK &&
        st->akai_fs.volume_count > 0U) {
        st->mounted_fs = OS_FS_AKAI;
        if (st->akai_fs.volume_count > 1U) {
            st->browse_level = OS_BROWSE_VOLUMES;
            st->item_count = st->akai_fs.volume_count;
            os_storage_load_window(st, 0U);
            copy_str(st->summary, sizeof(st->summary), "Akai ISO: Select Volume");
            return S760_OK;
        }
        if (s760_akai_read_volume(&st->akai_fs, 0U, &st->akai_vol) == S760_OK) {
            st->browse_level = OS_BROWSE_ENTRIES;
            st->akai_entry_count = count_akai_vol_entries(st);
            st->item_count = st->akai_entry_count;
            os_storage_load_window(st, 0U);
            copy_str(st->summary, sizeof(st->summary), "Akai S1000/S3000 Volume");
            return S760_OK;
        }
    }

    /* 3. Try FAT16 .WAV volume */
    if (os_fat16_open(&st->fat_fs, storage_read_sector512, st,
                      st->total_sectors, scratch) == S760_OK) {
        st->mounted_fs = OS_FS_FAT16;
        st->browse_level = OS_BROWSE_ENTRIES;
        st->item_count = st->fat_fs.wav_count;
        os_storage_load_window(st, 0U);
        copy_str(st->summary, sizeof(st->summary), "FAT16 WAV Collection");
        return S760_OK;
    }

    copy_str(st->summary, sizeof(st->summary), "No Roland/Akai/WAV FS detected");
    return S760_NOT_READY;
}

os_storage_ctx g_storage;

/* BlueSCSI Toolbox directory rows (100 x 40 B). Kept out of g_storage and
 * placed at a fixed near address by os/build_os.py, so the large struct still
 * fits a free near-data span and the buffer never crosses a 16 KB window. */
_Alignas(2) uint16_t os_scsi_rows_words[OS_MAX_BROWSE_IMAGES * 20U];

int os_storage_init(os_storage_ctx *st, uint32_t wave_words) {
    if (!st) return S760_INVALID;
    memset(st, 0, sizeof(*st));
    for (uint8_t i = 0U; i < OS_MAX_LOADED_SAMPLES; ++i) st->name_slot[i] = i;
    st->next_wave_word = OS_WAVE_USER_BASE;
    st->floppy_spt = 18U;
    st->write_protect = 1U; /* Safe default: require explicit unlock before format/delete/save */
    st->wave_words_cap = wave_words ? wave_words : OS_WAVE_MAX_WORDS;
    int err = s760_media_open(18U, st->wave_words_cap, &st->media);
    if (err != S760_OK) {
        copy_str(st->summary, sizeof(st->summary), "Media open failed");
        return err;
    }
    st->media_open = 1;
    copy_str(st->summary, sizeof(st->summary), "Storage ready");
    return S760_OK;
}

#ifdef __clang__
static
#endif
void os_storage_close(os_storage_ctx *st) {
    if (!st || !st->media_open) return;
    os_storage_stop_audition(st);
    (void)s760_media_close(st->media);
    st->media_open = 0;
}

int os_storage_select_device(os_storage_ctx *st, uint8_t dev_slot) {
    if (!st || !st->media_open || dev_slot >= OS_DEV_COUNT) return S760_INVALID;
    os_storage_stop_audition(st);
    st->active_dev = dev_slot;
    st->bluescsi_active = 0;
    st->cached_cd_valid = 0;
    st->scsi_block_is_cd = (dev_slot >= OS_DEV_CD2 && dev_slot <= OS_DEV_CD4) ? 1U : 0U;
    st->browse_level = OS_BROWSE_ENTRIES;
    st->mounted_fs = OS_FS_NONE;
    st->item_count = 0;
    st->window_count = 0;

    if (dev_slot == OS_DEV_FDD) {
        /* Auto-detect 1.44MB HD (spt=18, 500kbps) vs 720KB DD (spt=9, 250kbps) on Gotek/FDD */
        uint8_t cur_spt = st->floppy_spt ? st->floppy_spt : 18U;
        if (s760_floppy_block(st->media, 0U, 0U, st->sector512_words, OS_IO_TICKS) != S760_OK) {
            uint8_t alt_spt = (cur_spt == 18U) ? 9U : 18U;
            (void)s760_media_close(st->media);
            if (s760_media_open(alt_spt, st->wave_words_cap ? st->wave_words_cap : OS_WAVE_MAX_WORDS, &st->media) == S760_OK) {
                st->floppy_spt = alt_spt;
                cur_spt = alt_spt;
                (void)s760_floppy_block(st->media, 0U, 0U, st->sector512_words, OS_IO_TICKS);
            } else {
                int rerr = s760_media_open(cur_spt, st->wave_words_cap ? st->wave_words_cap : OS_WAVE_MAX_WORDS, &st->media);
                if (rerr != S760_OK) {
                    st->media_open = 0U;
                    copy_str(st->summary, sizeof(st->summary), "FDD reopen failed");
                    return rerr;
                }
            }
        }
        st->total_sectors = (cur_spt == 9U) ? 1440U : 2880U;
        return mount_current_volume(st);
    }

    /* Probe BlueSCSI Toolbox folder (up to 100 .iso / .img files per target!) */
    uint8_t target = dev_to_scsi_target(dev_slot);
    _Alignas(2) s760_scsi_collection col;
    memset(&col, 0, sizeof(col));
    col.target = target;
    col.kind = st->scsi_block_is_cd ? 5U : 0U;
    col.directory[0] = st->scsi_block_is_cd ? 'C' : 'H';
    col.directory[1] = 'D';
    col.directory[2] = (char)('0' + target);
    col.directory[3] = '0';
    col.directory[4] = '\0';

    int br_err = s760_scsi_browser_refresh(&st->scsi_browser, st->media, &col,
                                           os_scsi_rows_words, OS_MAX_BROWSE_IMAGES, OS_IO_TICKS);
    if (br_err == S760_OK && st->scsi_browser.count > 0U) {
        st->bluescsi_active = 1;
        st->browse_level = OS_BROWSE_IMAGES;
        st->item_count = (uint16_t)st->scsi_browser.count;
        os_storage_load_window(st, 0U);
        copy_str(st->summary, sizeof(st->summary), "BlueSCSI Folder: Select Image");
        return S760_OK;
    }
    if (br_err == S760_NO_DEVICE) {
        copy_str(st->summary, sizeof(st->summary), "SCSI target not present");
        return br_err;
    }

    /* Fallback: standard SCSI INQUIRY + READ CAPACITY(10) direct mount */
    uint16_t inq_words[18];
    uint16_t cap_words[4];
    int err = s760_scsi_info(st->media, target, inq_words, cap_words, OS_IO_TICKS);
    if (err != S760_OK) {
        copy_str(st->summary, sizeof(st->summary), "SCSI target not ready");
        return err;
    }
    const uint8_t *cap = (const uint8_t *)cap_words;
    uint32_t last_lba = be32(cap);
    uint32_t blk_len = be32(cap + 4);
    st->scsi_block_is_cd = (blk_len == 2048U) ? 1U : 0U;
    if (last_lba == 0xFFFFFFFFUL || (st->scsi_block_is_cd && last_lba >= 0x3FFFFFFFUL)) {
        st->total_sectors = 0UL;
        copy_str(st->summary, sizeof(st->summary), "Invalid SCSI capacity");
        return S760_INVALID;
    }
    st->total_sectors = st->scsi_block_is_cd ? ((last_lba + 1UL) * 4UL) : (last_lba + 1UL);
    return mount_current_volume(st);
}

static int load_entry_to_wave(os_storage_ctx *st, uint16_t item_idx, uint32_t dest_wave,
                              uint32_t max_words, os_loaded_sample *meta_out, char name_out[17]) {
    if (!st || item_idx >= st->item_count) return S760_INVALID;
    os_browse_item it;
    int err = read_item_at(st, item_idx, &it);
    if (err != S760_OK) return err;

    os_loaded_sample meta;
    memset(&meta, 0, sizeof(meta));
    if (name_out) copy_str(name_out, 17U, it.name);
    meta.wave_word_addr = dest_wave;
    meta.low_key = 0U;
    meta.high_key = 127U;
    meta.zone_group = 0U;
    meta.source_fs = st->mounted_fs;
    meta.in_use = 1;
    uint8_t cache_slot = (dest_wave >= OS_WAVE_USER_BASE)
        ? free_waveform_slot(st) : OS_WAVE_CACHE_SLOTS;
    uint8_t cache_complete = 0U;
    uint16_t cache_peak = 0U;

    if (st->mounted_fs == OS_FS_ROLAND) {
        s760_roland_sample_info r;
        err = s760_roland_read_sample(&st->roland_fs, item_idx, &r);
        if (err != S760_OK) return err;
        uint32_t expected = (uint32_t)r.cluster_count * S760_ROLAND_CLUSTER_SECTORS * 256UL;
        if (expected > max_words) expected = max_words;
        wave_stream_ctx w;
        wave_stream_init(&w, st, dest_wave, max_words, expected, cache_slot);
        err = s760_roland_stream_sample(&st->roland_fs, &r,
                                        roland_pcm_to_wave_sink, &w, 0);
        if (err != S760_OK) return err;
        if (w.cache_enabled) os_waveform_finish(&w.waveform);
        meta.frame_count = w.words_written;
        if (w.cache_enabled && w.waveform.position == meta.frame_count &&
            w.waveform.total == meta.frame_count) {
            cache_complete = 1U;
            cache_peak = w.waveform.peak_abs;
        }
        meta.loop_start = r.loop_start_frame;
        meta.loop_end = r.loop_end_frame;
        meta.loop_mode = r.loop_mode;
        meta.root_key = r.root_key;
        meta.sample_rate_hz = r.sample_rate_hz;
    } else if (st->mounted_fs == OS_FS_AKAI) {
        s760_akai_entry ent;
        s760_akai_sample as;
        err = s760_akai_read_entry(&st->akai_fs, &st->akai_vol, item_idx, &ent);
        if (err != S760_OK) return err;
        if (ent.type != 's' && ent.type != 'S') return S760_UNSUPPORTED;
        err = s760_akai_read_sample(&st->akai_fs, &ent, &as);
        if (err != S760_OK) return err;
        wave_stream_ctx w;
        wave_stream_init(&w, st, dest_wave, max_words, as.sample_count, cache_slot);
        uint32_t streamed = 0;
        err = s760_akai_stream_sample_pcm(&st->akai_fs, &as, pcm_to_wave_sink, &w, &streamed);
        if (err != S760_OK) return err;
        if (w.cache_enabled) os_waveform_finish(&w.waveform);
        meta.frame_count = w.words_written;
        if (w.cache_enabled && w.waveform.position == meta.frame_count &&
            w.waveform.total == meta.frame_count) {
            cache_complete = 1U;
            cache_peak = w.waveform.peak_abs;
        }
        meta.loop_end = as.loop_end;
        meta.loop_start = (as.loop_end > as.loop_length) ? (as.loop_end - as.loop_length) : 0U;
        meta.loop_mode = (as.playback_type <= 1U) ? 0U : 2U;
        meta.root_key = as.root_key;
        meta.sample_rate_hz = as.sample_rate_hz;
    } else if (st->mounted_fs == OS_FS_FAT16) {
        os_fat16_file f;
        os_wav_info wi;
        err = os_fat16_read_wav_entry(&st->fat_fs, item_idx, &f);
        if (err != S760_OK) return err;
        err = os_wav_inspect(&st->fat_fs, &f, &wi);
        if (err != S760_OK) return err;
        wave_stream_ctx w;
        wave_stream_init(&w, st, dest_wave, max_words, wi.frame_count, cache_slot);
        uint32_t streamed = 0;
        err = os_wav_stream_pcm(&st->fat_fs, &f, &wi, pcm_to_wave_sink, &w, &streamed);
        if (err != S760_OK) return err;
        if (w.cache_enabled) os_waveform_finish(&w.waveform);
        meta.frame_count = w.words_written;
        if (w.cache_enabled && w.waveform.position == meta.frame_count &&
            w.waveform.total == meta.frame_count) {
            cache_complete = 1U;
            cache_peak = w.waveform.peak_abs;
        }
        meta.loop_start = wi.loop_start;
        meta.loop_end = wi.loop_end;
        meta.loop_mode = wi.loop_mode;
        meta.root_key = wi.root_key;
        meta.sample_rate_hz = wi.sample_rate_hz;
    } else {
        return S760_NOT_READY;
    }

    /* Clamp loop points against actual loaded frame_count unconditionally (ON-1) */
    if (meta.loop_end > meta.frame_count) meta.loop_end = meta.frame_count;
    if (meta.loop_start >= meta.frame_count) meta.loop_start = 0U;
    if (meta.loop_mode == 0U && (meta.loop_end <= meta.loop_start || meta.frame_count == 0U)) {
        meta.loop_mode = 2U;
        meta.loop_start = 0U;
        meta.loop_end = 0U;
    }

    if (cache_complete && meta.frame_count > 0U) {
        uint32_t peak_addr = OS_WAVE_CACHE_BASE +
            (uint32_t)cache_slot * OS_WAVE_CACHE_WORDS + OS_WAVE_COLS;
        if (s760_wave_transfer(st->media, 1U, peak_addr,
                               &cache_peak, 2U, OS_IO_TICKS) == S760_OK) {
            meta.source_fs = (uint8_t)((meta.source_fs & OS_SOURCE_FS_MASK) |
                OS_SOURCE_WAVE_CACHE_VALID | (cache_slot << 2));
        }
    }

    if (meta_out) *meta_out = meta;
    return S760_OK;
}

static uint8_t alloc_zone_group_id(const os_storage_ctx *st) {
    for (uint8_t gid = 1U; gid < 255U; ++gid) {
        uint8_t used = 0U;
        for (uint8_t i = 0U; i < st->loaded_count; ++i) {
            if (st->loaded[i].in_use && st->loaded[i].zone_group == gid) { used = 1U; break; }
        }
        if (!used) return gid;
    }
    return (uint8_t)(st->loaded_count + 1U);
}

int os_storage_open_item(os_storage_ctx *st, uint16_t item_idx) {
    if (!st || item_idx >= st->item_count) return S760_INVALID;

    /* 1. Mounting a BlueSCSI .iso or .img from a folder of up to 100 images */
    if (st->browse_level == OS_BROWSE_IMAGES && st->bluescsi_active) {
        s760_scsi_image_entry ient;
        uint32_t img_sectors = 0UL;
        if (s760_scsi_browser_entry(&st->scsi_browser, item_idx, &ient) == S760_OK) {
            if (ient.size_high != 0U) {
                img_sectors = (ient.size_high >= 512U) ? 0xFFFFFFFFUL
                    : (((uint32_t)ient.size_high << 23) | (ient.size_low >> 9));
            } else {
                img_sectors = ient.size_low >> 9;
            }
        }
        int err = s760_scsi_browser_select(&st->scsi_browser, item_idx, OS_IO_TICKS);
        if (err != S760_OK) {
            copy_str(st->summary, sizeof(st->summary), "BlueSCSI image mount failed");
            return err;
        }
        st->cached_cd_valid = 0U;
        if (img_sectors == 0UL) {
            uint16_t inq_words[18];
            uint16_t cap_words[4];
            if (s760_scsi_info(st->media, st->scsi_browser.collection.target, inq_words, cap_words, OS_IO_TICKS) == S760_OK) {
                const uint8_t *cap = (const uint8_t *)cap_words;
                uint32_t last = ((uint32_t)cap[0] << 24) | ((uint32_t)cap[1] << 16)
                              | ((uint32_t)cap[2] << 8) | (uint32_t)cap[3];
                uint32_t blk_len = ((uint32_t)cap[4] << 24) | ((uint32_t)cap[5] << 16)
                                 | ((uint32_t)cap[6] << 8) | (uint32_t)cap[7];
                uint32_t raw_blks = (last < 0xFFFFFFFFUL) ? (last + 1UL) : 0xFFFFFFFFUL;
                img_sectors = (blk_len == 2048UL)
                    ? ((raw_blks > 0x3FFFFFFFUL) ? 0xFFFFFFFFUL : (raw_blks * 4UL))
                    : raw_blks;
            }
        }
        st->total_sectors = img_sectors ? img_sectors : 1048576UL;
        return mount_current_volume(st);
    }

    /* 2. Entering an Akai S1000/S3000 volume inside an ISO */
    if (st->browse_level == OS_BROWSE_VOLUMES && st->mounted_fs == OS_FS_AKAI) {
        int err = s760_akai_read_volume(&st->akai_fs, item_idx, &st->akai_vol);
        if (err != S760_OK) return err;
        st->browse_level = OS_BROWSE_ENTRIES;
        st->akai_entry_count = count_akai_vol_entries(st);
        st->item_count = st->akai_entry_count;
        os_storage_load_window(st, 0U);
        copy_str(st->summary, sizeof(st->summary), st->akai_vol.name);
        return S760_OK;
    }

    /* 3a. Akai S1000/S3000 Program ('p'/'P'): load all keygroups + referenced samples! */
    if (st->mounted_fs == OS_FS_AKAI) {
        s760_akai_entry pent;
        if (s760_akai_read_entry(&st->akai_fs, &st->akai_vol, item_idx, &pent) == S760_OK &&
            (pent.type == 'p' || pent.type == 'P')) {
            s760_akai_program prg;
            int perr = s760_akai_read_program(&st->akai_fs, &pent, &prg);
            if (perr != S760_OK) {
                copy_str(st->summary, sizeof(st->summary), "Akai PRG header error");
                return perr;
            }
            uint8_t loaded_kgs = 0U;
            uint8_t group_id = alloc_zone_group_id(st);
            for (uint8_t k = 0; k < prg.num_keygroups && st->loaded_count < OS_MAX_LOADED_SAMPLES; ++k) {
                s760_akai_keygroup kg;
                if (s760_akai_read_keygroup(&st->akai_fs, &prg, k, &kg) != S760_OK) continue;
                if (!kg.zone1_sample[0]) continue;
                /* Find sample entry in current Akai volume matching kg.zone1_sample */
                for (uint16_t ei = 0; ei < st->akai_entry_count; ++ei) {
                    s760_akai_entry se;
                    if (s760_akai_read_entry(&st->akai_fs, &st->akai_vol, ei, &se) != S760_OK) break;
                    if ((se.type == 's' || se.type == 'S') && strcmp(se.name, kg.zone1_sample) == 0) {
                        uint32_t cap = st->wave_words_cap ? st->wave_words_cap : OS_WAVE_MAX_WORDS;
                        uint32_t avail = (cap > st->next_wave_word) ? (cap - st->next_wave_word) : 0U;
                        os_loaded_sample ls;
                        char name[17];
                        if (load_entry_to_wave(st, ei, st->next_wave_word, avail, &ls, name) == S760_OK &&
                            os_storage_set_loaded_name(st, st->loaded_count, name) == S760_OK) {
                            ls.low_key = kg.low_key;
                            ls.high_key = kg.high_key ? kg.high_key : 127U;
                            ls.zone_group = group_id;
                            st->loaded[st->loaded_count++] = ls;
                            st->next_wave_word += (ls.frame_count + 255U) & ~255UL;
                            loaded_kgs++;
                        }
                        break;
                    }
                }
            }
            if (loaded_kgs > 0U) {
                copy_str(st->summary, sizeof(st->summary), "Loaded Akai PRG multisample");
                return S760_OK;
            }
            copy_str(st->summary, sizeof(st->summary), "Akai PRG: no samples found");
            return S760_NOT_READY;
        }
    }

    /* 2b. Roland Volume multisample batch load ([LOAD ALL VOLUME] sentinel item) */
    if (st->mounted_fs == OS_FS_ROLAND && st->roland_fs.sample_count > 1U &&
        item_idx == st->roland_fs.sample_count) {
        uint8_t base_slot = st->loaded_count;
        uint8_t grp = alloc_zone_group_id(st);
        uint8_t loaded_n = 0U;
        uint32_t cap = st->wave_words_cap ? st->wave_words_cap : OS_WAVE_MAX_WORDS;
        for (uint16_t si = 0; si < st->roland_fs.sample_count && st->loaded_count < OS_MAX_LOADED_SAMPLES; ++si) {
            uint32_t avail = (cap > st->next_wave_word) ? (cap - st->next_wave_word) : 0U;
            os_loaded_sample ls;
            char name[17];
            if (load_entry_to_wave(st, si, st->next_wave_word, avail, &ls, name) == S760_OK &&
                os_storage_set_loaded_name(st, st->loaded_count, name) == S760_OK) {
                ls.zone_group = grp;
                st->loaded[st->loaded_count++] = ls;
                st->next_wave_word += (ls.frame_count + 255U) & ~255UL;
                loaded_n++;
            }
        }
        if (loaded_n > 0U) {
            /* Backwards-compatible Roland Patch key_to_partial[88] split import (MIDI 21..108) */
            uint8_t used_patch_map = 0U;
            if (st->roland_fs.patch_count > 0U) {
                s760_roland_patch_info patch_info;
                if (s760_roland_read_patch(&st->roland_fs, 0U, &patch_info) == S760_OK) {
                    uint8_t lo_arr[OS_MAX_LOADED_SAMPLES];
                    uint8_t hi_arr[OS_MAX_LOADED_SAMPLES];
                    for (uint8_t i = 0; i < loaded_n; ++i) { lo_arr[i] = 127U; hi_arr[i] = 0U; }
                    for (uint8_t k = 0; k < 88U; ++k) {
                        uint8_t pidx = patch_info.key_to_partial[k];
                        if (pidx < loaded_n) {
                            uint8_t note = (uint8_t)(21U + k);
                            if (note < lo_arr[pidx]) lo_arr[pidx] = note;
                            if (note > hi_arr[pidx]) hi_arr[pidx] = note;
                            used_patch_map = 1U;
                        }
                    }
                    if (used_patch_map) {
                        for (uint8_t i = 0; i < loaded_n; ++i) {
                            uint8_t idx_i = (uint8_t)(base_slot + i);
                            if (lo_arr[i] <= hi_arr[i]) {
                                st->loaded[idx_i].low_key = lo_arr[i];
                                st->loaded[idx_i].high_key = hi_arr[i];
                            }
                        }
                    }
                }
            }
            /* Fallback: compute midpoint keyboard split zones from each sample's root_key */
            if (!used_patch_map) {
                for (uint8_t i = 0; i < loaded_n; ++i) {
                    uint8_t idx_i = (uint8_t)(base_slot + i);
                    uint8_t rk = st->loaded[idx_i].root_key ? st->loaded[idx_i].root_key : 60U;
                    uint8_t lo = 0U, hi = 127U;
                    for (uint8_t j = 0; j < loaded_n; ++j) {
                        if (j == i) continue;
                        uint8_t rj = st->loaded[base_slot + j].root_key ? st->loaded[base_slot + j].root_key : 60U;
                        if (rj < rk) {
                            uint8_t mid = (uint8_t)(((uint16_t)rj + (uint16_t)rk + 1U) >> 1);
                            if (mid > lo) lo = mid;
                        } else if (rj > rk) {
                            uint8_t mid = (uint8_t)(((uint16_t)rk + (uint16_t)rj) >> 1);
                            if (mid < hi) hi = mid;
                        }
                    }
                    st->loaded[idx_i].low_key = lo;
                    st->loaded[idx_i].high_key = hi;
                }
            }
            /* Parse on-disk Roland Partial TVF/Tune parameters if present */
            st->roland_patch_valid = 0U;
            if (st->roland_fs.partial_count > 0U) {
                s760_roland_partial_info pi;
                if (s760_roland_read_partial(&st->roland_fs, 0U, &pi) == S760_OK) {
                    st->roland_patch_valid = 1U;
                    st->roland_coarse_tune = pi.coarse_tune;
                    st->roland_tvf_mode    = pi.tvf_mode;
                    st->roland_tvf_cutoff  = pi.tvf_cutoff;
                    st->roland_tvf_reso    = pi.tvf_resonance;
                    int env_d = (int)pi.tvf_env_depth - 64;
                    st->roland_tvf_env     = (int8_t)(env_d < -63 ? -63 : (env_d > 63 ? 63 : env_d));
                }
            }
            copy_str(st->summary, sizeof(st->summary), "Loaded Roland Vol multisample");
            return S760_OK;
        }
        copy_str(st->summary, sizeof(st->summary), "Roland Vol load failed");
        return S760_NOT_READY;
    }

    /* 3. Non-destructive Append/Merge sample load into Wave RAM */
    if (st->loaded_count >= OS_MAX_LOADED_SAMPLES) {
        copy_str(st->summary, sizeof(st->summary), "Workspace sample slots full");
        return S760_CAPACITY;
    }
    os_loaded_sample loaded;
    char name[17];
    uint32_t cap = st->wave_words_cap ? st->wave_words_cap : OS_WAVE_MAX_WORDS;
    uint32_t avail = (cap > st->next_wave_word) ? (cap - st->next_wave_word) : 0U;
    s_io_fail_src = 0U;
    s_io_fail_val = 0U;
    int err = load_entry_to_wave(st, item_idx, st->next_wave_word, avail, &loaded, name);
    if (err == S760_OK) err = os_storage_set_loaded_name(st, st->loaded_count, name);
    if (err != S760_OK) {
        st->last_io_err = (int16_t)err;
        if (err == S760_CAPACITY) copy_str(st->summary, sizeof(st->summary), "Append fail: Wave RAM full");
        else if (err == S760_TIMEOUT) {
            char num[12];
            fmt_u32_str(num, s_io_fail_val);
            const char *pfx = (s_io_fail_src == 2U) ? "Wave TMO W=" : "SCSI TMO L=";
            unsigned k = 0;
            for (; pfx[k] && k < 15U; ++k) st->summary[k] = pfx[k];
            for (unsigned j = 0; num[j] && k + 1U < sizeof(st->summary); ++j) st->summary[k++] = num[j];
            st->summary[k] = '\0';
        }
        else if (err == S760_IO) copy_str(st->summary, sizeof(st->summary), "Append fail: Read/FAT err");
        else if (err == S760_UNSUPPORTED) copy_str(st->summary, sizeof(st->summary), "Akai PRG: select AKA sample");
        else copy_str(st->summary, sizeof(st->summary), "Sample append failed");
        return err;
    }
    st->loaded[st->loaded_count++] = loaded;
    st->next_wave_word += (loaded.frame_count + 255U) & ~255UL;
    copy_str(st->summary, sizeof(st->summary), "Appended sample to Wave RAM");
    return S760_OK;
}

int os_storage_back(os_storage_ctx *st) {
    if (!st) return S760_INVALID;
    os_storage_stop_audition(st);
    if (st->browse_level == OS_BROWSE_ENTRIES &&
        st->mounted_fs == OS_FS_AKAI && st->akai_fs.volume_count > 1U) {
        st->browse_level = OS_BROWSE_VOLUMES;
        st->item_count = st->akai_fs.volume_count;
        os_storage_load_window(st, 0U);
        copy_str(st->summary, sizeof(st->summary), "Akai ISO: Select Volume");
        return S760_OK;
    }
    if (st->browse_level != OS_BROWSE_IMAGES && st->bluescsi_active) {
        return os_storage_select_device(st, st->active_dev);
    }
    return S760_OK;
}

int os_storage_audition_item(os_storage_ctx *st, uint16_t item_idx) {
    if (!st || st->browse_level != OS_BROWSE_ENTRIES || item_idx >= st->item_count) {
        return S760_INVALID;
    }
    os_storage_stop_audition(st);
    os_loaded_sample meta;
    char audition_name[17];
    int err = load_entry_to_wave(st, item_idx, OS_WAVE_AUDITION_BASE, OS_WAVE_AUDITION_MAX, &meta, audition_name);
    if (err != S760_OK || meta.frame_count == 0U) {
        copy_str(st->summary, sizeof(st->summary), "Audition load failed");
        return err ? err : S760_INVALID;
    }
    unsigned play_frames = (meta.frame_count > 2048U) ? 2048U : (unsigned)meta.frame_count;
    err = s760_audio_play(st->media, OS_WAVE_AUDITION_BASE,
                          OS_WAVE_AUDITION_BASE + 2048UL, play_frames);
    if (err != S760_OK) {
        copy_str(st->summary, sizeof(st->summary), "Audio play failed");
        return err;
    }
    st->audition_active = 1;
    copy_str(st->summary, sizeof(st->summary), "Auditioning from scratch slot");
    return S760_OK;
}

#ifdef __clang__
static
#endif
void os_storage_stop_audition(os_storage_ctx *st) {
    if (!st || !st->audition_active) return;
    (void)s760_audio_stop(st->media);
    st->audition_active = 0;
}

typedef struct {
    s760_media media;
    uint32_t base_word;
    uint32_t total_words;
} wave_read_src_ctx;

static int wave_pcm_source(void *context, uint32_t sector_index, uint8_t *out512) {
    wave_read_src_ctx *w = (wave_read_src_ctx *)context;
    uint32_t word_off = sector_index * 256U;
    if (word_off >= w->total_words) {
        memset(out512, 0, 512U);
        return S760_OK;
    }
    uint32_t take = w->total_words - word_off;
    if (take > 256U) take = 256U;
    if (take < 256U) memset(out512, 0, 512U);
    return s760_wave_transfer(w->media, 0U, w->base_word + word_off,
                              out512, (unsigned)(take * 2U), OS_IO_TICKS);
}

int os_storage_save_roland_sample(os_storage_ctx *st, uint8_t loaded_idx, uint16_t target_sample_idx) {
    if (!st || st->mounted_fs != OS_FS_ROLAND || loaded_idx >= st->loaded_count) {
        return S760_INVALID;
    }
    if (st->write_protect) {
        st->last_io_err = S760_READ_ONLY;
        copy_str(st->summary, sizeof(st->summary), "Disk write-protected");
        return S760_READ_ONLY;
    }
    int err = s760_roland_enable_write(&st->roland_fs, storage_write_sector512, st,
                                       st->scsi_block_is_cd);
    if (err != S760_OK) return err;

    const os_loaded_sample *s = &st->loaded[loaded_idx];
    uint32_t start_off = (s->sample_start < s->frame_count) ? s->sample_start : 0U;
    uint32_t save_frames = s->frame_count - start_off;
    s760_roland_sample_info meta;
    memset(&meta, 0, sizeof(meta));
    if (os_storage_get_loaded_name(st, loaded_idx, meta.name) != S760_OK) return S760_IO;
    meta.start_frame = 0;
    meta.loop_start_frame = (s->loop_start > start_off) ? (s->loop_start - start_off) : 0U;
    meta.loop_end_frame = (s->loop_end > start_off) ? (s->loop_end - start_off) : save_frames;
    if (meta.loop_end_frame > save_frames) meta.loop_end_frame = save_frames;
    meta.release_end_frame = save_frames;
    meta.loop_mode = s->loop_mode;
    meta.sample_rate_hz = s->sample_rate_hz ? s->sample_rate_hz : 44100U;
    /* Canonical Roland rate_code: 0=48k, 1=44.1k, 2=24k, 3=22.05k, 4=30k, 5=15k, 6=32k, 7=16k */
    meta.rate_code = (meta.sample_rate_hz >= 46000U) ? 0U
                   : (meta.sample_rate_hz >= 38000U) ? 1U
                   : (meta.sample_rate_hz >= 31000U) ? 6U
                   : (meta.sample_rate_hz >= 27000U) ? 4U
                   : (meta.sample_rate_hz >= 23000U) ? 2U
                   : (meta.sample_rate_hz >= 19000U) ? 3U
                   : (meta.sample_rate_hz >= 15500U) ? 7U : 5U;
    meta.root_key = s->root_key ? s->root_key : 60U;
    uint32_t bytes = save_frames * 2U;
    meta.cluster_count = (uint16_t)((bytes + S760_ROLAND_CLUSTER_BYTES - 1U) / S760_ROLAND_CLUSTER_BYTES);
    if (meta.cluster_count == 0U) meta.cluster_count = 1U;

    uint16_t cluster_scratch[64];
    wave_read_src_ctx src = { st->media, s->wave_word_addr + start_off, save_frames };
    s760_roland_sample_info written;
    err = s760_roland_write_sample(&st->roland_fs, target_sample_idx, &meta,
                                   wave_pcm_source, &src, cluster_scratch, 64U, &written);
    st->last_io_err = (int16_t)err;
    if (err == S760_OK) {
        st->save_count++;
        if (st->browse_level == OS_BROWSE_ENTRIES && st->mounted_fs == OS_FS_ROLAND) {
            st->item_count = (st->roland_fs.sample_count > 1U)
                           ? (uint16_t)(st->roland_fs.sample_count + 1U)
                           : st->roland_fs.sample_count;
        }
        copy_str(st->summary, sizeof(st->summary), "Saved to Roland OS 2.24 disk");
    }
    return err;
}

int os_storage_save_roland_partial(os_storage_ctx *st, uint16_t partial_idx,
                                   int8_t coarse_tune, uint8_t tvf_mode, uint8_t tvf_cutoff,
                                   uint8_t tvf_reso, int8_t tvf_env) {
    if (!st || st->mounted_fs != OS_FS_ROLAND) return S760_INVALID;
    if (st->write_protect || st->scsi_block_is_cd) {
        copy_str(st->summary, sizeof(st->summary), "Write protected");
        return S760_READ_ONLY;
    }
    int err = s760_roland_enable_write(&st->roland_fs, storage_write_sector512, st, st->scsi_block_is_cd);
    if (err != S760_OK) return err;
    s760_roland_partial_info pi;
    err = s760_roland_read_partial(&st->roland_fs, partial_idx, &pi);
    if (err != S760_OK) return err;
    pi.coarse_tune = coarse_tune;
    pi.tvf_mode = tvf_mode;
    pi.tvf_cutoff = tvf_cutoff;
    pi.tvf_resonance = tvf_reso;
    pi.tvf_env_depth = (uint8_t)((int)tvf_env + 64);
    err = s760_roland_update_partial(&st->roland_fs, partial_idx, &pi);
    st->last_io_err = (int16_t)err;
    if (err == S760_OK) {
        st->save_count++;
        copy_str(st->summary, sizeof(st->summary), "Saved Roland Partial OK");
    }
    return err;
}

int os_storage_delete_roland_sample(os_storage_ctx *st, uint16_t sample_idx) {
    if (!st || st->mounted_fs != OS_FS_ROLAND) return S760_INVALID;
    if (st->write_protect || st->scsi_block_is_cd) {
        copy_str(st->summary, sizeof(st->summary), "Write protected");
        return S760_READ_ONLY;
    }
    int err = s760_roland_enable_write(&st->roland_fs, storage_write_sector512, st, st->scsi_block_is_cd);
    if (err != S760_OK) return err;
    err = s760_roland_delete_sample(&st->roland_fs, sample_idx);
    st->last_io_err = (int16_t)err;
    if (err == S760_OK) {
        st->item_count = (st->roland_fs.sample_count > 1U)
                       ? (uint16_t)(st->roland_fs.sample_count + 1U)
                       : st->roland_fs.sample_count;
        copy_str(st->summary, sizeof(st->summary), "Deleted Roland Sample");
    }
    return err;
}

int os_storage_save_wav(os_storage_ctx *st, uint8_t loaded_idx) {
    if (!st || st->mounted_fs != OS_FS_FAT16 || loaded_idx >= st->loaded_count) {
        if (st) copy_str(st->summary, sizeof(st->summary), "WAV save requires FAT disk");
        return S760_INVALID;
    }
    if (st->write_protect || st->scsi_block_is_cd) {
        st->last_io_err = S760_READ_ONLY;
        copy_str(st->summary, sizeof(st->summary), "Write protected");
        return S760_READ_ONLY;
    }
    const os_loaded_sample *s = &st->loaded[loaded_idx];
    uint32_t start_off = (s->sample_start < s->frame_count) ? s->sample_start : 0U;
    uint32_t save_frames = s->frame_count - start_off;
    uint32_t data_bytes = save_frames * 2UL;
    uint32_t total_bytes = 44UL + data_bytes;
    uint16_t spc = st->fat_fs.sectors_per_cluster ? st->fat_fs.sectors_per_cluster : 1U;
    uint32_t clus_bytes = (uint32_t)spc * 512UL;
    uint32_t need_clus = (total_bytes + clus_bytes - 1UL) / clus_bytes;
    if (need_clus == 0UL) need_clus = 1UL;
    if (need_clus > st->fat_fs.cluster_count || need_clus >= 65524UL) {
        copy_str(st->summary, sizeof(st->summary), "FAT disk full");
        return S760_CAPACITY;
    }

    /* 1. Build a legal 8.3 stem (no embedded spaces, stop at '.') & find free root slot BEFORE allocating FAT */
    uint8_t *sec = (uint8_t *)st->sector512_words;
    uint8_t name11[11];
    char sample_name[17];
    if (os_storage_get_loaded_name(st, loaded_idx, sample_name) != S760_OK) return S760_IO;
    unsigned stem_len = 0U;
    for (unsigned k = 0U; k < 16U && sample_name[k] && sample_name[k] != '.' && stem_len < 8U; ++k) {
        char ch = sample_name[k];
        if (ch >= 'a' && ch <= 'z') ch = (char)(ch - 32);
        if ((ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == '_' || ch == '-') {
            name11[stem_len++] = (uint8_t)ch;
        }
    }
    if (stem_len == 0U) { memcpy(name11, "SAMPLE", 6U); stem_len = 6U; }
    for (unsigned k = stem_len; k < 8U; ++k) name11[k] = (uint8_t)' ';
    name11[8] = 'W'; name11[9] = 'A'; name11[10] = 'V';

    uint32_t root_sectors = ((uint32_t)st->fat_fs.root_entries * 32U + 511U) / 512U;
    uint32_t free_sec = 0xFFFFFFFFUL;
    unsigned free_e = 0U;
    uint8_t name_ok = 0U;
    unsigned base_len = (stem_len > 5U) ? 5U : stem_len;
    for (uint8_t suffix = 0U; suffix < 100U; ++suffix) {
        if (suffix > 0U) {
            name11[base_len + 0U] = '~';
            name11[base_len + 1U] = (uint8_t)('0' + (suffix / 10U));
            name11[base_len + 2U] = (uint8_t)('0' + (suffix % 10U));
            for (unsigned k = base_len + 3U; k < 8U; ++k) name11[k] = (uint8_t)' ';
        }
        uint8_t dup = 0U, end_dir = 0U;
        for (uint32_t rs = 0U; rs < root_sectors && !end_dir; ++rs) {
            int err = storage_read_sector512(st, st->fat_fs.root_lba + rs, sec);
            if (err != S760_OK) { copy_str(st->summary, sizeof(st->summary), "FAT dir read error"); return err; }
            for (unsigned e = 0; e < 16U; ++e) {
                const uint8_t *de = sec + e * 32U;
                if (de[0] == 0x00U || de[0] == 0xE5U) {
                    if (free_sec == 0xFFFFFFFFUL) { free_sec = rs; free_e = e; }
                    if (de[0] == 0x00U) { end_dir = 1U; break; }
                } else if (memcmp(de, name11, 11U) == 0) {
                    dup = 1U;
                    break;
                }
            }
            if (dup) break;
        }
        if (!dup) { name_ok = 1U; break; }
    }
    if (!name_ok || free_sec == 0xFFFFFFFFUL) {
        copy_str(st->summary, sizeof(st->summary), "FAT root dir full");
        return S760_CAPACITY;
    }

    /* 2. Search across the full FAT12/FAT16 cluster space (skipping bad/reserved 0xFFF7U entries) */
    uint32_t max_c = st->fat_fs.cluster_count + 2UL;
    if (max_c > 65524UL) max_c = 65524UL;
    uint16_t first_c = 0U;
    uint32_t run = 0UL;
    for (uint32_t c = 2UL; c < max_c; ++c) {
        uint16_t v = 0xFFFFU;
        int err = os_fat_get_entry(&st->fat_fs, (uint16_t)c, &v);
        if (err != S760_OK) { copy_str(st->summary, sizeof(st->summary), "FAT read error"); return err; }
        if (v == 0U) {
            if (run == 0UL) first_c = (uint16_t)c;
            if (++run >= need_clus) break;
        } else {
            run = 0UL;
        }
    }
    if (run < need_clus) {
        copy_str(st->summary, sizeof(st->summary), "No contiguous FAT space");
        return S760_CAPACITY;
    }

    /* 3. Write RIFF/WAVE header + PCM sectors BEFORE committing FAT/directory */
    uint32_t lba = st->fat_fs.data_lba + (uint32_t)(first_c - 2U) * (uint32_t)spc;
    uint32_t sr = s->sample_rate_hz ? s->sample_rate_hz : 44100UL;
    uint32_t riff_sz = 36UL + data_bytes;
    uint32_t byte_rate = sr * 2UL;
    uint32_t rem = data_bytes;
    uint32_t woff = 0U;
    memset(sec, 0, 512U);
    memcpy(sec + 0, "RIFF", 4U);
    sec[4] = (uint8_t)riff_sz; sec[5] = (uint8_t)(riff_sz >> 8);
    sec[6] = (uint8_t)(riff_sz >> 16); sec[7] = (uint8_t)(riff_sz >> 24);
    memcpy(sec + 8, "WAVEfmt ", 8U);
    sec[16] = 16U; sec[20] = 1U; sec[22] = 1U;
    sec[24] = (uint8_t)sr; sec[25] = (uint8_t)(sr >> 8);
    sec[26] = (uint8_t)(sr >> 16); sec[27] = (uint8_t)(sr >> 24);
    sec[28] = (uint8_t)byte_rate; sec[29] = (uint8_t)(byte_rate >> 8);
    sec[30] = (uint8_t)(byte_rate >> 16); sec[31] = (uint8_t)(byte_rate >> 24);
    sec[32] = 2U; sec[34] = 16U;
    memcpy(sec + 36, "data", 4U);
    sec[40] = (uint8_t)data_bytes; sec[41] = (uint8_t)(data_bytes >> 8);
    sec[42] = (uint8_t)(data_bytes >> 16); sec[43] = (uint8_t)(data_bytes >> 24);
    uint32_t first_pcm = (rem > 468UL) ? 468UL : rem;
    if (first_pcm > 0U) {
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + start_off, sec + 44, (unsigned)first_pcm, OS_IO_TICKS);
        if (err != S760_OK) return err;
        woff += first_pcm >> 1;
        rem -= first_pcm;
    }
    int err = storage_write_sector512(st, lba++, sec);
    if (err != S760_OK) return err;
    while (rem > 0U) {
        uint32_t take = (rem > 512UL) ? 512UL : rem;
        if (take < 512UL) memset(sec, 0, 512U);
        err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + start_off + woff, sec, (unsigned)take, OS_IO_TICKS);
        if (err != S760_OK) return err;
        err = storage_write_sector512(st, lba++, sec);
        if (err != S760_OK) return err;
        woff += take >> 1;
        rem -= take;
    }

    /* 4. Commit FAT chain (all copies) and root directory entry */
    for (uint32_t i = 0UL; i < need_clus; ++i) {
        uint16_t c = (uint16_t)(first_c + i);
        uint16_t nxt = (i + 1UL < need_clus) ? (uint16_t)(c + 1U) : 0xFFFFU;
        err = os_fat_set_entry(&st->fat_fs, storage_write_sector512, st, c, nxt);
        if (err != S760_OK) return err;
    }

    err = storage_read_sector512(st, st->fat_fs.root_lba + free_sec, sec);
    if (err != S760_OK) return err;
    uint8_t *de = sec + free_e * 32U;
    memset(de, 0, 32U);
    memcpy(de, name11, 11U);
    de[11] = 0x20U;
    de[26] = (uint8_t)(first_c & 0xFFU);
    de[27] = (uint8_t)(first_c >> 8);
    de[28] = (uint8_t)total_bytes; de[29] = (uint8_t)(total_bytes >> 8);
    de[30] = (uint8_t)(total_bytes >> 16); de[31] = (uint8_t)(total_bytes >> 24);
    err = storage_write_sector512(st, st->fat_fs.root_lba + free_sec, sec);
    if (err == S760_OK) {
        st->save_count++;
        st->fat_fs.wav_count++;
        if (st->browse_level == OS_BROWSE_ENTRIES && st->mounted_fs == OS_FS_FAT16) {
            st->item_count = st->fat_fs.wav_count;
        }
        copy_str(st->summary, sizeof(st->summary), "Exported WAV OK");
    }
    return err;
}

int os_storage_record_sample(os_storage_ctx *st, const char *name, uint16_t frames) {
    static const uint32_t k_rec_rates[5] = { 44100UL, 48000UL, 32000UL, 22050UL, 24000UL };
    static const uint32_t k_rec_lens[4]  = { 4096UL, 16384UL, 65536UL, 131072UL };
    if (!st || !st->media_open) return S760_INVALID;
    if (st->loaded_count >= OS_MAX_LOADED_SAMPLES) return S760_CAPACITY;
    os_storage_stop_audition(st);

    /* Optional ADC Trigger Gate ("Waiting for Trigger") & live peak VU meter */
    if (st->rec_thresh_7bit > 0U && frames == 0U) {
        uint16_t thr = (uint16_t)st->rec_thresh_7bit * 256U;
        uint16_t peak = 0U;
        for (uint8_t poll = 0U; poll < 6U; ++poll) {
            if (s760_audio_capture(st->media, OS_WAVE_AUDITION_BASE, OS_WAVE_AUDITION_BASE + 64UL, 64U) == S760_OK) {
                unsigned c = 0U;
                (void)s760_audio_wait(st->media, OS_IO_TICKS, &c);
                (void)s760_audio_stop(st->media);
                int16_t probe[32];
                if (s760_wave_transfer(st->media, 0U, OS_WAVE_AUDITION_BASE, probe, sizeof(probe), OS_IO_TICKS) == S760_OK) {
                    for (unsigned i = 0; i < 32U; ++i) {
                        int32_t sv = (int32_t)probe[i];
                        uint16_t a = (sv < 0) ? (uint16_t)(-sv) : (uint16_t)sv;
                        if (a > peak) peak = a;
                    }
                }
            }
            st->rec_peak_level = (uint8_t)(peak >> 8);
            if (peak >= thr) break;
        }
        if (peak < thr) {
            copy_str(st->summary, sizeof(st->summary), "Trigger timed out");
            return S760_TIMEOUT;
        }
    }

    uint32_t target_frames = frames ? (uint32_t)frames : k_rec_lens[st->rec_len_idx % 4U];
    uint32_t dest = st->next_wave_word;
    if (dest == 0U) dest = OS_WAVE_USER_BASE;
    uint32_t cap = st->wave_words_cap ? st->wave_words_cap : OS_WAVE_MAX_WORDS;
    uint32_t words_needed = st->rec_stereo ? (target_frames * 2UL) : target_frames;
    if (dest + words_needed >= cap) return S760_CAPACITY;

    /* Capture in 1024-frame hardware ADC bursts (~23.2 ms @ 44.1 kHz < 30 ms OS_IO_TICKS) */
    uint32_t done_frames = 0U;
    while (done_frames < target_frames) {
        uint32_t chunk = target_frames - done_frames;
        if (chunk > 1024UL) chunk = 1024UL;
        uint32_t left_addr = dest + done_frames;
        uint32_t right_addr = st->rec_stereo ? (dest + target_frames + done_frames) : OS_WAVE_AUDITION_BASE;
        int err = s760_audio_capture(st->media, left_addr, right_addr, (unsigned)chunk);
        if (err != S760_OK) {
            st->last_io_err = (int16_t)err;
            copy_str(st->summary, sizeof(st->summary), "Audio capture start failed");
            return err;
        }
        unsigned completed = 0;
        err = s760_audio_wait(st->media, OS_IO_TICKS, &completed);
        (void)s760_audio_stop(st->media);
        st->last_io_err = (int16_t)err;
        if (err != S760_OK) {
            copy_str(st->summary, sizeof(st->summary), "Audio capture wait failed");
            return err;
        }
        done_frames += completed ? (uint32_t)completed : chunk;
        if (frames > 0U && frames <= 1024U) break; /* Short probe completes in one burst */
    }

    uint8_t slot = st->loaded_count;
    int name_err = os_storage_set_loaded_name(st, slot, name ? name : "REC_SAMPLE");
    if (name_err != S760_OK) return name_err;
    os_loaded_sample *s = &st->loaded[st->loaded_count++];
    memset(s, 0, sizeof(*s));
    s->wave_word_addr = dest;
    s->sample_start   = 0U;
    s->frame_count    = done_frames;
    s->loop_start     = 0U;
    s->loop_end       = done_frames;
    s->loop_mode      = 2U; /* one-shot */
    s->root_key       = 60U;
    s->sample_rate_hz = k_rec_rates[st->rec_rate_idx % 5U];
    s->is_stereo      = st->rec_stereo ? 1U : 0U;
    s->source_fs      = OS_FS_ROLAND;
    s->in_use         = 1;

    st->next_wave_word = dest + ((words_needed + 255UL) & ~255UL);
    st->rec_count++;
    copy_str(st->summary, sizeof(st->summary), "Captured audio OK");
    return S760_OK;
}

int os_storage_delete_loaded(os_storage_ctx *st, uint8_t loaded_idx) {
    if (!st || loaded_idx >= st->loaded_count) return S760_INVALID;
    uint8_t freed_name_slot = st->name_slot[loaded_idx];
    for (uint8_t i = loaded_idx; (uint8_t)(i + 1U) < st->loaded_count; ++i) {
        st->name_slot[i] = st->name_slot[i + 1U];
        st->loaded[i] = st->loaded[i + 1U];
    }
    st->loaded_count--;
    st->name_slot[st->loaded_count] = freed_name_slot;
    memset(&st->loaded[st->loaded_count], 0, sizeof(st->loaded[0]));
    copy_str(st->summary, sizeof(st->summary), "Sample deleted");
    return S760_OK;
}

int os_storage_format_roland(os_storage_ctx *st, const char *vol_label) {
    if (!st || !st->media_open || st->total_sectors < 16UL) return S760_INVALID;
    if (st->write_protect || st->scsi_block_is_cd) {
        st->last_io_err = S760_READ_ONLY;
        copy_str(st->summary, sizeof(st->summary), "Write protected");
        return S760_READ_ONLY;
    }
    uint8_t *sec = (uint8_t *)st->sector512_words;
    const char *lbl = (vol_label && vol_label[0]) ? vol_label : "S760 NEXT VOL   ";
    int err;

    if (st->active_dev == OS_DEV_FDD) {
        /* Canonical Roland S-760 floppy layout (matches s760_roland_open):
         * byte 0x0F = '2' (1.44MB HD, 2880 secs) or '3' (720KB DD, 1440 secs),
         * counts at 0x106..0x110, FAT/map cleared in sectors 1..8, label at sector 9. */
        uint8_t is_dd = (st->total_sectors <= 1440UL) ? 1U : 0U;
        memset(sec, 0, 512U);
        memcpy(sec + 4, "S770 MR25A", 10U);
        sec[0x0F] = is_dd ? (uint8_t)'3' : (uint8_t)'2';
        sec[0x106] = 1U; /* 1 volume */
        sec[0x108] = 0U; /* 0 perfs */
        sec[0x10A] = 0U; /* 0 patches */
        sec[0x10C] = 0U; /* 0 partials */
        sec[0x10E] = 0U; /* 0 samples */
        sec[0x110] = 0U; /* 0 used clusters */
        err = storage_write_sector512(st, 0U, sec);
        st->last_io_err = (int16_t)err;
        if (err != S760_OK) return err;
        /* Clear allocation / directory sectors 1..8 so stale entries never remain */
        memset(sec, 0, 512U);
        for (uint32_t s = 1UL; s <= 8UL; ++s) {
            err = storage_write_sector512(st, s, sec);
            if (err != S760_OK) { st->last_io_err = (int16_t)err; return err; }
        }
        /* Write volume label to sector 9 (stop at NUL, pad spaces) */
        unsigned li = 0U;
        for (; li < 16U && lbl[li]; ++li) sec[li] = (uint8_t)lbl[li];
        for (; li < 16U; ++li) sec[li] = (uint8_t)' ';
        err = storage_write_sector512(st, 9UL, sec);
        st->last_io_err = (int16_t)err;
        if (err != S760_OK) return err;
    } else {
        /* Canonical Roland S-760 SCSI HDD layout (tag = 0x00, requires >= 5566 sectors) */
        if (st->total_sectors < 5566UL) {
            st->last_io_err = S760_INVALID;
            copy_str(st->summary, sizeof(st->summary), "SCSI disk too small");
            return S760_INVALID;
        }
        uint32_t secs = st->total_sectors;
        memset(sec, 0, 512U);
        memcpy(sec + 4, "S770 MR25A", 10U);
        sec[0x0F] = 0x00U;
        unsigned li = 0U;
        for (; li < 16U && lbl[li]; ++li) sec[0x100U + li] = (uint8_t)lbl[li];
        for (; li < 16U; ++li) sec[0x100U + li] = (uint8_t)' ';
        sec[0x110] = (uint8_t)(secs & 0xFFU);
        sec[0x111] = (uint8_t)((secs >> 8) & 0xFFU);
        sec[0x112] = (uint8_t)((secs >> 16) & 0xFFU);
        sec[0x113] = (uint8_t)((secs >> 24) & 0xFFU);
        sec[0x114] = 1U; /* 1 volume */
        sec[0x116] = 0U; /* 0 perfs */
        sec[0x118] = 0U; /* 0 patches */
        sec[0x11A] = 0U; /* 0 partials */
        sec[0x11C] = 0U; /* 0 samples */
        err = storage_write_sector512(st, 0U, sec);
        st->last_io_err = (int16_t)err;
        if (err != S760_OK) return err;
        /* Clear canonical Roland SCSI FAT at 0x0404..0x0503 (bounded by volume cluster count) */
        uint32_t data_clus = (secs - 0x15ACUL) / S760_ROLAND_CLUSTER_SECTORS;
        uint32_t fat_secs = ((data_clus + 2UL) + 255UL) / 256UL;
        if (fat_secs > 256UL) fat_secs = 256UL;
        memset(sec, 0, 512U);
        for (uint32_t s = 0UL; s < fat_secs; ++s) {
            err = storage_write_sector512(st, 0x0404UL + s, sec);
            if (err != S760_OK) { st->last_io_err = (int16_t)err; return err; }
        }
        li = 0U;
        for (; li < 16U && lbl[li]; ++li) sec[li] = (uint8_t)lbl[li];
        for (; li < 16U; ++li) sec[li] = (uint8_t)' ';
        err = storage_write_sector512(st, 0x0504UL, sec);
        st->last_io_err = (int16_t)err;
        if (err != S760_OK) return err;
    }
    copy_str(st->summary, sizeof(st->summary), "Formatted Roland OK");
    return mount_current_volume(st);
}
