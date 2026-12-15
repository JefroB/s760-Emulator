#include "boot_hw.h"

/* Observable telemetry in 03F0 Work RAM (.bss) for native MAME verification */
volatile uint16_t boot_stage = 0;      /* 1=init, 2=setup, 3=loading, 4=handoff, 5=no_media */
volatile uint16_t boot_in_setup = 0;
volatile uint16_t boot_in_diag = 0;
volatile uint16_t boot_diag_ram_ok = 0;
volatile uint16_t boot_diag_scsi_mask = 0;
volatile uint16_t boot_has_crt = 0;
volatile uint16_t boot_loaded_src = 0; /* 0=none, 8=floppy, 1..7=scsi+1 */

static uint8_t s_has_crt;
static uint8_t s_logo_drawn;

static void fmt_int(char *dst, int16_t v) {
    char tmp[8];
    uint8_t n = 0U, p = 0U;
    if (v < 0) {
        dst[p++] = '-';
        v = (int16_t)(-v);
    }
    if (v == 0) {
        tmp[n++] = '0';
    } else {
        while (v > 0 && n < 6U) {
            int16_t q = 0;
            while (v >= 10) { v = (int16_t)(v - 10); ++q; }
            tmp[n++] = (char)('0' + v);
            v = q;
        }
    }
    while (n > 0U) dst[p++] = tmp[--n];
    dst[p] = '\0';
}

static const char *ctrl_name(uint8_t c) {
    if (c == 1U) return "MOUSE ";
    if (c == 2U) return "RC-100";
    if (c == 3U) return "GB-6  ";
    return "PANEL ";
}

static const char *drive_name(uint8_t d) {
    static const char *const k_names[9] = {
        "AUTO  ", "FLOPPY", "SCSI 0", "SCSI 1", "SCSI 2",
        "SCSI 3", "SCSI 4", "SCSI 5", "SCSI 6"
    };
    return k_names[(d <= 8U) ? d : 0U];
}

static void show_progress(uint8_t pct) {
    boot_lcd_progress(6U, pct);
    if (s_has_crt) boot_crt_progress(20U, pct);
}

static void draw_splash(const char *status_line, const char *sub_line) {
    if (!s_logo_drawn) {
        boot_lcd_clear();
        boot_lcd_text(0U, 0U, " TH3RDWAVE.com S760 ", 1U);
        boot_lcd_logo(0U, 8U);
        boot_lcd_text(7U, 0U, "[MODE] Setup Menu   ", 0U);
        if (s_has_crt) {
            boot_crt_clear();
            boot_crt_logo(14U, 14U, 0U);
            boot_crt_text(15U, 7U, "TH3RDWAVE.com  -  S-760", 0xE0U);
            boot_crt_text(23U, 3U, "Hold [MODE] at power-on for Setup", 0xF0U);
        }
        s_logo_drawn = 1U;
    }
    boot_lcd_text(2U, 7U, "             ", 0U);
    boot_lcd_text(2U, 7U, status_line, 0U);
    boot_lcd_text(4U, 7U, "             ", 0U);
    if (sub_line) boot_lcd_text(4U, 7U, sub_line, 0U);

    if (s_has_crt) {
        boot_crt_text(17U, 4U, "                                ", 0x80U);
        boot_crt_text(17U, 4U, status_line, 0xF0U);
        boot_crt_text(18U, 4U, "                                ", 0x80U);
        if (sub_line) boot_crt_text(18U, 4U, sub_line, 0xB0U);
    }
}

