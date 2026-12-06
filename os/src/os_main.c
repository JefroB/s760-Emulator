#include <s760/bsp.h>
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
volatile uint16_t os_midi_dbg[6] = { 0, 0, 0, 0, 0, 0 };
volatile uint16_t os_ed_peak = 0;
volatile uint16_t os_ed_slices = 0;
volatile uint16_t os_ed_loaded = 0;
volatile uint16_t os_rec_count = 0;
volatile uint16_t os_save_count = 0;
volatile uint16_t os_io_err = 0;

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

extern unsigned __s760_bsp_read(unsigned port);
extern void __s760_bsp_write(unsigned port, unsigned value);
extern int __s760_console_batch(unsigned cmd, unsigned word_addr, const uint16_t *words, unsigned count);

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

static int hw_fill_gfx_rows(unsigned y0, unsigned y1, uint16_t w0, uint16_t w1) {
    static uint16_t pkt[80];
    for (unsigned i = 0; i < 80U; i += 2U) { pkt[i] = w0; pkt[i + 1U] = w1; }
    for (unsigned y = y0; y <= y1 && y < 200U; ++y) {
        int e = __s760_console_batch(8U, (uint16_t)(0x0C00U + y * 80U), pkt, 80U);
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
    static uint16_t clear_pkt[64];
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
    for (unsigned i = 0; i < 64U; ++i) clear_pkt[i] = 0x0020U;
    for (unsigned a = 0x0800U; a < 0x0C00U; a += 64U) {
        if ((e = __s760_console_batch(8U, a, clear_pkt, 64U)) != S760_OK) return e;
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
    return __s760_console_batch(8U, (uint16_t)(OS_TXT_BASE_WORD + (uint16_t)row * OS_TXT_COLS), cells, OS_TXT_COLS);
}

static uint8_t s_chrome_screen = 0xFFU;
static uint8_t s_chrome_subpage = 0xFFU;
static uint8_t s_chrome_jump = 0U;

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
    static uint16_t row[80];
    if (!os_has_crt) return;
    for (unsigned y = 16U; y <= 188U; ++y) {
        for (unsigned i = 0; i < 80U; i += 2U) { row[i] = 0x0000U; row[i + 1U] = 0xFF00U; }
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
        (void)__s760_console_batch(8U, (uint16_t)(0x0C00U + y * 80U), row, 80U);
    }
    s_chrome_screen = screen;
    s_chrome_subpage = subpage;
}

/* Instant <1ms yellow loading banner on 40x25 text row 20 before blocking SCSI/Wave I/O */
static void crt_show_busy_cb(void *user, const char *msg) {
    (void)user;
    if (!os_has_crt || !dev_crt || !msg) return;
    static uint16_t busy_row[OS_TXT_COLS];
    uint16_t attr = ((uint16_t)(OS_TA_YELLOW | OS_TA_INV)) << 8;
    for (unsigned c = 0; c < OS_TXT_COLS; ++c) busy_row[c] = attr | ' ';
    unsigned len = 0;
    while (msg[len] && len < OS_TXT_COLS) ++len;
    unsigned x0 = (OS_TXT_COLS - len) >> 1;
    for (unsigned i = 0; i < len; ++i) busy_row[x0 + i] = attr | (uint8_t)msg[i];
    (void)__s760_console_batch(8U, (uint16_t)(OS_TXT_BASE_WORD + 20U * OS_TXT_COLS), busy_row, OS_TXT_COLS);
    g_text.row_hash[20U] ^= 0xFFFFU; /* force clean restore on next present */
}

static void hw_draw_jump_chrome(void) {
    static uint16_t row[80];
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
        (void)__s760_console_batch(8U, (uint16_t)(0x0C00U + y * 80U + 12U), row, 56U);
    }
}

static uint8_t s_gfx_defer_ticks = 0U;

static void present_hybrid_crt(uint8_t defer_gfx) {
    if (!os_has_crt) return;
    uint8_t screen_changed = (g_ui.screen != s_chrome_screen || g_ui.subpage != s_chrome_subpage) ? 1U : 0U;
    uint8_t jump_closed = (s_chrome_jump && !g_ui.jump_open) ? 1U : 0U;
    uint8_t jump_opened = (!s_chrome_jump && g_ui.jump_open) ? 1U : 0U;
    if (screen_changed || jump_closed) {
        hw_draw_screen_chrome(g_ui.screen, g_ui.subpage);
    }
    if (jump_opened) {
        hw_draw_jump_chrome();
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
            (void)os_gfx_present(&g_gfx, os_ui_draw, &g_ui);
        }
    } else {
        s_gfx_defer_ticks = 0U;
    }
    os_flushes_count = g_text.flushes_total + g_gfx.flushes_total;
}

static int crt_flush_cb(void *user, uint16_t word_addr, const uint16_t *words, uint16_t count) {
    (void)user;
    if (!dev_crt) return 0;
    int e = __s760_console_batch(8U, word_addr, words, count);
    if ((++s_flush_div & 15U) == 0U) hw_service_cursor_live();
    return e;
}

static int lcd_write_cb(void *user, uint16_t offset, const uint8_t *data, uint16_t count) {
    (void)user;
    if (!dev_lcd || !data || !count) return 0;
    uint8_t addr[2] = { (uint8_t)(offset & 0xFFU), (uint8_t)(offset >> 8) };
    int e = hw_lcd_params(0x46U, addr, 2U);
    if (!e) e = hw_lcd_send(0xF802U, 0x42U);
    for (uint16_t i = 0; !e && i < count; ++i) e = hw_lcd_send(0xF800U, data[i]);
    return e;
}

