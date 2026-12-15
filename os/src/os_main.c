#include <stddef.h>
#include <s760/bsp.h>
#include <s760/runtime.h>
#include <s760/startup.h>
#include "os_config.h"
#include "os_editor.h"
#include "os_engine.h"
#include "os_gfx.h"
#include "os_input.h"
#include "os_lcd.h"
#include "os_storage.h"
#include "os_text.h"
#include "os_ui.h"

/* Observable cold-boot & runtime telemetry for emulator/hardware verification. */
volatile uint16_t os_boot_stage = 0;
volatile uint16_t os_last_error = 0;
volatile uint16_t os_controller_mode = 0;
volatile uint16_t os_has_crt = 0;
volatile uint32_t os_frame_count = 0;
volatile uint32_t os_flushes_count = 0;
volatile uint16_t os_active_screen = 0;
volatile uint16_t os_storage_ready = 0;
volatile uint16_t os_storage_fs = 0;
volatile uint16_t os_storage_items = 0;
volatile uint16_t os_midi_rx_count = 0;
volatile uint16_t os_active_voices = 0;
volatile uint16_t os_part0_cutoff = 0;
/* MIDI RX ISR statistics (BUG-323), written by os_midi_isr.asm, read over SysEx (RQ1 00 16..19):
 * [0] last ISR entry time  [2] max gap between entries  [3] bytes dropped, ring full
 * [4] entries >= 320 ticks after the previous one (one MIDI byte time)  [5] OR of UART status bytes. */
volatile uint16_t os_midi_dbg[6] = { 0, 0, 0, 0, 0, 0 };
volatile uint16_t os_ed_peak = 0;
volatile uint16_t os_ed_slices = 0;
volatile uint16_t os_ed_loaded = 0;
volatile uint16_t os_rec_count = 0;
volatile uint16_t os_save_count = 0;
volatile uint16_t os_io_err = 0;
volatile uint16_t os_ic30_updates = 0;

static s760_device dev_lcd = 0;
static s760_device dev_crt = 0;
static s760_device dev_panel = 0;
static s760_device dev_pointer = 0;
static s760_device dev_midi = 0;

static os_gfx_ctx g_gfx;
static os_text_ctx g_text;
static os_lcd_ctx g_lcd;
static os_input_state g_input;
static os_ui_state g_ui;
/* Observer contract for MAME journeys: byte offset of g_ui.status_msg, so
 * tests do not hard-code the os_ui_state layout. */
volatile uint16_t os_ui_status_offset = (uint16_t)offsetof(os_ui_state, status_msg);

extern unsigned __s760_bsp_read(unsigned port);
extern void __s760_bsp_write(unsigned port, unsigned value);
extern void __s760_bsp_write16(unsigned port, unsigned value);
extern void __s760_bsp_arm(unsigned ticks);
extern void __s760_midi_rx_isr(void);
extern int __s760_console_batch(unsigned cmd, unsigned word_addr, const uint16_t *words, unsigned count);
extern int __s760_wave_init(void);
extern void __s760_audio_parameter(unsigned reg, unsigned value);
extern void __s760_audio_voice_start(unsigned slot);
extern void __s760_audio_position_set(unsigned slot, uint32_t position);
extern void __s760_audio_clock(unsigned clk_bits);
extern void __s760_board_audio_initial(void);
extern void __s760_board_audio_note(unsigned ch);
extern void __s760_board_audio_gains(unsigned ch, unsigned l, unsigned r);

/* Real-hardware IC18/IC19/IC30 polyphonic synth voice sink (up to 16 voices).
 * Maps synth slot 0..15 -> IC18 voice slot 4..19, IC19 TVF 0..15, IC30 MEQ 0..15. */
static uint8_t  s_hw_audio_armed = 0U;
static uint16_t s_hw_voice_mask = 0U;
static uint16_t s_hw_voice_handles[S760_SYNTH_MAX_VOICES];
static uint8_t  s_hw_voice_bus[S760_SYNTH_MAX_VOICES];
static uint16_t s_hw_eq_sig[OS_MAX_EQ_BUSES];
static uint8_t  s_hw_freq_idx = 0U;
static uint8_t  s_hw_booster = 1U;
static uint16_t s_last_rec_count = 0U;

static void hw_ic30_put(unsigned slot, unsigned lo, unsigned hi) {
    uint32_t irq = __s760_irq_save();
    __s760_bsp_write16(0xDC00U, lo);
    __s760_bsp_write16(0xDC02U, hi);
    __s760_bsp_write16(0xDC06U, slot);
    __s760_irq_restore(irq);
    os_ic30_updates++;
}

/* Authored IC30 (TC24SC220AF-007) per-voice program words from audio_default.inc */
typedef struct {
    uint8_t  lr;
    uint16_t lo[4];
    uint8_t  keep[4]; /* untouched byte in hi: [0]=wr, [1]=wr, [2]=rd, [3]=rd */
} ic30_voice_map;

static const ic30_voice_map k_ic30_vmap[16] = {
    {  36, {0x8081,0x8085,0x80e4,0x80e5}, {0x01,0x80,0x69,0x80} },
    {  46, {0x8081,0x8085,0x80e4,0x80e5}, {0x68,0x6a,0x6c,0x80} },
    {  56, {0x0081,0x0085,0x00e4,0x00e7}, {0x6b,0x6d,0x6f,0x80} },
    {  66, {0x0081,0x0085,0x00e4,0x00e7}, {0x6e,0x70,0x72,0x80} },
    {  76, {0x0081,0x0087,0x00e0,0x0081}, {0x71,0x73,0x80,0x00} },
    {  79, {0x0081,0x0085,0x00e4,0x00e5}, {0x01,0x80,0x75,0x80} },
    {  89, {0x0081,0x0085,0x00e4,0x00e6}, {0x74,0x76,0x80,0x67} },
    {  96, {0x0481,0x0685,0x00e4,0x40e5}, {0x80,0x80,0x78,0x80} },
    { 106, {0x4081,0x4087,0x40e0,0x4081}, {0x77,0x79,0x80,0x00} },
    { 109, {0x4081,0x4085,0x40e4,0x40e5}, {0x01,0x80,0x7b,0x80} },
    { 122, {0x8081,0x8087,0x80e4,0x80e4}, {0x01,0x80,0x80,0x73} },
    { 129, {0x8481,0x8087,0x80e0,0x8081}, {0x80,0x5b,0x80,0x00} },
    { 132, {0x8081,0x8085,0x80e4,0x80e5}, {0x01,0x80,0x7e,0x80} },
    { 144, {0x8081,0x8085,0x80e6,0x80e4}, {0x0b,0x03,0x04,0x80} },
    { 153, {0x0081,0x0085,0x00e6,0x00e4}, {0x0e,0x06,0x07,0x80} },
    { 162, {0x0081,0x0085,0x00e4,0x00e6}, {0x5e,0x5f,0x60,0x5b} }
};

static void hw_ic30_set_voice_bus(unsigned ch, uint8_t bus) {
    if (ch >= 16U) return;
    bus &= 3U;
    s_hw_voice_bus[ch] = bus;
    const ic30_voice_map *m = &k_ic30_vmap[ch];
    uint8_t lb = (uint8_t)(bus * 2U);
    uint8_t rb = (uint8_t)(lb + 1U);
    /* Preserve shared neighbor bus nibble on overlapping slots 79, 109, 132 */
    uint8_t lr_hi = (ch == 5U || ch == 9U || ch == 12U) ? (uint8_t)(s_hw_voice_bus[ch - 1U] * 2U + 1U) : m->keep[0];
    uint8_t rw_lo = (ch == 4U || ch == 8U || ch == 11U) ? (uint8_t)(s_hw_voice_bus[ch + 1U] * 2U) : m->keep[3];
    hw_ic30_put(m->lr + 0U, m->lo[0], ((unsigned)lr_hi << 8) | lb);
    hw_ic30_put(m->lr + 1U, m->lo[1], ((unsigned)m->keep[1] << 8) | rb);
    hw_ic30_put(m->lr + 2U, m->lo[2], ((unsigned)lb << 8) | m->keep[2]);
    hw_ic30_put(m->lr + 3U, m->lo[3], ((unsigned)rb << 8) | rw_lo);
}

/* Physically-verified IC30 bilinear shelving EQ coefficients (-12..+12 dB, 3 dB steps) */
static const uint16_t k_eq_low[9][3] = {
    {0x87cb,0x8858,0x8773}, {0x87da,0x8851,0x8789}, {0x87e7,0x884b,0x879b},
    {0x87f4,0x8849,0x87ab}, {0x1400,0x0000,0x0000}, {0x9406,0x8849,0x87c4},
    {0x940d,0x884c,0x87cd}, {0x9414,0x8852,0x87d5}, {0x941b,0x885a,0x87dc}
};
static const uint16_t k_eq_high[9][3] = {
    {0x82c7,0x8f46,0x85f4}, {0x839b,0x8ec6,0x859f}, {0x84b2,0x8e0e,0x8540},
    {0x8620,0x8d0a,0x84d6}, {0x1400,0x0000,0x0000}, {0x9539,0x89af,0x83de},
    {0x96d1,0x9b87,0x8351}, {0xa470,0x99c3,0x82ba}, {0xa5c3,0xabb6,0x8219}
};
/* IC30 Coefficient RAM slots for Buses 0..3 (L/R: High[3], Low[3]) from audio_default.json */
static const uint8_t k_eq_slots[8][6] = {
    {  5,  3,  1,   7,  2,  4}, { 15, 13, 11,  17, 12, 14},
    { 43, 41, 39,  45, 40, 42}, { 53, 51, 49,  55, 50, 52},
    { 63, 61, 59,  65, 60, 62}, { 73, 71, 69,  75, 70, 72},
    { 86, 84, 82,  88, 83, 85}, {103,101, 99, 105,100,102}
};

