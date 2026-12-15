#include "os_editor.h"
#include <string.h>

#define OS_ED_TICKS 30000U

static os_editor_ctx s_editor_instance;

os_editor_ctx *os_editor_global(void) {
    return &s_editor_instance;
}

static uint16_t abs16(int16_t v) {
    return (v < 0) ? (uint16_t)(-(int32_t)v) : (uint16_t)v;
}

static void push_undo(os_editor_ctx *ed, uint8_t sample_idx, const os_loaded_sample *s) {
    if (!ed || !s) return;
    if (ed->undo_count == OS_UNDO_DEPTH) {
        for (uint8_t i = 0; i + 1U < OS_UNDO_DEPTH; ++i) ed->undo[i] = ed->undo[i + 1U];
        ed->undo_count = OS_UNDO_DEPTH - 1U;
    }
    os_undo_entry *u = &ed->undo[ed->undo_count++];
    u->frame_count    = s->frame_count;
    u->loop_start     = s->loop_start;
    u->loop_end       = s->loop_end;
    u->sample_rate_hz = s->sample_rate_hz;
    u->sample_idx     = sample_idx;
    u->loop_mode      = s->loop_mode;
    u->valid          = 1;
}

static void invalidate_waveform_cache(os_editor_ctx *ed, os_storage_ctx *st,
                                      uint8_t sample_idx) {
    if (ed) ed->wave_valid = 0U;
    if (!st || sample_idx >= st->loaded_count) return;
    uint32_t addr = st->loaded[sample_idx].wave_word_addr;
    for (uint8_t i = 0U; i < st->loaded_count; ++i) {
        if (st->loaded[i].wave_word_addr == addr)
            st->loaded[i].source_fs &= (uint8_t)~OS_SOURCE_WAVE_CACHE_VALID;
    }
}

static void invalidate_undo_for(os_editor_ctx *ed, os_storage_ctx *st,
                                uint8_t sample_idx) {
    if (!ed) return;
    invalidate_waveform_cache(ed, st, sample_idx);
    for (uint8_t i = 0; i < ed->undo_count; ++i) {
        if (ed->undo[i].sample_idx == sample_idx) ed->undo[i].valid = 0U;
    }
}

void os_editor_init(os_editor_ctx *ed) {
    if (!ed) return;
    memset(ed, 0, sizeof(*ed));
    ed->slice_sens = 50U;
}

int os_editor_build_waveform(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    const os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count == 0U) return S760_INVALID;
    ed->wave_valid = 0U;
    ed->active_sample = sample_idx;
    ed->peak_abs = 0U;
    if (OS_SOURCE_WAVE_CACHE_HAS(s)) {
        uint32_t base = OS_WAVE_CACHE_BASE +
            (uint32_t)OS_SOURCE_WAVE_CACHE_SLOT(s) * OS_WAVE_CACHE_WORDS;
        uint16_t pairs[8];
        for (uint16_t i = 0U; i < OS_WAVE_COLS; i += 8U) {
            int err = s760_wave_transfer(st->media, 0U, base + i,
                                         pairs, 16U, OS_ED_TICKS);
            if (err != S760_OK) return err;
            for (uint8_t j = 0U; j < 8U; j += 2U) {
                int8_t mn0 = (int8_t)(pairs[j] & 0xFFU);
                int8_t mn1 = (int8_t)(pairs[j + 1U] & 0xFFU);
                int8_t mx0 = (int8_t)(pairs[j] >> 8);
                int8_t mx1 = (int8_t)(pairs[j + 1U] >> 8);
                uint16_t col = (uint16_t)((i + j) / 2U);
                ed->wave_min[col] = (mn0 < mn1) ? mn0 : mn1;
                ed->wave_max[col] = (mx0 > mx1) ? mx0 : mx1;
            }
        }
        int err = s760_wave_transfer(st->media, 0U, base + OS_WAVE_COLS,
                                     &ed->peak_abs, 2U, OS_ED_TICKS);
        if (err != S760_OK) return err;
    } else {
        /* Two distributed eight-word slices per LCD time bin. These are not
         * exact peaks, but keep rebuilds bounded and IRQ-off spans short. */
        int16_t *buf = (int16_t *)st->sector512_words;
        uint32_t total = s->frame_count;
        for (uint16_t col = 0U; col < OS_WAVE_LCD_COLS; ++col) {
            uint32_t f0 = ((uint32_t)col * total) / OS_WAVE_LCD_COLS;
            uint32_t f1 = (((uint32_t)col + 1U) * total) / OS_WAVE_LCD_COLS;
            if (f1 <= f0) f1 = f0 + 1U;
            if (f1 > total) f1 = total;
            uint32_t span = f1 - f0;
            int16_t mn = 32767, mx = -32768;
            uint8_t slices = (span > 16U) ? 2U : 1U;
            for (uint8_t slice = 0U; slice < slices; ++slice) {
                uint32_t start = (slices == 2U)
                    ? f0 + ((slice == 0U) ? (span - 8U) / 4U : ((span - 8U) * 3U) / 4U)
                    : f0;
                uint16_t remaining = (slices == 2U) ? 8U : (uint16_t)span;
                while (remaining) {
                    uint16_t count = remaining > 8U ? 8U : remaining;
                    int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + start,
                                                 buf, count * 2U, OS_ED_TICKS);
                    if (err != S760_OK) return err;
                    for (uint16_t i = 0U; i < count; ++i) {
                        if (buf[i] < mn) mn = buf[i];
                        if (buf[i] > mx) mx = buf[i];
                        uint16_t a = abs16(buf[i]);
                        if (a > ed->peak_abs) ed->peak_abs = a;
                    }
                    start += count;
                    remaining = (uint16_t)(remaining - count);
                }
            }
            int8_t qmin = (int8_t)(mn / 256);
            int8_t qmax = (int8_t)(mx / 256);
            ed->wave_min[col] = qmin;
            ed->wave_max[col] = qmax;
        }
    }
    ed->wave_valid = 1U;
    return S760_OK;
}

