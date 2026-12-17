/* S-760FX v4: Standalone Realtime Filter, Modulation & Lo-Fi Processor OS.
 * Boots directly from IC15 Boot ROM on floppy/Gotek (S760FX.IMG).
 * 4-page studio CRT UI (OP-760 320x200 RGB + 40x25 text) + simultaneous 160x64 LCD,
 * Sony GB-6 / Mouse / Front-Panel control, MIDI RX + Clock PLL, IC20 duplex ring,
 * hardware Stereo Chorus/Flanger, Granular Freeze, Wave-RAM Lo-Fi Crusher,
 * and 16 CRC32-protected User Preset Slots (U01..U16) on Floppy or SCSI ID 1.
 */
#include <s760/bsp.h>
#include <s760/console.h>
#include <s760/eeprom.h>
#include <s760/ic30.h>
#include <s760/media.h>
#include <s760/midi.h>
#include "fx_engine.h"
#include "fx_ui.h"

int __s760_console_batch(unsigned, unsigned, const uint16_t *, unsigned);
unsigned __s760_bsp_read(unsigned);
unsigned __s760_bsp_read16(unsigned);
void __s760_bsp_write(unsigned, unsigned);
void __s760_bsp_write16(unsigned, unsigned);
void __s760_audio_parameter(unsigned, unsigned);
void __s760_audio_position_set(unsigned, uint32_t);
uint32_t __s760_audio_position_get(unsigned);
void __s760_audio_voice_start(unsigned);
void __s760_audio_clock(unsigned);
void __s760_board_audio_note(unsigned);
void __s760_board_audio_gains(unsigned, unsigned, unsigned);
int s760_wave_transfer_live(s760_media, unsigned, uint32_t, void *, unsigned, unsigned);
int __s760_floppy_block_wait(s760_media, unsigned, unsigned, void *, unsigned, unsigned);
extern void __s760_bsp_arm(unsigned);
extern uint32_t __s760_irq_save(void);
extern void __s760_irq_restore(uint32_t);
extern void __s760_midi_rx_isr(void);
extern void __s760_soft_reboot(void);
extern int fx_ota_run(s760_media media, s760_fx_engine *fx);

#define FX_MIDI_RX_RING_SIZE 128U
volatile uint8_t s_midi_rx_ring[FX_MIDI_RX_RING_SIZE];
volatile uint8_t s_midi_rx_head;
volatile uint8_t s_midi_rx_tail;
static uint8_t s_midi_irq_active;

/* Observable telemetry for native MAME verification */
volatile unsigned fx_ready, fx_error, fx_ticks, fx_crt, fx_page;
volatile unsigned fx_cutoff_15, fx_reso_7, fx_mode, fx_preset, fx_midi_rx_count;
volatile unsigned fx_ic30_commits, fx_eeprom_saves;

static s760_fx_engine g_fx;
static s760_fx_ui g_ui;
static s760_midi_parser g_midi_parser;
static uint8_t g_sysex_buf[64];
static s760_media g_media;
static s760_device g_midi_dev;

static int fx_midi_tx_cb(void *user, uint8_t byte) {
 (void)user;
 if (!g_midi_dev) return S760_NOT_READY;
 return s760_midi_write(g_midi_dev, byte, 2000U); /* >6x 320us MIDI byte period */
}

/* Wave RAM ring buffer layout (32768 frames/channel = ~743 ms at 44.1 kHz,
 * enabling real rhythmic 250–600 ms stereo echo taps + 16x fewer ring wraps). */
#define FX_RING_L_BASE   0x00010000UL
#define FX_RING_R_BASE   0x00020000UL
#define FX_RING_FRAMES   32768U
#define FX_RING_LAG      512U

static int crt_row_writer(void *ctx, unsigned row, const uint16_t cells[FX_CRT_COLS]) {
 (void)ctx;
 return __s760_console_batch(8U, 0x0800U + row * FX_CRT_COLS, cells, FX_CRT_COLS);
}

static int gfx_span_writer(void *ctx, unsigned vram_addr, const uint16_t *words, unsigned count) {
 (void)ctx;
 return __s760_console_batch(8U, vram_addr, words, count);
}

/* Direct SED1335 160x64 graphical LCD scanline writer (works in both CRT+LCD and Panel-Only mode). */
static int lcd_put_byte(unsigned port, unsigned val) {
 unsigned budget = 4096U;
 do {
  if (!(__s760_bsp_read(0xF800U) & 0x40U)) { __s760_bsp_write(port, val); return S760_OK; }
 } while (--budget);
 return S760_TIMEOUT;
}

static int lcd_scanline_writer(void *ctx, unsigned y, const uint8_t row26[26]) {
 (void)ctx;
 if (y >= 64U || !row26) return S760_INVALID;
 unsigned addr = y * 32U;
 if (lcd_put_byte(0xF802U, 0x46U)) return S760_TIMEOUT;
 if (lcd_put_byte(0xF800U, addr & 0xFFU)) return S760_TIMEOUT;
 if (lcd_put_byte(0xF800U, (addr >> 8) & 0xFFU)) return S760_TIMEOUT;
 if (lcd_put_byte(0xF802U, 0x42U)) return S760_TIMEOUT;
 for (unsigned c = 0; c < 26U; ++c) {
  if (lcd_put_byte(0xF800U, row26[c])) return S760_TIMEOUT;
 }
 return S760_OK;
}

static int16_t g_wave_buf[32];
static uint16_t g_active_freeze_frames;
static uint8_t g_active_hw_clk;
static uint16_t g_active_ic20_pitch;
static uint16_t g_lofi_cursor;
static uint8_t g_lofi_synced;
__attribute__((aligned(2))) static uint8_t g_persist_sec[512];

#define FX_PERSIST_LBA0    2053U
#define FX_PERSIST_MAGIC   0x58463637UL /* "76FX" LE */
#define FX_PERSIST_VERSION 1U
#define FX_EEPROM_BASE     0x28U        /* Upper 93C46 words 0x28..0x2C (IC15/OS Next safe) */
#define FX_EEPROM_MAGIC    0x4658U      /* "FX" */

static uint8_t g_active_out_bus = 0xFFU;
static uint16_t g_active_eq_sig = 0xFFFFU;
static uint16_t g_active_gain_l = 0xFFFFU;
static uint16_t g_active_gain_r = 0xFFFFU;

