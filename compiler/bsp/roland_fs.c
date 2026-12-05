#include <s760/roland_fs.h>

static uint16_t rd_u16(const uint8_t *p) {
 return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t rd_u32(const uint8_t *p) {
 return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
  | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void copy_name16(char out[17], const uint8_t *src) {
 for (unsigned i = 0; i < 16U; ++i) {
  uint8_t c = src[i];
  out[i] = (c >= 32U && c <= 126U) ? (char)c : ' ';
 }
 unsigned end = 16U;
 while (end > 0U && out[end - 1U] == ' ') --end;
 out[end] = '\0';
}

static void wr_u16(uint8_t *p, uint16_t v) {
 p[0] = (uint8_t)v;
 p[1] = (uint8_t)(v >> 8);
}

static void wr_u32(uint8_t *p, uint32_t v) {
 p[0] = (uint8_t)v;
 p[1] = (uint8_t)(v >> 8);
 p[2] = (uint8_t)(v >> 16);
 p[3] = (uint8_t)(v >> 24);
}

static void write_name16(uint8_t *dst, const char *src) {
 unsigned i = 0;
 if (src) {
  for (; i < 16U && src[i]; ++i) {
   uint8_t c = (uint8_t)src[i];
   dst[i] = (c >= 32U && c <= 126U) ? c : (uint8_t)' ';
  }
 }
 for (; i < 16U; ++i) dst[i] = (uint8_t)' ';
}

static int read_sec(s760_roland_fs *fs, uint32_t sector) {
 if (!fs || !fs->read_sector || !fs->scratch512) return S760_INVALID;
 if (sector >= fs->total_sectors) return S760_IO;
 return fs->read_sector(fs->read_context, sector, fs->scratch512);
}

static int write_sec(s760_roland_fs *fs, uint32_t sector, const uint8_t *buf512) {
 if (!fs || !buf512) return S760_INVALID;
 if (fs->read_only || !fs->write_sector) return S760_READ_ONLY;
 if (sector >= fs->total_sectors) return S760_IO;
 return fs->write_sector(fs->write_context, sector, buf512);
}

uint32_t s760_roland_rate_hz(uint8_t rate_code) {
 static const uint32_t rates[8] = {
  48000UL, 44100UL, 24000UL, 22050UL,
  30000UL, 15000UL, 32000UL, 16000UL
 };
 return rate_code < 8U ? rates[rate_code] : 0UL;
}

int s760_roland_open(s760_roland_fs *fs, s760_sector512_read reader, void *context,
 uint32_t total_sectors, uint8_t *scratch512) {
 if (!fs || !reader || !scratch512 || total_sectors < 256UL) return S760_INVALID;
 fs->read_sector = reader;
 fs->read_context = context;
 fs->write_sector = 0;
 fs->write_context = 0;
 fs->scratch512 = scratch512;
 fs->total_sectors = total_sectors;
 fs->media_kind = S760_ROLAND_MEDIA_UNKNOWN;
 fs->volume_count = fs->perf_count = fs->patch_count = fs->partial_count = fs->sample_count = 0;
 fs->used_clusters = 0;
 fs->read_only = 1;
 fs->label[0] = '\0';

 int e = read_sec(fs, 0UL);
 if (e) return e;

 /* Genuine Roland S-760/S-770 signature is at byte offset 4 ("S770 MR25A\0"). */
 static const char sig[11] = {'S','7','7','0',' ','M','R','2','5','A','\0'};
 for (unsigned i = 0; i < 11U; ++i) {
  if (scratch512[4U + i] != (uint8_t)sig[i]) return S760_UNSUPPORTED;
 }

 uint8_t tag = scratch512[15U];
 if (tag == 'P') return S760_UNSUPPORTED; /* System disk, not sample volume */

 if (tag == '3' || tag == '2') {
  uint32_t expected = (tag == '3') ? 1440UL : 2880UL;
  if (total_sectors < expected) return S760_IO;
  fs->media_kind = (tag == '3') ? S760_ROLAND_MEDIA_FLOPPY_DD : S760_ROLAND_MEDIA_FLOPPY_HD;
  fs->volume_count = rd_u16(scratch512 + 0x106U);
  fs->perf_count = rd_u16(scratch512 + 0x108U);
  fs->patch_count = rd_u16(scratch512 + 0x10AU);
  fs->partial_count = rd_u16(scratch512 + 0x10CU);
  fs->sample_count = rd_u16(scratch512 + 0x10EU);
  fs->used_clusters = rd_u16(scratch512 + 0x110U);
  if (fs->volume_count > 64U || fs->perf_count > 64U || fs->patch_count > 128U
   || fs->partial_count > 256U || fs->sample_count > 512U) return S760_IO;
  /* Read volume name from sector 9 (0x1200) if present. */
  if (fs->volume_count > 0U && read_sec(fs, 9UL) == S760_OK) {
   copy_name16(fs->label, scratch512);
  }
  return S760_OK;
 }

 if (tag == 0x00U) {
  if (total_sectors < 5566UL) return S760_IO; /* must reach cluster 2 at sector 5548 */
  uint32_t declared = rd_u32(scratch512 + 0x110U);
  if (declared < 5566UL || declared > total_sectors) return S760_IO;
  fs->total_sectors = declared;
  fs->media_kind = S760_ROLAND_MEDIA_SCSI;
  copy_name16(fs->label, scratch512 + 0x100U);
  fs->volume_count = rd_u16(scratch512 + 0x114U);
  fs->perf_count = rd_u16(scratch512 + 0x116U);
  fs->patch_count = rd_u16(scratch512 + 0x118U);
  fs->partial_count = rd_u16(scratch512 + 0x11AU);
  fs->sample_count = rd_u16(scratch512 + 0x11CU);
  if (fs->volume_count > 128U || fs->perf_count > 512U || fs->patch_count > 1024U
   || fs->partial_count > 4096U || fs->sample_count > 8192U) return S760_IO;
  return S760_OK;
 }

 return S760_UNSUPPORTED;
}

int s760_roland_read_volume_name(s760_roland_fs *fs, uint16_t index, s760_roland_name_entry *out) {
 if (!fs || !out || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (index >= fs->volume_count) return S760_INVALID;
 uint32_t sector;
 unsigned offset;
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  sector = 0x0504UL + (uint32_t)(index >> 4);
  offset = (unsigned)(index & 15U) * 32U;
 } else {
  sector = 9UL + (uint32_t)(index >> 5);
  offset = (unsigned)(index & 31U) * 16U;
 }
 int e = read_sec(fs, sector);
 if (e) return e;
 copy_name16(out->name, fs->scratch512 + offset);
 out->index = index;
 return S760_OK;
}

int s760_roland_read_patch(s760_roland_fs *fs, uint16_t index, s760_roland_patch_info *out) {
 if (!fs || !out || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (index >= fs->patch_count) return S760_INVALID;
 uint32_t sector;
 unsigned offset;
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  sector = 0x0AACUL + (uint32_t)index;
  offset = 0U;
 } else {
  sector = 71UL + (uint32_t)(index >> 1);
  offset = (unsigned)(index & 1U) * 256U;
 }
 int e = read_sec(fs, sector);
 if (e) return e;
 const uint8_t *rec = fs->scratch512 + offset;
 copy_name16(out->name, rec);
 out->index = index;
 for (unsigned i = 0; i < 88U; ++i) out->key_to_partial[i] = rec[0x20U + i];
 return S760_OK;
}

int s760_roland_read_partial(s760_roland_fs *fs, uint16_t index, s760_roland_partial_info *out) {
 if (!fs || !out || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (index >= fs->partial_count) return S760_INVALID;
 uint32_t base = (fs->media_kind == S760_ROLAND_MEDIA_SCSI) ? 0x0EACUL : 135UL;
 uint32_t sector = base + (uint32_t)(index >> 2);
 unsigned offset = (unsigned)(index & 3U) * 128U;
 int e = read_sec(fs, sector);
 if (e) return e;
 const uint8_t *rec = fs->scratch512 + offset;
 copy_name16(out->name, rec);
 out->index = index;
 out->coarse_tune = (int8_t)rec[0x15U];
 out->tvf_mode = rec[0x4BU];
 out->tvf_cutoff = rec[0x4CU];
 out->tvf_resonance = rec[0x4DU];
 for (unsigned i = 0; i < 4U; ++i) {
  out->tvf_env_level[i] = rec[0x52U + i];
  out->tvf_env_time[i] = rec[0x56U + i];
 }
 out->tvf_env_depth = rec[0x5AU];
 return S760_OK;
}

int s760_roland_read_sample(s760_roland_fs *fs, uint16_t index, s760_roland_sample_info *out) {
 if (!fs || !out || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (index >= fs->sample_count) return S760_INVALID;

 uint16_t dir_first = 0, dir_count = 0;
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  uint32_t dsec = 0x066CUL + (uint32_t)(index >> 4);
  unsigned doff = (unsigned)(index & 15U) * 32U;
  int e = read_sec(fs, dsec);
  if (e) return e;
  const uint8_t *de = fs->scratch512 + doff;
  if (de[16U] != 0x44U) return S760_IO;
  dir_first = rd_u16(de + 28U);
  dir_count = rd_u16(de + 30U);
 }

 uint32_t base = (fs->media_kind == S760_ROLAND_MEDIA_SCSI) ? 0x12ACUL : 199UL;
 uint32_t psec = base + (uint32_t)(index / 10U);
 unsigned poff = (unsigned)(index % 10U) * 48U;
 int e = read_sec(fs, psec);
 if (e) return e;
 const uint8_t *rec = fs->scratch512 + poff;

 copy_name16(out->name, rec);
 out->index = index;
 out->start_frame = rd_u32(rec + 0x10U) >> 8;
 out->loop_start_frame = rd_u32(rec + 0x14U) >> 8;
 out->loop_end_frame = rd_u32(rec + 0x18U) >> 8;
 out->release_start_frame = rd_u32(rec + 0x1CU) >> 8;
 out->release_end_frame = rd_u32(rec + 0x20U) >> 8;
 out->loop_mode = rec[0x24U];
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  out->first_cluster = dir_first;
  out->cluster_count = dir_count;
 } else {
  out->first_cluster = rd_u16(rec + 0x28U);
  out->cluster_count = rd_u16(rec + 0x2AU);
 }
 out->rate_code = rec[0x2CU];
 out->root_key = rec[0x2DU];
 out->sample_rate_hz = s760_roland_rate_hz(out->rate_code);
 return S760_OK;
}

static int read_scsi_fat_next(s760_roland_fs *fs, uint16_t cluster, uint16_t *next_out) {
 uint32_t fsec = 0x0404UL + (uint32_t)(cluster >> 8);
 unsigned foff = (unsigned)(cluster & 255U) * 2U;
 int e = read_sec(fs, fsec);
 if (e) return e;
 *next_out = rd_u16(fs->scratch512 + foff);
 return S760_OK;
}

int s760_roland_stream_sample(s760_roland_fs *fs, const s760_roland_sample_info *sample,
 s760_roland_pcm_sink sink, void *sink_context, uint32_t *sectors_streamed) {
 if (sectors_streamed) *sectors_streamed = 0;
 if (!fs || !sample || !sink || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (sample->cluster_count == 0U || sample->cluster_count > 0xFFF4U) return S760_IO;

 /* Pass 1 (SCSI): validate entire FAT chain before streaming (bounds, cycles, exact length). */
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  uint16_t cur = sample->first_cluster;
  uint16_t tort = cur;
  uint16_t step_count = 0;
  for (uint16_t i = 0; i < sample->cluster_count; ++i) {
   if (cur < 2U || cur >= 0xFFF6U) return S760_IO;
   uint32_t base_sec = 0x15ACUL + (uint32_t)(cur - 2U) * S760_ROLAND_CLUSTER_SECTORS;
   if (base_sec + S760_ROLAND_CLUSTER_SECTORS > fs->total_sectors) return S760_IO;
   uint16_t nxt = 0;
   int e = read_scsi_fat_next(fs, cur, &nxt);
   if (e) return e;
   cur = nxt;
   /* Brent cycle detection without heap or large bitsets. */
   if (i + 1U < sample->cluster_count) {
    if (cur == tort) return S760_IO;
    ++step_count;
    if ((step_count & (step_count - 1U)) == 0U) tort = cur;
   }
  }
  if (cur != 0U && cur < 0xFFF6U) return S760_IO; /* chain longer than declared cluster_count */
 } else {
  /* Floppy: contiguous cluster span starting at sector 252 + cluster * 18. */
  uint32_t last_cluster = (uint32_t)sample->first_cluster + (uint32_t)sample->cluster_count;
  uint32_t end_sec = 252UL + last_cluster * S760_ROLAND_CLUSTER_SECTORS;
  if (end_sec > fs->total_sectors) return S760_IO;
 }

 /* Pass 2: stream 512-byte PCM sectors in validated order. */
 uint32_t out_index = 0;
 uint16_t cur = sample->first_cluster;
 for (uint16_t i = 0; i < sample->cluster_count; ++i) {
  uint32_t base_sec = (fs->media_kind == S760_ROLAND_MEDIA_SCSI)
   ? (0x15ACUL + (uint32_t)(cur - 2U) * S760_ROLAND_CLUSTER_SECTORS)
   : (252UL + (uint32_t)(sample->first_cluster + i) * S760_ROLAND_CLUSTER_SECTORS);
  for (unsigned s = 0; s < S760_ROLAND_CLUSTER_SECTORS; ++s) {
   int e = read_sec(fs, base_sec + s);
   if (e) return e;
   e = sink(sink_context, fs->scratch512, out_index++);
   if (e) return e;
  }
  if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
   int e = read_scsi_fat_next(fs, cur, &cur);
   if (e) return e;
  }
 }
 if (sectors_streamed) *sectors_streamed = out_index;
 return S760_OK;
}

typedef struct {
 s760_media media;
 uint32_t wave_addr;
 uint32_t remaining_words;
 uint32_t written_words;
 unsigned ticks;
} wave_sink_ctx;

static int wave_pcm_sink(void *context, const uint8_t *sector512, uint32_t sector_index) {
 (void)sector_index;
 wave_sink_ctx *w = (wave_sink_ctx *)context;
 if (w->remaining_words == 0UL) return S760_OK;
 uint32_t take = w->remaining_words < 256UL ? w->remaining_words : 256UL;
 int e = s760_wave_transfer(w->media, 1U, w->wave_addr, (void *)sector512, (unsigned)(take * 2UL), w->ticks);
 if (e) return e;
 w->wave_addr += take;
 w->remaining_words -= take;
 w->written_words += take;
 return S760_OK;
}

int s760_roland_load_sample_to_wave(s760_roland_fs *fs, const s760_roland_sample_info *sample,
 s760_media media, uint32_t wave_word_address, uint32_t max_words, unsigned ticks,
 uint32_t *words_loaded) {
 if (words_loaded) *words_loaded = 0;
 if (!fs || !sample || !max_words) return S760_INVALID;
 wave_sink_ctx ctx;
 ctx.media = media;
 ctx.wave_addr = wave_word_address;
 ctx.remaining_words = max_words;
 ctx.written_words = 0;
 ctx.ticks = ticks;
 int e = s760_roland_stream_sample(fs, sample, wave_pcm_sink, &ctx, 0);
 if (words_loaded) *words_loaded = ctx.written_words;
 return e;
}

int s760_roland_enable_write(s760_roland_fs *fs, s760_sector512_write writer,
 void *write_context, uint8_t is_read_only_target) {
 if (!fs || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (is_read_only_target) {
  fs->write_sector = 0;
  fs->write_context = 0;
  fs->read_only = 1;
  return S760_READ_ONLY;
 }
 if (!writer) return S760_INVALID;
 fs->write_sector = writer;
 fs->write_context = write_context;
 fs->read_only = 0;
 return S760_OK;
}

static int write_scsi_fat_entry(s760_roland_fs *fs, uint16_t cluster, uint16_t value) {
 uint32_t fsec = 0x0404UL + (uint32_t)(cluster >> 8);
 unsigned foff = (unsigned)(cluster & 255U) * 2U;
 int e = read_sec(fs, fsec);
 if (e) return e;
 wr_u16(fs->scratch512 + foff, value);
 return write_sec(fs, fsec, fs->scratch512);
}

static int free_scsi_chain(s760_roland_fs *fs, uint16_t first_cluster, uint16_t cluster_count) {
 uint16_t cur = first_cluster;
 for (uint16_t i = 0; i < cluster_count; ++i) {
  if (cur < 2U || cur >= 0xFFF6U) return S760_IO;
  uint16_t nxt = 0;
  int e = read_scsi_fat_next(fs, cur, &nxt);
  if (e) return e;
  e = write_scsi_fat_entry(fs, cur, 0x0000U);
  if (e) return e;
  cur = nxt;
 }
 return S760_OK;
}

int s760_roland_write_sample(s760_roland_fs *fs, uint16_t index,
 const s760_roland_sample_info *meta, s760_roland_pcm_source source,
 void *source_context, uint16_t *cluster_scratch, uint16_t cluster_scratch_cap,
 s760_roland_sample_info *written_out) {
 if (!fs || !meta || !source || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (fs->read_only || !fs->write_sector) return S760_READ_ONLY;
 if (meta->cluster_count == 0U || meta->cluster_count > 0xFFF4U) return S760_INVALID;
 if (meta->rate_code >= 8U || meta->root_key > 127U) return S760_INVALID;

 uint16_t max_samples = (fs->media_kind == S760_ROLAND_MEDIA_SCSI) ? 8192U : 512U;
 if (index > fs->sample_count || index >= max_samples) return S760_CAPACITY;
 uint8_t is_new = (index == fs->sample_count) ? 1U : 0U;

 uint16_t old_first = 0, old_count = 0;
 uint8_t had_old = 0;
 if (!is_new) {
  s760_roland_sample_info prev;
  if (s760_roland_read_sample(fs, index, &prev) == S760_OK && prev.cluster_count > 0U) {
   old_first = prev.first_cluster;
   old_count = prev.cluster_count;
   had_old = 1U;
  }
 }

 uint16_t first_cluster = 0;
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  if (!cluster_scratch || cluster_scratch_cap < meta->cluster_count) return S760_CAPACITY;
  uint32_t pool_sectors = fs->total_sectors > 0x15ACUL ? (fs->total_sectors - 0x15ACUL) : 0UL;
  uint32_t max_clusters_32 = pool_sectors / S760_ROLAND_CLUSTER_SECTORS;
  uint16_t max_cluster = (max_clusters_32 > 0xFFF3UL) ? 0xFFF5U : (uint16_t)(max_clusters_32 + 2UL);

  /* Step 1: find meta->cluster_count free clusters (0x0000) before any write. */
  uint16_t found = 0;
  for (uint16_t c = 2U; c < max_cluster && found < meta->cluster_count; ++c) {
   uint32_t fsec = 0x0404UL + (uint32_t)(c >> 8);
   if ((c & 255U) == 0U || c == 2U) {
    int e = read_sec(fs, fsec);
    if (e) return e;
   }
   if (rd_u16(fs->scratch512 + (unsigned)(c & 255U) * 2U) == 0U) {
    cluster_scratch[found++] = c;
   }
  }
  if (found < meta->cluster_count) return S760_CAPACITY;
  first_cluster = cluster_scratch[0];

  /* Step 2: write PCM sectors into newly allocated clusters first (failure-safe). */
  uint32_t sec_idx = 0;
  for (uint16_t i = 0; i < meta->cluster_count; ++i) {
   uint32_t base_sec = 0x15ACUL + (uint32_t)(cluster_scratch[i] - 2U) * S760_ROLAND_CLUSTER_SECTORS;
   for (unsigned s = 0; s < S760_ROLAND_CLUSTER_SECTORS; ++s) {
    int e = source(source_context, sec_idx++, fs->scratch512);
    if (e) return e;
    e = write_sec(fs, base_sec + s, fs->scratch512);
    if (e) return e;
   }
  }

  /* Step 3: publish FAT chain for new clusters. */
  for (uint16_t i = 0; i < meta->cluster_count; ++i) {
   uint16_t nxt = (i + 1U < meta->cluster_count) ? cluster_scratch[i + 1U] : 0xFFFFU;
   int e = write_scsi_fat_entry(fs, cluster_scratch[i], nxt);
   if (e) return e;
  }
 } else {
  /* Floppy: in-place replace if same cluster count, otherwise append contiguous clusters. */
  if (had_old && old_count == meta->cluster_count) {
   first_cluster = old_first;
  } else {
   first_cluster = fs->used_clusters;
   uint32_t end_sec = 252UL + ((uint32_t)first_cluster + (uint32_t)meta->cluster_count) * S760_ROLAND_CLUSTER_SECTORS;
   if (end_sec > fs->total_sectors) return S760_CAPACITY;
  }
  uint32_t sec_idx = 0;
  for (uint16_t i = 0; i < meta->cluster_count; ++i) {
   uint32_t base_sec = 252UL + (uint32_t)(first_cluster + i) * S760_ROLAND_CLUSTER_SECTORS;
   for (unsigned s = 0; s < S760_ROLAND_CLUSTER_SECTORS; ++s) {
    int e = source(source_context, sec_idx++, fs->scratch512);
    if (e) return e;
    e = write_sec(fs, base_sec + s, fs->scratch512);
    if (e) return e;
   }
  }
 }

 /* Step 4: read-modify-write 48-byte Sample Parameter Record (preserving other 9 records). */
 {
  uint32_t base = (fs->media_kind == S760_ROLAND_MEDIA_SCSI) ? 0x12ACUL : 199UL;
  uint32_t psec = base + (uint32_t)(index / 10U);
  unsigned poff = (unsigned)(index % 10U) * 48U;
  int e = read_sec(fs, psec);
  if (e) return e;
  uint8_t *rec = fs->scratch512 + poff;
  write_name16(rec, meta->name);
  wr_u32(rec + 0x10U, meta->start_frame << 8);
  wr_u32(rec + 0x14U, meta->loop_start_frame << 8);
  wr_u32(rec + 0x18U, meta->loop_end_frame << 8);
  wr_u32(rec + 0x1CU, meta->release_start_frame << 8);
  wr_u32(rec + 0x20U, meta->release_end_frame << 8);
  rec[0x24U] = meta->loop_mode;
  rec[0x25U] = rec[0x26U] = rec[0x27U] = 0;
  wr_u16(rec + 0x28U, (fs->media_kind == S760_ROLAND_MEDIA_SCSI) ? 0U : first_cluster);
  wr_u16(rec + 0x2AU, meta->cluster_count);
  rec[0x2CU] = meta->rate_code;
  rec[0x2DU] = meta->root_key;
  e = write_sec(fs, psec, fs->scratch512);
  if (e) return e;
 }

 /* Step 5: read-modify-write Directory (SCSI) or Catalog (Floppy). */
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  uint32_t dsec = 0x066CUL + (uint32_t)(index >> 4);
  unsigned doff = (unsigned)(index & 15U) * 32U;
  int e = read_sec(fs, dsec);
  if (e) return e;
  uint8_t *de = fs->scratch512 + doff;
  write_name16(de, meta->name);
  de[16U] = 0x44U;
  wr_u16(de + 28U, first_cluster);
  wr_u16(de + 30U, meta->cluster_count);
  e = write_sec(fs, dsec, fs->scratch512);
  if (e) return e;
  /* Reclaim replaced sample's old FAT chain only after new directory entry is committed. */
  if (had_old) free_scsi_chain(fs, old_first, old_count);
 } else {
  uint32_t csec = 23UL + (uint32_t)(index >> 5);
  unsigned coff = (unsigned)(index & 31U) * 16U;
  int e = read_sec(fs, csec);
  if (e) return e;
  write_name16(fs->scratch512 + coff, meta->name);
  e = write_sec(fs, csec, fs->scratch512);
  if (e) return e;
 }

 /* Step 6: publish updated header counts in Sector 0 last. */
 if (is_new || (fs->media_kind != S760_ROLAND_MEDIA_SCSI && !(had_old && old_count == meta->cluster_count))) {
  int e = read_sec(fs, 0UL);
  if (e) return e;
  if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
   if (is_new) {
    ++fs->sample_count;
    wr_u16(fs->scratch512 + 0x11CU, fs->sample_count);
   }
  } else {
   if (is_new) {
    ++fs->sample_count;
    wr_u16(fs->scratch512 + 0x10EU, fs->sample_count);
   }
   if (!(had_old && old_count == meta->cluster_count)) {
    fs->used_clusters = (uint16_t)(first_cluster + meta->cluster_count);
    wr_u16(fs->scratch512 + 0x110U, fs->used_clusters);
   }
  }
  e = write_sec(fs, 0UL, fs->scratch512);
  if (e) return e;
 }

 if (written_out) {
  *written_out = *meta;
  written_out->index = index;
  written_out->first_cluster = first_cluster;
  written_out->sample_rate_hz = s760_roland_rate_hz(meta->rate_code);
 }
 return S760_OK;
}