static uint32_t find_zero_crossing(os_storage_ctx *st, uint32_t base_addr,
                                   uint32_t total_frames, uint32_t target) {
    if (total_frames < 4U) return 0U;
    if (target >= total_frames) target = total_frames - 1U;
    uint32_t start = (target > 128U) ? (target - 128U) : 0U;
    if (start >= total_frames) return total_frames - 1U;
    uint32_t count = 256U;
    if (count > total_frames - start) count = total_frames - start;
    if (count < 2U) return target;

    int16_t *buf = (int16_t *)st->sector512_words;
    if (s760_wave_transfer(st->media, 0U, base_addr + start,
                           buf, (unsigned)(count * 2U), OS_ED_TICKS) != S760_OK) {
        return target;
    }

    uint32_t best = target;
    uint32_t best_dist = 0xFFFFFFFFUL;
    for (uint32_t i = 1U; i < count; ++i) {
        if (buf[i - 1U] <= 0 && buf[i] > 0) {
            uint32_t pos = start + i;
            uint32_t dist = (pos > target) ? (pos - target) : (target - pos);
            if (dist < best_dist) {
                best_dist = dist;
                best = pos;
            }
        }
    }
    return best;
}

int os_editor_snap_zero_crossing(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count < 8U) return S760_INVALID;

    push_undo(ed, sample_idx, s);
    uint32_t ls = (s->loop_start > 0U && s->loop_start < s->frame_count - 1U)
        ? s->loop_start : (s->frame_count / 4U);
    uint32_t le = (s->loop_end > ls && s->loop_end <= s->frame_count) ? s->loop_end : (s->frame_count - 1U);
    s->loop_start = find_zero_crossing(st, s->wave_word_addr, s->frame_count, ls);
    s->loop_end   = find_zero_crossing(st, s->wave_word_addr, s->frame_count, le);
    if (s->loop_end <= s->loop_start) s->loop_end = s->frame_count - 1U;
    s->loop_mode = 0U; /* Forward loop */
    return S760_OK;
}

