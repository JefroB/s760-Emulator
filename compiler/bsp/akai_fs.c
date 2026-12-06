#include <s760/akai_fs.h>

static uint16_t rd16(const uint8_t *p) {
 return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}
static uint32_t rd24(const uint8_t *p) {
 return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16);
}
static uint32_t rd32(const uint8_t *p) {
 return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
  | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

void s760_akai_decode_name(const uint8_t src12[12], char out13[13]) {
 static const char alpha[41] = "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ#+-.";
 for (unsigned i = 0; i < 12U; ++i) {
  uint8_t b = src12[i];
  out13[i] = (b < 41U) ? alpha[b] : '?';
 }
 unsigned end = 12U;
 while (end > 0U && out13[end - 1U] == ' ') --end;
 out13[end] = '\0';
}

static int read_part_bytes(s760_akai_fs *fs, uint32_t byte_off, uint8_t *dst, uint16_t len) {
 while (len > 0U) {
  uint32_t sec = fs->partition_base_sector + (byte_off >> 9);
  unsigned off = (unsigned)(byte_off & 511UL);
  if (sec >= fs->total_sectors) return S760_IO;
  int e = fs->read_sector(fs->read_context, sec, fs->scratch512);
  if (e) return e;
  uint16_t take = (uint16_t)(512U - off);
  if (take > len) take = len;
  for (uint16_t i = 0; i < take; ++i) dst[i] = fs->scratch512[off + i];
  dst += take;
  byte_off += take;
  len = (uint16_t)(len - take);
 }
 return S760_OK;
}

static int read_akai_fat(s760_akai_fs *fs, uint16_t block, uint16_t *next_out) {
 if (block >= fs->partition_blocks) return S760_IO;
 uint8_t raw[2];
 int e = read_part_bytes(fs, 0x070AUL + (uint32_t)block * 2UL, raw, 2U);
 if (e) return e;
 *next_out = rd16(raw);
 return S760_OK;
}

int s760_akai_open(s760_akai_fs *fs, s760_sector512_read reader, void *context,
 uint32_t total_sectors, uint32_t partition_base_sector, uint8_t *scratch512) {
 if (!fs || !reader || !scratch512 || total_sectors < 64UL || partition_base_sector >= total_sectors)
  return S760_INVALID;
 fs->read_sector = reader;
 fs->read_context = context;
 fs->scratch512 = scratch512;
 fs->total_sectors = total_sectors;
 fs->partition_base_sector = partition_base_sector;
 fs->partition_blocks = 0;
 fs->volume_count = 0;

 uint8_t hdr[2];
 int e = read_part_bytes(fs, 0UL, hdr, 2U);
 if (e) return e;
 uint16_t pblocks = rd16(hdr);
 uint32_t avail_blocks = (total_sectors - partition_base_sector) / S760_AKAI_BLOCK_SECTORS;
 if (pblocks < 4U || pblocks > 8192U || (uint32_t)pblocks > avail_blocks) return S760_UNSUPPORTED;

 /* Verify at least one valid volume entry (type 1=S1000 or 3=S3000, start_block >= 3). */
 uint16_t vols = 0;
 for (uint16_t i = 0; i < 100U; ++i) {
  uint8_t ve[16];
  e = read_part_bytes(fs, 0x00CAUL + (uint32_t)i * 16UL, ve, 16U);
  if (e) return e;
  uint16_t vtype = rd16(ve + 12U);
  uint16_t vblk = rd16(ve + 14U);
  if ((vtype == 1U || vtype == 3U) && vblk >= 3U && vblk < pblocks) ++vols;
 }
 if (vols == 0U) return S760_UNSUPPORTED;

 fs->partition_blocks = pblocks;
 fs->volume_count = vols;
 return S760_OK;
}

int s760_akai_read_volume(s760_akai_fs *fs, uint16_t volume_index, s760_akai_volume *out) {
 if (!fs || !out || fs->partition_blocks == 0U) return S760_INVALID;
 uint16_t seen = 0;
 for (uint16_t i = 0; i < 100U; ++i) {
  uint8_t ve[16];
  int e = read_part_bytes(fs, 0x00CAUL + (uint32_t)i * 16UL, ve, 16U);
  if (e) return e;
  uint16_t vtype = rd16(ve + 12U);
  uint16_t vblk = rd16(ve + 14U);
  if ((vtype == 1U || vtype == 3U) && vblk >= 3U && vblk < fs->partition_blocks) {
   if (seen == volume_index) {
    s760_akai_decode_name(ve, out->name);
    out->index = i;
    out->type = vtype;
    out->start_block = vblk;
    return S760_OK;
   }
   ++seen;
  }
 }
 return S760_INVALID;
}

int s760_akai_read_entry(s760_akai_fs *fs, const s760_akai_volume *vol, uint16_t entry_index, s760_akai_entry *out) {
 if (!fs || !vol || !out || fs->partition_blocks == 0U) return S760_INVALID;
 if (vol->start_block < 3U || vol->start_block >= fs->partition_blocks || entry_index >= 128U)
  return S760_INVALID;
 uint8_t raw[24];
 uint32_t off = (uint32_t)vol->start_block * S760_AKAI_BLOCK_BYTES + (uint32_t)entry_index * 24UL;
 int e = read_part_bytes(fs, off, raw, 24U);
 if (e) return e;
 uint8_t ftype = raw[16U];
 if (ftype == 0U) return S760_NOT_READY; /* empty slot */
 s760_akai_decode_name(raw, out->name);
 out->index = entry_index;
 /* Real Akai S1000/S3000 CD-ROMs set bit 7 on file types (0xF3='s'|0x80, 0xF0='p'|0x80). */
 out->type = (uint8_t)(ftype & 0x7FU);
 out->size_bytes = rd24(raw + 17U);
 out->start_block = rd16(raw + 20U);
 if (out->start_block < 3U || out->start_block >= fs->partition_blocks) return S760_IO;
 return S760_OK;
}

static int read_file_span(s760_akai_fs *fs, uint16_t start_block, uint32_t file_size,
 uint32_t file_offset, uint8_t *dst, uint16_t len) {
 if (file_offset + len > file_size) return S760_IO;
 uint16_t blk = start_block;
 uint32_t skip_blocks = file_offset / S760_AKAI_BLOCK_BYTES;
 uint16_t tort = blk, steps = 0;
 for (uint32_t i = 0; i < skip_blocks; ++i) {
  if (blk < 3U || blk >= fs->partition_blocks) return S760_IO;
  int e = read_akai_fat(fs, blk, &blk);
  if (e) return e;
  if (blk == tort) return S760_IO;
  ++steps;
  if ((steps & (steps - 1U)) == 0U) tort = blk;
 }
 uint32_t in_blk = file_offset % S760_AKAI_BLOCK_BYTES;
 while (len > 0U) {
  if (blk < 3U || blk >= fs->partition_blocks) return S760_IO;
  uint16_t take = (uint16_t)(S760_AKAI_BLOCK_BYTES - in_blk);
  if (take > len) take = len;
  int e = read_part_bytes(fs, (uint32_t)blk * S760_AKAI_BLOCK_BYTES + in_blk, dst, take);
  if (e) return e;
  dst += take;
  len = (uint16_t)(len - take);
  in_blk = 0;
  if (len > 0U) {
   e = read_akai_fat(fs, blk, &blk);
   if (e) return e;
  }
 }
 return S760_OK;
}

int s760_akai_read_sample(s760_akai_fs *fs, const s760_akai_entry *entry, s760_akai_sample *out) {
 if (!fs || !entry || !out) return S760_INVALID;
 if (entry->type != 's' && entry->type != 'S') return S760_UNSUPPORTED;
 if (entry->size_bytes < 150UL) return S760_IO;
 uint8_t h[150];
 int e = read_file_span(fs, entry->start_block, entry->size_bytes, 0UL, h, 150U);
 if (e) return e;
 if (h[0] != 3U) return S760_IO;
 s760_akai_decode_name(h + 3U, out->name);
 out->root_key = h[2U];
 out->num_loops = h[16U];
 out->playback_type = h[20U];
 out->tune_cents = (int8_t)h[21U];
 out->tune_semis = (int8_t)h[22U];
 out->sample_count = rd32(h + 26U);
 out->start_offset = rd32(h + 30U);
 out->end_offset = rd32(h + 34U);
 out->loop_end = rd32(h + 38U);
 out->loop_length_frac = rd16(h + 42U);
 out->loop_length = rd32(h + 44U);
 out->sample_rate_hz = rd16(h + 138U);
 if (out->sample_rate_hz == 0U) out->sample_rate_hz = (h[1U] == 0U) ? 22050U : 44100U;
 out->start_block = entry->start_block;
 out->file_size_bytes = entry->size_bytes;
 uint32_t max_frames = (entry->size_bytes - 150UL) / 2UL;
 if (out->sample_count == 0UL || out->sample_count > max_frames) {
  out->sample_count = max_frames;
 }
 return S760_OK;
}

int s760_akai_read_program(s760_akai_fs *fs, const s760_akai_entry *entry, s760_akai_program *out) {
 if (!fs || !entry || !out) return S760_INVALID;
 if (entry->type != 'p' && entry->type != 'P') return S760_UNSUPPORTED;
 if (entry->size_bytes < 150UL) return S760_IO;
 uint8_t h[150];
 int e = read_file_span(fs, entry->start_block, entry->size_bytes, 0UL, h, 150U);
 if (e) return e;
 if (h[0] != 1U) return S760_IO;
 s760_akai_decode_name(h + 3U, out->name);
 out->midi_program = h[15U];
 out->midi_channel = h[16U];
 out->polyphony = h[17U];
 out->num_keygroups = h[42U];
 out->start_block = entry->start_block;
 out->file_size_bytes = entry->size_bytes;
 if (150UL + (uint32_t)out->num_keygroups * 150UL > entry->size_bytes) return S760_IO;
 return S760_OK;
}

int s760_akai_read_keygroup(s760_akai_fs *fs, const s760_akai_program *prog, uint8_t kg_index, s760_akai_keygroup *out) {
 if (!fs || !prog || !out || kg_index >= prog->num_keygroups) return S760_INVALID;
 uint8_t k[150];
 int e = read_file_span(fs, prog->start_block, prog->file_size_bytes,
  150UL + (uint32_t)kg_index * 150UL, k, 150U);
 if (e) return e;
 if (k[0] != 2U) return S760_IO;
 out->low_key = k[3U];
 out->high_key = k[4U];
 out->tune_cents = (int8_t)k[5U];
 out->tune_semis = (int8_t)k[6U];
 out->filter_cutoff = k[7U];
 for (unsigned i = 0; i < 4U; ++i) out->amp_env[i] = k[12U + i];
 s760_akai_decode_name(k + 34U, out->zone1_sample);
 out->zone1_low_vel = k[46U];
 out->zone1_high_vel = k[47U];
 /* Check if velocity zone 2..4 carries a non-space sample name (24 bytes per zone). */
 out->extra_zones_present = 0;
 for (unsigned z = 1U; z < 4U; ++z) {
  if (k[34U + z * 24U] != 10U && k[34U + z * 24U] != 0U) out->extra_zones_present = 1U;
 }
 return S760_OK;
}

int s760_akai_stream_sample_pcm(s760_akai_fs *fs, const s760_akai_sample *sample,
 s760_akai_pcm_sink sink, void *sink_context, uint32_t *frames_streamed) {
 if (frames_streamed) *frames_streamed = 0;
 if (!fs || !sample || !sink) return S760_INVALID;
 uint32_t total_bytes = 150UL + sample->sample_count * 2UL;
 uint32_t need_blocks = (total_bytes + S760_AKAI_BLOCK_BYTES - 1UL) / S760_AKAI_BLOCK_BYTES;

 /* Pass 1: validate FAT chain (bounds + Brent cycle detection). */
 uint16_t cur = sample->start_block, tort = cur, steps = 0;
 uint32_t file_blocks = (sample->file_size_bytes + S760_AKAI_BLOCK_BYTES - 1UL) / S760_AKAI_BLOCK_BYTES;
 if (file_blocks < need_blocks) file_blocks = need_blocks;
 for (uint32_t i = 0; i < need_blocks; ++i) {
  if (cur < 3U || cur >= fs->partition_blocks) return S760_IO;
  uint16_t nxt = 0;
  int e = read_akai_fat(fs, cur, &nxt);
  if (e) return e;
  if (i + 1UL < need_blocks) {
   if (nxt >= 0x8000U || nxt == 0x4000U || nxt == 0U || nxt == tort) return S760_IO;
   ++steps;
   if ((steps & (steps - 1U)) == 0U) tort = nxt;
  } else if (nxt < 0x8000U && nxt != 0x4000U && nxt != 0U) {
   /* Trailing blocks beyond sample_count: ensure the remainder terminates without cycling. */
   uint16_t tail = nxt;
   for (uint32_t j = need_blocks; j <= file_blocks + 4UL; ++j) {
    if (tail == tort || tail == sample->start_block) return S760_IO;
    if (tail < 3U || tail >= fs->partition_blocks) return S760_IO;
    uint16_t tnext = 0;
    e = read_akai_fat(fs, tail, &tnext);
    if (e) return e;
    if (tnext >= 0x8000U || tnext == 0x4000U || tnext == 0U) { nxt = tnext; break; }
    ++steps;
    if ((steps & (steps - 1U)) == 0U) tort = tail;
    tail = tnext;
   }
   if (nxt < 0x8000U && nxt != 0x4000U && nxt != 0U) return S760_IO;
  }
  cur = nxt;
 }

 /* Pass 2: stream 16-bit LE PCM frames starting at file byte offset 150. */
 uint32_t remaining = sample->sample_count;
 uint32_t emitted = 0;
 uint32_t skip = 150UL;
 _Alignas(2) int16_t chunk[64];
 cur = sample->start_block;
 while (remaining > 0UL) {
  uint32_t blk_sec = fs->partition_base_sector + (uint32_t)cur * S760_AKAI_BLOCK_SECTORS;
  for (unsigned s = 0; s < S760_AKAI_BLOCK_SECTORS && remaining > 0UL; ++s) {
   int e = fs->read_sector(fs->read_context, blk_sec + s, fs->scratch512);
   if (e) return e;
   unsigned off = 0;
   if (skip > 0UL) {
    if (skip >= 512UL) { skip -= 512UL; continue; }
    off = (unsigned)skip;
    skip = 0;
   }
   uint16_t avail = (uint16_t)((512U - off) / 2U);
   if ((uint32_t)avail > remaining) avail = (uint16_t)remaining;
   if (((uintptr_t)(fs->scratch512 + off) & 1U) == 0U) {
    /* Zero-copy 2-byte-aligned 512B transfer (4x fewer wave_transfer calls!) */
    e = sink(sink_context, (const int16_t *)(const void *)(fs->scratch512 + off), avail);
    if (e) return e;
    emitted += avail;
    remaining -= avail;
   } else {
    uint16_t pos = 0;
    while (pos < avail) {
     uint16_t batch = (uint16_t)(avail - pos);
     if (batch > 64U) batch = 64U;
     for (uint16_t i = 0; i < batch; ++i) {
      chunk[i] = (int16_t)rd16(fs->scratch512 + off + (pos + i) * 2U);
     }
     e = sink(sink_context, chunk, batch);
     if (e) return e;
     pos = (uint16_t)(pos + batch);
     emitted += batch;
     remaining -= batch;
    }
   }
  }
  if (remaining > 0UL) {
   int e = read_akai_fat(fs, cur, &cur);
   if (e) return e;
  }
 }
 if (frames_streamed) *frames_streamed = emitted;
 return S760_OK;
}

int s760_akai_resample_linear(const int16_t *in_pcm, uint32_t in_frames, uint32_t in_rate_hz,
 int16_t *out_pcm, uint32_t out_capacity, uint32_t out_rate_hz, uint32_t *out_frames) {
 if (out_frames) *out_frames = 0;
 if (!in_pcm || !out_pcm || in_frames < 2UL || !in_rate_hz || !out_rate_hz) return S760_INVALID;
 uint64_t expected = ((uint64_t)in_frames * (uint64_t)out_rate_hz + (uint64_t)(in_rate_hz / 2UL)) / (uint64_t)in_rate_hz;
 if (expected == 0ULL || expected > (uint64_t)out_capacity) return S760_CAPACITY;
 uint32_t n = (uint32_t)expected;
 for (uint32_t i = 0; i < n; ++i) {
  uint64_t num = (uint64_t)i * (uint64_t)in_rate_hz;
  uint32_t idx = (uint32_t)(num / (uint64_t)out_rate_hz);
  uint32_t rem = (uint32_t)(num % (uint64_t)out_rate_hz);
  if (idx >= in_frames - 1UL) {
   out_pcm[i] = in_pcm[in_frames - 1UL];
  } else {
   int32_t a = in_pcm[idx];
   int32_t b = in_pcm[idx + 1UL];
   int32_t diff = b - a;
   out_pcm[i] = (int16_t)(a + (int32_t)(((int64_t)diff * (int64_t)rem) / (int64_t)out_rate_hz));
  }
 }
 if (out_frames) *out_frames = n;
 return S760_OK;
}

static uint32_t scale_pos(uint32_t pos, uint32_t src_rate, uint32_t dst_rate) {
 if (src_rate == dst_rate || !src_rate) return pos;
 return (uint32_t)(((uint64_t)pos * (uint64_t)dst_rate + (uint64_t)(src_rate / 2UL)) / (uint64_t)src_rate);
}

int s760_akai_sample_to_roland(const s760_akai_sample *akai, uint32_t target_rate_hz,
 s760_roland_sample_info *roland_out, s760_akai_convert_report *report_out) {
 if (!akai || !roland_out || !report_out || !target_rate_hz) return S760_INVALID;
 uint16_t flags = S760_AKAI_CONV_NONE;
 uint32_t src_rate = akai->sample_rate_hz ? (uint32_t)akai->sample_rate_hz : 44100UL;
 if (src_rate != target_rate_hz) flags |= S760_AKAI_CONV_RESAMPLED;
 if (akai->num_loops > 1U) flags |= S760_AKAI_CONV_MULTI_LOOP;
 if (akai->loop_length_frac != 0U) flags |= S760_AKAI_CONV_LOOP_FRAC;
 if (akai->tune_cents != 0) flags |= S760_AKAI_CONV_FINE_TUNE;

 uint32_t dst_frames = scale_pos(akai->sample_count, src_rate, target_rate_hz);
 uint32_t start_f = scale_pos(akai->start_offset, src_rate, target_rate_hz);
 uint32_t end_f = akai->end_offset ? scale_pos(akai->end_offset, src_rate, target_rate_hz) : dst_frames;
 uint32_t loop_end_f = (akai->num_loops && akai->loop_end)
  ? scale_pos(akai->loop_end, src_rate, target_rate_hz) : end_f;
 uint32_t loop_len_f = akai->num_loops ? scale_pos(akai->loop_length, src_rate, target_rate_hz) : 0UL;
 uint32_t loop_start_f = (loop_len_f <= loop_end_f) ? (loop_end_f - loop_len_f) : start_f;

 for (unsigned i = 0; i < 13U; ++i) roland_out->name[i] = akai->name[i];
 roland_out->name[13] = '\0';
 roland_out->index = 0;
 roland_out->start_frame = start_f;
 roland_out->loop_start_frame = loop_start_f;
 roland_out->loop_end_frame = loop_end_f;
 roland_out->release_start_frame = loop_end_f;
 roland_out->release_end_frame = end_f;
 roland_out->loop_mode = (akai->num_loops && (akai->playback_type == 0U || akai->playback_type == 1U)) ? 0U : 2U;
 roland_out->rate_code = (target_rate_hz == 48000UL) ? 0U : 1U;
 roland_out->root_key = akai->root_key <= 127U ? akai->root_key : 60U;
 roland_out->first_cluster = 0;
 roland_out->cluster_count = (uint16_t)((dst_frames * 2UL + S760_ROLAND_CLUSTER_BYTES - 1UL) / S760_ROLAND_CLUSTER_BYTES);
 if (roland_out->cluster_count == 0U) roland_out->cluster_count = 1U;
 roland_out->sample_rate_hz = target_rate_hz;

 report_out->flags = flags;
 report_out->source_rate_hz = src_rate;
 report_out->target_rate_hz = target_rate_hz;
 report_out->source_frames = akai->sample_count;
 report_out->target_frames = dst_frames;
 return S760_OK;
}

int s760_akai_keygroup_to_partial(const s760_akai_keygroup *kg, const char *name,
 s760_roland_partial_info *partial_out, s760_akai_convert_report *report_out) {
 if (!kg || !partial_out || !report_out) return S760_INVALID;
 uint16_t flags = S760_AKAI_CONV_FILTER_SCALED | S760_AKAI_CONV_ENV_SCALED;
 if (kg->extra_zones_present) flags |= S760_AKAI_CONV_MULTI_VEL_ZONE;
 if (kg->tune_cents != 0) flags |= S760_AKAI_CONV_FINE_TUNE;

 unsigned i = 0;
 if (name) { for (; i < 16U && name[i]; ++i) partial_out->name[i] = name[i]; }
 partial_out->name[i] = '\0';
 partial_out->index = 0;
 partial_out->coarse_tune = kg->tune_semis;
 partial_out->tvf_mode = 0U; /* LPF */
 uint8_t fc = kg->filter_cutoff > 99U ? 99U : kg->filter_cutoff;
 partial_out->tvf_cutoff = (uint8_t)(((uint16_t)fc * 127U + 49U) / 99U);
 partial_out->tvf_resonance = 0U;
 for (unsigned j = 0; j < 4U; ++j) {
  uint8_t v = kg->amp_env[j] > 99U ? 99U : kg->amp_env[j];
  partial_out->tvf_env_level[j] = (uint8_t)(((uint16_t)v * 127U + 49U) / 99U);
  partial_out->tvf_env_time[j] = (uint8_t)(((uint16_t)v * 127U + 49U) / 99U);
 }
 partial_out->tvf_env_depth = 0U;

 report_out->flags = flags;
 report_out->source_rate_hz = 0;
 report_out->target_rate_hz = 0;
 report_out->source_frames = 0;
 report_out->target_frames = 0;
 return S760_OK;
}