static uint16_t fx_crc16(const uint16_t *words, unsigned count) {
 uint16_t crc = 0xFFFFU;
 for (unsigned i = 0; i < count; ++i) {
  uint8_t bytes[2] = { (uint8_t)(words[i] & 0xFFU), (uint8_t)(words[i] >> 8) };
  for (unsigned j = 0; j < 2U; ++j) {
   crc ^= (uint16_t)((uint16_t)bytes[j] << 8);
   for (unsigned b = 0; b < 8U; ++b) {
    crc = (crc & 0x8000U) ? (uint16_t)((crc << 1) ^ 0x1021U) : (uint16_t)(crc << 1);
   }
  }
 }
 return crc;
}

static int fx_eeprom_save_cfg(void) {
 uint16_t w[5];
 int e;
 w[0] = FX_EEPROM_MAGIC;
 w[1] = (uint16_t)(((uint16_t)g_fx.preset_index << 8) | g_fx.params.midi_channel);
 w[2] = (uint16_t)(((uint16_t)g_fx.params.out_bus << 8) | (uint8_t)(g_fx.params.eq_low_db + 16));
 w[3] = (uint16_t)(((uint16_t)(uint8_t)(g_fx.params.eq_high_db + 16) << 8) | g_fx.params.hw_clock);
 w[4] = fx_crc16(w, 4U);
 /* Write payload + CRC-16 first, then commit magic word 0 last so a failed
  * write does not destroy the previously stored config (FX-L7). */
 for (uint8_t i = 1U; i < 5U; ++i) {
  e = s760_eeprom_write_word((uint8_t)(FX_EEPROM_BASE + i), w[i]);
  if (e != S760_OK) { g_fx.err_blink = 60U; return e; }
 }
 e = s760_eeprom_write_word(FX_EEPROM_BASE, w[0]);
 if (e != S760_OK) { g_fx.err_blink = 60U; return e; }
 fx_eeprom_saves++;
 return S760_OK;
}

static void fx_eeprom_load_cfg(void) {
 uint16_t w[5];
 int eq_lo, eq_hi;
 for (uint8_t i = 0U; i < 5U; ++i) {
  w[i] = s760_eeprom_read_word((uint8_t)(FX_EEPROM_BASE + i));
 }
 if (w[0] != FX_EEPROM_MAGIC || w[4] != fx_crc16(w, 4U)) return;
 s760_fx_load_preset(&g_fx, (uint8_t)((w[1] >> 8) % S760_FX_FACTORY_COUNT));
 g_fx.params.midi_channel = (uint8_t)((w[1] & 0xFFU) % 17U);
 g_fx.params.out_bus      = (uint8_t)((w[2] >> 8) & 3U);
 eq_lo = (int)(w[2] & 0xFFU) - 16;
 eq_hi = (int)(w[3] >> 8) - 16;
 if (eq_lo < -12) eq_lo = -12;
 if (eq_lo > 12) eq_lo = 12;
 if (eq_hi < -12) eq_hi = -12;
 if (eq_hi > 12) eq_hi = 12;
 g_fx.params.eq_low_db    = (int8_t)eq_lo;
 g_fx.params.eq_high_db   = (int8_t)eq_hi;
 g_fx.params.hw_clock     = (uint8_t)((w[3] & 0xFFU) % 3U);
}

static uint32_t fx_crc32(const uint8_t *p, unsigned n) {
 uint32_t crc = 0xFFFFFFFFUL;
 for (unsigned i = 0; i < n; ++i) {
  crc ^= (uint32_t)p[i];
  for (unsigned b = 0; b < 8U; ++b) crc = (crc & 1UL) ? ((crc >> 1) ^ 0xEDB88320UL) : (crc >> 1);
 }
 return ~crc;
}

static void hw_set_cursor(int16_t x, int16_t y) {
 if (!fx_crt) return;
 __s760_bsp_write(0xE80CU, (unsigned)(x & 0xFF));
 __s760_bsp_write(0xE810U, (unsigned)((x >> 8) & 1));
 __s760_bsp_write(0xE80EU, (unsigned)(y & 0xFF));
}

static int fx_storage_block(uint8_t dest, unsigned write, uint32_t lba, void *buf) {
 if (!g_media) return S760_INVALID;
 if (dest == S760_FX_STORE_SCSI1) {
  return s760_scsi_block(g_media, write, 1U, lba, buf, 512U, 30000U);
 }
 return __s760_floppy_block_wait(g_media, write, (unsigned)lba, buf, 30000U, 16U);
}

static uint8_t fx_sector_is_blank(const uint8_t *sec) {
 for (unsigned i = 0; i < 512U; ++i) {
  if (sec[i] != 0U) return 0U;
 }
 return 1U;
}

/* Verify target medium is an S-760FX system disk (sector 0 banner), already carries
 * a valid 76FX preset bank at LBA 2053, or (for SCSI ID 1) is a completely blank
 * zero-initialized disk, preventing blind raw writes to arbitrary disks
 * (such as OS Next BlueSCSI HD10 volumes or user Roland/FAT floppies). */
static int fx_verify_storage_disk(uint8_t dest) {
 uint8_t sec0_blank = 0U;
 if (fx_storage_block(dest, 0U, 0UL, g_persist_sec) == S760_OK) {
  /* Check Roland system header "S770 MR25A" + "S-760FX" in banner (0x10..0x3F) */
  if (g_persist_sec[4] == 'S' && g_persist_sec[5] == '7' && g_persist_sec[6] == '7' && g_persist_sec[7] == '0') {
   for (unsigned i = 0x10U; i + 7U <= 0x40U; ++i) {
    if (g_persist_sec[i] == 'S' && g_persist_sec[i + 1U] == '-' && g_persist_sec[i + 2U] == '7' &&
        g_persist_sec[i + 3U] == '6' && g_persist_sec[i + 4U] == '0' && g_persist_sec[i + 5U] == 'F' &&
        g_persist_sec[i + 6U] == 'X') {
     return S760_OK;
    }
   }
  }
  sec0_blank = fx_sector_is_blank(g_persist_sec);
 }
 /* Also allow a disk that already has a verified 76FX preset header in slot 0,
  * or a completely blank (all-zero sector 0 + LBA 2053) SCSI ID 1 preset disk. */
 if (fx_storage_block(dest, 0U, FX_PERSIST_LBA0, g_persist_sec) == S760_OK) {
  uint32_t magic = (uint32_t)g_persist_sec[0] | ((uint32_t)g_persist_sec[1] << 8)
   | ((uint32_t)g_persist_sec[2] << 16) | ((uint32_t)g_persist_sec[3] << 24);
  uint32_t crc = (uint32_t)g_persist_sec[508] | ((uint32_t)g_persist_sec[509] << 8)
   | ((uint32_t)g_persist_sec[510] << 16) | ((uint32_t)g_persist_sec[511] << 24);
  if (magic == FX_PERSIST_MAGIC && fx_crc32(g_persist_sec, 508U) == crc) return S760_OK;
  if (dest == S760_FX_STORE_SCSI1 && sec0_blank && fx_sector_is_blank(g_persist_sec)) {
   if (fx_storage_block(dest, 0U, 1UL, g_persist_sec) == S760_OK && fx_sector_is_blank(g_persist_sec) &&
       fx_storage_block(dest, 0U, 2052UL, g_persist_sec) == S760_OK && fx_sector_is_blank(g_persist_sec)) {
    return S760_OK;
   }
  }
 }
 return S760_INVALID;
}

