#include "os_wav.h"
#include <string.h>

#ifdef __clang__
static uint8_t os_wav_parse_note_name(const char *filename, uint8_t default_key);
#endif

static inline uint16_t rd16(const uint8_t *p) {
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static inline uint32_t rd32(const uint8_t *p) {
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static inline int is_wav_dir_entry(const uint8_t *e) {
    if (e[0] == 0x00U || e[0] == 0xE5U) return 0;
    if (e[11] & 0x18U) return 0; /* Volume label or directory */
    if ((e[11] & 0x0FU) == 0x0FU) return 0; /* LFN entry */
    return (e[8] == 'W' || e[8] == 'w')
        && (e[9] == 'A' || e[9] == 'a')
        && (e[10] == 'V' || e[10] == 'v');
}

static void format_83_name(const uint8_t *e, char out[13]) {
    unsigned n = 0;
    for (unsigned i = 0; i < 8U && e[i] != ' '; ++i) out[n++] = (char)e[i];
    out[n++] = '.';
    for (unsigned i = 8U; i < 11U && e[i] != ' '; ++i) out[n++] = (char)e[i];
    out[n] = '\0';
}

static int parse_bpb(os_fat16_fs *fs, uint32_t part_lba) {
    int err = fs->read_sector(fs->read_context, part_lba, fs->scratch512);
    if (err != S760_OK) return err;
    const uint8_t *b = fs->scratch512;
    if (b[510] != 0x55U || b[511] != 0xAAU) return S760_INVALID;
    uint16_t bps = rd16(b + 11);
    uint8_t spc = b[13];
    uint16_t rsvd = rd16(b + 14);
    uint8_t nfats = b[16];
    uint16_t root_ent = rd16(b + 17);
    uint16_t tot16 = rd16(b + 19);
    uint16_t spf = rd16(b + 22);
    uint32_t tot32 = rd32(b + 32);
    if (bps != 512U || spc == 0U || (spc & (spc - 1U)) != 0U || rsvd == 0U || nfats == 0U || root_ent == 0U || spf == 0U) {
        return S760_INVALID;
    }
    uint32_t root_sectors = ((uint32_t)root_ent * 32U + 511U) / 512U;
    uint32_t fat_lba = part_lba + rsvd;
    uint32_t root_lba = fat_lba + (uint32_t)nfats * spf;
    uint32_t data_lba = root_lba + root_sectors;
    if (data_lba >= fs->total_sectors) return S760_INVALID;

    uint32_t vol_secs = tot16 ? (uint32_t)tot16 : tot32;
    uint32_t max_part_secs = fs->total_sectors - part_lba;
    if (vol_secs == 0U || vol_secs > max_part_secs) vol_secs = max_part_secs;
    uint32_t hdr_secs = data_lba - part_lba;
    if (vol_secs <= hdr_secs) return S760_INVALID;
    uint32_t cluster_count = (vol_secs - hdr_secs) / (uint32_t)spc;
    if (cluster_count < 2U || cluster_count >= 65525U) {
        /* Reject empty volumes and FAT32 volumes (>= 65525 clusters) */
        return S760_UNSUPPORTED;
    }

    fs->part_lba = part_lba;
    fs->fat_lba = fat_lba;
    fs->root_lba = root_lba;
    fs->data_lba = data_lba;
    fs->sectors_per_cluster = spc;
    fs->root_entries = root_ent;
    fs->fat_sectors = spf;
    fs->num_fats = nfats;
    fs->cluster_count = cluster_count;
    fs->fat_type = (cluster_count < 4085U) ? 12U : 16U;
    return S760_OK;
}

int os_fat16_open(os_fat16_fs *fs, s760_sector512_read reader, void *context,
                  uint32_t total_sectors, uint8_t *scratch512) {
    if (!fs || !reader || !scratch512 || total_sectors < 16U) return S760_INVALID;
    memset(fs, 0, sizeof(*fs));
    fs->read_sector = reader;
    fs->read_context = context;
    fs->scratch512 = scratch512;
    fs->total_sectors = total_sectors;

    /* Try superfloppy BPB at LBA 0 first; if not BPB, check MBR partition 0. */
    int err = parse_bpb(fs, 0U);
    if (err != S760_OK) {
        err = reader(context, 0U, scratch512);
        if (err != S760_OK) return err;
        if (scratch512[510] != 0x55U || scratch512[511] != 0xAAU) return S760_INVALID;
        uint32_t p0_lba = rd32(scratch512 + 446 + 8);
        if (p0_lba == 0U || p0_lba >= total_sectors) return S760_INVALID;
        err = parse_bpb(fs, p0_lba);
        if (err != S760_OK) return err;
    }

    /* Count .WAV files in root directory */
    uint32_t root_sectors = ((uint32_t)fs->root_entries * 32U + 511U) / 512U;
    uint16_t count = 0;
    for (uint32_t s = 0; s < root_sectors; ++s) {
        err = reader(context, fs->root_lba + s, scratch512);
        if (err != S760_OK) return err;
        for (unsigned off = 0; off < 512U; off += 32U) {
            if (scratch512[off] == 0x00U) {
                fs->wav_count = count;
                return S760_OK;
            }
            if (is_wav_dir_entry(scratch512 + off)) count++;
        }
    }
    fs->wav_count = count;
    return S760_OK;
}

int os_fat16_read_wav_entry(os_fat16_fs *fs, uint16_t wav_index, os_fat16_file *out) {
    if (!fs || !out || wav_index >= fs->wav_count) return S760_INVALID;
    uint32_t root_sectors = ((uint32_t)fs->root_entries * 32U + 511U) / 512U;
    uint16_t seen = 0;
    for (uint32_t s = 0; s < root_sectors; ++s) {
        int err = fs->read_sector(fs->read_context, fs->root_lba + s, fs->scratch512);
        if (err != S760_OK) return err;
        for (unsigned off = 0; off < 512U; off += 32U) {
            const uint8_t *e = fs->scratch512 + off;
            if (e[0] == 0x00U) return S760_INVALID;
            if (is_wav_dir_entry(e)) {
                if (seen == wav_index) {
                    format_83_name(e, out->name);
                    out->first_cluster = rd16(e + 26);
                    out->file_size = rd32(e + 28);
                    return S760_OK;
                }
                seen++;
            }
        }
    }
    return S760_INVALID;
}

int os_fat_get_entry(os_fat16_fs *fs, uint16_t cluster, uint16_t *val_out) {
    if (!fs || !val_out || cluster < 2U || (uint32_t)cluster >= fs->cluster_count + 2UL) return S760_INVALID;
    if (fs->fat_type == 12U) {
        uint32_t byte_off = (uint32_t)cluster + ((uint32_t)cluster >> 1);
        uint32_t sec = byte_off / 512U;
        uint16_t off = (uint16_t)(byte_off % 512U);
        if (sec >= fs->fat_sectors) return S760_INVALID;
        int err = fs->read_sector(fs->read_context, fs->fat_lba + sec, fs->scratch512);
        if (err != S760_OK) return err;
        uint8_t lo = fs->scratch512[off];
        uint8_t hi;
        if (off == 511U) {
            if (sec + 1U >= fs->fat_sectors) return S760_INVALID;
            err = fs->read_sector(fs->read_context, fs->fat_lba + sec + 1U, fs->scratch512);
            if (err != S760_OK) return err;
            hi = fs->scratch512[0];
        } else {
            hi = fs->scratch512[off + 1U];
        }
        uint16_t raw = (uint16_t)lo | ((uint16_t)hi << 8);
        uint16_t v = (cluster & 1U) ? (uint16_t)(raw >> 4) : (uint16_t)(raw & 0x0FFFU);
        if (v >= 0x0FF0U && v <= 0x0FF7U) { *val_out = 0xFFF7U; return S760_OK; } /* reserved/bad cluster sentinel */
        *val_out = (v >= 0x0FF8U) ? 0xFFFFU : v;
        return S760_OK;
    }
    uint32_t byte_off = (uint32_t)cluster * 2U;
    uint32_t sec = byte_off / 512U;
    uint16_t off = (uint16_t)(byte_off % 512U);
    if (sec >= fs->fat_sectors) return S760_INVALID;
    int err = fs->read_sector(fs->read_context, fs->fat_lba + sec, fs->scratch512);
    if (err != S760_OK) return err;
    uint16_t v = rd16(fs->scratch512 + off);
    if (v >= 0xFFF0U && v <= 0xFFF7U) { *val_out = 0xFFF7U; return S760_OK; } /* reserved/bad cluster sentinel */
    *val_out = (v >= 0xFFF8U) ? 0xFFFFU : v;
    return S760_OK;
}

int os_fat_set_entry(os_fat16_fs *fs, s760_sector512_write writer, void *write_ctx,
                     uint16_t cluster, uint16_t val) {
    if (!fs || !writer || cluster < 2U || (uint32_t)cluster >= fs->cluster_count + 2UL) return S760_INVALID;
    uint8_t copies = fs->num_fats ? fs->num_fats : 1U;
    if (fs->fat_type == 12U) {
        uint16_t v12 = (val == 0x0FF7U || val == 0xFFF7U) ? 0x0FF7U
                     : ((val >= 0x0FF8U) ? 0x0FFFU : (uint16_t)(val & 0x0FFFU));
        uint32_t byte_off = (uint32_t)cluster + ((uint32_t)cluster >> 1);
        uint32_t sec = byte_off / 512U;
        uint16_t off = (uint16_t)(byte_off % 512U);
        if (sec >= fs->fat_sectors) return S760_INVALID;
        if (off == 511U && sec + 1U >= fs->fat_sectors) return S760_INVALID;
        for (uint8_t f = 0U; f < copies; ++f) {
            uint32_t base = fs->fat_lba + (uint32_t)f * fs->fat_sectors;
            int err = fs->read_sector(fs->read_context, base + sec, fs->scratch512);
            if (err != S760_OK) return err;
            if (off < 511U) {
                uint16_t cur = rd16(fs->scratch512 + off);
                uint16_t nw = (cluster & 1U)
                    ? (uint16_t)((cur & 0x000FU) | (v12 << 4))
                    : (uint16_t)((cur & 0xF000U) | v12);
                fs->scratch512[off]     = (uint8_t)(nw & 0xFFU);
                fs->scratch512[off + 1] = (uint8_t)(nw >> 8);
                err = writer(write_ctx, base + sec, fs->scratch512);
                if (err != S760_OK) return err;
            } else {
                /* 12-bit entry straddles sector boundary (byte 511 of sec, byte 0 of sec+1) */
                if (cluster & 1U) {
                    fs->scratch512[511] = (uint8_t)((fs->scratch512[511] & 0x0FU) | ((v12 & 0x0FU) << 4));
                } else {
                    fs->scratch512[511] = (uint8_t)(v12 & 0xFFU);
                }
                err = writer(write_ctx, base + sec, fs->scratch512);
                if (err != S760_OK) return err;
                err = fs->read_sector(fs->read_context, base + sec + 1U, fs->scratch512);
                if (err != S760_OK) return err;
                if (cluster & 1U) {
                    fs->scratch512[0] = (uint8_t)(v12 >> 4);
                } else {
                    fs->scratch512[0] = (uint8_t)((fs->scratch512[0] & 0xF0U) | ((v12 >> 8) & 0x0FU));
                }
                err = writer(write_ctx, base + sec + 1U, fs->scratch512);
                if (err != S760_OK) return err;
            }
        }
        return S760_OK;
    }
    uint32_t byte_off = (uint32_t)cluster * 2U;
    uint32_t sec = byte_off / 512U;
    uint16_t off = (uint16_t)(byte_off % 512U);
    if (sec >= fs->fat_sectors) return S760_INVALID;
    for (uint8_t f = 0U; f < copies; ++f) {
        uint32_t base = fs->fat_lba + (uint32_t)f * fs->fat_sectors;
        int err = fs->read_sector(fs->read_context, base + sec, fs->scratch512);
        if (err != S760_OK) return err;
        fs->scratch512[off]     = (uint8_t)(val & 0xFFU);
        fs->scratch512[off + 1] = (uint8_t)(val >> 8);
        err = writer(write_ctx, base + sec, fs->scratch512);
        if (err != S760_OK) return err;
    }
    return S760_OK;
}

static inline uint32_t cluster_to_lba(const os_fat16_fs *fs, uint16_t cluster) {
    return fs->data_lba + (uint32_t)(cluster - 2U) * fs->sectors_per_cluster;
}

/* Read `len` bytes at arbitrary byte `offset` within a FAT12/FAT16 file. */
static int fat_file_read_at(os_fat16_fs *fs, const os_fat16_file *file,
                            uint32_t offset, uint8_t *dst, uint32_t len) {
    if (len > file->file_size || offset > file->file_size - len) return S760_INVALID;
    uint32_t max_c = fs->cluster_count + 2UL;
    uint32_t clus_bytes = (uint32_t)fs->sectors_per_cluster * 512U;
    if (clus_bytes == 0U) return S760_INVALID;
    uint32_t target_clus_idx = offset / clus_bytes;
    if (target_clus_idx >= fs->cluster_count) return S760_IO;
    uint32_t in_clus = offset % clus_bytes;
    uint16_t clus = file->first_cluster;
    uint32_t steps = 0U;
    for (uint32_t c = 0U; c < target_clus_idx; ++c) {
        if (clus < 2U || (uint32_t)clus >= max_c || ++steps > fs->cluster_count) return S760_IO;
        uint16_t nxt = 0U;
        int err = os_fat_get_entry(fs, clus, &nxt);
        if (err != S760_OK) return err;
        clus = nxt;
    }
    uint32_t done = 0U;
    while (done < len) {
        if (clus < 2U || (uint32_t)clus >= max_c) return S760_IO;
        uint32_t sec_in_clus = in_clus / 512U;
        uint32_t off_in_sec = in_clus % 512U;
        uint32_t take = 512U - off_in_sec;
        if (take > len - done) take = len - done;
        int err = fs->read_sector(fs->read_context, cluster_to_lba(fs, clus) + sec_in_clus, fs->scratch512);
        if (err != S760_OK) return err;
        memcpy(dst + done, fs->scratch512 + off_in_sec, (size_t)take);
        done += take;
        in_clus += take;
        if (in_clus >= clus_bytes && done < len) {
            if (++steps > fs->cluster_count) return S760_IO;
            in_clus -= clus_bytes;
            uint16_t nxt = 0U;
            err = os_fat_get_entry(fs, clus, &nxt);
            if (err != S760_OK) return err;
            clus = nxt;
        }
    }
    return S760_OK;
}

int os_wav_inspect(os_fat16_fs *fs, const os_fat16_file *file, os_wav_info *out) {
    if (!fs || !file || !out || file->first_cluster < 2U || file->file_size < 44U) return S760_INVALID;
    memset(out, 0, sizeof(*out));
    out->root_key = os_wav_parse_note_name(file->name, 60U);
    out->loop_mode = 2U; /* one-shot unless smpl loop found */

    uint8_t hdr[12];
    int err = fat_file_read_at(fs, file, 0U, hdr, 12U);
    if (err != S760_OK) return err;
    if (memcmp(hdr, "RIFF", 4) != 0 || memcmp(hdr + 8, "WAVE", 4) != 0) return S760_INVALID;

    uint32_t pos = 12U;
    uint8_t got_fmt = 0, got_data = 0;
    uint16_t max_chunks = 64U;
    while (pos + 8U <= file->file_size && max_chunks--) {
        uint8_t chdr[8];
        err = fat_file_read_at(fs, file, pos, chdr, 8U);
        if (err != S760_OK) return err;
        uint32_t csize = rd32(chdr + 4U);
        if (memcmp(chdr, "fmt ", 4) == 0 && csize >= 16U && pos + 24U <= file->file_size) {
            uint8_t fbuf[16];
            err = fat_file_read_at(fs, file, pos + 8U, fbuf, 16U);
            if (err != S760_OK) return err;
            uint16_t fmt_tag = rd16(fbuf + 0U);
            if (fmt_tag != 1U) return S760_UNSUPPORTED; /* PCM only */
            out->channels = rd16(fbuf + 2U);
            out->sample_rate_hz = rd32(fbuf + 4U);
            out->bits_per_sample = rd16(fbuf + 14U);
            if ((out->channels != 1U && out->channels != 2U) || out->bits_per_sample != 16U) {
                return S760_UNSUPPORTED;
            }
            if (out->sample_rate_hz == 0UL) return S760_INVALID;
            if (out->sample_rate_hz > 65535UL) out->sample_rate_hz = 48000UL;
            got_fmt = 1;
        } else if (memcmp(chdr, "smpl", 4) == 0 && csize >= 36U && pos + 44U <= file->file_size) {
            uint8_t sbuf[60];
            uint32_t slen = (csize >= 60U && pos + 68U <= file->file_size) ? 60U : 36U;
            err = fat_file_read_at(fs, file, pos + 8U, sbuf, slen);
            if (err != S760_OK) return err;
            out->has_smpl = 1;
            uint32_t unity = rd32(sbuf + 12U);
            if (unity <= 127U) out->root_key = (uint8_t)unity;
            uint32_t nloops = rd32(sbuf + 28U);
            if (nloops >= 1U && slen >= 60U) {
                out->loop_start = rd32(sbuf + 44U);
                out->loop_end = rd32(sbuf + 48U);
                out->loop_mode = 0U; /* forward loop */
            }
        } else if (memcmp(chdr, "data", 4) == 0 && !got_data) {
            out->data_offset = pos + 8U;
            uint32_t max_avail = file->file_size - out->data_offset;
            out->data_bytes = (csize > max_avail) ? max_avail : csize;
            got_data = 1;
            /* Continue scanning in case a trailing "smpl" chunk appears after "data" */
        }
        uint32_t pad = csize & 1U;
        if (csize > file->file_size - pos - 8U) break;
        uint32_t step = 8U + csize + pad;
        if (step < 8U || pos > file->file_size - step) break;
        pos += step;
    }

    if (!got_fmt || !got_data) return S760_INVALID;
    uint32_t bytes_per_frame = (uint32_t)out->channels * 2U;
    out->frame_count = out->data_bytes / bytes_per_frame;
    if (out->loop_mode == 0U && (out->loop_end > out->frame_count || out->loop_end <= out->loop_start)) {
        out->loop_mode = 2U;
        out->loop_start = 0;
        out->loop_end = 0;
    }
    return S760_OK;
}

int os_wav_stream_pcm(os_fat16_fs *fs, const os_fat16_file *file, const os_wav_info *info,
                      os_wav_pcm_sink sink, void *sink_context, uint32_t *frames_streamed) {
    if (!fs || !file || !info || !sink) return S760_INVALID;
    if (info->channels != 1U && info->channels != 2U) return S760_UNSUPPORTED;
    if (frames_streamed) *frames_streamed = 0;

    uint16_t cluster = file->first_cluster;
    uint32_t file_pos = 0;
    uint32_t data_end = info->data_offset + info->data_bytes;
    if (data_end < info->data_offset || data_end > file->file_size) data_end = file->file_size;
    uint32_t total_frames = 0;
    int16_t pcm_buf[256];
    uint8_t rem_buf[4];
    uint8_t rem_len = 0U;
    uint32_t stride = (uint32_t)info->channels * 2U;
    uint32_t max_c = fs->cluster_count + 2UL;
    uint32_t max_clusters = fs->cluster_count ? (fs->cluster_count + 2U) : 65535U;

    while (cluster >= 2U && (uint32_t)cluster < max_c && file_pos < data_end && max_clusters--) {
        uint32_t base_lba = cluster_to_lba(fs, cluster);
        for (uint16_t s = 0; s < fs->sectors_per_cluster && file_pos < data_end; ++s) {
            int err = fs->read_sector(fs->read_context, base_lba + s, fs->scratch512);
            if (err != S760_OK) return err;
            uint32_t sec_start = file_pos;
            uint32_t sec_end = file_pos + 512U;
            if (sec_end > info->data_offset && sec_start < data_end) {
                uint32_t lo = (sec_start < info->data_offset) ? (info->data_offset - sec_start) : 0U;
                uint32_t hi = (sec_end > data_end) ? (data_end - sec_start) : 512U;
                uint16_t n = 0;
                uint32_t off = lo;
                /* Finish any partial frame straddling the previous 512-byte sector boundary */
                if (rem_len > 0U) {
                    while (rem_len < stride && off < hi) {
                        rem_buf[rem_len++] = fs->scratch512[off++];
                    }
                    if (rem_len == stride) {
                        if (info->channels == 2U) {
                            int32_t l = (int16_t)rd16(rem_buf);
                            int32_t r = (int16_t)rd16(rem_buf + 2U);
                            pcm_buf[n++] = (int16_t)((l + r) >> 1);
                        } else {
                            pcm_buf[n++] = (int16_t)rd16(rem_buf);
                        }
                        rem_len = 0U;
                    }
                }
                while (off + stride <= hi) {
                    if (info->channels == 2U) {
                        int32_t l = (int16_t)rd16(fs->scratch512 + off);
                        int32_t r = (int16_t)rd16(fs->scratch512 + off + 2U);
                        pcm_buf[n++] = (int16_t)((l + r) >> 1);
                    } else {
                        pcm_buf[n++] = (int16_t)rd16(fs->scratch512 + off);
                    }
                    off += stride;
                }
                while (off < hi && rem_len < 4U) {
                    rem_buf[rem_len++] = fs->scratch512[off++];
                }
                if (n > 0) {
                    err = sink(sink_context, pcm_buf, n);
                    if (err != S760_OK) return err;
                    total_frames += n;
                }
            }
            file_pos = sec_end;
        }
        if (file_pos < data_end) {
            uint16_t next = 0;
            int err = os_fat_get_entry(fs, cluster, &next);
            if (err != S760_OK) return err;
            cluster = next;
        }
    }
    if (frames_streamed) *frames_streamed = total_frames;
    /* Do not silently return OK if the cluster chain ended before reaching data_end */
    if (file_pos < data_end) return S760_IO;
    return S760_OK;
}

#ifdef __clang__
static
#endif
uint8_t os_wav_parse_note_name(const char *filename, uint8_t default_key) {
    if (!filename) return default_key;
    static const int8_t letter_semi[7] = { 9, 11, 0, 2, 4, 5, 7 }; /* A B C D E F G */
    for (const char *p = filename; *p && *p != '.'; ++p) {
        char c = *p;
        if (c >= 'a' && c <= 'g') c = (char)(c - 'a' + 'A');
        if (c < 'A' || c > 'G') continue;
        /* Require separator before note token unless at start of string */
        if (p != filename && p[-1] != '_' && p[-1] != '-' && p[-1] != ' ') continue;
        const char *q = p + 1;
        int semi = letter_semi[c - 'A'];
        if (*q == '#' || *q == 'S' || *q == 's') { semi += 1; q++; }
        else if (*q == 'b') { semi -= 1; q++; }
        int neg = 0;
        if (*q == '-') { neg = 1; q++; }
        if (*q >= '0' && *q <= '9') {
            int oct = (*q - '0');
            if (neg) oct = -oct;
            /* Ensure end of token */
            char after = q[1];
            if (after == '\0' || after == '.' || after == '_' || after == '-' || after == ' ') {
                int midi = (oct + 1) * 12 + semi;
                if (midi >= 0 && midi <= 127) return (uint8_t)midi;
            }
        }
    }
    return default_key;
}