int os_editor_auto_slice(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    const os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count == 0U) return S760_INVALID;

    /* Ensure waveform overview is up to date, then detect transient energy rises */
    if (!ed->wave_valid || ed->active_sample != sample_idx) {
        int err = os_editor_build_waveform(ed, st, sample_idx);
        if (err != S760_OK) return err;
    }

    ed->slice_count = 0;
    ed->slices[ed->slice_count++] = 0U; /* Slice 0 always starts at frame 0 */

    /* Map sensitivity 1..100 to amplitude floor, rise delta, and cooldown */
    uint8_t sens = (ed->slice_sens >= 1U && ed->slice_sens <= 100U) ? ed->slice_sens : 50U;
    uint8_t floor_thr = (uint8_t)(4U + ((uint16_t)(100U - sens) * 56U) / 100U);
    uint8_t rise_thr  = (uint8_t)(4U + ((uint16_t)(100U - sens) * 32U) / 100U);
    uint8_t cool_cols = (uint8_t)(3U + ((uint16_t)(100U - sens) * 8U) / 100U);

    int8_t a0 = ed->wave_max[0];
    int8_t b0 = ed->wave_min[0];
    uint8_t prev_env = (uint8_t)((a0 > -b0) ? a0 : -b0);
    uint8_t cooldown = cool_cols; /* Respect minimum spacing from slice 0 */
    for (uint16_t col = 1U; col < OS_WAVE_LCD_COLS && ed->slice_count < OS_MAX_SLICES; ++col) {
        int8_t a = ed->wave_max[col];
        int8_t b = ed->wave_min[col];
        uint8_t env = (uint8_t)((a > -b) ? a : -b);
        if (cooldown > 0U) {
            cooldown--;
        } else if (env >= floor_thr && env > (uint8_t)(prev_env + rise_thr)) {
            uint32_t q = s->frame_count / OS_WAVE_LCD_COLS;
            uint32_t r = s->frame_count % OS_WAVE_LCD_COLS;
            ed->slices[ed->slice_count++] = (uint32_t)col * q +
                ((uint32_t)col * r) / OS_WAVE_LCD_COLS;
            cooldown = cool_cols; /* Minimum spacing between detected transients */
        }
        prev_env = env;
    }
    return S760_OK;
}

int os_editor_slice_to_keys(os_editor_ctx *ed, os_storage_ctx *st,
                            uint8_t sample_idx, uint8_t start_key,
                            uint8_t *out_group) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    if (!st->loaded[sample_idx].in_use || st->loaded[sample_idx].frame_count == 0U) return S760_INVALID;

    if (ed->slice_count <= 1U || ed->active_sample != sample_idx) {
        int err = os_editor_auto_slice(ed, st, sample_idx);
        if (err != S760_OK) return err;
    }

    os_loaded_sample orig = st->loaded[sample_idx];
    push_undo(ed, sample_idx, &orig);

    /* Allocate a fresh zone_group ID (1..OS_MAX_LOADED_SAMPLES) */
    uint8_t max_grp = 0U;
    for (uint8_t i = 0; i < st->loaded_count; ++i) {
        if (st->loaded[i].in_use && st->loaded[i].zone_group > max_grp) {
            max_grp = st->loaded[i].zone_group;
        }
    }
    uint8_t grp = (uint8_t)((max_grp < OS_MAX_LOADED_SAMPLES) ? (max_grp + 1U) : 1U);
    if (start_key > 127U) start_key = 36U;

    uint8_t count = ed->slice_count;
    if (count == 0U) count = 1U;

    for (uint8_t k = 0; k < count; ++k) {
        uint8_t key = (uint8_t)(start_key + k);
        if (key > 127U) break;

        uint8_t dst_idx;
        if (k == 0U) {
            dst_idx = sample_idx;
        } else {
            if (st->loaded_count >= OS_MAX_LOADED_SAMPLES) break;
            dst_idx = st->loaded_count++;
        }

        uint32_t s_start = ed->slices[k];
        uint32_t s_end   = (k + 1U < count) ? ed->slices[k + 1U] : orig.frame_count;
        if (s_end <= s_start) s_end = orig.frame_count;

        os_loaded_sample *ch = &st->loaded[dst_idx];
        *ch = orig;
        ch->in_use       = 1U;
        ch->wave_word_addr = orig.wave_word_addr; /* Zero-copy shared Wave RAM */
        ch->sample_start = s_start;
        ch->loop_start   = s_start;
        ch->loop_end     = s_end;
        if (s_start != 0U || s_end != orig.frame_count)
            ch->source_fs &= (uint8_t)~OS_SOURCE_WAVE_CACHE_VALID;
        ch->loop_mode    = 2U; /* 1SH one-shot chop */
        ch->root_key     = key;
        ch->low_key      = key;
        ch->high_key     = key;
        ch->zone_group   = grp;

        /* Compact chop name: "CHOP 01".."CHOP 16" */
        char chop_name[8] = "CHOP 00";
        chop_name[5] = (char)('0' + ((k + 1U) / 10U));
        chop_name[6] = (char)('0' + ((k + 1U) % 10U));
        if (os_storage_set_loaded_name(st, dst_idx, chop_name) != S760_OK) return S760_IO;
    }

    if (out_group) *out_group = grp;
    return S760_OK;
}