static inline __attribute__((always_inline)) void hw_ic30_apply_eq(const os_engine_ctx *eng, uint8_t bus) {
    if (!eng || bus >= OS_MAX_EQ_BUSES) return;
    const os_eq_band *eq = &eng->out_eq[bus];
    uint8_t li = eq->bypass ? 4U : (uint8_t)((eq->low_gain_db + 13) / 3);
    uint8_t hi = eq->bypass ? 4U : (uint8_t)((eq->high_gain_db + 13) / 3);
    if (li > 8U) li = 8U;
    if (hi > 8U) hi = 8U;
    for (uint8_t side = 0U; side < 2U; ++side) {
        const uint8_t *sl = k_eq_slots[bus * 2U + side];
        for (uint8_t k = 0U; k < 3U; ++k) {
            hw_ic30_put(0x200U | sl[k],      k_eq_high[hi][k], 0U);
            hw_ic30_put(0x200U | sl[3U + k], k_eq_low[li][k],  0U);
        }
    }
}

static void hw_ic30_apply_booster(uint8_t booster) {
    static const uint8_t k_out_slots[8] = { 188, 93, 189, 94, 29, 126, 30, 127 };
    /* Signed 12-bit mantissa with shifts 0, 1, 2 or 4. Keep 0 dB at unity. */
    static const uint16_t k_boost_w[4]  = { 0x0400U, 0x1400U, 0x2400U, 0x3200U };
    uint16_t w = k_boost_w[booster & 3U];
    for (uint8_t i = 0U; i < 8U; ++i) hw_ic30_put(0x200U | k_out_slots[i], w, 0U);
}

static void hw_audio_arm_once(void) {
    if (s_hw_audio_armed) return;
    if (__s760_wave_init() != S760_OK) return;
    /* Physically-qualified cold-boot audio startup (media.c board_begin + audio_profile):
     * Stop IC18, clear PORT1.4..5 & IC20 PA.2..3 (internal VCO + RAS), set 44.1 kHz clock,
     * upload authored IC30 program + coefficients, then unmute & start IC18 clocks. */
    __s760_bsp_write16(0xC002U, 0U);
    __s760_bsp_write16(0xC000U, 0U);
    __s760_bsp_write(15U, __s760_bsp_read(15U) & ~0x30U);
    __s760_bsp_write(0xF000U, __s760_bsp_read(0xF000U) & ~0x0CU);
    __s760_audio_clock(0U);
    __s760_board_audio_initial();
    for (unsigned i = 0U; i < S760_SYNTH_MAX_VOICES; ++i) s_hw_voice_bus[i] = 0U;
    /* The board upload above restores factory EQ and booster coefficients. Send the user's
     * choices again, or a restart after recording silently drops them (BUG-322). */
    {
        const os_engine_ctx *ue = os_engine_global();
        for (uint8_t eb = 0U; eb < OS_MAX_EQ_BUSES; ++eb) hw_ic30_apply_eq(ue, eb);
        hw_ic30_apply_booster(ue->digital_booster);
        s_hw_booster = ue->digital_booster;
    }
    /* Enable board audio outputs (PORT1.4 + IC20 PA.2) & IC18 playback clocks */
    __s760_bsp_write(15U, __s760_bsp_read(15U) | 0x10U);
    __s760_bsp_write(0xF000U, __s760_bsp_read(0xF000U) | 0x04U);
    __s760_bsp_write16(0xC002U, 0x10U);
    __s760_bsp_write16(0xC000U, 0x10U);
    s_hw_audio_armed = 1U;
}

static void hw_apply_tvf_voice(unsigned ch, uint8_t mode, uint16_t cut15, uint16_t res15, uint16_t atten15) {
    /* IC29 mode words follow the original playback trace. An authored quadratic
     * curve gives the software cutoff more range at the low end of the filter. */
    uint16_t cut_word = (mode == S760_TVF_BYPASS) ? 0xBFFFU :
        (uint16_t)(((uint32_t)cut15 * (uint32_t)cut15) >> 16);
    uint16_t mode_hi = (mode == S760_TVF_BPF) ? 0x0400U : (mode == S760_TVF_HPF) ? 0x0200U : 0U;
    __s760_bsp_write16(0xD018U, 0x4E00U);
    __s760_bsp_write16(0xD040U, ch);
    __s760_bsp_write16(0xD00AU, mode_hi);
    __s760_bsp_write16(0xD008U, 0x0FFFU);
    __s760_bsp_write16(0xD02EU, 0U);
    __s760_bsp_write16(0xD02CU, res15 & 0x7FFFU);
    __s760_bsp_write16(0xD032U, 0U);
    __s760_bsp_write16(0xD030U, cut_word);
    __s760_bsp_write16(0xD036U, 0U);
    __s760_bsp_write16(0xD034U, atten15 & 0x7FFFU);
    __s760_bsp_write16(0xD018U, 27U);
    __s760_bsp_write16(0xD018U, 28U);
}

static uint16_t s_hw_voice_bsig[S760_SYNTH_MAX_VOICES];

static void hw_voice_dsp_sink(void *ctx, const s760_voice_dsp_frame *f) {
    os_engine_ctx *eng = (os_engine_ctx *)ctx;
    if (!eng || !f || f->slot >= S760_SYNTH_MAX_VOICES) return;
    unsigned ch = f->slot;
    /* IC18 hardware playback slots: 4..15 for ch 0..11, 20..31 for ch 12..23 (slots 16..19 are non-voice) */
    unsigned hw_slot = (ch < 12U) ? (4U + ch) : (8U + ch);
    uint16_t bit = (uint16_t)(1U << ch);

    if (!f->active) {
        if (s_hw_voice_mask & bit) {
            s_hw_voice_mask &= (uint16_t)(~bit);
            s_hw_voice_handles[ch] = 0U;
            hw_apply_tvf_voice(ch, S760_TVF_BYPASS, 0x7FFFU, 0U, 0x7FFFU);
            __s760_bsp_write16(0xD012U, s_hw_voice_mask);
            __s760_bsp_write16(0xD010U, 0U);
        }
        return;
    }

    hw_audio_arm_once();
    if (!s_hw_audio_armed) return;

    const s760_voice *v = &eng->synth.voices[ch];
    uint8_t part_idx = (ch < 16U && eng->voice_part[ch] < OS_MAX_PARTS) ? eng->voice_part[ch] : (v->channel & 15U);
    /* Apply Master Tune offset (4400 = 440.0 Hz) + Part Fine Tune (-50..+50 cents) */
    int32_t pitch14 = (int32_t)f->pitch_ratio_q12 << 2;
    int32_t tune_d = (int32_t)eng->master_tune_tenths_hz - 4400L;
    if (part_idx < OS_MAX_PARTS) {
        tune_d += (int32_t)eng->parts[part_idx].fine_tune * 3L;
    }
    if (tune_d != 0L) {
        pitch14 += (pitch14 * tune_d) / 4400L;
    }
    if (pitch14 < 0x0400L) pitch14 = 0x0400L;
    if (pitch14 > 0xFFFFL) pitch14 = 0xFFFFL;

    /* Rising edge or stolen voice: program IC18 wave bounds & start voice */
    {
        uint32_t start = v->patch.wave_start + v->patch.start_frame;
        uint32_t loop_s = v->patch.wave_start + v->patch.loop_start_frame;
        uint32_t end = v->patch.wave_start + (v->patch.loop_end_frame ? v->patch.loop_end_frame : 256UL);
        if (end <= start) end = start + 256UL;
        if (loop_s >= end) loop_s = start;
        uint32_t last = end - 1UL;
        uint8_t lmode = v->patch.loop_mode;
        unsigned last_hi = (unsigned)((last >> 16) & 0x1FFFUL)
                         | ((lmode == 2U) ? 0x2000U : (lmode == 4U) ? 0x4000U : 0U);
        uint16_t bsig = (uint16_t)((loop_s & 0xFFFFU) ^ (loop_s >> 16) ^
                                   ((end & 0x7FFFU) << 1) ^ (end >> 15) ^ ((uint16_t)lmode << 12));
        unsigned base = 0xC400U + hw_slot * 16U;
        if (!(s_hw_voice_mask & bit) || s_hw_voice_handles[ch] != v->handle) {
            uint32_t pos = (start << 3) | (4UL << 28);
            unsigned vals[8] = {
                (unsigned)last, last_hi, (unsigned)pitch14,
                (unsigned)(loop_s << 8), (unsigned)(loop_s >> 8),
                (unsigned)(end << 8), (unsigned)(end >> 8), 0U
            };
            for (unsigned i = 0; i < 8U; ++i) __s760_audio_parameter(base + i * 2U, vals[i]);
            __s760_audio_position_set(hw_slot, pos);
            __s760_audio_voice_start(hw_slot);
            __s760_board_audio_note(ch);
            s_hw_voice_handles[ch] = v->handle;
            s_hw_voice_bsig[ch]    = bsig;
            s_hw_voice_mask |= bit;
            __s760_bsp_write16(0xD012U, s_hw_voice_mask);
            __s760_bsp_write16(0xD010U, 0U);
        } else {
            /* Always update pitch; only rewrite IC18 loop bounds when loop_scrub or loop_mode changed */
            __s760_audio_parameter(base + 4U, (unsigned)pitch14);
            if (bsig != s_hw_voice_bsig[ch]) {
                __s760_audio_parameter(base + 0U, (unsigned)last);
                __s760_audio_parameter(base + 2U, last_hi);
                __s760_audio_parameter(base + 6U, (unsigned)(loop_s << 8));
                __s760_audio_parameter(base + 8U, (unsigned)(loop_s >> 8));
                __s760_audio_parameter(base + 10U, (unsigned)(end << 8));
                __s760_audio_parameter(base + 12U, (unsigned)(end >> 8));
                s_hw_voice_bsig[ch] = bsig;
            }
        }
    }

    /* Scale TVA gain by Master Out Level (0..127), route IC30 Multi-Out & Pan, update IC19 TVF */
    uint8_t out_bus = (part_idx < OS_MAX_PARTS) ? (eng->parts[part_idx].out_bus & 3U) : 0U;
    if (s_hw_voice_bus[ch] != out_bus) {
        hw_ic30_set_voice_bus(ch, out_bus);
    }
    unsigned lg = (unsigned)(((uint32_t)f->gain_left  * (uint32_t)eng->master_out_level) / 127UL);
    unsigned rg = (unsigned)(((uint32_t)f->gain_right * (uint32_t)eng->master_out_level) / 127UL);
    if (lg > 0x7FFU) lg = 0x7FFU;
    if (rg > 0x7FFU) rg = 0x7FFU;
    __s760_board_audio_gains(ch, lg, rg);
    uint32_t peak_g = (lg > rg) ? lg : rg;
    uint16_t atten15 = (uint16_t)(0x7FFFU - (uint16_t)(peak_g << 4));
    uint16_t res15 = (uint16_t)((uint16_t)f->tvf_resonance << 8);
    hw_apply_tvf_voice(ch, f->tvf_mode, f->tvf_cutoff_15, res15, atten15);
}