static int fx_load_user_slot(uint8_t dest, uint8_t slot) {
 s760_fx_preset loaded;
 uint32_t magic, crc;
 if (slot >= S760_FX_USER_SLOTS) { g_fx.err_blink = 60U; return S760_INVALID; }
 if (fx_storage_block(dest, 0U, FX_PERSIST_LBA0 + (uint32_t)slot, g_persist_sec) != S760_OK) {
  g_fx.err_blink = 60U;
  return S760_IO;
 }
 magic = (uint32_t)g_persist_sec[0] | ((uint32_t)g_persist_sec[1] << 8)
  | ((uint32_t)g_persist_sec[2] << 16) | ((uint32_t)g_persist_sec[3] << 24);
 crc = (uint32_t)g_persist_sec[508] | ((uint32_t)g_persist_sec[509] << 8)
  | ((uint32_t)g_persist_sec[510] << 16) | ((uint32_t)g_persist_sec[511] << 24);
 if (magic != FX_PERSIST_MAGIC || fx_crc32(g_persist_sec, 508U) != crc) { g_fx.err_blink = 60U; return S760_INVALID; }
 /* Validate slot/dest identity, layout version, and struct size (FX-5) */
 if (g_persist_sec[4] != slot || g_persist_sec[5] != dest ||
     g_persist_sec[6] != FX_PERSIST_VERSION || g_persist_sec[7] != (uint8_t)sizeof(s760_fx_preset)) {
  g_fx.err_blink = 60U;
  return S760_UNSUPPORTED;
 }
 for (unsigned k = 0; k < sizeof(s760_fx_preset); ++k) {
  ((uint8_t *)&loaded)[k] = g_persist_sec[16U + k];
 }
 s760_fx_apply_loaded_preset(&g_fx, &loaded);
 g_fx.load_blink = 40U;
 return S760_OK;
}

static int fx_save_user_slot(uint8_t dest, uint8_t slot) {
 uint32_t crc;
 if (slot >= S760_FX_USER_SLOTS) { g_fx.err_blink = 60U; return S760_INVALID; }
 if (fx_verify_storage_disk(dest) != S760_OK) { g_fx.err_blink = 60U; return S760_INVALID; }
 for (unsigned i = 0; i < 512U; ++i) g_persist_sec[i] = 0U;
 g_persist_sec[0] = (uint8_t)(FX_PERSIST_MAGIC & 0xFFU);
 g_persist_sec[1] = (uint8_t)((FX_PERSIST_MAGIC >> 8) & 0xFFU);
 g_persist_sec[2] = (uint8_t)((FX_PERSIST_MAGIC >> 16) & 0xFFU);
 g_persist_sec[3] = (uint8_t)((FX_PERSIST_MAGIC >> 24) & 0xFFU);
 g_persist_sec[4] = slot;
 g_persist_sec[5] = dest;
 g_persist_sec[6] = FX_PERSIST_VERSION;
 g_persist_sec[7] = (uint8_t)sizeof(s760_fx_preset);
 for (unsigned k = 0; k < sizeof(s760_fx_preset); ++k) {
  g_persist_sec[16U + k] = ((const uint8_t *)&g_fx.params)[k];
 }
 crc = fx_crc32(g_persist_sec, 508U);
 g_persist_sec[508] = (uint8_t)(crc & 0xFFU);
 g_persist_sec[509] = (uint8_t)((crc >> 8) & 0xFFU);
 g_persist_sec[510] = (uint8_t)((crc >> 16) & 0xFFU);
 g_persist_sec[511] = (uint8_t)((crc >> 24) & 0xFFU);
 if (fx_storage_block(dest, 1U, FX_PERSIST_LBA0 + (uint32_t)slot, g_persist_sec) == S760_OK) {
  g_fx.save_blink = 40U;
  return S760_OK;
 }
 g_fx.err_blink = 60U;
 return S760_IO;
}

static void hw_apply_tvf_channel(unsigned ch, uint8_t mode, uint16_t cut15, uint16_t res15, uint16_t atten15) {
 uint16_t cut_word = (mode == S760_TVF_BYPASS) ? 0xBFFFU :
  (uint16_t)(((uint32_t)cut15 * (uint32_t)cut15) >> 16);
 uint16_t res_word = (uint16_t)(res15 & 0x7FFFU);
 uint16_t mode_hi = (mode == S760_TVF_BPF) ? 0x0400U : (mode == S760_TVF_HPF) ? 0x0200U : 0U;
 __s760_bsp_write16(0xD018U, 0x4E00U);
 __s760_bsp_write16(0xD040U, ch);
 __s760_bsp_write16(0xD00AU, mode_hi);
 __s760_bsp_write16(0xD008U, 0x0FFFU);
 __s760_bsp_write16(0xD02EU, 0U);
 __s760_bsp_write16(0xD02CU, res_word);
 __s760_bsp_write16(0xD032U, 0U);
 __s760_bsp_write16(0xD030U, cut_word);
 __s760_bsp_write16(0xD036U, 0U);
 /* IC29 0xD034 is linear gain (0x7FFF = full volume, 0x0000 = mute), inverted from atten15 */
 __s760_bsp_write16(0xD034U, (uint16_t)(32767U - (atten15 & 0x7FFFU)));
 __s760_bsp_write16(0xD018U, 27U);
 __s760_bsp_write16(0xD018U, 28U);
}