int os_editor_auto_trim(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t threshold) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count < 16U) return S760_INVALID;

    push_undo(ed, sample_idx, s);
    int16_t *buf = (int16_t *)st->sector512_words;
    uint32_t last_active = s->frame_count;

    /* Scan backward in 256-sample blocks to trim trailing silence */
    while (last_active > 256U) {
        uint32_t blk = last_active - 256U;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + blk, buf, 512U, OS_ED_TICKS);
        if (err != S760_OK) return err;
        uint8_t found = 0;
        for (int i = 255; i >= 0; --i) {
            if (abs16(buf[i]) >= threshold) {
                last_active = blk + (uint32_t)i + 1U;
                found = 1;
                break;
            }
        }
        if (found) break;
        last_active = blk;
    }

    if (last_active >= 16U && last_active < s->frame_count) {
        s->frame_count = last_active;
        if (s->loop_end > s->frame_count) s->loop_end = s->frame_count;
        if (s->loop_start >= s->loop_end) s->loop_start = 0U;
        invalidate_waveform_cache(ed, st, sample_idx);
    }
    return S760_OK;
}

int os_editor_normalize(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count == 0U) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    int16_t *buf = (int16_t *)st->sector512_words;
    /* Pass 1: find true full-sample peak across all frames (avoids clipping from subsampled peak_abs) */
    uint16_t true_peak = 0U;
    uint32_t pos = 0U;
    while (pos < s->frame_count) {
        uint32_t chunk = s->frame_count - pos;
        if (chunk > 256U) chunk = 256U;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + pos,
                                     buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        for (uint32_t i = 0; i < chunk; ++i) {
            uint16_t a = abs16(buf[i]);
            if (a > true_peak) true_peak = a;
        }
        pos += chunk;
    }
    ed->peak_abs = true_peak;
    if (true_peak < 64U || true_peak >= 30000U) return S760_OK;

    /* Pass 2: Q8 gain factor targeting ~31000 peak */
    uint32_t gain_q8 = (31000UL * 256UL) / (uint32_t)true_peak;
    pos = 0U;
    while (pos < s->frame_count) {
        uint32_t chunk = s->frame_count - pos;
        if (chunk > 256U) chunk = 256U;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + pos,
                                     buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        for (uint32_t i = 0; i < chunk; ++i) {
            int32_t scaled = ((int32_t)buf[i] * (int32_t)gain_q8) >> 8;
            if (scaled > 32767L) scaled = 32767L;
            if (scaled < -32768L) scaled = -32768L;
            buf[i] = (int16_t)scaled;
        }
        err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + pos,
                                 buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        pos += chunk;
    }
    return os_editor_build_waveform(ed, st, sample_idx);
}

int os_editor_undo(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx) {
    if (!ed || !st || sample_idx >= st->loaded_count || ed->undo_count == 0U) return S760_NOT_READY;
    /* Search from top of stack without destroying undo entries belonging to other samples */
    for (int i = (int)ed->undo_count - 1; i >= 0; --i) {
        os_undo_entry *u = &ed->undo[i];
        if (!u->valid || u->sample_idx != sample_idx) continue;
        os_loaded_sample *s = &st->loaded[sample_idx];
        s->frame_count    = u->frame_count;
        s->loop_start     = u->loop_start;
        s->loop_end       = u->loop_end;
        s->sample_rate_hz = u->sample_rate_hz;
        s->loop_mode      = u->loop_mode;
        u->valid = 0U;
        /* Compact stack slot i while preserving all other samples' entries */
        for (uint8_t j = (uint8_t)i; (uint8_t)(j + 1U) < ed->undo_count; ++j) {
            ed->undo[j] = ed->undo[j + 1U];
        }
        ed->undo_count--;
        invalidate_waveform_cache(ed, st, sample_idx);
        return S760_OK;
    }
    return S760_NOT_READY;
}