/* 93C46 Microwire EEPROM driver (PORT1.0=CS, PORT1.1=CLK, PORT1.2=DI, PORT2.7=DO).
 * Stores OS Next System Settings in upper reserved words 0x30..0x37 so IC15's
 * boot configuration (0x00..0x1F) is 100% untouched! */
#define OS_EEPROM_BASE_ADDR 0x30U
#define OS_EEPROM_MAGIC     0x4E37U /* "7N" */

static void eep_delay(void) {
    for (volatile unsigned d = 0; d < 8U; ++d) {}
}

static void eep_send_bits(unsigned base_p1, uint16_t val, uint8_t nbits) {
    for (int8_t b = (int8_t)(nbits - 1); b >= 0; --b) {
        unsigned di = ((val >> (uint8_t)b) & 1U) ? 0x04U : 0x00U;
        __s760_bsp_write(15U, base_p1 | 0x01U | di);
        eep_delay();
        __s760_bsp_write(15U, base_p1 | 0x01U | 0x02U | di);
        eep_delay();
        __s760_bsp_write(15U, base_p1 | 0x01U | di);
    }
}

static uint16_t hw_eeprom_read_word(uint8_t addr) {
    unsigned base = __s760_bsp_read(15U) & ~0x07U;
    __s760_bsp_write(15U, base); eep_delay();
    __s760_bsp_write(15U, base | 0x01U); eep_delay();
    eep_send_bits(base, (uint16_t)(0x180U | (addr & 0x3FU)), 9U);
    uint16_t out = 0U;
    for (uint8_t i = 0; i < 16U; ++i) {
        __s760_bsp_write(15U, base | 0x01U | 0x02U);
        eep_delay();
        out = (uint16_t)((out << 1) | ((__s760_bsp_read(16U) & 0x80U) ? 1U : 0U));
        __s760_bsp_write(15U, base | 0x01U);
        eep_delay();
    }
    __s760_bsp_write(15U, base);
    return out;
}

static int hw_eeprom_write_word(uint8_t addr, uint16_t val) {
    unsigned base = __s760_bsp_read(15U) & ~0x07U;
    /* EWEN */
    __s760_bsp_write(15U, base); eep_delay();
    __s760_bsp_write(15U, base | 0x01U); eep_delay();
    eep_send_bits(base, 0x130U, 9U);
    __s760_bsp_write(15U, base); eep_delay();
    /* WRITE */
    __s760_bsp_write(15U, base | 0x01U); eep_delay();
    eep_send_bits(base, (uint16_t)(0x140U | (addr & 0x3FU)), 9U);
    eep_send_bits(base, val, 16U);
    __s760_bsp_write(15U, base); eep_delay();
    /* Ready/Busy poll (up to 15ms) */
    __s760_bsp_write(15U, base | 0x01U); eep_delay();
    uint16_t t0 = s760_timer_now();
    int ok = S760_TIMEOUT;
    while ((uint16_t)(s760_timer_now() - t0) < 15000U) {
        if (__s760_bsp_read(16U) & 0x80U) { ok = S760_OK; break; }
    }
    __s760_bsp_write(15U, base); eep_delay();
    /* EWDS */
    __s760_bsp_write(15U, base | 0x01U); eep_delay();
    eep_send_bits(base, 0x100U, 9U);
    __s760_bsp_write(15U, base);
    return ok;
}

static int hw_midi_tx_cb(void *user, uint8_t byte) {
    (void)user;
    return dev_midi ? s760_midi_write(dev_midi, byte, 1000U) : S760_OK;
}

/* The resident ISR on Vector 5 fills this ring and masks its head with 0x7F.
 * The nested pump drains it during redraws. */
#define OS_MIDI_RX_RING_SIZE 128U
#define OS_MIDI_RX_RING_MASK (OS_MIDI_RX_RING_SIZE - 1U)
volatile uint8_t s_midi_rx_ring[OS_MIDI_RX_RING_SIZE];
volatile uint8_t s_midi_rx_head = 0U;
volatile uint8_t s_midi_rx_tail = 0U;
static volatile uint8_t s_midi_irq_active = 0U;

/* Cooperative MIDI service during long CRT/LCD redraws.
 *
 * A full redraw blocks the main loop for hundreds of ms, which delayed Note/Thru
 * and SysEx replies by ~600 ms on hardware. The flush callbacks call
 * hw_midi_service_nested() between output chunks so channel messages, MIDI Thru and
 * SysEx parameter reads/writes are handled mid-render. Host-routed writes (remote
 * 0x40 commands, sample slots 0x30..0x5F) may switch screens, touch storage or enter
 * OTA, so inside a redraw the whole frame is deferred and nested draining stops until
 * the main loop replays it; this preserves strict message order. A frame can carry up
 * to 40 values (a sample-slot write has 6), and near-data RAM has no room for a value
 * queue, so nothing is copied: the engine's sysex_buf keeps the complete frame while the
 * pump is held, and the main loop re-runs that frame with the host reachable (BUG-321). */
static uint8_t s_midi_nested = 0U;
static uint8_t s_midi_pumping = 0U;
static uint8_t s_midi_hold = 0U;
static uint8_t s_midi_defer_n = 0U; /* 1 = a host-routed frame waits in eng->sysex_buf */
static uint16_t s_midi_msgs_seen = 0U;
extern void (*os_render_yield_hook)(void); /* os_lcd.c */
static os_sysex_host_fn s_ui_sysex_host = 0;
static void *s_ui_sysex_host_user = 0;

static uint8_t hw_sysex_host_gate(void *user, uint8_t is_write, uint8_t ah, uint8_t al, uint8_t val) {
    (void)user;
    if (ah == 0x00U && !is_write && al >= 0x16U && al <= 0x19U) {
        /* MIDI RX ISR statistics, 7-bit: late-entry count, max gap in 16-tick units, ring drops, status OR */
        uint16_t v = (al == 0x16U) ? os_midi_dbg[4] : (al == 0x17U) ? (uint16_t)(os_midi_dbg[2] >> 4)
                   : (al == 0x18U) ? os_midi_dbg[3] : (uint16_t)(os_midi_dbg[5] & 0x7FU);
        return (uint8_t)((v > 127U) ? 127U : v);
    }
    if (ah == 0x40U && is_write && al == 0x07U && val == 12U) { /* DT1 40 07 0C: clear ISR statistics */
        os_midi_dbg[2] = 0U; os_midi_dbg[3] = 0U; os_midi_dbg[4] = 0U; os_midi_dbg[5] = 0U;
        return 0U;
    }
    if (is_write && s_midi_nested) {
        /* Every value of this frame reaches here; none is applied now. The first one
         * marks the frame pending, the rest are no-ops until the replay. */
        s_midi_defer_n = 1U;
        s_midi_hold = 1U;
        return 0U;
    }
    return s_ui_sysex_host ? s_ui_sysex_host(s_ui_sysex_host_user, is_write, ah, al, val) : 0U;
}