static void draw_setup_menu(uint8_t sel, uint8_t full_clear) {
    volatile uint8_t *cfg = (volatile uint8_t *)BOOT_CFG_BASE_ADDR;
    char nbuf[8];

    if (full_clear) boot_lcd_clear();
    boot_lcd_text(0U, 0U, "  IC15 BOOT SETUP   ", 1U);

    /* Row 0: Controller */
    boot_lcd_text(1U, 0U, "Ctrl: ", sel == 0U);
    boot_lcd_text(1U, 6U, ctrl_name(cfg[CFG_OFF_CONTROLLER]), sel == 0U);

    /* Row 1: Boot Drive */
    boot_lcd_text(2U, 0U, "Boot: ", sel == 1U);
    boot_lcd_text(2U, 6U, drive_name(cfg[CFG_OFF_BOOT_DRIVE]), sel == 1U);

    /* Row 2: Self SCSI ID */
    fmt_int(nbuf, (int16_t)cfg[CFG_OFF_SELF_SCSI_ID]);
    boot_lcd_text(3U, 0U, "SCSI: ID ", sel == 2U);
    boot_lcd_text(3U, 9U, nbuf, sel == 2U);
    boot_lcd_text(3U, 10U, "   ", sel == 2U);

    /* Row 3: LCD Contrast */
    fmt_int(nbuf, (int16_t)(int8_t)cfg[CFG_OFF_CONTRAST]);
    boot_lcd_text(4U, 0U, "LCD :        ", sel == 3U);
    boot_lcd_text(4U, 6U, nbuf, sel == 3U);

    /* Row 4: TV System */
    boot_lcd_text(5U, 0U, "TV  : ", sel == 4U);
    boot_lcd_text(5U, 6U, cfg[CFG_OFF_TV_SYS] ? "PAL " : "NTSC", sel == 4U);

    /* Row 5: Reset Defaults */
    boot_lcd_text(6U, 0U, "Rst : ", sel == 5U);
    boot_lcd_text(6U, 6U, "[R] DEFAULTS  ", sel == 5U);

    boot_lcd_text(7U, 0U, "F1:SAV F2:GO F3:DIAG", 1U);

    if (s_has_crt) {
        if (full_clear) boot_crt_clear();
        boot_crt_text(2U, 4U, "   S-760 IC15 SYSTEM SETUP MENU ", 0xF1U);
        boot_crt_text(6U, 6U, "Controller Mode : ", sel == 0U ? 0xB1U : 0xF0U);
        boot_crt_text(6U, 24U, ctrl_name(cfg[CFG_OFF_CONTROLLER]), sel == 0U ? 0xB1U : 0xE0U);

        boot_crt_text(8U, 6U, "Boot Drive      : ", sel == 1U ? 0xB1U : 0xF0U);
        boot_crt_text(8U, 24U, drive_name(cfg[CFG_OFF_BOOT_DRIVE]), sel == 1U ? 0xB1U : 0xE0U);

        fmt_int(nbuf, (int16_t)cfg[CFG_OFF_SELF_SCSI_ID]);
        boot_crt_text(10U, 6U, "Self SCSI ID    : ", sel == 2U ? 0xB1U : 0xF0U);
        boot_crt_text(10U, 24U, nbuf, sel == 2U ? 0xB1U : 0xE0U);
        boot_crt_text(10U, 25U, "   ", sel == 2U ? 0xB1U : 0xE0U);

        fmt_int(nbuf, (int16_t)(int8_t)cfg[CFG_OFF_CONTRAST]);
        boot_crt_text(12U, 6U, "LCD Contrast    :       ", sel == 3U ? 0xB1U : 0xF0U);
        boot_crt_text(12U, 24U, nbuf, sel == 3U ? 0xB1U : 0xE0U);

        boot_crt_text(14U, 6U, "TV Video System : ", sel == 4U ? 0xB1U : 0xF0U);
        boot_crt_text(14U, 24U, cfg[CFG_OFF_TV_SYS] ? "PAL " : "NTSC", sel == 4U ? 0xB1U : 0xE0U);

        boot_crt_text(16U, 6U, "EEPROM Defaults : ", sel == 5U ? 0xB1U : 0xF0U);
        boot_crt_text(16U, 24U, "[RIGHT] RESET", sel == 5U ? 0xB1U : 0xE0U);

        boot_crt_text(19U, 4U, "[UP/DN] Select   [L/R or VAL] Edit", 0xE0U);
        boot_crt_text(21U, 4U, "[F1] Save+Boot [F2] Boot [F3] Diag", 0xA0U);
    }
}