/* Real hardware master clock switching (PORT1[7:6] + PORT2.6 latch -> IC51 74HC151
 * selects the physical 16.9344 / 18.432 / 12.288 MHz crystal for CS5339-K ADC & AK4328 DACs). */
static void hw_update_converter_clock(uint8_t clk_bits) {
 if (clk_bits == g_active_hw_clk) return;
 g_active_hw_clk = clk_bits;
 __s760_audio_clock(clk_bits);
}

/* Keep IC20 playback pitch locked 1:1 (0x4000) with ADC record slots 4/20, which always
 * write at 1x converter clock; hardware sample-rate reduction is performed by the physical
 * 32.0 kHz crystal clock (hw_update_converter_clock) with zero pitch drift. */
static void hw_update_ic20_decimation(uint16_t base_pitch) {
 (void)base_pitch;
 if (g_active_ic20_pitch == 0x4000U) return;
 g_active_ic20_pitch = 0x4000U;
 __s760_audio_parameter(0xC400U + 4U * 16U + 4U, 0x4000U);
 __s760_audio_parameter(0xC400U + 20U * 16U + 4U, 0x4000U);
 __s760_audio_parameter(0xC400U + 5U * 16U + 4U, 0x4000U);
 __s760_audio_parameter(0xC400U + 21U * 16U + 4U, 0x4000U);
}

static void hw_program_subloop_slot(unsigned slot, uint32_t start_addr, uint16_t frames, uint16_t init_offset, uint16_t pitch);
static uint8_t g_active_sr_dec = 1U;

static void hw_slew_main_pitch(uint16_t target_lag, uint16_t base_pitch) {
 uint32_t rec = __s760_audio_position_get(4U);
 uint32_t ply = __s760_audio_position_get(5U);
 int32_t pitch = 0x4000L;
 uint8_t dec = g_fx.master_bypass ? 1U : g_fx.params.sr_decimate;
 (void)base_pitch;
 if (g_active_freeze_frames) return;
 if (dec > 1U) {
  return; /* Handled at high rate by hw_process_lofi_ring() true ZOH sample-and-hold */
 }
 if (g_active_sr_dec > 1U && rec >= FX_RING_L_BASE && rec < FX_RING_L_BASE + FX_RING_FRAMES) {
  uint16_t rec_rel = (uint16_t)(rec - FX_RING_L_BASE);
  uint16_t init_off = (uint16_t)((rec_rel - target_lag) & (FX_RING_FRAMES - 1U));
  __s760_audio_parameter(0xC400U + 5U * 16U + 4U, 0x4000U);
  __s760_audio_parameter(0xC400U + 21U * 16U + 4U, 0x4000U);
  __s760_audio_position_set(5U, FX_RING_L_BASE + init_off);
  __s760_audio_position_set(21U, FX_RING_R_BASE + init_off);
  g_active_sr_dec = 1U;
  return;
 }
 if (rec >= FX_RING_L_BASE && rec < FX_RING_L_BASE + FX_RING_FRAMES
  && ply >= FX_RING_L_BASE && ply < FX_RING_L_BASE + FX_RING_FRAMES) {
  uint32_t cur_lag = (rec - ply) & (FX_RING_FRAMES - 1U);
  int32_t err = (int32_t)target_lag - (int32_t)cur_lag;
  if (err > (int32_t)(FX_RING_FRAMES / 2U)) err -= (int32_t)FX_RING_FRAMES;
  else if (err < -(int32_t)(FX_RING_FRAMES / 2U)) err += (int32_t)FX_RING_FRAMES;
  if (err > 32L) {
   int32_t delta = err;
   if (delta > 64L) delta = 64L;
   pitch -= delta;
  } else if (err < -32L) {
   int32_t delta = -err;
   if (delta > 64L) delta = 64L;
   pitch += delta;
  }
  __s760_audio_parameter(0xC400U + 5U * 16U + 4U, (unsigned)pitch);
  __s760_audio_parameter(0xC400U + 21U * 16U + 4U, (unsigned)pitch);
 }
}

/* Clickless tape-echo pitch slew + Hardware Stereo Chorus/Flanger LFO pitch mod! */
static void hw_slew_delay_pitch(uint16_t target_lag, int16_t chorus_delta, uint16_t base_pitch) {
 uint32_t rec = __s760_audio_position_get(4U);
 uint32_t dly = __s760_audio_position_get(6U);
 int32_t pitch = 0x4000L + (int32_t)chorus_delta;
 (void)base_pitch;
 if (!g_active_freeze_frames
  && rec >= FX_RING_L_BASE && rec < FX_RING_L_BASE + FX_RING_FRAMES
  && dly >= FX_RING_L_BASE && dly < FX_RING_L_BASE + FX_RING_FRAMES) {
  uint32_t cur_lag = (rec - dly) & (FX_RING_FRAMES - 1U);
  int32_t err = (int32_t)target_lag - (int32_t)cur_lag;
  if (err > (int32_t)(FX_RING_FRAMES / 2U)) err -= (int32_t)FX_RING_FRAMES;
  else if (err < -(int32_t)(FX_RING_FRAMES / 2U)) err += (int32_t)FX_RING_FRAMES;
  if (err > 256L || err < -256L) {
   uint16_t snap_off = (uint16_t)(((rec - FX_RING_L_BASE) - target_lag) & (FX_RING_FRAMES - 1U));
   __s760_audio_position_set(6U, ((FX_RING_L_BASE + snap_off) << 3) | (4UL << 28));
   __s760_audio_position_set(22U, ((FX_RING_R_BASE + snap_off) << 3) | (4UL << 28));
  } else if (err > 32L) {
   int32_t delta = err;
   if (delta > 64L) delta = 64L;
   pitch -= delta;
  } else if (err < -32L) {
   int32_t delta = -err;
   if (delta > 64L) delta = 64L;
   pitch += delta;
  }
 }
 if (pitch < 0x2000L) pitch = 0x2000L;
 if (pitch > 0x6000L) pitch = 0x6000L;
 __s760_audio_parameter(0xC400U + 6U * 16U + 4U, (unsigned)pitch);
 __s760_audio_parameter(0xC400U + 22U * 16U + 4U, (unsigned)pitch);
}