static void hw_midi_replay_deferred(void) {
    uint8_t pending = s_midi_defer_n;
    s_midi_defer_n = 0U;
    s_midi_hold = 0U;
    if (pending) {
        /* Not nested here, so the gate passes every value of the frame to the host. Feed the
         * held bytes back through the existing parser entry: each byte rewrites sysex_buf[i]
         * with itself, so replaying in place is safe. */
        os_engine_ctx *eng = os_engine_global();
        const os_storage_ctx *st = os_storage_ready ? &g_storage : (const os_storage_ctx *)0;
        uint8_t n = eng->sysex_len;
        if (eng->sysex_rx_count) eng->sysex_rx_count--; /* the first pass already counted it */
        os_engine_feed_midi_byte(eng, 0xF0U, st);
        for (uint8_t i = 0U; i < n; ++i) os_engine_feed_midi_byte(eng, eng->sysex_buf[i], st);
        os_engine_feed_midi_byte(eng, 0xF7U, st);
    }
}

/* Drain up to `limit` bytes from the IRQ ring into Thru + the engine parser. */
static void hw_midi_pump(unsigned limit) {
    os_engine_ctx *eng = os_engine_global();
    const os_storage_ctx *st = os_storage_ready ? &g_storage : (const os_storage_ctx *)0;
    s_midi_pumping = 1U;
    while (limit--) {
        if (s_midi_rx_tail == s_midi_rx_head) break;
        if (s_midi_nested && s_midi_hold) break;
        uint8_t mb = s_midi_rx_ring[s_midi_rx_tail];
        s_midi_rx_tail = (uint8_t)((s_midi_rx_tail + 1U) & OS_MIDI_RX_RING_MASK);
        if (eng->midi_thru_en) (void)hw_midi_tx_cb((void *)0, mb);
        os_engine_feed_midi_byte(eng, mb, st);
    }
    s_midi_pumping = 0U;
}

__attribute__((noinline)) static void hw_midi_service_nested(void) {
    if (!s_midi_irq_active || s_midi_pumping || s_midi_hold) return;
    if (s_midi_rx_tail == s_midi_rx_head) return;
    s_midi_nested = 1U;
    hw_midi_pump(48U);
    s_midi_nested = 0U;
}

/* Bound the number of VDP writes per interrupt-masked console batch. A full
 * 80-word row can outlast the 320 us available to read each MIDI byte. */
#define OS_CONSOLE_CHUNK 4U
__attribute__((noinline)) static int hw_console_write(unsigned word_addr, const uint16_t *words, unsigned count) {
    while (count) {
        unsigned n = (count > OS_CONSOLE_CHUNK) ? OS_CONSOLE_CHUNK : count;
        int e = __s760_console_batch(8U, word_addr, words, n);
        if (e != S760_OK) return e;
        word_addr += n;
        words += n;
        count -= n;
    }
    return S760_OK;
}

static uint16_t hw_eeprom_crc16(const uint16_t *w, uint8_t count) {
    uint16_t crc = 0xFFFFU;
    for (uint8_t i = 0U; i < count; ++i) {
        uint8_t bytes[2] = { (uint8_t)(w[i] & 0xFFU), (uint8_t)(w[i] >> 8) };
        for (uint8_t k = 0U; k < 2U; ++k) {
            crc ^= (uint16_t)bytes[k] << 8;
            for (uint8_t b = 0U; b < 8U; ++b) {
                crc = (crc & 0x8000U) ? (uint16_t)((crc << 1) ^ 0x1021U) : (uint16_t)(crc << 1);
            }
        }
    }
    return crc;
}

static int hw_sys_eeprom_io(void *user, uint8_t is_save) {
    (void)user;
    os_engine_ctx *eng = os_engine_global();
    if (!eng) return S760_INVALID;
    uint16_t w[8];
    if (is_save) {
        w[0] = OS_EEPROM_MAGIC;
        w[1] = eng->master_tune_tenths_hz;
        w[2] = (uint16_t)(((uint16_t)eng->master_out_level << 8) | eng->input_preamp_gain);
        w[3] = (uint16_t)(((uint16_t)eng->control_ch << 8) | eng->sysex_device_id);
        w[4] = (uint16_t)(((uint16_t)eng->lcd_contrast << 8) | g_ui.theme);
        w[5] = (uint16_t)(((uint16_t)eng->mouse_sensitivity << 8) | eng->sysex_rx_enable);
        w[6] = (uint16_t)(((uint16_t)(eng->master_freq_idx & 3U) << 12) |
                          ((uint16_t)(eng->digital_booster & 3U) << 10) |
                          ((uint16_t)(eng->init_drive & 7U) << 6) |
                          ((uint16_t)(eng->preview_chord & 1U) << 2) |
                          ((uint16_t)(eng->output_focus & 1U) << 1) |
                          (eng->midi_thru_en & 1U));
        w[7] = hw_eeprom_crc16(w, 7U);
        /* Invalidate magic first, write payload + CRC, then commit magic last so a torn write is never trusted */
        (void)hw_eeprom_write_word(OS_EEPROM_BASE_ADDR, 0x0000U);
        for (uint8_t i = 1U; i < 8U; ++i) {
            int e = hw_eeprom_write_word((uint8_t)(OS_EEPROM_BASE_ADDR + i), w[i]);
            if (e != S760_OK || hw_eeprom_read_word((uint8_t)(OS_EEPROM_BASE_ADDR + i)) != w[i]) {
                return (e != S760_OK) ? e : S760_IO;
            }
        }
        int e = hw_eeprom_write_word(OS_EEPROM_BASE_ADDR, w[0]);
        if (e != S760_OK || hw_eeprom_read_word(OS_EEPROM_BASE_ADDR) != w[0]) {
            return (e != S760_OK) ? e : S760_IO;
        }
        return S760_OK;
    }
    for (uint8_t i = 0; i < 8U; ++i) {
        w[i] = hw_eeprom_read_word((uint8_t)(OS_EEPROM_BASE_ADDR + i));
    }
    uint16_t crc = hw_eeprom_crc16(w, 7U);
    if (w[0] != OS_EEPROM_MAGIC || w[7] != crc) return S760_NOT_READY;
    if (w[1] >= 4153U && w[1] <= 4662U) eng->master_tune_tenths_hz = w[1];
    eng->master_out_level  = (uint8_t)((w[2] >> 8) & 0x7FU);
    eng->input_preamp_gain = (uint8_t)(w[2] & 0x7FU);
    eng->control_ch        = (uint8_t)((w[3] >> 8) & 0x0FU);
    uint8_t sid            = (uint8_t)(w[3] & 0xFFU);
    if (sid >= 17U && sid <= 32U) eng->sysex_device_id = sid;
    eng->lcd_contrast      = (uint8_t)((w[4] >> 8) & 0x0FU);
    g_ui.theme             = (uint8_t)((w[4] & 0xFFU) % OS_THEME_COUNT);
    eng->mouse_sensitivity = (uint8_t)((w[5] >> 8) & 0x0FU);
    eng->sysex_rx_enable   = (uint8_t)(w[5] & 1U);
    eng->master_freq_idx   = (uint8_t)((w[6] >> 12) & 3U);
    if (eng->master_freq_idx > 2U) eng->master_freq_idx = 0U;
    eng->digital_booster   = (uint8_t)((w[6] >> 10) & 3U);
    eng->init_drive        = (uint8_t)((w[6] >> 6) & 7U);
    if (eng->init_drive >= OS_DEV_COUNT) eng->init_drive = 0U;
    eng->preview_chord     = (uint8_t)((w[6] >> 2) & 1U);
    eng->output_focus      = (uint8_t)((w[6] >> 1) & 1U);
    eng->midi_thru_en      = (uint8_t)(w[6] & 1U);
    return S760_OK;
}

/* Hardware-qualified SED1335 busy-bit protocol (bit 6 = BUSY, 0 = ready).
 * Matches compiler/bsp/console.c and S-760FX on real S-760 silicon & MAME. */
static int hw_lcd_send(unsigned port, unsigned val) {
    unsigned budget = 65535U;
    do {
        if (!(__s760_bsp_read(0xF800U) & 0x40U)) {
            __s760_bsp_write(port, val);
            return S760_OK;
        }
    } while (--budget);
    return S760_TIMEOUT;
}

static int hw_lcd_params(unsigned cmd, const uint8_t *p, unsigned n) {
    int e = hw_lcd_send(0xF802U, cmd);
    for (unsigned i = 0; !e && i < n; ++i) e = hw_lcd_send(0xF800U, p[i]);
    return e;
}

