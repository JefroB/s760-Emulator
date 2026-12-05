#include "os_wav.h"
#include <string.h>

static uint16_t rd16(const uint8_t *p) {
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static uint32_t rd32(const uint8_t *p) {
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static int is_wav_dir_entry(const uint8_t *e) {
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
    uint16_t spf = rd16(b + 22);
    if (bps != 512U || spc == 0U || (spc & (spc - 1U)) != 0U || rsvd == 0U || nfats == 0U || root_ent == 0U || spf == 0U) {
        return S760_INVALID;
    }
    uint32_t root_sectors = ((uint32_t)root_ent * 32U + 511U) / 512U;
    uint32_t fat_lba = part_lba + rsvd;
    uint32_t root_lba = fat_lba + (uint32_t)nfats * spf;
    uint32_t data_lba = root_lba + root_sectors;
    if (data_lba >= fs->total_sectors) return S760_INVALID;

    fs->part_lba = part_lba;
    fs->fat_lba = fat_lba;
    fs->root_lba = root_lba;
    fs->data_lba = data_lba;
    fs->sectors_per_cluster = spc;
    fs->root_entries = root_ent;
    fs->fat_sectors = spf;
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

static int fat16_next_cluster(os_fat16_fs *fs, uint16_t cluster, uint16_t *next_out) {
    uint32_t byte_off = (uint32_t)cluster * 2U;
    uint32_t sec = byte_off / 512U;
    uint16_t off = (uint16_t)(byte_off % 512U);
    if (sec >= fs->fat_sectors) return S760_INVALID;
    int err = fs->read_sector(fs->read_context, fs->fat_lba + sec, fs->scratch512);
    if (err != S760_OK) return err;
    *next_out = rd16(fs->scratch512 + off);
    return S760_OK;
}

static uint32_t cluster_to_lba(const os_fat16_fs *fs, uint16_t cluster) {
    return fs->data_lba + (uint32_t)(cluster - 2U) * fs->sectors_per_cluster;
}

int os_wav_inspect(os_fat16_fs *fs, const os_fat16_file *file, os_wav_info *out) {
    if (!fs || !file || !out || file->first_cluster < 2U || file->file_size < 44U) return S760_INVALID;
    memset(out, 0, sizeof(*out));
    out->root_key = os_wav_parse_note_name(file->name, 60U);
    out->loop_mode = 2U; /* one-shot unless smpl loop found */

    /* Read first sector of the WAV file (covers RIFF + fmt + smpl/data headers in standard WAVs). */
    uint32_t lba = cluster_to_lba(fs, file->first_cluster);
    int err = fs->read_sector(fs->read_context, lba, fs->scratch512);
    if (err != S760_OK) return err;
    const uint8_t *b = fs->scratch512;

    if (memcmp(b, "RIFF", 4) != 0 || memcmp(b + 8, "WAVE", 4) != 0) return S760_INVALID;

    uint32_t pos = 12U;
    uint8_t got_fmt = 0, got_data = 0;
    while (pos + 8U <= 512U && pos + 8U <= file->file_size) {
        uint32_t csize = rd32(b + pos + 4U);
        if (memcmp(b + pos, "fmt ", 4) == 0 && pos + 24U <= 512U) {
            uint16_t fmt_tag = rd16(b + pos + 8U);
            if (fmt_tag != 1U) return S760_UNSUPPORTED; /* PCM only */
            out->channels = rd16(b + pos + 10U);
            out->sample_rate_hz = rd32(b + pos + 12U);
            out->bits_per_sample = rd16(b + pos + 22U);
            if ((out->channels != 1U && out->channels != 2U) || out->bits_per_sample != 16U) {
                return S760_UNSUPPORTED;
            }
            got_fmt = 1;
        } else if (memcmp(b + pos, "smpl", 4) == 0 && pos + 44U <= 512U) {
            out->has_smpl = 1;
            uint32_t unity = rd32(b + pos + 20U);
            if (unity <= 127U) out->root_key = (uint8_t)unity;
            uint32_t nloops = rd32(b + pos + 36U);
            if (nloops >= 1U && pos + 68U <= 512U) {
                out->loop_start = rd32(b + pos + 52U);
                out->loop_end = rd32(b + pos + 56U);
                out->loop_mode = 0U; /* forward loop */
            }
        } else if (memcmp(b + pos, "data", 4) == 0) {
            out->data_offset = pos + 8U;
            out->data_bytes = csize;
            got_data = 1;
            break;
        }
        uint32_t step = 8U + csize + (csize & 1U);
        if (step < 8U || pos + step <= pos) break;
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
    if (frames_streamed) *frames_streamed = 0;

    uint16_t cluster = file->first_cluster;
    uint32_t file_pos = 0;
    uint32_t data_end = info->data_offset + info->data_bytes;
    uint32_t total_frames = 0;
    int16_t pcm_buf[256];
    uint16_t max_clusters = 4096U;

    while (cluster >= 2U && cluster < 0xFFF8U && file_pos < data_end && max_clusters--) {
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
                uint32_t stride = (uint32_t)info->channels * 2U;
                for (uint32_t off = lo; off + stride <= hi; off += stride) {
                    pcm_buf[n++] = (int16_t)rd16(fs->scratch512 + off);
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
            int err = fat16_next_cluster(fs, cluster, &next);
            if (err != S760_OK) return err;
            cluster = next;
        }
    }
    if (frames_streamed) *frames_streamed = total_frames;
    return S760_OK;
}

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