int s760_roland_delete_sample(s760_roland_fs *fs, uint16_t index) {
 if (!fs || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (fs->read_only || !fs->write_sector) return S760_READ_ONLY;
 if (fs->media_kind != S760_ROLAND_MEDIA_SCSI) return S760_UNSUPPORTED;
 if (index >= fs->sample_count) return S760_INVALID;

 s760_roland_sample_info prev;
 int e = s760_roland_read_sample(fs, index, &prev);
 if (e) return e;

 /* Clear directory entry first so an interrupted delete never leaves dangling pointers. */
 uint32_t dsec = 0x066CUL + (uint32_t)(index >> 4);
 unsigned doff = (unsigned)(index & 15U) * 32U;
 e = read_sec(fs, dsec);
 if (e) return e;
 uint8_t *de = fs->scratch512 + doff;
 de[16U] = 0x00U;
 wr_u16(de + 28U, 0U);
 wr_u16(de + 30U, 0U);
 e = write_sec(fs, dsec, fs->scratch512);
 if (e) return e;

 if (prev.cluster_count > 0U) {
  e = free_scsi_chain(fs, prev.first_cluster, prev.cluster_count);
  if (e) return e;
 }
 return S760_OK;
}

int s760_roland_update_partial(s760_roland_fs *fs, uint16_t index, const s760_roland_partial_info *info) {
 if (!fs || !info || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (fs->read_only || !fs->write_sector) return S760_READ_ONLY;
 if (index >= fs->partial_count) return S760_INVALID;
 uint32_t base = (fs->media_kind == S760_ROLAND_MEDIA_SCSI) ? 0x0EACUL : 135UL;
 uint32_t sector = base + (uint32_t)(index >> 2);
 unsigned offset = (unsigned)(index & 3U) * 128U;
 int e = read_sec(fs, sector);
 if (e) return e;
 uint8_t *rec = fs->scratch512 + offset;
 write_name16(rec, info->name);
 rec[0x15U] = (uint8_t)info->coarse_tune;
 rec[0x4BU] = info->tvf_mode;
 rec[0x4CU] = info->tvf_cutoff;
 rec[0x4DU] = info->tvf_resonance;
 for (unsigned i = 0; i < 4U; ++i) {
  rec[0x52U + i] = info->tvf_env_level[i];
  rec[0x56U + i] = info->tvf_env_time[i];
 }
 rec[0x5AU] = info->tvf_env_depth;
 return write_sec(fs, sector, fs->scratch512);
}

int s760_roland_update_patch(s760_roland_fs *fs, uint16_t index, const s760_roland_patch_info *info) {
 if (!fs || !info || fs->media_kind == S760_ROLAND_MEDIA_UNKNOWN) return S760_INVALID;
 if (fs->read_only || !fs->write_sector) return S760_READ_ONLY;
 if (index >= fs->patch_count) return S760_INVALID;
 uint32_t sector;
 unsigned offset;
 if (fs->media_kind == S760_ROLAND_MEDIA_SCSI) {
  sector = 0x0AACUL + (uint32_t)index;
  offset = 0U;
 } else {
  sector = 71UL + (uint32_t)(index >> 1);
  offset = (unsigned)(index & 1U) * 256U;
 }
 int e = read_sec(fs, sector);
 if (e) return e;
 uint8_t *rec = fs->scratch512 + offset;
 write_name16(rec, info->name);
 for (unsigned i = 0; i < 88U; ++i) rec[0x20U + i] = info->key_to_partial[i];
 return write_sec(fs, sector, fs->scratch512);
}