static int hw_lcd_init(void) {
    /* 160x64 graphics mode, 20 bytes/row (AP=20), WF=1 two-frame AC drive,
     * P1=0x30 (IV=1, bit4=1 required by SED1335), TC/R=0x40 for S-760 clock. */
    static const uint8_t system_p[8]  = { 0x30U, 0x87U, 7U, 19U, 0x40U, 63U, 20U, 0U };
    static const uint8_t scroll_p[10] = { 0U, 0U, 63U, 0U, 8U, 63U, 0U, 0U, 0U, 0U };
    static const uint8_t overlay_p[1] = { 4U };
    static const uint8_t off_p[1]     = { 0U };
    static const uint8_t on_p[1]      = { 4U };
    static const uint8_t hdot_p[1]    = { 0U };
    static const uint8_t addr0[2]     = { 0U, 0U };
    int e = hw_lcd_params(0x40U, system_p, 8U);
    if (!e) e = hw_lcd_params(0x58U, off_p, 1U);
    if (!e) e = hw_lcd_params(0x44U, scroll_p, 10U);
    if (!e) e = hw_lcd_params(0x5BU, overlay_p, 1U);
    if (!e) e = hw_lcd_params(0x5AU, hdot_p, 1U);
    if (!e) e = hw_lcd_send(0xF802U, 0x4CU);
    if (!e) e = hw_lcd_params(0x46U, addr0, 2U);
    if (!e) e = hw_lcd_send(0xF802U, 0x42U);
    for (unsigned i = 0; !e && i < 1280U; ++i) e = hw_lcd_send(0xF800U, 0U);
    if (!e) e = hw_lcd_params(0x59U, on_p, 1U);
    return e;
}

static uint16_t s_gfx_row[80];

static int hw_fill_gfx_rows(unsigned y0, unsigned y1, uint16_t w0, uint16_t w1) {
    for (unsigned i = 0; i < 80U; i += 2U) { s_gfx_row[i] = w0; s_gfx_row[i + 1U] = w1; }
    for (unsigned y = y0; y <= y1 && y < 200U; ++y) {
        int e = hw_console_write((uint16_t)(0x0C00U + y * 80U), s_gfx_row, 80U);
        if (e != S760_OK) return e;
    }
    return S760_OK;
}

static int hw_crt_init(void) {
    /* Hardware-qualified RF5C16A Studio Chrome (matches S-760FX):
     * Preserve inherited IC15 8x8 font at 0x0000..0x07FF.
     * Graphics plane 0x0C00..0x4A80: royal-blue header/footer bars (y=0..7, 192..199),
     * crisp 1px cyan pixel hairlines (y=8, y=35, y=191), and deep-black body (y=9..190).
     * Foreground 40x25 text plane 0x0800..0x0BFF cleared to transparent (0x0020). */
    int e;
    if ((e = hw_fill_gfx_rows(0U, 7U,     0x0000U, 0xFFFFU)) != S760_OK) return e; /* Royal blue header */
    if ((e = hw_fill_gfx_rows(8U, 8U,     0xFF00U, 0xFFFFU)) != S760_OK) return e; /* 1px cyan divider */
    if ((e = hw_fill_gfx_rows(9U, 34U,    0x0000U, 0xFF00U)) != S760_OK) return e; /* Deep black */
    if ((e = hw_fill_gfx_rows(35U, 35U,   0xFF00U, 0xFFFFU)) != S760_OK) return e; /* 1px cyan divider */
    if ((e = hw_fill_gfx_rows(36U, 154U,  0x0000U, 0xFF00U)) != S760_OK) return e; /* Deep black body */
    if ((e = hw_fill_gfx_rows(155U, 155U, 0xFF00U, 0xFFFFU)) != S760_OK) return e; /* 1px cyan footer hairline */
    if ((e = hw_fill_gfx_rows(156U, 190U, 0x0000U, 0xFF00U)) != S760_OK) return e; /* Deep black summary */
    if ((e = hw_fill_gfx_rows(191U, 191U, 0xFF00U, 0xFFFFU)) != S760_OK) return e; /* 1px cyan divider */
    if ((e = hw_fill_gfx_rows(192U, 199U, 0x0000U, 0xFFFFU)) != S760_OK) return e; /* Royal blue footer */
    for (unsigned i = 0; i < 64U; ++i) s_gfx_row[i] = 0x0020U;
    for (unsigned a = 0x0800U; a < 0x0C00U; a += 64U) {
        if ((e = hw_console_write(a, s_gfx_row, 64U)) != S760_OK) return e;
    }
    __s760_bsp_write(0xE812U, 0x08U);
    __s760_bsp_write(0xE816U, 0x0CU);
    __s760_bsp_write(0xE814U, 0x00U);
    __s760_bsp_write(0xE810U, 0x02U);
    __s760_bsp_write(0xE80CU, 0x00U);
    __s760_bsp_write(0xE80EU, 0x00U);
    return S760_OK;
}

static uint16_t s_last_ptr_t = 0;

static void hw_set_cursor(int16_t x, int16_t y) {
    if (!os_has_crt) return;
    __s760_bsp_write(0xE80CU, (unsigned)(x & 0xFF));
    __s760_bsp_write(0xE810U, (unsigned)((x >> 8) & 1));
    __s760_bsp_write(0xE80EU, (unsigned)(y & 0xFF));
}

/* Keep the hardware VDP cursor responsive at ~120 Hz even during screen redraws. */
static void hw_service_cursor_live(void) {
    if (!dev_pointer || !os_has_crt) return;
    uint16_t now = s760_timer_now();
    if ((uint16_t)(now - s_last_ptr_t) < 8000U) return;
    s_last_ptr_t = now;
    s760_pointer_state ptr = { 0, 0, 0 };
    if (s760_pointer_read(dev_pointer, &ptr) == S760_OK && (ptr.x || ptr.y)) {
        int16_t gain = (os_controller_mode == S760_GB6) ? 4 : 2;
        int32_t nx = (int32_t)g_input.cursor_x + (int32_t)ptr.x * gain;
        int32_t ny = (int32_t)g_input.cursor_y + (int32_t)ptr.y * gain;
        if (nx < 0) nx = 0;
        if (nx >= (int32_t)OS_GFX_WIDTH) nx = (int32_t)(OS_GFX_WIDTH - 1U);
        if (ny < 0) ny = 0;
        if (ny > (int32_t)g_input.max_y) ny = (int32_t)g_input.max_y;
        g_input.cursor_x = (int16_t)nx;
        g_input.cursor_y = (int16_t)ny;
        hw_set_cursor(g_input.cursor_x, g_input.cursor_y);
    }
}

static uint8_t s_flush_div = 0;

static int crt_text_row_cb(void *user, uint8_t row, const uint16_t cells[OS_TXT_COLS]) {
    (void)user;
    if (!dev_crt) return 0;
    int e = hw_console_write((uint16_t)(OS_TXT_BASE_WORD + (uint16_t)row * OS_TXT_COLS), cells, OS_TXT_COLS);
    hw_midi_service_nested();
    return e;
}

static uint8_t s_chrome_screen = 0xFFU;
static uint8_t s_chrome_subpage = 0xFFU;
static uint8_t s_chrome_jump = 0U;
static uint8_t s_chrome_theme = 0xFFU;

static void chrome_set_px(uint16_t row[80], unsigned x, uint8_t c_bits) {
    if (x >= 320U) return;
    unsigned cell = x >> 3;
    uint8_t bit = (uint8_t)(0x80U >> (x & 7U));
    uint16_t *w0 = &row[cell * 2U];
    uint16_t *w1 = &row[cell * 2U + 1U];
    if (c_bits & 1U) *w0 |= (uint16_t)bit; else *w0 &= (uint16_t)(~bit);
    if (c_bits & 2U) *w0 |= (uint16_t)((uint16_t)bit << 8); else *w0 &= (uint16_t)(~((uint16_t)bit << 8));
    if (c_bits & 4U) *w1 |= (uint16_t)bit; else *w1 &= (uint16_t)(~bit);
}

static void chrome_hline(uint16_t row[80], unsigned x0, unsigned x1, uint8_t c_bits) {
    for (unsigned x = x0; x <= x1 && x < 320U; ++x) chrome_set_px(row, x, c_bits);
}

/* S-760FX-style per-screen 320x200 pixel chrome (drawn ONCE on screen/subpage switch!).
 * Gives BROWSER, PERFORM, and SYSTEM crisp beveled cyan card borders, device pill boxes,
 * and table column dividers behind the instant 40x25 hardware text plane. */