static void hw_program_slot_mode(unsigned slot, uint32_t start_addr, uint16_t frames, uint16_t init_offset, uint16_t pitch, uint32_t mode_nibble) {
 uint32_t end = start_addr + frames;
 uint32_t last = end - 1U;
 uint32_t init_pos = ((start_addr + (init_offset % frames)) << 3) | (mode_nibble << 28);
 unsigned reg_base = 0xC400U + slot * 16U;
 unsigned vals[8] = {
  (unsigned)last, (unsigned)(last >> 16), pitch,
  (unsigned)(start_addr << 8), (unsigned)(start_addr >> 8),
  (unsigned)(end << 8), (unsigned)(end >> 8), 0U
 };
 for (unsigned i = 0; i < 8U; ++i) __s760_audio_parameter(reg_base + i * 2U, vals[i]);
 __s760_audio_position_set(slot, init_pos);
}

static void hw_program_subloop_slot(unsigned slot, uint32_t start_addr, uint16_t frames, uint16_t init_offset, uint16_t pitch) {
 hw_program_slot_mode(slot, start_addr, frames, init_offset, pitch, 4UL);
}

static void hw_align_duplex_ring(uint16_t delay_lag) {
 /* Stop IC20 DMA before reprogramming all 6 slots so L (4/5/6) and R (20/21/22)
  * start simultaneously with 0-sample L/R phase offset. */
 __s760_bsp_write16(0xC002U, 0U);
 __s760_bsp_write16(0xC000U, 0U);
 /* Reprogram ADC record slots 4/20 (mode 8) to the full 32768-frame (~743ms) ring buffer */
 hw_program_slot_mode(4U, FX_RING_L_BASE, FX_RING_FRAMES, 0U, 0x4000U, 8UL);
 hw_program_slot_mode(20U, FX_RING_R_BASE, FX_RING_FRAMES, 0U, 0x4000U, 8UL);
 hw_program_subloop_slot(5U, FX_RING_L_BASE, FX_RING_FRAMES, FX_RING_FRAMES - FX_RING_LAG, 0x4000U);
 hw_program_subloop_slot(21U, FX_RING_R_BASE, FX_RING_FRAMES, FX_RING_FRAMES - FX_RING_LAG, 0x4000U);
 hw_program_subloop_slot(6U, FX_RING_L_BASE, FX_RING_FRAMES, FX_RING_FRAMES - delay_lag, 0x4000U);
 hw_program_subloop_slot(22U, FX_RING_R_BASE, FX_RING_FRAMES, FX_RING_FRAMES - delay_lag, 0x4000U);
 /* Start Delay/Chorus hardware voice pair (IC20 slots 6/22 -> IC29 ch 2/14 -> IC30 ch 2/14) */
 __s760_audio_voice_start(6U);
 __s760_audio_voice_start(22U);
 __s760_board_audio_note(2U);
 __s760_board_audio_note(14U);
 __s760_board_audio_gains(2U, 0x7FFU, 0U);
 __s760_board_audio_gains(14U, 0U, 0x7FFU);
 __s760_bsp_write16(0xD012U, 0x6006U);
 __s760_bsp_write16(0xD010U, 0U);
 __s760_bsp_write16(0xC002U, 0x70U);
 __s760_bsp_write16(0xC000U, 0x70U);
 g_active_freeze_frames = 0U;
 g_active_ic20_pitch = 0x4000U;
 g_active_hw_clk = 0x00U;
 g_active_gain_l = 0xFFFFU;
 g_active_gain_r = 0xFFFFU;
}

/* Granular Freeze / Stutter: lock slots 5 & 21 to a tight sub-loop behind the record head
 * and pause record slots 4/20 (clear bit 4 of 0xC000/0xC002) so the frozen grain holds indefinitely. */
static void hw_update_freeze(uint16_t freeze_frames, uint16_t base_pitch) {
 uint32_t rec;
 uint16_t rec_rel;
 if (freeze_frames == g_active_freeze_frames) return;
 g_active_freeze_frames = freeze_frames;
 rec = __s760_audio_position_get(4U);
 rec_rel = (rec >= FX_RING_L_BASE && rec < FX_RING_L_BASE + FX_RING_FRAMES)
  ? (uint16_t)(rec - FX_RING_L_BASE) : 512U;
 if (freeze_frames == 0U) {
  uint16_t init_off = (uint16_t)((rec_rel - FX_RING_LAG) & (FX_RING_FRAMES - 1U));
  hw_program_subloop_slot(5U, FX_RING_L_BASE, FX_RING_FRAMES, init_off, base_pitch);
  hw_program_subloop_slot(21U, FX_RING_R_BASE, FX_RING_FRAMES, init_off, base_pitch);
  __s760_bsp_write16(0xC002U, 0x70U);
  __s760_bsp_write16(0xC000U, 0x70U);
 } else {
  uint16_t rel;
  if (rec_rel >= (uint16_t)(freeze_frames + 16U)) {
   rel = (uint16_t)(rec_rel - freeze_frames - 16U);
  } else {
   rel = (uint16_t)(FX_RING_FRAMES - freeze_frames - 16U);
  }
  __s760_bsp_write16(0xC002U, 0x60U); /* Pause record slots 4/20 while holding frozen grain */
  __s760_bsp_write16(0xC000U, 0x60U);
  hw_program_subloop_slot(5U, FX_RING_L_BASE + rel, freeze_frames, 0U, base_pitch);
  hw_program_subloop_slot(21U, FX_RING_R_BASE + rel, freeze_frames, 0U, base_pitch);
 }
}

static uint16_t g_last_lofi_timer = 0U;

/* True hardware Zero-Order-Hold (Sample-and-Hold) decimation on IC20:
 * set pitch=0x0000 ONCE on playback slots 5/21 (keeping full ring bounds untouched)
 * and step ONLY their current Wave-RAM read address to the live record head every
 * (dec * 60) TIMER1 ticks -> ~8.3 kHz (2X), ~4.2 kHz (4X), ~2.1 kHz (8X), ~1.0 kHz (16X). */