static void run_diag_screen(void) {
    /* Test all 63 OS System RAM pages (0x000000..0x0FBFFF = 1,008 KB) */
    uint8_t ram_ok = 1U;
    for (uint8_t pg = 0U; pg < 63U; ++pg) {
        if (!boot_test_ram_page((uint16_t)pg << 4)) {
            ram_ok = 0U;
            break;
        }
    }
    uint8_t scsi_mask = boot_scsi_probe_mask();
    uint8_t eep_ok = boot_eep_verify();
    boot_diag_ram_ok = ram_ok;
    boot_diag_scsi_mask = scsi_mask;

    char scsi_str[15];
    for (uint8_t i = 0U; i < 7U; ++i) {
        scsi_str[i * 2U]     = (scsi_mask & (uint8_t)(1U << i)) ? (char)('0' + i) : '-';
        scsi_str[i * 2U + 1U] = ' ';
    }
    scsi_str[13] = '\0';

    boot_lcd_clear();
    boot_lcd_text(0U, 0U, " S-760 HW SELF-TEST ", 1U);
    boot_lcd_text(2U, 0U, ram_ok ? "RAM : 1008KB PASS" : "RAM : FAIL       ", 0U);
    boot_lcd_text(3U, 0U, "SCSI: ", 0U);
    boot_lcd_text(3U, 6U, scsi_str, 0U);
    boot_lcd_text(4U, 0U, s_has_crt ? "CRT : OP-760 OK  " : "CRT : NONE (LCD) ", 0U);
    boot_lcd_text(5U, 0U, eep_ok ? "EEP : 93C46 PASS " : "EEP : INIT REQ   ", 0U);
    boot_lcd_text(7U, 0U, "  [F2] BACK TO MENU ", 1U);

    if (s_has_crt) {
        boot_crt_clear();
        boot_crt_text(2U, 4U, "   S-760 HARDWARE DIAGNOSTICS   ", 0xF1U);
        boot_crt_text(6U, 6U, "System RAM (1008K): ", 0xF0U);
        boot_crt_text(6U, 26U, ram_ok ? "PASS" : "FAIL", ram_ok ? 0xA0U : 0x90U);
        boot_crt_text(8U, 6U, "SCSI Bus (ID 0-6) : ", 0xF0U);
        boot_crt_text(8U, 26U, scsi_str, 0xE0U);
        boot_crt_text(10U, 6U, "OP-760 CRT Board  : ", 0xF0U);
        boot_crt_text(10U, 26U, "DETECTED", 0xA0U);
        boot_crt_text(12U, 6U, "93C46 EEPROM      : ", 0xF0U);
        boot_crt_text(12U, 26U, eep_ok ? "PASS" : "CHECK", eep_ok ? 0xA0U : 0xB0U);
        boot_crt_text(21U, 4U, "Press [F2] to return to Setup Menu", 0xE0U);
    }

    boot_in_diag = 1U;
    uint16_t prev = boot_panel_poll(0);
    for (;;) {
        uint16_t btn = boot_panel_poll(0);
        uint16_t edge = (uint16_t)(btn & (uint16_t)(~prev));
        prev = btn;
        if (edge & (BTN_F2 | BTN_MODE)) {
            boot_in_diag = 0U;
            return;
        }
        boot_delay_ticks(18000U); /* ~18ms debounce for real tactile front-panel switches */
    }
}