static void hw_draw_screen_chrome(uint8_t screen, uint8_t subpage) {
    uint16_t *row = s_gfx_row;
    if (!os_has_crt) return;
    uint16_t bg_w1 = (g_ui.theme == OS_THEME_LIGHT) ? 0xFFFFU : 0xFF00U;
    for (unsigned y = 16U; y <= 188U; ++y) {
        for (unsigned i = 0; i < 80U; i += 2U) { row[i] = 0x0000U; row[i + 1U] = bg_w1; }
        if (y == 35U) {
            chrome_hline(row, 0U, 319U, 6U); /* 1px cyan sub-header hairline */
        } else if (screen == OS_SCR_BROWSER) {
            /* 6 device pill outline boxes around HD0..FDD (y=22..33) */
            if (y == 22U || y == 33U) {
                for (unsigned d = 0; d < 6U; ++d) chrome_hline(row, 6U + d * 32U, 34U + d * 32U, 6U);
            } else if (y > 22U && y < 33U) {
                for (unsigned d = 0; d < 6U; ++d) {
                    chrome_set_px(row, 6U + d * 32U, 6U);
                    chrome_set_px(row, 34U + d * 32U, 6U);
                }
            }
            /* Beveled file-list card frame (y=44..148) + tag|name vertical divider */
            if (y == 44U || y == 148U) chrome_hline(row, 4U, 315U, 6U);
            else if (y > 44U && y < 148U) {
                chrome_set_px(row, 4U, 6U);
                chrome_set_px(row, 48U, 4U);  /* subtle blue tag divider */
                chrome_set_px(row, 315U, 6U);
            } else if (y == 155U) {
                chrome_hline(row, 0U, 319U, 6U); /* footer hairline */
            }
        } else if (screen == OS_SCR_PERFORM && subpage == 0U) {
            /* 6-part performance matrix frame + column dividers */
            if (y == 44U || y == 148U) chrome_hline(row, 4U, 315U, 6U);
            else if (y > 44U && y < 148U) {
                chrome_set_px(row, 4U, 6U);
                chrome_set_px(row, 90U, 4U);
                chrome_set_px(row, 194U, 4U);
                chrome_set_px(row, 226U, 4U);
                chrome_set_px(row, 266U, 4U);
                chrome_set_px(row, 315U, 6U);
            }
        } else if (screen == OS_SCR_PATCH && subpage == 0U) {
            /* 6 beveled parameter boxes for MODE / CUT / RES / ENV / ATK / REL (y=124..156) */
            if (y == 124U || y == 138U || y == 156U) {
                for (unsigned t = 0; t < 6U; ++t) chrome_hline(row, 12U + t * 48U, 54U + t * 48U, 6U);
            } else if (y > 124U && y < 138U) {
                for (unsigned t = 0; t < 6U; ++t) {
                    chrome_hline(row, 13U + t * 48U, 53U + t * 48U, 4U); /* royal-blue header strip */
                    chrome_set_px(row, 12U + t * 48U, 6U);
                    chrome_set_px(row, 54U + t * 48U, 6U);
                }
            } else if (y > 138U && y < 156U) {
                for (unsigned t = 0; t < 6U; ++t) {
                    chrome_set_px(row, 12U + t * 48U, 6U);
                    chrome_set_px(row, 54U + t * 48U, 6U);
                }
            }
        } else if (screen == OS_SCR_SAMPLE && subpage == 0U) {
            /* 6 beveled action button boxes for SNAP / SLICE / NORM / REC / SAVE / UNDO */
            if (y == 124U || y == 139U) {
                for (unsigned t = 0; t < 6U; ++t) chrome_hline(row, 12U + t * 48U, 56U + t * 48U, 6U);
            } else if (y > 124U && y < 139U) {
                for (unsigned t = 0; t < 6U; ++t) {
                    chrome_hline(row, 13U + t * 48U, 55U + t * 48U, 4U);
                    chrome_set_px(row, 12U + t * 48U, 6U);
                    chrome_set_px(row, 56U + t * 48U, 6U);
                }
            }
        } else if (screen == OS_SCR_MIXER) {
            /* 8-channel numeric mixer console grid (y=44..158, x=4..311) */
            if (y == 44U || y == 64U || y == 88U || y == 112U || y == 136U || y == 158U) {
                chrome_hline(row, 4U, 311U, (y == 44U || y == 158U) ? 6U : 4U);
            } else if (y > 44U && y < 158U) {
                chrome_set_px(row, 4U, 6U);
                chrome_set_px(row, 44U, 6U);
                for (unsigned ch = 1U; ch < 8U; ++ch) chrome_set_px(row, 44U + ch * 32U, 4U);
                chrome_set_px(row, 311U, 6U);
            }
        } else {
            /* Key/Value parameter card frame for PERFORM P2-4, PATCH P2-3, SAMPLE P2-3, SYSTEM */
            if (y == 44U || y == 176U) chrome_hline(row, 4U, 315U, 6U);
            else if (y > 44U && y < 176U) {
                chrome_set_px(row, 4U, 6U);
                chrome_set_px(row, 196U, 4U);
                chrome_set_px(row, 315U, 6U);
            }
        }
        (void)hw_console_write((uint16_t)(0x0C00U + y * 80U), row, 80U);
        hw_midi_service_nested();
        /* Leave the chrome cache dirty so the next draw retries after the main
         * loop applies the deferred command and resumes draining MIDI. */
        if (s_midi_hold) return;
    }
    s_chrome_screen = screen;
    s_chrome_subpage = subpage;
}

/* Instant <1ms yellow loading banner on 40x25 text row 20 before blocking SCSI/Wave I/O */
static void crt_show_busy_cb(void *user, const char *msg) {
    (void)user;
    if (!os_has_crt || !dev_crt || !msg) return;
    /* The foreground UI calls this between renders. The VDP write below
     * consumes the row synchronously. */
    uint16_t *busy_row = s_gfx_row;
    uint16_t attr = ((uint16_t)(OS_TA_YELLOW | OS_TA_INV)) << 8;
    for (unsigned c = 0; c < OS_TXT_COLS; ++c) busy_row[c] = attr | ' ';
    unsigned len = 0;
    while (msg[len] && len < OS_TXT_COLS) ++len;
    unsigned x0 = (OS_TXT_COLS - len) >> 1;
    for (unsigned i = 0; i < len; ++i) busy_row[x0 + i] = attr | (uint8_t)msg[i];
    (void)hw_console_write((uint16_t)(OS_TXT_BASE_WORD + 20U * OS_TXT_COLS), busy_row, OS_TXT_COLS);
    g_text.row_hash[20U] ^= 0xFFFFU; /* force clean restore on next present */
}

static void hw_draw_jump_chrome(void) {
    uint16_t *row = s_gfx_row;
    if (!os_has_crt) return;
    /* Solid royal-blue dialog box (x=48..271, y=48..151) with crisp 1px cyan border */
    for (unsigned y = 48U; y <= 151U; ++y) {
        /* Only update cells 6..33 (28 cells = 56 words) so surrounding screen is untouched! */
        for (unsigned i = 0; i < 56U; i += 2U) {
            if (y == 48U || y == 56U || y == 151U) {
                row[i] = 0xFF00U; row[i + 1U] = 0xFFFFU; /* 1px cyan border/divider */
            } else {
                row[i] = 0x0000U; row[i + 1U] = 0xFFFFU; /* solid royal blue */
            }
        }
        if (y > 48U && y < 151U) {
            /* Left cyan pixel at x=48 (cell 0 bit 7) and right cyan pixel at x=271 (cell 27 bit 0) */
            row[0] |= 0x8000U;
            row[54] |= 0x0100U;
        }
        (void)hw_console_write((uint16_t)(0x0C00U + y * 80U + 12U), row, 56U);
        hw_midi_service_nested();
        if (s_midi_hold) return;
    }
}

static uint8_t s_gfx_defer_ticks = 0U;

static void present_hybrid_crt(uint8_t defer_gfx) {
    if (!os_has_crt) return;
    uint8_t screen_changed = (g_ui.screen != s_chrome_screen || g_ui.subpage != s_chrome_subpage ||
                              g_ui.theme != s_chrome_theme) ? 1U : 0U;
    uint8_t jump_closed = (s_chrome_jump && !g_ui.jump_open) ? 1U : 0U;
    uint8_t jump_opened = (!s_chrome_jump && g_ui.jump_open) ? 1U : 0U;
    if (screen_changed || jump_closed) {
        hw_draw_screen_chrome(g_ui.screen, g_ui.subpage);
        if (s_midi_hold) return;
        s_chrome_theme = g_ui.theme;
    }
    if (jump_opened) {
        hw_draw_jump_chrome();
        if (s_midi_hold) return;
    }
    s_chrome_jump = g_ui.jump_open;
    (void)os_text_present(&g_text, &g_ui);
    uint8_t has_gfx = os_text_screen_has_gfx(&g_ui);
    /* Discard any legacy full-screen os_gfx_invalidate_all() rects so os_ui_draw
     * NEVER paints bitmap text/bars behind the 40x25 hardware text plane! */
    g_gfx.dirty_count = 0U;
    g_gfx.full_dirty = 0U;
    if (has_gfx) {
        if (defer_gfx && !screen_changed && !jump_closed) {
            /* Defer 320x200 curve/fader repaint (~80ms) so rapid clicks & drags are instant! */
            s_gfx_defer_ticks = 10U;
        } else {
            s_gfx_defer_ticks = 0U;
            uint16_t band_h = (g_ui.screen == OS_SCR_MIXER) ? 88U : 72U;
            os_gfx_invalidate(&g_gfx, 0U, 48U, OS_GFX_WIDTH, band_h);
            (void)os_ui_present_gfx(&g_gfx, &g_ui);
        }
    } else {
        s_gfx_defer_ticks = 0U;
    }
    os_flushes_count = g_text.flushes_total + g_gfx.flushes_total;
}