static void hw_process_lofi_ring(void) {
 uint8_t dec = (g_fx.master_bypass || g_active_freeze_frames) ? 1U : g_fx.params.sr_decimate;
 if (dec <= 1U) return;
 if (g_active_sr_dec <= 1U) {
  __s760_audio_parameter(0xC400U + 5U * 16U + 4U, 0x0000U);
  __s760_audio_parameter(0xC400U + 21U * 16U + 4U, 0x0000U);
  g_active_sr_dec = dec;
  g_last_lofi_timer = s760_timer_now();
 }
 {
  uint16_t now = s760_timer_now();
  uint16_t period = (uint16_t)(dec * 60U);
  if ((uint16_t)(now - g_last_lofi_timer) < period) return;
  g_last_lofi_timer = now;
 }
 {
  uint32_t rec = __s760_audio_position_get(4U);
  if (rec >= FX_RING_L_BASE && rec < FX_RING_L_BASE + FX_RING_FRAMES) {
   uint16_t rec_rel = (uint16_t)(rec - FX_RING_L_BASE);
   uint16_t pos = (uint16_t)((rec_rel - 8U) & (FX_RING_FRAMES - 1U));
   __s760_audio_position_set(5U, FX_RING_L_BASE + pos);
   __s760_audio_position_set(21U, FX_RING_R_BASE + pos);
   g_active_sr_dec = dec;
  }
 }
}

/* Read live CS5339-K ADC PCM samples using the exact OS 2.24 (0070:57CE) sequence:
 * poll 0xC000 bit 6 == 0 (L ready) / bit 7 == 0 (R ready), 16-bit word read 0xC01C,
 * and return AC peak-to-peak / 2 so any ADC DC offset cancels out completely! */
static uint16_t hw_peek_input_peak(void) {
 int32_t min_s = 32767L, max_s = -32768L;
 uint8_t got = 0U;
 for (unsigned i = 0U; i < 64U; ++i) {
  unsigned guard = 256U;
  while ((__s760_bsp_read16(0xC000U) & 0x0040U) && --guard) {}
  if (guard) {
   int32_t s = (int32_t)(int16_t)__s760_bsp_read16(0xC01CU);
   if (s < min_s) min_s = s;
   if (s > max_s) max_s = s;
   got = 1U;
  }
  guard = 256U;
  while ((__s760_bsp_read16(0xC000U) & 0x0080U) && --guard) {}
  if (guard) {
   int32_t s = (int32_t)(int16_t)__s760_bsp_read16(0xC01CU);
   if (s < min_s) min_s = s;
   if (s > max_s) max_s = s;
   got = 1U;
  }
 }
 if (!got || max_s <= min_s) return 0U;
 return (uint16_t)((max_s - min_s) >> 1);
}

static uint16_t map_panel_buttons(const s760_panel_state *p) {
 uint16_t m = 0;
 if (p->rows[1] & 0x04U) m |= FX_BTN_UP;                              /* UP */
 if (p->rows[3] & 0x04U) m |= FX_BTN_DOWN;                            /* DOWN */
 if ((p->rows[2] & 0x04U) || (p->rows[0] & 0x02U)) m |= FX_BTN_LEFT;  /* LEFT / S1-DEC */
 if ((p->rows[0] & 0x08U) || (p->rows[0] & 0x04U)) m |= FX_BTN_RIGHT; /* RIGHT / S2-INC */
 if (p->rows[3] & 0x02U) {                                            /* SHIFT chords */
  if (p->rows[2] & 0x01U) m |= FX_BTN_F4;                             /* SHIFT+F1 -> F4 (Sys) */
  if (p->rows[3] & 0x01U) m |= FX_BTN_F5;                             /* SHIFT+F2 -> F5 */
 } else {
  if (p->rows[2] & 0x01U) m |= FX_BTN_F1;                             /* F1 (Filter) */
  if (p->rows[3] & 0x01U) m |= FX_BTN_F2;                             /* F2 (Mod) */
  if (p->rows[2] & 0x02U) m |= FX_BTN_F3;                             /* F3 (FX) */
  if (p->rows[1] & 0x01U) m |= FX_BTN_F4;                             /* MODE -> F4 (Sys) */
  if (p->rows[0] & 0x11U) m |= FX_BTN_F5;                             /* COMMAND / VALUE PUSH -> F5 */
 }
 return m;
}

static void redraw_page_graphics(void) {
 if (!fx_crt) return;
 s760_fx_ui_draw_chrome(&g_ui, gfx_span_writer, 0);
 s760_fx_ui_draw_scope(&g_ui, &g_fx, 1U, gfx_span_writer, 0);
 s760_fx_ui_draw_meters(&g_ui, &g_fx, gfx_span_writer, 0);
}