static void run_setup_menu(void) {
    volatile uint8_t *cfg = (volatile uint8_t *)BOOT_CFG_BASE_ADDR;
    uint8_t sel = 0U;
    uint16_t prev_btn = boot_panel_poll(0);

    boot_stage = 2U;
    if (s_logo_drawn && s_has_crt) boot_crt_logo(14U, 14U, 1U);
    s_logo_drawn = 0U;
    draw_setup_menu(sel, 1U);
    boot_in_setup = 1U;

    /* Wait for initial MODE release if held at power-on */
    for (uint16_t w = 0U; w < 400U; ++w) {
        if (!(boot_panel_poll(0) & BTN_MODE)) break;
        boot_delay_ticks(64U);
    }
    boot_write8(0xF012U, 0U); /* Clear any stale power-on encoder latch */
    prev_btn = boot_panel_poll(0);

    for (;;) {
        int8_t vd = 0;
        uint16_t btn = boot_panel_poll(&vd);
        uint16_t edge = (uint16_t)(btn & (uint16_t)(~prev_btn));
        prev_btn = btn;

        if (edge & BTN_F1) {
            if (!boot_cfg_save()) {
                boot_lcd_text(7U, 0U, "EEPROM SAVE ERROR!  ", 1U);
                if (s_has_crt) boot_crt_text(21U, 4U, "EEPROM SAVE FAILED! Press F2 Boot ", 0x90U);
                continue;
            }
            boot_in_setup = 0U;
            return;
        }
        if (edge & BTN_F2) {
            boot_in_setup = 0U;
            return;
        }
        if (edge & BTN_F3) {
            run_diag_screen();
            draw_setup_menu(sel, 1U);
            prev_btn = boot_panel_poll(0);
            continue;
        }

        uint8_t dirty = 0U;
        if (edge & BTN_UP) {
            sel = (sel == 0U) ? 5U : (uint8_t)(sel - 1U);
            dirty = 1U;
        } else if (edge & BTN_DOWN) {
            sel = (sel >= 5U) ? 0U : (uint8_t)(sel + 1U);
            dirty = 1U;
        }

        int8_t step = vd;
        if (edge & BTN_RIGHT) step = 1;
        else if (edge & BTN_LEFT) step = -1;

        if (step != 0) {
            if (sel == 0U) {
                if (s_has_crt) {
                    int16_t c = (int16_t)cfg[CFG_OFF_CONTROLLER] + step;
                    if (c < 0) c = 3;
                    if (c > 3) c = 0;
                    cfg[CFG_OFF_CONTROLLER] = (uint8_t)c;
                } else {
                    cfg[CFG_OFF_CONTROLLER] = 0U;
                }
            } else if (sel == 1U) {
                int16_t d = (int16_t)cfg[CFG_OFF_BOOT_DRIVE] + step;
                if (d < 0) d = 8;
                if (d > 8) d = 0;
                cfg[CFG_OFF_BOOT_DRIVE] = (uint8_t)d;
            } else if (sel == 2U) {
                int16_t s = (int16_t)cfg[CFG_OFF_SELF_SCSI_ID] + step;
                if (s < 0) s = 7;
                if (s > 7) s = 0;
                cfg[CFG_OFF_SELF_SCSI_ID] = (uint8_t)s;
            } else if (sel == 3U) {
                int16_t k = (int16_t)(int8_t)cfg[CFG_OFF_CONTRAST] + step;
                if (k < -50) k = -50;
                if (k > 50)  k = 50;
                cfg[CFG_OFF_CONTRAST] = (uint8_t)(int8_t)k;
                boot_apply_contrast((int8_t)k);
            } else if (sel == 4U) {
                cfg[CFG_OFF_TV_SYS] = cfg[CFG_OFF_TV_SYS] ? 0U : 1U;
                *(volatile uint8_t *)BOOT_VDP_FLAGS_ADDR = cfg[CFG_OFF_TV_SYS] ? 0x04U : 0x00U;
                if (s_has_crt) boot_write8(0xE80AU, cfg[CFG_OFF_TV_SYS] ? 0xF8U : 0xFCU);
            } else if (sel == 5U && step > 0) {
                /* Stage defaults in RAM only — user must press [F1] Save+Boot to commit to EEPROM */
                boot_cfg_defaults(s_has_crt);
                boot_apply_contrast(0);
                *(volatile uint8_t *)BOOT_VDP_FLAGS_ADDR = 0x00U;
                if (s_has_crt) boot_write8(0xE80AU, 0xFCU);
            }
            dirty = 1U;
        }

        if (dirty) draw_setup_menu(sel, 0U);
        boot_delay_ticks(18000U); /* ~18ms debounce for real tactile front-panel switches */
    }
}