static int crt_flush_cb(void *user, uint16_t word_addr, const uint16_t *words, uint16_t count) {
    (void)user;
    if (!dev_crt) return 0;
    int e = hw_console_write(word_addr, words, count);
    if ((++s_flush_div & 15U) == 0U) hw_service_cursor_live();
    hw_midi_service_nested();
    return e;
}

static int lcd_write_cb(void *user, uint16_t offset, const uint8_t *data, uint16_t count) {
    (void)user;
    if (!dev_lcd || !data || !count) return 0;
    uint8_t addr[2] = { (uint8_t)(offset & 0xFFU), (uint8_t)(offset >> 8) };
    int e = hw_lcd_params(0x46U, addr, 2U);
    if (!e) e = hw_lcd_send(0xF802U, 0x42U);
    for (uint16_t i = 0; !e && i < count; ++i) e = hw_lcd_send(0xF800U, data[i]);
    hw_midi_service_nested();
    return e;
}

void os_irq_tick(void) {
    /* Serviced directly by resident __s760_midi_rx_isr on Vector 5 */
}

void app_run(void) {
    os_boot_stage = 1;

    /* Auto-detect IC15 boot controller (GB-6 / Mouse / Panel); fallback to Panel if unknown. */
    int err = s760_bsp_configure(S760_AUTO);
    if (err != S760_OK) {
        err = s760_bsp_configure(S760_PANEL_ONLY);
        if (err != S760_OK) {
            os_last_error = (uint16_t)err;
            for (;;) {}
        }
    }

    unsigned ctrl = s760_bsp_controller();
    unsigned caps = s760_bsp_capabilities();
    os_controller_mode = (uint16_t)ctrl;
    os_boot_stage = 2;

    if ((err = s760_bsp_open(S760_LCD, &dev_lcd)) != S760_OK) {
        os_last_error = (uint16_t)err;
    } else {
        err = hw_lcd_init();
        if (err != S760_OK) os_last_error = (uint16_t)err;
    }

    if ((err = s760_bsp_open(S760_PANEL, &dev_panel)) != S760_OK) {
        os_last_error = (uint16_t)err;
    }

    if (ctrl != S760_PANEL_ONLY && (caps & S760_CAP(S760_CRT))) {
        if (s760_bsp_open(S760_CRT, &dev_crt) == S760_OK) {
            if (hw_crt_init() == S760_OK) {
                os_has_crt = 1;
            }
        }
    }

    if (ctrl != S760_PANEL_ONLY && (caps & S760_CAP(S760_POINTER))) {
        (void)s760_bsp_open(S760_POINTER, &dev_pointer);
    }
    (void)s760_bsp_open(S760_MIDI, &dev_midi);

    os_boot_stage = 3;

    os_storage_ctx *st = &g_storage;
    if (os_storage_init(st, OS_WAVE_MAX_WORDS) == S760_OK) {
        os_storage_ready = 1;
    }

    os_engine_ctx *eng = os_engine_global();
    (void)os_engine_init(eng, OS_WAVE_MAX_WORDS);
    os_engine_set_dsp_sink(eng, hw_voice_dsp_sink, eng);
    for (uint8_t eb = 0U; eb < OS_MAX_EQ_BUSES; ++eb) {
        const os_eq_band *q = &eng->out_eq[eb];
        s_hw_eq_sig[eb] = (uint16_t)(((uint16_t)(uint8_t)(q->low_gain_db + 16) << 8) |
                                     ((uint16_t)(uint8_t)(q->high_gain_db + 16) << 1) |
                                     (q->bypass & 1U));
    }
    os_part0_cutoff = eng->parts[0].tvf_cutoff;

    os_editor_ctx *ed = os_editor_global();
    os_editor_init(ed);

    os_ui_init(&g_ui, (uint8_t)ctrl, os_storage_ready ? st : (os_storage_ctx *)0, eng, ed);
    g_ui.on_busy = crt_show_busy_cb;
    g_ui.busy_user = (void *)0;
    g_ui.on_sys_eeprom = hw_sys_eeprom_io;
    g_ui.sys_eeprom_user = (void *)0;
    g_ui.on_midi_tx = hw_midi_tx_cb;
    g_ui.midi_tx_user = (void *)0;
    os_engine_set_midi_tx(eng, hw_midi_tx_cb, (void *)0);
    /* Service MIDI between rendered text rows / LCD sections, not only on flushes. */
    os_render_yield_hook = hw_midi_service_nested;
    /* Route host-level SysEx writes through the redraw-safe deferral gate. */
    s_ui_sysex_host = eng->sysex_host;
    s_ui_sysex_host_user = eng->sysex_host_user;
    eng->sysex_host = hw_sysex_host_gate;
    eng->sysex_host_user = (void *)0;
    (void)hw_sys_eeprom_io((void *)0, 0U); /* Auto-load saved System Settings from 93C46 EEPROM */
    os_input_init(&g_input, (uint8_t)ctrl, OS_GFX_HEIGHT);
    os_lcd_init(&g_lcd, lcd_write_cb, (void *)0);
    os_gfx_init(&g_gfx, OS_GFX_HEIGHT, os_ui_palette(g_ui.theme)->bg,
                os_has_crt ? crt_flush_cb : (os_gfx_flush_fn)0, (void *)0);
    os_text_init(&g_text, os_has_crt ? crt_text_row_cb : (os_text_row_fn)0, (void *)0);

    /* Present the initial OS Next UI immediately on the 40x25 hardware text plane
     * before any SCSI auto-probe runs. */
    hw_set_cursor(g_input.cursor_x, g_input.cursor_y);
    os_ui_sync_lcd(&g_ui, &g_lcd);
    (void)os_lcd_flush(&g_lcd);
    present_hybrid_crt(0U);

    /* Probe saved EEPROM init_drive first, then fall back to HD0 -> CD2 -> HD1 */
    if (os_storage_ready) {
        uint8_t init_d = (eng->init_drive < OS_DEV_COUNT) ? eng->init_drive : OS_DEV_HD0;
        if (os_storage_select_device(st, init_d) != S760_OK ||
            (st->mounted_fs == OS_FS_NONE && st->item_count == 0U)) {
            if (os_storage_select_device(st, OS_DEV_HD0) != S760_OK ||
                (st->mounted_fs == OS_FS_NONE && st->item_count == 0U)) {
                if (os_storage_select_device(st, OS_DEV_CD2) != S760_OK || st->item_count == 0U) {
                    (void)os_storage_select_device(st, OS_DEV_HD1);
                }
            }
        }
        os_storage_fs = st->mounted_fs;
        os_storage_items = st->item_count;
        if (st->mounted_fs != OS_FS_NONE || st->item_count > 0U) {
            os_ui_sync_lcd(&g_ui, &g_lcd);
            (void)os_lcd_flush(&g_lcd);
            present_hybrid_crt(0U);
        }
    }

    os_flushes_count = g_text.flushes_total + g_gfx.flushes_total;
    os_active_screen = g_ui.screen;
    os_frame_count = 1;
    os_boot_stage = 4;

    /* Drain any stale power-on pointer counter before entering the main loop */
    if (dev_pointer) {
        s760_pointer_state init_ptr = { 0, 0, 0 };
        (void)s760_pointer_read(dev_pointer, &init_ptr);
    }
    hw_set_cursor(g_input.cursor_x, g_input.cursor_y);

    uint16_t last_tick_t = s760_timer_now();
    s_last_ptr_t = last_tick_t;
    int16_t drag_accum = 0;
    uint8_t lcd_defer_ticks = 0U;
    uint8_t midi_ui_defer_ticks = 0U;
    uint8_t ui_dirty = 0U;

    /* Start HSO Software Timer 0 (Vector 5) at 60 ticks to poll the MIDI UART
     * through the resident ring-buffer ISR before entering the main loop. */
    if (dev_midi) {
        unsigned flush_guard = 8U;
        while (flush_guard-- && (__s760_bsp_read(0x114U) & 1U)) {
            (void)__s760_bsp_read(0x116U);
        }
        s_midi_rx_head = 0U;
        s_midi_rx_tail = 0U;
        s_midi_irq_active = 1U;
        *(volatile uint16_t *)0x200AU = (uint16_t)(uintptr_t)&__s760_midi_rx_isr;
        __s760_bsp_arm(60U);
        uint32_t irq_st = __s760_irq_save();
        /* PSW is in the upper 16 bits: INT_MASK bit 5 (0x20 = Software Timer) + PSW.I (0x0200 = EI) */
        irq_st |= (0x0220UL << 16);
        __s760_irq_restore(irq_st);
    }

    /* Main interactive OS loop */
    for (;;) {

        /* 1. Drain incoming 31250-baud MIDI UART bytes from the IRQ ring buffer */
        if (dev_midi) {
            /* Compare against the last count seen here (not this iteration's start) so
             * messages handled by the nested pump mid-redraw still schedule a refresh. */
            uint16_t prev_msgs = s_midi_msgs_seen;
            /* Apply remote commands queued during a redraw before reading newer bytes. */
            if (s_midi_hold || s_midi_defer_n) hw_midi_replay_deferred();
            if (s_midi_irq_active) {
                hw_midi_pump(128U);
            } else {
                uint8_t mb = 0;
                unsigned limit = 64U;
                while (limit--) {
                    if (s760_midi_read(dev_midi, &mb, 0U) != S760_OK) break;
                    if (eng->midi_thru_en) (void)hw_midi_tx_cb((void *)0, mb);
                    os_engine_feed_midi_byte(eng, mb, os_storage_ready ? st : (const os_storage_ctx *)0);
                }
            }
            if ((uint16_t)eng->midi_rx_msgs != prev_msgs) {
                s_midi_msgs_seen = (uint16_t)eng->midi_rx_msgs;
                os_midi_rx_count = (uint16_t)eng->midi_rx_msgs;
                os_active_voices = eng->active_voices;
                os_part0_cutoff  = eng->parts[0].tvf_cutoff;
                /* Defer CRT/LCD redraw (~144 ms) while MIDI/SysEx bursts are active. */
                midi_ui_defer_ticks = 18U;
            }
        }

        /* 2. Paced ~125 Hz panel & pointer (8ms settle for GB-6/MU-1) + ~62 Hz synth tick.
         * Strictly gated on the 8ms timer so heavy MIDI traffic never accelerates envelopes/LFOs. */
        uint16_t now = s760_timer_now();
        if ((uint16_t)(now - last_tick_t) >= 8000U) {
            last_tick_t = now;
            s_last_ptr_t = now;

            s760_panel_state panel = { {0, 0, 0, 0}, 0 };
            s760_pointer_state ptr = { 0, 0, 0 };
            os_raw_input raw;
            os_input_event ev;

            uint8_t dragging = 0U;
            (void)s760_panel_read(dev_panel, &panel);
            if (dev_pointer && s760_pointer_read(dev_pointer, &ptr) == S760_OK) {
                dragging = ((ptr.buttons & 3U) == 1U && g_ui.screen != OS_SCR_BROWSER && !g_ui.jump_open) ? 1U : 0U;
                if (!dragging && (ptr.x || ptr.y)) {
                    int16_t gain = (ctrl == S760_GB6) ? 4 : 2;
                    int16_t nx = (int16_t)(g_input.cursor_x + ptr.x * gain);
                    int16_t ny = (int16_t)(g_input.cursor_y + ptr.y * gain);
                    if (nx < 0) nx = 0;
                    if (nx >= (int16_t)OS_GFX_WIDTH) nx = (int16_t)(OS_GFX_WIDTH - 1U);
                    if (ny < 0) ny = 0;
                    if (ny > (int16_t)g_input.max_y) ny = (int16_t)g_input.max_y;
                    if (nx != g_input.cursor_x || ny != g_input.cursor_y) {
                        g_input.cursor_x = nx;
                        g_input.cursor_y = ny;
                        hw_set_cursor(nx, ny);
                    }
                }
            }

            /* Pointer motion moves the VDP hardware cursor directly without
             * triggering runaway list-scroll redraws or SCSI reads. */
            raw.ptr_dx = 0;
            raw.ptr_dy = 0;
            raw.panel_rows[0] = panel.rows[0];
            raw.panel_rows[1] = panel.rows[1];
            raw.panel_rows[2] = panel.rows[2];
            raw.panel_rows[3] = panel.rows[3];
            raw.value_delta   = panel.value;
            raw.ptr_buttons   = ptr.buttons;

            os_input_step(&g_input, &raw, &ev);
            if ((ev.actions & OS_ACT_CONFIRM) && (ptr.buttons & 1U) &&
                !(panel.rows[2] & 0x01U) && !(panel.rows[0] & 0x11U)) {
                ev.actions |= OS_ACT_PTR_CLICK;
            }
            if ((ev.actions & OS_ACT_CANCEL) && (ptr.buttons & 2U) &&
                !(panel.rows[3] & 0x01U) && !(panel.rows[1] & 0x02U)) {
                ev.actions |= OS_ACT_PTR_RCLICK;
            }
            /* Classic click-and-drag: holding Left button while moving pointer on
             * parameter screens continuously adjusts the focused parameter. */
            if (dragging) {
                int16_t move = (int16_t)(ptr.x - ptr.y);
                if (move != 0) {
                    int16_t dgain = (ctrl == S760_GB6) ? 2 : 1;
                    ev.value_delta = (int16_t)(ev.value_delta + move * dgain);
                }
            }

            if (g_ui.audition_rel_ticks > 0U && --g_ui.audition_rel_ticks == 0U) {
                uint8_t ach = g_ui.audition_ch & 0x0FU;
                for (uint8_t ni = 0U; ni < g_ui.audition_cnt && ni < 3U; ++ni) {
                    os_engine_feed_midi_byte(eng, (uint8_t)(0x80U | ach), os_storage_ready ? st : (const os_storage_ctx *)0);
                    os_engine_feed_midi_byte(eng, g_ui.audition_notes[ni], os_storage_ready ? st : (const os_storage_ctx *)0);
                    os_engine_feed_midi_byte(eng, 0U, os_storage_ready ? st : (const os_storage_ctx *)0);
                }
                g_ui.audition_cnt = 0U;
            }
            if ((g_ui.tick_count & 1U) == 0U) {
                if (os_storage_ready && st->rec_count != s_last_rec_count) {
                    s_last_rec_count = st->rec_count;
                    s_hw_audio_armed = 0U;
                    s_hw_voice_mask = 0U;
                }
                os_engine_tick(eng);
                os_active_voices = eng->active_voices;
                os_part0_cutoff = eng->parts[0].tvf_cutoff;
                for (uint8_t eb = 0U; eb < OS_MAX_EQ_BUSES; ++eb) {
                    const os_eq_band *q = &eng->out_eq[eb];
                    uint16_t sig = (uint16_t)(((uint16_t)(uint8_t)(q->low_gain_db + 16) << 8) |
                                              ((uint16_t)(uint8_t)(q->high_gain_db + 16) << 1) |
                                              (q->bypass & 1U));
                    if (sig != s_hw_eq_sig[eb]) {
                        s_hw_eq_sig[eb] = sig;
                        if (!s_hw_audio_armed) hw_audio_arm_once();
                        if (s_hw_audio_armed) hw_ic30_apply_eq(eng, eb);
                    }
                }
                if (eng->master_freq_idx != s_hw_freq_idx) {
                    static const unsigned k_clk[3] = { 0x00U, 0x80U, 0xC0U };
                    s_hw_freq_idx = eng->master_freq_idx;
                    __s760_audio_clock(k_clk[s_hw_freq_idx % 3U]);
                }
                if (eng->digital_booster != s_hw_booster) {
                    s_hw_booster = eng->digital_booster;
                    if (!s_hw_audio_armed) hw_audio_arm_once();
                    if (s_hw_audio_armed) hw_ic30_apply_booster(s_hw_booster);
                }
            }

            if (ev.actions != 0 || ev.value_delta != 0) {
                /* When CRT is active, defer the heavy 160x64 LCD render/flush until
                 * clicks/drags pause (~200ms) so the CRT reacts immediately! */
                os_ui_handle_input(&g_ui, &ev, &g_gfx, os_has_crt ? (os_lcd_ctx *)0 : &g_lcd);
                os_active_screen = g_ui.screen;
                os_ed_peak   = ed->peak_abs;
                os_ed_slices = ed->slice_count;
                os_ed_loaded = st->loaded_count;
                os_storage_items = st->item_count;
                os_rec_count = st->rec_count;
                os_save_count = st->save_count;
                os_io_err = (uint16_t)st->last_io_err;
                ui_dirty = 1;
                if (os_has_crt) lcd_defer_ticks = 12U;
            }
            if (midi_ui_defer_ticks > 0U && --midi_ui_defer_ticks == 0U) {
                ui_dirty = 1;
                if (os_has_crt) lcd_defer_ticks = 12U;
            }
            if (ui_dirty) {
                ui_dirty = 0U;
                if (os_has_crt) {
                    present_hybrid_crt(1U);
                } else {
                    os_ui_sync_lcd(&g_ui, &g_lcd);
                    (void)os_lcd_flush(&g_lcd);
                }
                os_frame_count++;
            } else if (os_has_crt && midi_ui_defer_ticks == 0U) {
                if (s_gfx_defer_ticks > 0U && --s_gfx_defer_ticks == 0U) {
                    present_hybrid_crt(0U);
                } else if (lcd_defer_ticks > 0U && --lcd_defer_ticks == 0U) {
                    os_ui_sync_lcd(&g_ui, &g_lcd);
                    (void)os_lcd_flush(&g_lcd);
                }
            }
            g_ui.tick_count++;
        }
    }
}