void app_run(void) {
 int e;
 s760_panel_state panel;
 s760_pointer_state ptr;
 uint16_t last_timer;

 e = s760_console_open();
 if (e) {
  e = s760_console_open_ex(S760_PANEL_ONLY, S760_CONSOLE_BATCH);
  if (e) { fx_error = (unsigned)e; for (;;) {} }
 }
 fx_crt = s760_console_has_crt();

 s760_midi_parser_init(&g_midi_parser, g_sysex_buf, sizeof(g_sysex_buf));
 s760_bsp_open(S760_MIDI, &g_midi_dev);
 if (g_midi_dev) {
  unsigned flush_guard = 8U;
  while (flush_guard-- && (__s760_bsp_read(0x114U) & 1U)) {
   (void)__s760_bsp_read(0x116U);
  }
  s_midi_rx_head = 0U;
  s_midi_rx_tail = 0U;
  s_midi_irq_active = 1U;
  *(volatile uint16_t *)0x200AU = (uint16_t)(uintptr_t)&__s760_midi_rx_isr;
  __s760_bsp_arm(60U);
  {
   uint32_t irq_st = __s760_irq_save();
   irq_st |= (0x0220UL << 16);
   __s760_irq_restore(irq_st);
  }
 }

 s760_fx_init(&g_fx, 0U);
 s760_fx_set_midi_tx(&g_fx, fx_midi_tx_cb, 0);
 s760_console_input(&panel, &ptr);
 s760_fx_ui_init(&g_ui, map_panel_buttons(&panel));
 s760_fx_ui_bind_sysex(&g_ui, &g_fx);
 {
  unsigned ctrl = s760_bsp_controller();
  g_ui.controller_kind = (ctrl == S760_GB6) ? 2U : (ctrl == S760_MOUSE ? 1U : 0U);
 }

 /* Load U01 from floppy first (if present), then overlay 93C46 EEPROM studio config
  * so EEPROM studio settings (out_bus, EQ, MIDI ch, hw_clock) are never clobbered by U01. */
 e = s760_media_open(18U, 0x1000000UL, &g_media);
 if (e == S760_OK) {
  int u01_ok = (fx_load_user_slot(S760_FX_STORE_FLOPPY, 0U) == S760_OK);
  g_fx.load_blink = 0U;
  g_fx.err_blink = 0U;
  if (!u01_ok) fx_eeprom_load_cfg();
  else {
   /* Preserve U01 patch params while overlaying global studio config from EEPROM */
   uint16_t w[5];
   for (uint8_t i = 0U; i < 5U; ++i) w[i] = s760_eeprom_read_word((uint8_t)(FX_EEPROM_BASE + i));
   if (w[0] == FX_EEPROM_MAGIC && w[4] == fx_crc16(w, 4U)) {
    int eq_lo = (int)(w[2] & 0xFFU) - 16;
    int eq_hi = (int)(w[3] >> 8) - 16;
    if (eq_lo < -12) eq_lo = -12; else if (eq_lo > 12) eq_lo = 12;
    if (eq_hi < -12) eq_hi = -12; else if (eq_hi > 12) eq_hi = 12;
    g_fx.params.midi_channel = (uint8_t)((w[1] & 0xFFU) % 17U);
    g_fx.params.out_bus      = (uint8_t)((w[2] >> 8) & 3U);
    g_fx.params.eq_low_db    = (int8_t)eq_lo;
    g_fx.params.eq_high_db   = (int8_t)eq_hi;
    g_fx.params.hw_clock     = (uint8_t)((w[3] & 0xFFU) % 3U);
   }
  }
  s760_fx_tick(&g_fx, 0);
  e = s760_audio_duplex(g_media, 0x3000UL, 0x4000UL, 2048U,
   FX_RING_L_BASE, FX_RING_R_BASE, 2048U);
  if (e == S760_OK) {
   hw_align_duplex_ring(g_fx.last_hw.delay_lag_frames);
  } else {
   fx_error = (unsigned)e;
   g_fx.err_blink = 60U;
  }
 } else {
  fx_eeprom_load_cfg();
  fx_error = (unsigned)e;
  g_fx.err_blink = 60U;
 }

 g_ui.page_changed = 0U;
 redraw_page_graphics();
 if (fx_crt) hw_set_cursor(g_ui.cursor_x, g_ui.cursor_y);
 s760_fx_ui_render(&g_ui, &g_fx);
 s760_fx_ui_flush(&g_ui, fx_crt ? crt_row_writer : 0, 0, 0);
 s760_fx_ui_draw_lcd_gfx(&g_ui, &g_fx, 1U, lcd_scanline_writer, 0);
 fx_page = g_ui.active_page;
 fx_ready = 1U;
 last_timer = s760_timer_now();
 uint16_t last_ptr_timer = last_timer;
 uint16_t last_ui_timer = last_timer;
 uint8_t ui_phase = 0U;
 uint8_t ptr_active_hold = 0U;

 for (;;) {
  /* 1. Drain incoming MIDI bytes from IRQ ring buffer (non-blocking) */
  if (g_midi_dev) {
   uint8_t b = 0;
   unsigned burst = 0;
   if (s_midi_irq_active) {
    while (burst < 32U && s_midi_rx_tail != s_midi_rx_head) {
     s760_midi_message msg;
     b = s_midi_rx_ring[s_midi_rx_tail];
     s_midi_rx_tail = (uint8_t)((s_midi_rx_tail + 1U) & (FX_MIDI_RX_RING_SIZE - 1U));
     fx_midi_rx_count++;
     burst++;
     if (s760_midi_parser_feed(&g_midi_parser, b, &msg) > 0) {
      s760_fx_process_midi(&g_fx, &msg);
     }
    }
   } else {
    while (burst < 16U && s760_midi_read(g_midi_dev, &b, 0U) == S760_OK) {
     s760_midi_message msg;
     fx_midi_rx_count++;
     burst++;
     if (s760_midi_parser_feed(&g_midi_parser, b, &msg) > 0) {
      s760_fx_process_midi(&g_fx, &msg);
     }
    }
   }
  }
  if (g_ui.ota_requested) {
   uint32_t ota_irq = __s760_irq_save();
   g_ui.ota_requested = 0U;
   (void)fx_ota_run(g_media, &g_fx);
   __s760_irq_restore(ota_irq);
  }
  if (g_ui.reboot_requested) {
   g_ui.reboot_requested = 0U;
   __s760_soft_reboot();
  }
  hw_process_lofi_ring();

  /* 2. Paced ~250 Hz (4000 us) modulation + hardware TVF/Chorus/Freeze tick (silky-smooth LFO/Env) */
  if ((uint16_t)(s760_timer_now() - last_timer) >= 4000U) {
   s760_fx_hw_frame hw;
   uint8_t moved_now = 0U;
   last_timer = s760_timer_now();

   /* Poll Front Panel + Mouse/GB-6 at paced ~125 Hz (>=8ms settle for real GB-6/MU-1
    * hardware counters) so VDP cursor updates stay silky smooth with zero jitter. */
   if ((uint16_t)(last_timer - last_ptr_timer) >= 8000U && s760_console_input(&panel, &ptr) == S760_OK) {
    last_ptr_timer = last_timer;
    s760_fx_ui_handle_input(&g_ui, &g_fx, map_panel_buttons(&panel), panel.value, 0);
    if (fx_crt && (ptr.x || ptr.y || ptr.buttons || g_ui.ptr_prev_btn)) {
     int16_t dx = ptr.x, dy = ptr.y;
     if (!(ptr.buttons & 1U)) {
      if (g_ui.controller_kind == 2U) {
       /* GB-6: 4x gain (matches hardware-verified patches/gb6 v9) */
       dx = (int16_t)(dx * 4);
       dy = (int16_t)(dy * 4);
      } else {
       /* Roland MU-1 / MSX Mouse: 2x base gain + 3x fast-sweep acceleration */
       int16_t ax = (dx < 0) ? (int16_t)(-dx) : dx;
       int16_t ay = (dy < 0) ? (int16_t)(-dy) : dy;
       int16_t gain = (ax >= 3 || ay >= 3) ? 3 : 2;
       dx = (int16_t)(dx * gain);
       dy = (int16_t)(dy * gain);
      }
     }
     s760_fx_ui_handle_pointer(&g_ui, &g_fx, dx, dy, ptr.buttons);
     hw_set_cursor(g_ui.cursor_x, g_ui.cursor_y);
     if (ptr.x || ptr.y) {
      moved_now = 1U;
      ptr_active_hold = 6U;
     }
    }
   }
   if (g_ui.load_requested) {
    g_ui.load_requested = 0U;
    if (fx_load_user_slot(g_fx.storage_dest, g_fx.user_slot) == S760_OK) g_ui.persist_ops++;
   }
   if (g_ui.save_requested) {
    g_ui.save_requested = 0U;
    if (fx_save_user_slot(g_fx.storage_dest, g_fx.user_slot) == S760_OK) {
     (void)fx_eeprom_save_cfg();
     g_ui.persist_ops++;
    }
   }
   if (g_ui.eeprom_save_requested) {
    g_ui.eeprom_save_requested = 0U;
    if (fx_eeprom_save_cfg() == S760_OK) g_ui.persist_ops++;
   }
   if (!moved_now && ptr_active_hold) ptr_active_hold--;

   if (g_media && g_fx.params.autowah_depth != 0) {
    uint16_t raw_pk = hw_peek_input_peak();
    uint32_t pk = (raw_pk > 200U) ? ((uint32_t)(raw_pk - 200U) * 4UL) : 0UL;
    if (pk > 32767UL) pk = 32767UL;
    s760_fx_feed_audio_peak(&g_fx, (uint16_t)pk);
   }
   hw_process_lofi_ring();
   s760_fx_tick(&g_fx, &hw);

   /* Real Hardware Converter Clock (44.1 / 48.0 / 32.0 kHz) + IC20 Hardware Rate Decimation */
   hw_update_converter_clock(hw.hw_clock_bits);
   hw_update_ic20_decimation(hw.ic20_base_pitch);

   /* Granular Freeze + Main TVF stereo pair (ch 1 & 13) */
   hw_update_freeze(hw.freeze_frames, hw.ic20_base_pitch);
   hw_slew_main_pitch(FX_RING_LAG, hw.ic20_base_pitch);
   hw_apply_tvf_channel(1U, hw.tvf_mode, hw.tvf_cutoff_15, hw.tvf_resonance_15, hw.tva_atten_15);
   hw_apply_tvf_channel(13U, hw.tvf_mode, hw.tvf_cutoff_15, hw.tvf_resonance_15, hw.tva_atten_15);

   /* Delay + Hardware Chorus/Flanger stereo pair (ch 2 & 14) */
   hw_slew_delay_pitch(hw.delay_lag_frames, hw.chorus_pitch_delta, hw.ic20_base_pitch);
   hw_apply_tvf_channel(2U, hw.tvf_mode, hw.tvf_cutoff_15, hw.tvf_resonance_15, hw.delay_atten_15);
   hw_apply_tvf_channel(14U, hw.tvf_mode, hw.tvf_cutoff_15, hw.tvf_resonance_15, hw.delay_atten_15);

   /* Live IC30 stereo pan/tremolo gains for main (ch 1/13) and delay/chorus (ch 2/14) */
   if (hw.gain_left != g_active_gain_l || hw.gain_right != g_active_gain_r) {
    g_active_gain_l = hw.gain_left;
    g_active_gain_r = hw.gain_right;
    __s760_board_audio_gains(1U, hw.gain_left, 0U);
    __s760_board_audio_gains(13U, 0U, hw.gain_right);
    __s760_board_audio_gains(2U, hw.gain_left, 0U);
    __s760_board_audio_gains(14U, 0U, hw.gain_right);
   }

   /* Live IC30 (TC24SC220AF-007) 4-Bus Multi-Out Routing & 2-Band Hardware Shelving EQ */
   {
    uint8_t bus = g_fx.params.out_bus & 3U;
    uint16_t eq_sig = (uint16_t)(((uint16_t)bus << 12) |
                                 ((uint16_t)(uint8_t)(g_fx.params.eq_low_db + 16) << 6) |
                                 ((uint16_t)(uint8_t)(g_fx.params.eq_high_db + 16) << 1) |
                                 (g_fx.master_bypass & 1U));
    if (bus != g_active_out_bus) {
     g_active_out_bus = bus;
     s760_ic30_set_voice_bus(1U, bus);
     s760_ic30_set_voice_bus(13U, bus);
     s760_ic30_set_voice_bus(2U, bus);
     s760_ic30_set_voice_bus(14U, bus);
    }
    if (eq_sig != g_active_eq_sig) {
     g_active_eq_sig = eq_sig;
     s760_ic30_set_bus_eq(bus, g_fx.params.eq_low_db, g_fx.params.eq_high_db, g_fx.master_bypass);
    }
    fx_ic30_commits = s760_ic30_commit_count;
   }

   fx_cutoff_15 = hw.tvf_cutoff_15;
   fx_reso_7 = hw.tvf_resonance_7;
   fx_mode = hw.tvf_mode;
   fx_preset = g_fx.preset_index;
   fx_ticks++;

   /* Decoupled UI updates (~15 Hz, 65 ms) so VDP/LCD flushes never throttle the 250 Hz LFO/Chorus loop. */
   if (g_ui.page_changed) {
    g_ui.page_changed = 0U;
    last_ui_timer = last_timer;
    redraw_page_graphics();
    s760_fx_ui_render(&g_ui, &g_fx);
    s760_fx_ui_flush(&g_ui, fx_crt ? crt_row_writer : 0, 0, 0);
    s760_fx_ui_draw_lcd_gfx(&g_ui, &g_fx, 1U, lcd_scanline_writer, 0);
    fx_page = g_ui.active_page;
   } else if (!ptr_active_hold && g_active_sr_dec <= 1U && (uint16_t)(last_timer - last_ui_timer) >= 65000U) {
    last_ui_timer = last_timer;
    ui_phase = (uint8_t)((ui_phase + 1U) & 7U);
    if ((ui_phase & 1U) == 0U) {
     s760_fx_ui_render(&g_ui, &g_fx);
     s760_fx_ui_flush(&g_ui, fx_crt ? crt_row_writer : 0, 0, 0);
    } else if (ui_phase == 7U) {
     s760_fx_ui_draw_lcd_gfx(&g_ui, &g_fx, 0U, lcd_scanline_writer, 0);
    } else if (fx_crt && ui_phase == 3U) {
     s760_fx_ui_draw_meters(&g_ui, &g_fx, gfx_span_writer, 0);
    } else if (fx_crt && ui_phase == 5U) {
     s760_fx_ui_draw_scope(&g_ui, &g_fx, 0U, gfx_span_writer, 0);
    }
   }
  }
 }
}