int os_editor_defrag_wave_ram(os_storage_ctx *st) {
    if (!st || !st->media_open) return S760_INVALID;
    uint32_t write_cursor = OS_WAVE_USER_BASE;
    int16_t *buf = (int16_t *)st->sector512_words;
    uint8_t done[OS_MAX_LOADED_SAMPLES];
    memset(done, 0, sizeof(done));

    /* Compact unique Wave RAM blocks in ascending address order so shared-memory
     * chops (from os_editor_slice_to_keys) are moved once and updated together. */
    for (;;) {
        uint32_t min_addr = 0xFFFFFFFFUL;
        int best = -1;
        for (uint8_t i = 0; i < st->loaded_count; ++i) {
            const os_loaded_sample *s = &st->loaded[i];
            if (done[i] || !s->in_use || s->frame_count == 0U) continue;
            if (s->wave_word_addr < min_addr) {
                min_addr = s->wave_word_addr;
                best = (int)i;
            }
        }
        if (best < 0) break;

        /* frame_count is already the full buffer length from wave_word_addr (not after sample_start);
         * stereo recordings store 2 * frame_count words (L then R). */
        uint32_t max_words = 0U;
        for (uint8_t i = 0; i < st->loaded_count; ++i) {
            const os_loaded_sample *s = &st->loaded[i];
            if (!done[i] && s->in_use && s->wave_word_addr == min_addr) {
                uint32_t span = s->is_stereo ? (s->frame_count * 2UL) : s->frame_count;
                if (span > max_words) max_words = span;
            }
        }

        uint32_t new_addr = min_addr;
        if (min_addr > write_cursor && max_words > 0U) {
            uint32_t moved = 0U;
            while (moved < max_words) {
                uint32_t chunk = max_words - moved;
                if (chunk > 256U) chunk = 256U;
                int err = s760_wave_transfer(st->media, 0U, min_addr + moved,
                                             buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
                if (err != S760_OK) return err;
                err = s760_wave_transfer(st->media, 1U, write_cursor + moved,
                                         buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
                if (err != S760_OK) return err;
                moved += chunk;
            }
            new_addr = write_cursor;
        }
        for (uint8_t i = 0; i < st->loaded_count; ++i) {
            os_loaded_sample *s = &st->loaded[i];
            if (!done[i] && s->in_use && s->wave_word_addr == min_addr) {
                s->wave_word_addr = new_addr;
                done[i] = 1U;
            }
        }
        write_cursor = new_addr + ((max_words + 255U) & ~255UL);
    }
    st->next_wave_word = write_cursor;
    return S760_OK;
}

void os_editor_save_setlist(os_editor_ctx *ed, uint8_t slot, const char *name, const os_engine_ctx *eng) {
    if (!ed || !eng || slot >= OS_SETLIST_SLOTS) return;
    os_setlist_slot *sl = &ed->setlist[slot];
    sl->used = 1;
    unsigned i = 0;
    if (name) {
        for (; i < 12U && name[i]; ++i) sl->name[i] = name[i];
    }
    sl->name[i] = '\0';
    sl->part_mute_mask = 0U;
    for (uint8_t p = 0; p < OS_MAX_PARTS; ++p) {
        sl->part_level[p]  = eng->parts[p].level;
        if (eng->parts[p].mute) sl->part_mute_mask |= (uint16_t)(1U << p);
        sl->part_cutoff[p] = eng->parts[p].tvf_cutoff;
    }
}

void os_editor_recall_setlist(const os_editor_ctx *ed, uint8_t slot, os_engine_ctx *eng) {
    if (!ed || !eng || slot >= OS_SETLIST_SLOTS || !ed->setlist[slot].used) return;
    const os_setlist_slot *sl = &ed->setlist[slot];
    for (uint8_t p = 0; p < OS_MAX_PARTS; ++p) {
        eng->parts[p].level      = sl->part_level[p];
        eng->parts[p].mute       = (uint8_t)((sl->part_mute_mask >> p) & 1U);
        eng->parts[p].tvf_cutoff = sl->part_cutoff[p];
    }
}

int os_editor_crossfade_loop(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t xfade_frames) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->loop_end <= s->loop_start || s->loop_end > s->frame_count) return S760_INVALID;
    uint32_t loop_len = s->loop_end - s->loop_start;
    if (xfade_frames == 0U || xfade_frames > 128U) xfade_frames = 64U;
    if ((uint32_t)xfade_frames > loop_len / 2U) xfade_frames = (uint16_t)(loop_len / 2U);
    if (xfade_frames == 0U || s->loop_start < (uint32_t)xfade_frames) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    int16_t *pre = (int16_t *)st->sector512_words;
    int16_t *end = pre + 128U;
    uint32_t pre_off = s->loop_start - (uint32_t)xfade_frames;
    uint32_t end_off = s->loop_end - (uint32_t)xfade_frames;
    int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + pre_off, pre, (unsigned)(xfade_frames * 2U), OS_ED_TICKS);
    if (err != S760_OK) return err;
    err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + end_off, end, (unsigned)(xfade_frames * 2U), OS_ED_TICKS);
    if (err != S760_OK) return err;

    for (uint16_t i = 0; i < xfade_frames; ++i) {
        int32_t w_pre = (int32_t)(i + 1U);
        int32_t w_end = (int32_t)(xfade_frames - i);
        int32_t mixed = ((int32_t)pre[i] * w_pre + (int32_t)end[i] * w_end) / (int32_t)(xfade_frames + 1U);
        if (mixed > 32767L) mixed = 32767L;
        if (mixed < -32768L) mixed = -32768L;
        end[i] = (int16_t)mixed;
    }
    ed->wave_valid = 0U;
    return s760_wave_transfer(st->media, 1U, s->wave_word_addr + end_off, end, (unsigned)(xfade_frames * 2U), OS_ED_TICKS);
}