void os_irq_tick(void) {
    /* Reserved for Phase 3/4 1 kHz synth/MIDI timer tick */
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
    os_part0_cutoff = eng->parts[0].tvf_cutoff;

    os_editor_ctx *ed = os_editor_global();
    os_editor_init(ed);

    os_ui_init(&g_ui, (uint8_t)ctrl, os_storage_ready ? st : (os_storage_ctx *)0, eng, ed);
    g_ui.on_busy = crt_show_busy_cb;
    g_ui.busy_user = (void *)0;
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

    /* Auto-probe HD0 first; if absent/unformatted, auto-probe BlueSCSI CD2 (CD20/) then HD1 (HD10/) */
    if (os_storage_ready) {
        if (os_storage_select_device(st, OS_DEV_HD0) != S760_OK ||
            (st->mounted_fs == OS_FS_NONE && st->item_count == 0U)) {
            if (os_storage_select_device(st, OS_DEV_CD2) != S760_OK || st->item_count == 0U) {
                (void)os_storage_select_device(st, OS_DEV_HD1);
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

    /* Main interactive OS loop */
    for (;;) {
        uint8_t ui_dirty = 0;

        /* 1. Drain incoming 31250-baud MIDI UART bytes non-blockingly at full speed */
        if (dev_midi) {
            uint8_t mb = 0;
            unsigned limit = 32U;
            uint32_t prev_msgs = eng->midi_rx_msgs;
            while (limit-- && s760_midi_read(dev_midi, &mb, 0U) == S760_OK) {
                os_engine_feed_midi_byte(eng, mb, os_storage_ready ? st : (const os_storage_ctx *)0);
            }
            if (eng->midi_rx_msgs != prev_msgs) {
                os_midi_rx_count = (uint16_t)eng->midi_rx_msgs;
                os_active_voices = eng->active_voices;
                os_part0_cutoff  = eng->parts[0].tvf_cutoff;
                for (uint8_t li = 0; li < eng->log_count && li < 3U; ++li) {
                    os_midi_dbg[li * 2U]     = (uint16_t)(((uint16_t)eng->log[li].type << 8) | eng->log[li].d1);
                    os_midi_dbg[li * 2U + 1] = eng->log[li].d2;
                }
                os_gfx_invalidate(&g_gfx, 280U, 0U, 40U, 18U);
                if (g_ui.screen == OS_SCR_SYSTEM) {
                    os_gfx_invalidate(&g_gfx, 0U, 76U, OS_GFX_WIDTH, 88U);
                }
                ui_dirty = 1;
            }
        }

        /* 2. Paced ~125 Hz panel & pointer (8ms settle for GB-6/MU-1) + ~62 Hz synth tick */
        uint16_t now = s760_timer_now();
        if (ui_dirty || (uint16_t)(now - last_tick_t) >= 8000U) {
            last_tick_t = now;
            s_last_ptr_t = now;

            s760_panel_state panel = { {0, 0, 0, 0}, 0 };
            s760_pointer_state ptr = { 0, 0, 0 };
            os_raw_input raw;
            os_input_event ev;

            (void)s760_panel_read(dev_panel, &panel);
            if (dev_pointer && s760_pointer_read(dev_pointer, &ptr) == S760_OK) {
                uint8_t dragging = ((ptr.buttons & 1U) && !(ptr.buttons & 2U) &&
                                    g_ui.screen != OS_SCR_BROWSER && !g_ui.jump_open) ? 1U : 0U;
                if (!dragging && (ptr.x || ptr.y)) {
                    int16_t gain = (ctrl == S760_GB6) ? 4 : 2;
                    int32_t nx = (int32_t)g_input.cursor_x + (int32_t)ptr.x * gain;
                    int32_t ny = (int32_t)g_input.cursor_y + (int32_t)ptr.y * gain;
                    if (nx < 0) nx = 0;
                    if (nx >= (int32_t)OS_GFX_WIDTH) nx = (int32_t)(OS_GFX_WIDTH - 1U);
                    if (ny < 0) ny = 0;
                    if (ny > (int32_t)g_input.max_y) ny = (int32_t)g_input.max_y;
                    if ((int16_t)nx != g_input.cursor_x || (int16_t)ny != g_input.cursor_y) {
                        g_input.cursor_x = (int16_t)nx;
                        g_input.cursor_y = (int16_t)ny;
                        hw_set_cursor(g_input.cursor_x, g_input.cursor_y);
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
            if ((ev.actions & OS_ACT_CONFIRM) && (ptr.buttons & 1U) && !(panel.rows[2] & 0x01U)) {
                ev.actions |= OS_ACT_PTR_CLICK;
            }
            if ((ev.actions & OS_ACT_CANCEL) && (ptr.buttons & 2U) && !(panel.rows[3] & 0x01U)) {
                ev.actions |= OS_ACT_PTR_RCLICK;
            }
            /* Classic click-and-drag: holding Left button while moving pointer on
             * parameter screens continuously adjusts the focused parameter. */
            if ((ptr.buttons & 1U) && !(ptr.buttons & 2U) && g_ui.screen != OS_SCR_BROWSER && !g_ui.jump_open) {
                int16_t move = (int16_t)(ptr.x - ptr.y);
                if (move != 0) {
                    int16_t dgain = (ctrl == S760_GB6) ? 2 : 1;
                    ev.value_delta = (int16_t)(ev.value_delta + move * dgain);
                }
            } else {
                drag_accum = 0;
            }

            if ((g_ui.tick_count & 1U) == 0U) {
                os_engine_tick(eng);
                os_active_voices = eng->active_voices;
                os_part0_cutoff = eng->parts[0].tvf_cutoff;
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
            if (ui_dirty) {
                if (os_has_crt) {
                    present_hybrid_crt(1U);
                } else {
                    (void)os_lcd_flush(&g_lcd);
                }
                os_frame_count++;
            } else if (os_has_crt) {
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