static uint8_t try_boot_sequence(void) {
    volatile uint8_t *cfg = (volatile uint8_t *)BOOT_CFG_BASE_ADDR;
    uint8_t bdrv = cfg[CFG_OFF_BOOT_DRIVE];
    char banner[32];

    boot_stage = 3U;

    /* 1. Floppy first if AUTO (0) or FLOPPY (1) */
    if (bdrv == 0U || bdrv == 1U) {
        draw_splash("Checking Floppy...", "Drive: 1.44MB FDD");
        if (boot_load_floppy(banner, show_progress)) {
            cfg[CFG_OFF_LAST_BOOT] = 8U;
            boot_loaded_src = 8U;
            draw_splash("Loaded from Floppy:", banner);
            show_progress(100U);
            return 1U;
        }
    }

    /* 2. Specific SCSI target (2..8 => ID 0..6) */
    if (bdrv >= 2U && bdrv <= 8U) {
        uint8_t tid = (uint8_t)(bdrv - 2U);
        draw_splash("Checking SCSI...", drive_name(bdrv));
        if (boot_load_scsi(tid, banner, show_progress)) {
            cfg[CFG_OFF_LAST_BOOT] = tid;
            boot_loaded_src = (uint16_t)(tid + 1U);
            draw_splash("Loaded from SCSI:", banner);
            show_progress(100U);
            return 1U;
        }
    }

    /* 3. AUTO fallback: probe SCSI IDs 0..6 */
    if (bdrv == 0U) {
        uint8_t self_id = cfg[CFG_OFF_SELF_SCSI_ID] & 7U;
        for (uint8_t tid = 0U; tid < 7U; ++tid) {
            if (tid == self_id) continue;
            if (boot_panel_poll(0) & BTN_MODE) return 0U;
            draw_splash("Scanning SCSI...", drive_name((uint8_t)(tid + 2U)));
            if (boot_load_scsi(tid, banner, show_progress)) {
                cfg[CFG_OFF_LAST_BOOT] = tid;
                boot_loaded_src = (uint16_t)(tid + 1U);
                draw_splash("Loaded from SCSI:", banner);
                show_progress(100U);
                return 1U;
            }
        }
    }

    return 0U;
}

void boot_main(void) {
    volatile uint8_t *cfg = (volatile uint8_t *)BOOT_CFG_BASE_ADDR;
    boot_stage = 1U;

    /* 1. Detect OP-760 CRT board first so fallback EEPROM defaults match real hardware */
    s_has_crt = boot_detect_crt();
    boot_has_crt = s_has_crt;

    /* 2. Load & validate 93C46 EEPROM configuration into 0x4CAA..0x4D29 (RAM-only fallback) */
    boot_cfg_load(s_has_crt);

    if (!s_has_crt) {
        cfg[CFG_OFF_DISPLAY] = 0U;
        cfg[CFG_OFF_CONTROLLER] = 0U;
    } else if (cfg[CFG_OFF_DISPLAY] == 0U) {
        cfg[CFG_OFF_DISPLAY] = 1U;
    }

    /* 3. Apply LCD contrast and initialize displays */
    boot_apply_contrast((int8_t)cfg[CFG_OFF_CONTRAST]);
    boot_lcd_init();
    if (s_has_crt) {
        if (!boot_crt_init(cfg[CFG_OFF_TV_SYS])) {
            s_has_crt = 0U;
            boot_has_crt = 0U;
            cfg[CFG_OFF_DISPLAY] = 0U;
            cfg[CFG_OFF_CONTROLLER] = 0U;
        }
    }

    /* 4. Check power-on MODE button for IC15 Setup Menu */
    if (boot_panel_poll(0) & BTN_MODE) {
        run_setup_menu();
    }

    /* 5. Boot loop: load OS disk or wait for media / MODE */
    for (;;) {
        if (try_boot_sequence()) {
            boot_stage = 4U;
            boot_handoff();
        }
        boot_stage = 5U;
        draw_splash("Insert System Disk", "Press [MODE] Setup");
        /* Poll MODE for ~1.6s (200 x 8000 ticks) so a normal button press is never missed */
        for (uint16_t w = 0U; w < 200U; ++w) {
            if (boot_panel_poll(0) & BTN_MODE) {
                run_setup_menu();
                break;
            }
            boot_delay_ticks(8000U);
        }
    }
}