int os_editor_bit_reduce(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint8_t target_bits) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    if (target_bits < 4U || target_bits >= 16U) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count == 0U) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    uint8_t shift = (uint8_t)(16U - target_bits);
    uint16_t mask = (uint16_t)(0xFFFFU << shift);
    int16_t *buf = (int16_t *)st->sector512_words;
    for (uint32_t pos = 0; pos < s->frame_count; pos += 256U) {
        uint32_t chunk = s->frame_count - pos;
        if (chunk > 256U) chunk = 256U;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + pos, buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        for (uint32_t i = 0; i < chunk; ++i) {
            buf[i] = (int16_t)((uint16_t)buf[i] & mask);
        }
        err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + pos, buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
    }
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_rate_convert(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint8_t factor) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    if (factor < 2U || factor > 4U) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count < (uint32_t)factor * 4U) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    st->cached_cd_valid = 0U; /* os_cd_scratch_words is reused as output buffer */
    int16_t *in_buf = (int16_t *)st->sector512_words;
    int16_t *out_buf = (int16_t *)os_cd_scratch_words;
    uint32_t out_pos = 0;
    uint32_t phase = 0;
    for (uint32_t pos = 0; pos < s->frame_count; pos += 256U) {
        uint32_t chunk = s->frame_count - pos;
        if (chunk > 256U) chunk = 256U;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + pos, in_buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        uint32_t out_n = 0;
        for (uint32_t i = phase; i < chunk; i += factor) {
            out_buf[out_n++] = in_buf[i];
        }
        uint32_t rem = (chunk > phase) ? ((chunk - phase) % factor) : 0U;
        phase = (rem == 0U) ? 0U : (factor - rem);
        if (out_n > 0U) {
            err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + out_pos, out_buf, (unsigned)(out_n * 2U), OS_ED_TICKS);
            if (err != S760_OK) return err;
            out_pos += out_n;
        }
    }
    s->frame_count = out_pos;
    s->sample_start /= factor;
    if (s->sample_start >= s->frame_count) s->sample_start = 0U;
    s->sample_rate_hz = (s->sample_rate_hz ? s->sample_rate_hz : 44100UL) / factor;
    s->loop_start /= factor;
    s->loop_end /= factor;
    if (s->loop_end > s->frame_count) s->loop_end = s->frame_count;
    /* Clamp sibling chops sharing the same wave_word_addr (ON-11) */
    for (uint8_t j = 0U; j < st->loaded_count; ++j) {
        if (j == sample_idx || !st->loaded[j].in_use) continue;
        if (st->loaded[j].wave_word_addr == s->wave_word_addr) {
            if (st->loaded[j].frame_count > s->frame_count) st->loaded[j].frame_count = s->frame_count;
            if (st->loaded[j].sample_start >= s->frame_count) st->loaded[j].sample_start = 0U;
            if (st->loaded[j].loop_start >= s->frame_count) st->loaded[j].loop_start = 0U;
            if (st->loaded[j].loop_end > s->frame_count) st->loaded[j].loop_end = s->frame_count;
        }
    }
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_time_stretch(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t percent) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    if (percent < 50U || percent > 200U) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count < 16U) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    st->cached_cd_valid = 0U; /* os_cd_scratch_words is reused as source window */
    uint32_t src_start = (s->sample_start < s->frame_count) ? s->sample_start : 0U;
    uint32_t old_len = s->frame_count - src_start;
    if (old_len < 16U) return S760_INVALID;
    uint32_t new_len = (old_len * (uint32_t)percent) / 100UL;
    if (new_len < 16U) new_len = 16U;

    uint32_t cap = st->wave_words_cap ? st->wave_words_cap : OS_WAVE_MAX_WORDS;
    uint32_t dst_addr = st->next_wave_word;
    if (dst_addr < OS_WAVE_USER_BASE) dst_addr = OS_WAVE_USER_BASE;
    uint32_t aligned_new = (new_len + 255UL) & ~255UL;
    if (dst_addr + aligned_new > cap) return S760_CAPACITY;

    /* Zero-division Bresenham step accumulator (fast on 16-bit MCS-96, no __udivdi3!) */
    int16_t *src_win = (int16_t *)os_cd_scratch_words; /* up to 1024 frames cached */
    int16_t *out = (int16_t *)st->sector512_words;     /* 256 frames per write */
    uint32_t win_base = 0xFFFFFFFFUL;
    uint32_t win_len = 0U;
    uint32_t written = 0U;
    uint32_t si = 0U;
    uint32_t acc = 0U;
    while (written < new_len) {
        uint32_t chunk = new_len - written;
        if (chunk > 256U) chunk = 256U;
        for (uint32_t i = 0; i < chunk; ++i) {
            uint32_t cur_si = (si < old_len) ? si : (old_len - 1U);
            if (win_base == 0xFFFFFFFFUL || cur_si < win_base || cur_si >= win_base + win_len) {
                win_base = cur_si & ~255UL;
                win_len = old_len - win_base;
                if (win_len > 1024U) win_len = 1024U;
                int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + src_start + win_base,
                                             src_win, (unsigned)(win_len * 2U), OS_ED_TICKS);
                if (err != S760_OK) return err;
            }
            out[i] = src_win[cur_si - win_base];
            acc += old_len;
            while (acc >= new_len) { acc -= new_len; ++si; }
        }
        int err = s760_wave_transfer(st->media, 1U, dst_addr + written, out, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        written += chunk;
    }
    s->wave_word_addr = dst_addr;
    s->sample_start = 0U;
    s->frame_count = new_len;
    s->is_stereo = 0U; /* stretched output is mono L */
    st->next_wave_word = dst_addr + aligned_new;
    uint32_t ls_rel = (s->loop_start > src_start) ? (s->loop_start - src_start) : 0UL;
    uint32_t le_rel = (s->loop_end   > src_start) ? (s->loop_end   - src_start) : 0UL;
    s->loop_start = (ls_rel * (uint32_t)percent) / 100UL;
    s->loop_end   = (le_rel * (uint32_t)percent) / 100UL;
    if (s->loop_end > new_len) s->loop_end = new_len;
    if (s->loop_start >= s->loop_end) s->loop_start = 0U;
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_compress(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint16_t threshold, uint8_t ratio) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    if (threshold == 0U || ratio < 2U) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count == 0U) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    int16_t *buf = (int16_t *)st->sector512_words;
    for (uint32_t pos = 0; pos < s->frame_count; pos += 256U) {
        uint32_t chunk = s->frame_count - pos;
        if (chunk > 256U) chunk = 256U;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + pos, buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        for (uint32_t i = 0; i < chunk; ++i) {
            int32_t v = buf[i];
            uint16_t a = abs16(buf[i]);
            if (a > threshold) {
                uint32_t over = (uint32_t)(a - threshold) / (uint32_t)ratio;
                int32_t mag = (int32_t)threshold + (int32_t)over;
                buf[i] = (v < 0) ? (int16_t)(-mag) : (int16_t)mag;
            }
        }
        err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + pos, buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
    }
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_splice_erase(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint32_t start_f, uint32_t end_f) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || start_f >= end_f || end_f > s->frame_count) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    int16_t *buf = (int16_t *)st->sector512_words;
    memset(buf, 0, 512U);
    for (uint32_t pos = start_f; pos < end_f; pos += 256U) {
        uint32_t chunk = end_f - pos;
        if (chunk > 256U) chunk = 256U;
        int err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + pos, buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
    }
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_splice_cut(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx, uint32_t start_f, uint32_t end_f) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || start_f >= end_f || end_f > s->frame_count) return S760_INVALID;
    uint32_t cut_len = end_f - start_f;
    if (cut_len >= s->frame_count) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    int16_t *buf = (int16_t *)st->sector512_words;
    uint32_t tail = s->frame_count - end_f;
    for (uint32_t off = 0; off < tail; off += 256U) {
        uint32_t chunk = tail - off;
        if (chunk > 256U) chunk = 256U;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + end_f + off, buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + start_f + off, buf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
    }
    s->frame_count -= cut_len;
    if (s->loop_end > s->frame_count) s->loop_end = s->frame_count;
    if (s->loop_start >= s->loop_end) s->loop_start = 0U;
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_reverse(os_editor_ctx *ed, os_storage_ctx *st, uint8_t sample_idx) {
    if (!ed || !st || !st->media_open || sample_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *s = &st->loaded[sample_idx];
    if (!s->in_use || s->frame_count < 2U) return S760_INVALID;

    invalidate_undo_for(ed, st, sample_idx);
    int16_t *left = (int16_t *)st->sector512_words;
    int16_t *right = left + 128U;
    uint32_t half = s->frame_count / 2U;
    for (uint32_t off = 0; off < half; off += 128U) {
        uint32_t chunk = half - off;
        if (chunk > 128U) chunk = 128U;
        uint32_t r_off = s->frame_count - off - chunk;
        int err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + off, left, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        err = s760_wave_transfer(st->media, 0U, s->wave_word_addr + r_off, right, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        for (uint32_t i = 0; i < chunk; ++i) {
            int16_t tmp = left[i];
            left[i] = right[chunk - 1U - i];
            right[chunk - 1U - i] = tmp;
        }
        err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + off, left, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        err = s760_wave_transfer(st->media, 1U, s->wave_word_addr + r_off, right, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
    }
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_mix(os_editor_ctx *ed, os_storage_ctx *st, uint8_t dst_idx, uint8_t src_idx) {
    if (!ed || !st || !st->media_open || dst_idx >= st->loaded_count || src_idx >= st->loaded_count) return S760_INVALID;
    os_loaded_sample *d = &st->loaded[dst_idx];
    const os_loaded_sample *r = &st->loaded[src_idx];
    if (!d->in_use || !r->in_use || d->frame_count == 0U || r->frame_count == 0U) return S760_INVALID;

    invalidate_undo_for(ed, st, dst_idx);
    uint32_t len = (d->frame_count < r->frame_count) ? d->frame_count : r->frame_count;
    int16_t *dbuf = (int16_t *)st->sector512_words;
    int16_t *sbuf = dbuf + 128U;
    for (uint32_t pos = 0; pos < len; pos += 128U) {
        uint32_t chunk = len - pos;
        if (chunk > 128U) chunk = 128U;
        int err = s760_wave_transfer(st->media, 0U, d->wave_word_addr + pos, dbuf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        err = s760_wave_transfer(st->media, 0U, r->wave_word_addr + pos, sbuf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
        for (uint32_t i = 0; i < chunk; ++i) {
            int32_t sum = ((int32_t)dbuf[i] + (int32_t)sbuf[i]) >> 1;
            dbuf[i] = (int16_t)sum;
        }
        err = s760_wave_transfer(st->media, 1U, d->wave_word_addr + pos, dbuf, (unsigned)(chunk * 2U), OS_ED_TICKS);
        if (err != S760_OK) return err;
    }
    ed->wave_valid = 0U;
    return S760_OK;
}

int os_editor_mark(os_editor_ctx *ed, uint8_t slot, uint8_t screen, uint16_t focus_idx, uint8_t part_idx) {
    if (!ed || slot >= OS_MARK_SLOTS || screen >= OS_SCR_COUNT) return S760_INVALID;
    ed->marks[slot].screen = (uint8_t)(screen | 0x80U);
    ed->marks[slot].focus_idx = focus_idx;
    ed->marks[slot].part_idx = part_idx;
    return S760_OK;
}

int os_editor_jump(const os_editor_ctx *ed, uint8_t slot, uint8_t *screen, uint16_t *focus_idx, uint8_t *part_idx) {
    if (!ed || slot >= OS_MARK_SLOTS || !(ed->marks[slot].screen & 0x80U)) return S760_NOT_READY;
    if (screen) *screen = (uint8_t)(ed->marks[slot].screen & 0x7FU);
    if (focus_idx) *focus_idx = ed->marks[slot].focus_idx;
    if (part_idx) *part_idx = ed->marks[slot].part_idx;
    return S760_OK;
}

uint16_t os_editor_run_service_diag(os_editor_ctx *ed, const os_storage_ctx *st, const os_engine_ctx *eng) {
    uint16_t mask = 0x0001U; /* bit0: CPU/RAM alive */
    if (st && st->media_open) mask |= 0x0002U; /* bit1: Wave/Media bus ready */
    if (eng && eng->synth.max_voices > 0U) mask |= 0x0004U; /* bit2: Synth voice engine ready */
    if (eng && eng->master_tune_tenths_hz >= 4153U && eng->master_tune_tenths_hz <= 4662U) mask |= 0x0008U; /* bit3: System tuning valid */
    if (ed) {
        mask |= 0x0010U; /* bit4: Editor/Mark subsystem ready */
        ed->service_diag_mask = mask;
    }
    return mask;
}
