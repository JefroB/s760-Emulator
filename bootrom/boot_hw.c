#include "boot_hw.h"
#include "boot_logo.h"

/* 4-bit -> 8-bit 2x horizontal pixel expansion table for crisp 96x96 CRT logo */
static const uint8_t k_exp4[16] = {
    0x00,0x03,0x0C,0x0F,0x30,0x33,0x3C,0x3F,
    0xC0,0xC3,0xCC,0xCF,0xF0,0xF3,0xFC,0xFF
};

/* Compact clean-room 5x7 ASCII bitmap font (0x20..0x7E), bit4=left..bit0=right */
static const uint8_t k_font5x7[95][7] = {
    {0x00,0x00,0x00,0x00,0x00,0x00,0x00}, /* ' ' */
    {0x04,0x04,0x04,0x04,0x04,0x00,0x04}, /* '!' */
    {0x0A,0x0A,0x00,0x00,0x00,0x00,0x00}, /* '"' */
    {0x0A,0x1F,0x0A,0x0A,0x1F,0x0A,0x00}, /* '#' */
    {0x04,0x0F,0x14,0x0E,0x05,0x1E,0x04}, /* '$' */
    {0x18,0x19,0x02,0x04,0x08,0x13,0x03}, /* '%' */
    {0x08,0x14,0x14,0x08,0x15,0x12,0x0D}, /* '&' */
    {0x04,0x04,0x00,0x00,0x00,0x00,0x00}, /* ''' */
    {0x02,0x04,0x08,0x08,0x08,0x04,0x02}, /* '(' */
    {0x08,0x04,0x02,0x02,0x02,0x04,0x08}, /* ')' */
    {0x00,0x04,0x15,0x0E,0x15,0x04,0x00}, /* '*' */
    {0x00,0x04,0x04,0x1F,0x04,0x04,0x00}, /* '+' */
    {0x00,0x00,0x00,0x00,0x00,0x04,0x08}, /* ',' */
    {0x00,0x00,0x00,0x1F,0x00,0x00,0x00}, /* '-' */
    {0x00,0x00,0x00,0x00,0x00,0x00,0x04}, /* '.' */
    {0x01,0x01,0x02,0x04,0x08,0x10,0x10}, /* '/' */
    {0x0E,0x11,0x13,0x15,0x19,0x11,0x0E}, /* '0' */
    {0x04,0x0C,0x04,0x04,0x04,0x04,0x0E}, /* '1' */
    {0x0E,0x11,0x01,0x06,0x08,0x10,0x1F}, /* '2' */
    {0x1E,0x01,0x01,0x0E,0x01,0x01,0x1E}, /* '3' */
    {0x02,0x06,0x0A,0x12,0x1F,0x02,0x02}, /* '4' */
    {0x1F,0x10,0x1E,0x01,0x01,0x11,0x0E}, /* '5' */
    {0x0E,0x10,0x10,0x1E,0x11,0x11,0x0E}, /* '6' */
    {0x1F,0x01,0x02,0x04,0x08,0x08,0x08}, /* '7' */
    {0x0E,0x11,0x11,0x0E,0x11,0x11,0x0E}, /* '8' */
    {0x0E,0x11,0x11,0x0F,0x01,0x01,0x0E}, /* '9' */
    {0x00,0x04,0x00,0x00,0x00,0x04,0x00}, /* ':' */
    {0x00,0x04,0x00,0x00,0x00,0x04,0x08}, /* ';' */
    {0x02,0x04,0x08,0x10,0x08,0x04,0x02}, /* '<' */
    {0x00,0x00,0x1F,0x00,0x1F,0x00,0x00}, /* '=' */
    {0x08,0x04,0x02,0x01,0x02,0x04,0x08}, /* '>' */
    {0x0E,0x11,0x01,0x06,0x04,0x00,0x04}, /* '?' */
    {0x0E,0x11,0x17,0x15,0x17,0x10,0x0E}, /* '@' */
    {0x0E,0x11,0x11,0x1F,0x11,0x11,0x11}, /* 'A' */
    {0x1E,0x11,0x11,0x1E,0x11,0x11,0x1E}, /* 'B' */
    {0x0E,0x11,0x10,0x10,0x10,0x11,0x0E}, /* 'C' */
    {0x1C,0x12,0x11,0x11,0x11,0x12,0x1C}, /* 'D' */
    {0x1F,0x10,0x10,0x1E,0x10,0x10,0x1F}, /* 'E' */
    {0x1F,0x10,0x10,0x1E,0x10,0x10,0x10}, /* 'F' */
    {0x0E,0x11,0x10,0x17,0x11,0x11,0x0F}, /* 'G' */
    {0x11,0x11,0x11,0x1F,0x11,0x11,0x11}, /* 'H' */
    {0x0E,0x04,0x04,0x04,0x04,0x04,0x0E}, /* 'I' */
    {0x07,0x02,0x02,0x02,0x12,0x12,0x0C}, /* 'J' */
    {0x11,0x12,0x14,0x18,0x14,0x12,0x11}, /* 'K' */
    {0x10,0x10,0x10,0x10,0x10,0x10,0x1F}, /* 'L' */
    {0x11,0x1B,0x15,0x15,0x11,0x11,0x11}, /* 'M' */
    {0x11,0x19,0x15,0x13,0x11,0x11,0x11}, /* 'N' */
    {0x0E,0x11,0x11,0x11,0x11,0x11,0x0E}, /* 'O' */
    {0x1E,0x11,0x11,0x1E,0x10,0x10,0x10}, /* 'P' */
    {0x0E,0x11,0x11,0x11,0x15,0x12,0x0D}, /* 'Q' */
    {0x1E,0x11,0x11,0x1E,0x14,0x12,0x11}, /* 'R' */
    {0x0F,0x10,0x10,0x0E,0x01,0x01,0x1E}, /* 'S' */
    {0x1F,0x04,0x04,0x04,0x04,0x04,0x04}, /* 'T' */
    {0x11,0x11,0x11,0x11,0x11,0x11,0x0E}, /* 'U' */
    {0x11,0x11,0x11,0x11,0x11,0x0A,0x04}, /* 'V' */
    {0x11,0x11,0x11,0x15,0x15,0x1B,0x11}, /* 'W' */
    {0x11,0x11,0x0A,0x04,0x0A,0x11,0x11}, /* 'X' */
    {0x11,0x11,0x0A,0x04,0x04,0x04,0x04}, /* 'Y' */
    {0x1F,0x01,0x02,0x04,0x08,0x10,0x1F}, /* 'Z' */
    {0x0E,0x08,0x08,0x08,0x08,0x08,0x0E}, /* '[' */
    {0x10,0x10,0x08,0x04,0x02,0x01,0x01}, /* '\' */
    {0x0E,0x02,0x02,0x02,0x02,0x02,0x0E}, /* ']' */
    {0x04,0x0A,0x11,0x00,0x00,0x00,0x00}, /* '^' */
    {0x00,0x00,0x00,0x00,0x00,0x00,0x1F}, /* '_' */
    {0x08,0x04,0x00,0x00,0x00,0x00,0x00}, /* '`' */
    {0x00,0x00,0x0E,0x01,0x0F,0x11,0x0F}, /* 'a' */
    {0x10,0x10,0x1E,0x11,0x11,0x11,0x1E}, /* 'b' */
    {0x00,0x00,0x0E,0x10,0x10,0x11,0x0E}, /* 'c' */
    {0x01,0x01,0x0F,0x11,0x11,0x11,0x0F}, /* 'd' */
    {0x00,0x00,0x0E,0x11,0x1F,0x10,0x0E}, /* 'e' */
    {0x06,0x08,0x1E,0x08,0x08,0x08,0x08}, /* 'f' */
    {0x00,0x00,0x0F,0x11,0x0F,0x01,0x0E}, /* 'g' */
    {0x10,0x10,0x1E,0x11,0x11,0x11,0x11}, /* 'h' */
    {0x04,0x00,0x0C,0x04,0x04,0x04,0x0E}, /* 'i' */
    {0x02,0x00,0x06,0x02,0x02,0x12,0x0C}, /* 'j' */
    {0x10,0x10,0x12,0x14,0x18,0x14,0x12}, /* 'k' */
    {0x0C,0x04,0x04,0x04,0x04,0x04,0x0E}, /* 'l' */
    {0x00,0x00,0x1A,0x15,0x15,0x11,0x11}, /* 'm' */
    {0x00,0x00,0x1E,0x11,0x11,0x11,0x11}, /* 'n' */
    {0x00,0x00,0x0E,0x11,0x11,0x11,0x0E}, /* 'o' */
    {0x00,0x00,0x1E,0x11,0x1E,0x10,0x10}, /* 'p' */
    {0x00,0x00,0x0F,0x11,0x0F,0x01,0x01}, /* 'q' */
    {0x00,0x00,0x16,0x19,0x10,0x10,0x10}, /* 'r' */
    {0x00,0x00,0x0F,0x10,0x0E,0x01,0x1E}, /* 's' */
    {0x08,0x08,0x1E,0x08,0x08,0x09,0x06}, /* 't' */
    {0x00,0x00,0x11,0x11,0x11,0x13,0x0D}, /* 'u' */
    {0x00,0x00,0x11,0x11,0x11,0x0A,0x04}, /* 'v' */
    {0x00,0x00,0x11,0x11,0x15,0x15,0x0A}, /* 'w' */
    {0x00,0x00,0x11,0x0A,0x04,0x0A,0x11}, /* 'x' */
    {0x00,0x00,0x11,0x11,0x0F,0x01,0x0E}, /* 'y' */
    {0x00,0x00,0x1F,0x02,0x04,0x08,0x1F}, /* 'z' */
    {0x02,0x04,0x04,0x08,0x04,0x04,0x02}, /* '{' */
    {0x04,0x04,0x04,0x04,0x04,0x04,0x04}, /* '|' */
    {0x08,0x04,0x04,0x02,0x04,0x04,0x08}, /* '}' */
    {0x00,0x08,0x15,0x02,0x00,0x00,0x00}  /* '~' */
};

static const uint8_t k_cfg_magic[16] = {
    'S','7','6','0','C','L','N','B','O','O','T',' ','1','.','0','0'
};

static const uint8_t k_disk_sig[15] = {
    0x00,0x00,0x00,0x00,'S','7','7','0',' ','M','R','2','5','A',0x00
};

void boot_delay_ticks(uint16_t ticks) {
    uint16_t start = boot_timer_now();
    uint32_t guard = 200000UL;
    while (--guard && (uint16_t)(boot_timer_now() - start) < ticks) {}
}

/* =========================================================================
 * 93C46 Microwire EEPROM (P1.0=CS, P1.1=CLK, P1.2=DI, P2.7=DO)
 * ========================================================================= */
static void eep_delay(void) {
    for (volatile uint16_t d = 0U; d < 8U; ++d) {}
}

static void eep_send_bits(uint16_t base_p1, uint16_t val, uint8_t nbits) {
    for (int8_t b = (int8_t)(nbits - 1); b >= 0; --b) {
        uint16_t di = ((val >> (uint8_t)b) & 1U) ? 0x04U : 0x00U;
        boot_write8(15U, base_p1 | 0x01U | di);
        eep_delay();
        boot_write8(15U, base_p1 | 0x01U | 0x02U | di);
        eep_delay();
        boot_write8(15U, base_p1 | 0x01U | di);
    }
}

uint16_t boot_eep_read_word(uint8_t addr) {
    uint16_t base = boot_read8(15U) & ~0x07U;
    boot_write8(15U, base);
    eep_delay();
    eep_send_bits(base, (uint16_t)(0x180U | (addr & 0x3FU)), 9U);
    uint16_t out = 0U;
    for (uint8_t i = 0U; i < 16U; ++i) {
        boot_write8(15U, base | 0x01U | 0x02U);
        eep_delay();
        out = (uint16_t)((out << 1) | ((boot_read8(16U) & 0x80U) ? 1U : 0U));
        boot_write8(15U, base | 0x01U);
        eep_delay();
    }
    boot_write8(15U, base);
    return out;
}

uint8_t boot_eep_write_word(uint8_t addr, uint16_t val) {
    uint16_t base = boot_read8(15U) & ~0x07U;
    for (uint8_t attempt = 0U; attempt < 2U; ++attempt) {
        boot_write8(15U, base);
        eep_delay();
        eep_send_bits(base, 0x130U, 9U); /* EWEN */
        boot_write8(15U, base);
        eep_delay();
        eep_send_bits(base, (uint16_t)(0x140U | (addr & 0x3FU)), 9U); /* WRITE */
        eep_send_bits(base, val, 16U);
        boot_write8(15U, base);
        eep_delay();
        boot_write8(15U, base | 0x01U);
        eep_delay(); /* tSV settle: allow 93C46 to drive DO low before polling READY/BUSY */
        uint8_t ready = 0U;
        for (uint16_t t = 0U; t < 15000U; ++t) {
            if (boot_read8(16U) & 0x80U) { ready = 1U; break; }
        }
        boot_write8(15U, base);
        eep_delay();
        eep_send_bits(base, 0x100U, 9U); /* EWDS */
        boot_write8(15U, base);
        if (ready && boot_eep_read_word(addr) == val) return 1U;
    }
    return 0U;
}

void boot_cfg_defaults(uint8_t has_crt) {
    volatile uint8_t *cfg = (volatile uint8_t *)BOOT_CFG_BASE_ADDR;
    for (uint8_t i = 0U; i < 64U; ++i) cfg[i] = 0U;
    cfg[CFG_OFF_FORMAT]       = 2U;
    cfg[CFG_OFF_SELF_SCSI_ID] = 7U;
    cfg[CFG_OFF_DISPLAY]      = has_crt ? 1U : 0U;
    cfg[CFG_OFF_BOOT_DRIVE]   = 0U; /* AUTO */
    cfg[CFG_OFF_CONTRAST]     = 0U;
    cfg[CFG_OFF_CONTROLLER]   = has_crt ? 1U : 0U; /* Mouse+CRT or Panel-Only */
    cfg[CFG_OFF_LAST_BOOT]    = 8U; /* Floppy */
    cfg[CFG_OFF_FLAG4]        = 1U;
    cfg[CFG_OFF_TV_SYS]       = 0U; /* NTSC */
    for (uint8_t i = 0U; i < 16U; ++i) cfg[CFG_OFF_MAGIC + i] = k_cfg_magic[i];
    /* Staged in RAM only; caller commits to EEPROM explicitly via boot_cfg_save(). */
}

uint8_t boot_eep_verify(void) {
    uint16_t w0 = boot_eep_read_word(0U);
    return ((w0 & 0xFFU) == 2U && (w0 >> 8) <= 7U) ? 1U : 0U;
}

void boot_cfg_load(uint8_t has_crt) {
    volatile uint8_t *cfg = (volatile uint8_t *)BOOT_CFG_BASE_ADDR;
    /* Read all 64 words into 0x4CAA..0x4D29 (preserving OS Next / FX upper words in RAM too) */
    for (uint8_t w = 0U; w < 64U; ++w) {
        uint16_t v = boot_eep_read_word(w);
        cfg[w * 2U + 0U] = (uint8_t)(v & 0xFFU);
        cfg[w * 2U + 1U] = (uint8_t)(v >> 8);
    }
    uint8_t valid = (cfg[CFG_OFF_FORMAT] == 2U);
    if (valid) {
        for (uint8_t i = 0U; i < 16U; ++i) {
            if (cfg[CFG_OFF_MAGIC + i] != k_cfg_magic[i]) {
                /* Also accept pre-existing stock IC15 format-2 EEPROM if controller/drive are valid */
                if (cfg[CFG_OFF_BOOT_DRIVE] <= 8U && cfg[CFG_OFF_CONTROLLER] <= 3U && cfg[CFG_OFF_SELF_SCSI_ID] <= 7U) {
                    valid = 1U;
                } else {
                    valid = 0U;
                }
                break;
            }
        }
    }
    if (!valid) {
        /* Load safe defaults in RAM only — never wipe EEPROM automatically on boot! */
        boot_cfg_defaults(has_crt);
    }
    if (cfg[CFG_OFF_SELF_SCSI_ID] > 7U) cfg[CFG_OFF_SELF_SCSI_ID] = 7U;
    if (cfg[CFG_OFF_BOOT_DRIVE] > 8U)   cfg[CFG_OFF_BOOT_DRIVE] = 0U;
    if (cfg[CFG_OFF_CONTROLLER] > 3U)   cfg[CFG_OFF_CONTROLLER] = has_crt ? 1U : 0U;
    if (cfg[CFG_OFF_TV_SYS] > 1U)       cfg[CFG_OFF_TV_SYS] = 0U;
    if ((int8_t)cfg[CFG_OFF_CONTRAST] < -50) cfg[CFG_OFF_CONTRAST] = (uint8_t)(int8_t)-50;
    if ((int8_t)cfg[CFG_OFF_CONTRAST] > 50)  cfg[CFG_OFF_CONTRAST] = 50U;
}

uint8_t boot_cfg_save(void) {
    volatile uint8_t *cfg = (volatile uint8_t *)BOOT_CFG_BASE_ADDR;
    uint8_t ok = 1U;
    /* Write only boot config words 0..5 and magic words 8..15, preserving stock
     * words 6..7 and 16..31 as well as OS Next (0x30..0x37) & S-760FX (0x28..0x2C) (BR-3). */
    for (uint8_t w = 0U; w < 16U; ++w) {
        if (w == 6U || w == 7U) continue;
        uint16_t v = (uint16_t)cfg[w * 2U] | ((uint16_t)cfg[w * 2U + 1U] << 8);
        if (!boot_eep_write_word(w, v)) ok = 0U;
    }
    return ok;
}

void boot_apply_contrast(int8_t contrast) {
    int16_t c = contrast;
    if (c < -50) c = -50;
    if (c > 50)  c = 50;
    boot_write8(0xF006U, (uint8_t)((c * 2 + 0x80) & 0xFF));
}

/* =========================================================================
 * Display Board Detection, SED1335 160x64 LCD & OP-760 RF5C16A CRT
 * ========================================================================= */
static uint8_t s_lcd_dead;
static uint8_t s_vdp_dead;

uint8_t boot_detect_crt(void) {
    boot_write8(0xF00AU, 0U);
    uint8_t straps = (uint8_t)(boot_read8(0xF00AU) & 0xC0U);
    boot_write8(0xF00AU, 0U);
    if (straps != 0U) return 0U;
    /* Secondary liveness probe: verify VDP status ready bit (0xE808 bit 1) is asserted
     * so a floating-zero bus cannot falsely trigger 19,000 VDP writes. */
    for (uint16_t g = 0U; g < 1024U; ++g) {
        if (boot_read8(0xE808U) & 0x02U) {
            s_vdp_dead = 0U;
            return 1U;
        }
    }
    s_vdp_dead = 1U;
    return 0U;
}

/* Hardware-qualified SED1335 busy-bit protocol (bit 6 = BUSY, 0 = ready),
 * matching OS Next, S-760FX, and compiler/bsp/console.c on real silicon & MAME. */
static uint8_t lcd_wait_ready(void) {
    if (s_lcd_dead) return 0U;
    for (uint16_t g = 0U; g < 8000U; ++g) {
        if (!(boot_read8(0xF800U) & 0x40U)) return 1U;
    }
    s_lcd_dead = 1U;
    return 0U;
}

static void lcd_cmd(uint8_t c) {
    if (!lcd_wait_ready()) return;
    boot_write8(0xF802U, c);
}

static void lcd_dat(uint8_t d) {
    if (!lcd_wait_ready()) return;
    boot_write8(0xF800U, d);
}

static void lcd_set_addr(uint16_t off) {
    lcd_cmd(0x46U);
    lcd_dat((uint8_t)(off & 0xFFU));
    lcd_dat((uint8_t)(off >> 8));
}

void boot_lcd_init(void) {
    /* Hardware-qualified 160x64 graphics mode: P1=0x30 (IV=1, bit4=1), WF=1, TC/R=0x40 */
    static const uint8_t sys[8] = {0x30, 0x87, 7, 19, 0x40, 63, 20, 0};
    static const uint8_t scr[10] = {0, 0, 63, 0, 8, 63, 0, 0, 0, 0};
    s_lcd_dead = 0U;
    lcd_cmd(0x40U); for (uint8_t i = 0U; i < 8U; ++i) lcd_dat(sys[i]);
    lcd_cmd(0x58U); lcd_dat(0x00U);
    lcd_cmd(0x44U); for (uint8_t i = 0U; i < 10U; ++i) lcd_dat(scr[i]);
    lcd_cmd(0x5BU); lcd_dat(0x04U);
    lcd_cmd(0x5AU); lcd_dat(0x00U);
    lcd_cmd(0x4CU);
    boot_lcd_clear();
    lcd_cmd(0x59U); lcd_dat(0x04U);
}

void boot_lcd_clear(void) {
    lcd_set_addr(0U);
    lcd_cmd(0x42U);
    for (uint16_t i = 0U; i < 1280U; ++i) lcd_dat(0x00U);
}

void boot_lcd_text(uint8_t row, uint8_t col, const char *s, uint8_t invert) {
    if (row >= 8U || col >= 20U || !s) return;
    uint8_t inv = invert ? 0xFFU : 0x00U;
    uint8_t len = 0U;
    while (s[len] && (uint8_t)(col + len) < 20U) ++len;
    if (!len) return;
    for (uint8_t y = 0U; y < 8U; ++y) {
        uint16_t addr = (uint16_t)((row * 8U + y) * 20U + col);
        lcd_set_addr(addr);
        lcd_cmd(0x42U);
        for (uint8_t i = 0U; i < len; ++i) {
            uint8_t ch = (uint8_t)s[i];
            uint8_t bits = 0U;
            if (y < 7U && ch >= 0x20U && ch <= 0x7EU) {
                bits = (uint8_t)(k_font5x7[ch - 0x20U][y] << 2);
            }
            lcd_dat((uint8_t)(bits ^ inv));
        }
    }
}

void boot_lcd_progress(uint8_t row, uint8_t pct) {
    if (row >= 8U) return;
    if (pct > 100U) pct = 100U;
    /* Compact 12-byte (96px) progress bar at cols 7..18 so 48x48 logo stays visible on left */
    uint8_t fill_px = (uint8_t)(((uint16_t)pct * 236U) >> 8);
    for (uint8_t y = 1U; y < 7U; ++y) {
        uint16_t addr = (uint16_t)((row * 8U + y) * 20U + 7U);
        lcd_set_addr(addr);
        lcd_cmd(0x42U);
        for (uint8_t bx = 0U; bx < 12U; ++bx) {
            uint8_t b = 0U;
            if (y == 1U || y == 6U) {
                b = 0xFFU;
            } else {
                for (uint8_t bit = 0U; bit < 8U; ++bit) {
                    uint8_t px = (uint8_t)(bx * 8U + bit);
                    if (px == 0U || px == 95U || (px >= 2U && px < (uint8_t)(2U + fill_px))) {
                        b |= (uint8_t)(0x80U >> bit);
                    }
                }
            }
            lcd_dat(b);
        }
    }
}

void boot_lcd_logo(uint8_t col_byte, uint8_t y0) {
    for (uint8_t y = 0U; y < 48U; ++y) {
        uint16_t addr = (uint16_t)((uint16_t)(y0 + y) * 20U + col_byte);
        lcd_set_addr(addr);
        lcd_cmd(0x42U);
        for (uint8_t bx = 0U; bx < 6U; ++bx) {
            lcd_dat(k_th3rdwave_logo[y][bx]);
        }
    }
}

/* OP-760 RF5C16A VDP helpers */
static uint8_t vdp_wait(void) {
    if (s_vdp_dead) return 0U;
    for (uint16_t g = 0U; g < 8000U; ++g) {
        if (boot_read8(0xE808U) & 0x02U) return 1U;
    }
    s_vdp_dead = 1U;
    return 0U;
}

static void vdp_set_addr(uint16_t word_addr) {
    if (!vdp_wait()) return;
    /* Hardware-qualified RF5C16A order (stock IC15 3824..384A):
     * Ready -> command 0x08 -> address high (0xE806) -> address low (0xE804). */
    boot_write8(0xE808U, 0x08U);
    boot_write8(0xE806U, (uint8_t)(word_addr >> 8));
    boot_write8(0xE804U, (uint8_t)(word_addr & 0xFFU));
}

static void vdp_put(uint16_t w) {
    if (!vdp_wait()) return;
    boot_write8(0xE802U, (uint8_t)(w >> 8));
    boot_write8(0xE800U, (uint8_t)(w & 0xFFU));
}

uint8_t boot_crt_init(uint8_t tv_pal) {
    /* 1. Upload clean-room 8x8 ASCII font to VDP VRAM 0x0000..0x07FF (inherited by OS 2.24 & custom OSes!) */
    vdp_set_addr(0x0000U);
    for (uint16_t ch = 0U; ch < 256U; ++ch) {
        for (uint8_t y = 0U; y < 8U; ++y) {
            uint8_t bits = 0U;
            if (y < 7U && ch >= 0x20U && ch <= 0x7EU) {
                bits = (uint8_t)(k_font5x7[ch - 0x20U][y] << 2);
            }
            vdp_put((uint16_t)bits);
        }
    }
    /* 2. Clear text matrix 0x0800..0x0BE7 (1000 words) */
    boot_crt_clear();
    /* 3. Clear graphics plane 0x0C00..0x4A7F (16,000 words = 320x200 3-bitplane) */
    vdp_set_addr(0x0C00U);
    for (uint16_t i = 0U; i < 16000U; ++i) {
        vdp_put(0x0000U);
    }
    /* 4. Configure VDP base addresses and display control (0xE816 before 0xE814, final 0xE80A = FC/F8) */
    boot_write8(0xE812U, 0x08U); /* matrix = 0x0800 */
    boot_write8(0xE816U, 0x0CU); /* gfx    = 0x0C00 */
    boot_write8(0xE814U, 0x00U); /* font   = 0x0000 */
    boot_write8(0xE80CU, 0x00U);
    boot_write8(0xE80EU, 0x00U);
    boot_write8(0xE810U, 0x02U);
    boot_write8(0xE80AU, tv_pal ? 0xF8U : 0xFCU);
    *(volatile uint8_t *)BOOT_VDP_FLAGS_ADDR = tv_pal ? 0x04U : 0x00U;
    return s_vdp_dead ? 0U : 1U;
}

void boot_crt_clear(void) {
    vdp_set_addr(0x0800U);
    for (uint16_t i = 0U; i < 1000U; ++i) vdp_put(0x8020U);
}

void boot_crt_text(uint8_t row, uint8_t col, const char *s, uint8_t attr) {
    if (row >= 25U || col >= 40U || !s) return;
    vdp_set_addr((uint16_t)(0x0800U + (uint16_t)row * 40U + col));
    uint8_t c = col;
    while (*s && c < 40U) {
        vdp_put(((uint16_t)attr << 8) | (uint8_t)(*s++));
        ++c;
    }
}

void boot_crt_progress(uint8_t row, uint8_t pct) {
    if (row >= 25U) return;
    if (pct > 100U) pct = 100U;
    uint8_t filled = (uint8_t)(((uint16_t)pct * 77U) >> 8);
    vdp_set_addr((uint16_t)(0x0800U + (uint16_t)row * 40U + 4U));
    vdp_put(0xF05BU); /* '[' */
    for (uint8_t i = 0U; i < 30U; ++i) {
        vdp_put((i < filled) ? 0xA120U : 0x802DU); /* green solid block vs '-' */
    }
    vdp_put(0xF05DU); /* ']' */
}

void boot_crt_logo(uint8_t cell_x, uint8_t y0, uint8_t clear_only) {
    /* Draw (or clear) 48x48 logo at 2x scale = 96x96 pixels (12 cells wide x 96 lines) in VDP gfx plane 0x0C00 */
    for (uint8_t sy = 0U; sy < 48U; ++sy) {
        for (uint8_t rep = 0U; rep < 2U; ++rep) {
            uint16_t dy = (uint16_t)y0 + (uint16_t)sy * 2U + rep;
            uint16_t waddr = (uint16_t)(0x0C00U + 2U * (dy * 40U + cell_x));
            vdp_set_addr(waddr);
            for (uint8_t bx = 0U; bx < 6U; ++bx) {
                uint8_t src = clear_only ? 0U : k_th3rdwave_logo[sy][bx];
                uint8_t hi = k_exp4[src >> 4];
                uint8_t lo = k_exp4[src & 0x0FU];
                /* Bright white (R=G=B): word0 = (G<<8)|R, word1 = 0xFF00|B (stock IC15 3784..37D2) */
                vdp_put(((uint16_t)hi << 8) | hi);
                vdp_put(clear_only ? 0x0000U : (0xFF00U | (uint16_t)hi));
                vdp_put(((uint16_t)lo << 8) | lo);
                vdp_put(clear_only ? 0x0000U : (0xFF00U | (uint16_t)lo));
            }
        }
    }
}

/* =========================================================================
 * Front Panel & Value Dial
 * IC20 gate array resets row index on write to 0xF00A and auto-increments
 * across all 4 panel rows on each subsequent read of 0xF00A (verified in
 * compiler/bsp/basic.c and native MAME driver).
 * ========================================================================= */
uint16_t boot_panel_poll(int8_t *val_delta) {
    uint8_t rows[4];
    boot_write8(0xF00AU, 0U);
    for (uint8_t i = 0U; i < 4U; ++i) {
        rows[i] = (uint8_t)((~boot_read8(0xF00AU)) & 0x3FU);
    }
    if (val_delta) {
        uint8_t v = (uint8_t)boot_read8(0xF012U);
        *val_delta = (v & 2U) ? ((v & 1U) ? -1 : 1) : 0;
        if (v & 2U) boot_write8(0xF012U, 0U);
    }
    uint16_t mask = 0U;
    if (rows[1] & 0x01U) mask |= BTN_MODE;                         /* MODE */
    if (rows[1] & 0x04U) mask |= BTN_UP;                           /* UP */
    if (rows[3] & 0x04U) mask |= BTN_DOWN;                         /* DOWN */
    if ((rows[2] & 0x04U) || (rows[0] & 0x02U)) mask |= BTN_LEFT;  /* LEFT / S1-DEC */
    if ((rows[0] & 0x08U) || (rows[0] & 0x04U)) mask |= BTN_RIGHT; /* RIGHT / S2-INC */
    if ((rows[2] & 0x01U) || (rows[0] & 0x10U)) mask |= BTN_F1;    /* F1 / VALUE PUSH */
    if ((rows[3] & 0x01U) || (rows[1] & 0x02U)) mask |= BTN_F2;    /* F2 / EXIT */
    if ((rows[2] & 0x02U) || (rows[0] & 0x01U)) mask |= BTN_F3;    /* F3 / COMMAND */
    return mask;
}

/* =========================================================================
 * NEC uPD72068 Floppy FDC + IC4 DMA 112-Track OS Loader
 * ========================================================================= */
static uint8_t wait_port(uint16_t port, uint8_t mask, uint8_t val, uint16_t ticks) {
    uint16_t start = boot_timer_now();
    uint32_t guard = 65535UL;
    do {
        if ((boot_read8(port) & mask) == val) return 1U;
    } while (--guard && (uint16_t)(boot_timer_now() - start) < ticks);
    return 0U;
}

static uint8_t fdc_fifo(uint8_t b) {
    if (!wait_port(0xE000U, 0xC0U, 0x80U, 20000U)) return 0U;
    boot_write8(0xE002U, b);
    return 1U;
}

static uint8_t fdc_res(uint8_t *out) {
    if (!wait_port(0xE000U, 0xC0U, 0xC0U, 20000U)) return 0U;
    *out = (uint8_t)boot_read8(0xE002U);
    return 1U;
}

static uint8_t fdc_seek_wait(uint8_t cyl) {
    /* Allow up to ~1.05s (16384 x 64 ticks) so a full 80-cylinder recalibrate
     * at 10ms/step completes cleanly on real FDD hardware. */
    for (uint16_t tries = 0U; tries < 16384U; ++tries) {
        uint8_t st = 0U, pcn = 0U;
        if (!fdc_fifo(0x08U) || !fdc_res(&st)) return 0U;
        if (st != 0x80U) {
            if (!fdc_res(&pcn)) return 0U;
            if ((st & 0xFBU) == 0x20U && pcn == cyl) return 1U;
            if ((st & 0x03U) == 0U && (st & 0xC0U) == 0x40U) return 0U;
        }
        boot_delay_ticks(64U);
    }
    return 0U;
}

static uint8_t fdc_dma_read(uint8_t cyl, uint8_t head, uint8_t sec, uint8_t eot, uint32_t phys_dst, uint16_t nbytes) {
    /* Seek cylinder */
    if (!fdc_fifo(0x0FU) || !fdc_fifo((uint8_t)(head << 2)) || !fdc_fifo(cyl)) return 0U;
    if (!fdc_seek_wait(cyl)) return 0U;
    /* Program IC4 DMA */
    boot_write8(0x011DU, 0U);
    boot_write16(0x0118U, nbytes);
    boot_write16(0x011AU, (uint16_t)(phys_dst & 0xFFFFU));
    boot_write8(0x011CU, (uint8_t)(phys_dst >> 16));
    boot_write8(0x011DU, 0xD7U);
    /* READ DATA (0x46) */
    const uint8_t cmd[9] = { 0x46U, (uint8_t)(head << 2), cyl, head, sec, 2U, eot, 0x54U, 0x00U };
    for (uint8_t i = 0U; i < 9U; ++i) {
        if (!fdc_fifo(cmd[i])) { boot_write8(0x011DU, 0U); return 0U; }
    }
    /* Wait for DMA completion or FDC result phase (RQM=1, DIO=1, NDM=0 -> mask 0xE0 == 0xC0) */
    for (uint32_t g = 0U; g < 200000UL; ++g) {
        if (boot_read16(0x0118U) == 0U || (boot_read8(0xE000U) & 0xE0U) == 0xC0U) break;
    }
    /* Pulse IC20 F000 TC completion latch + ack IC4 0x11D only when DMA reached 0 */
    if (boot_read16(0x0118U) == 0U) {
        uint8_t l = (uint8_t)boot_read8(0xF000U);
        boot_write8(0xF000U, (uint8_t)(l | 0x03U));
        boot_write8(0xF000U, (uint8_t)((l | 0x03U) & 0xFDU));
        (void)boot_read8(0x011DU);
    }
    /* Drain 7-byte result phase */
    uint8_t r[7];
    if (!fdc_res(&r[0]) || r[0] == 0x80U) { boot_write8(0x011DU, 0U); return 0U; }
    for (uint8_t i = 1U; i < 7U; ++i) {
        if (!fdc_res(&r[i])) { boot_write8(0x011DU, 0U); return 0U; }
    }
    boot_write8(0x011DU, 0U);
    if (boot_read16(0x0118U) != 0U) return 0U;
    /* Accept clean normal termination (ST0[7:6]==0, ST1==0, ST2==0) OR
     * uPD765/72068 End-of-Cylinder (ST0[7:6]==01, ST1==0x80, ST2==0) when all
     * DMA bytes transferred without TC assertion on real hardware. */
    if (r[2] != 0U) return 0U;
    if ((r[0] & 0xC0U) == 0U && r[1] == 0U) return 1U;
    if ((r[0] & 0xC0U) == 0x40U && r[1] == 0x80U) return 1U;
    return 0U;
}

static uint8_t fdc_recal_once(void) {
    return (fdc_fifo(0x07U) && fdc_fifo(0x00U) && fdc_seek_wait(0U)) ? 1U : 0U;
}

/* uPD72068 RECALIBRATE issues at most 77 step pulses: retry once for cyl 78-79 */
static uint8_t fdc_recalibrate(void) {
    return fdc_recal_once() ? 1U : fdc_recal_once();
}

static uint8_t fdc_init_controller(uint8_t check_ready) {
    uint8_t d = 0U;
    boot_write8(0x011DU, 0U);
    boot_write16(0x0118U, 0U);
    boot_write8(0xE000U, 0x36U); /* Soft reset FDC */
    /* SPECIFY 03 BF 02, HD 18-sector 4B, Format 4F */
    if (!fdc_fifo(0x03U) || !fdc_fifo(0xBFU) || !fdc_fifo(0x02U)) return 0U;
    boot_write8(0xE000U, 0x4BU); if (!fdc_res(&d)) return 0U;
    boot_write8(0xE000U, 0x4FU); if (!fdc_res(&d)) return 0U;
    if (check_ready) {
        if (!fdc_fifo(0x04U) || !fdc_fifo(0x00U) || !fdc_res(&d)) return 0U;
        if (!(d & 0x20U)) return 0U; /* Drive not ready / no disk */
    }
    boot_write8(0xE000U, 0x1EU); if (!fdc_res(&d)) return 0U;
    return wait_port(0xE000U, 0xD0U, 0x80U, 20000U);
}

static uint8_t fdc_dma_read_retry(uint8_t cyl, uint8_t head, uint8_t sec, uint8_t eot, uint32_t phys_dst, uint16_t nbytes) {
    for (uint8_t attempt = 0U; attempt < 3U; ++attempt) {
        if (fdc_dma_read(cyl, head, sec, eot, phys_dst, nbytes)) return 1U;
        if (attempt < 2U) {
            /* Soft-reset FDC if wedged in execution/result phase before recalibrating */
            (void)fdc_init_controller(0U);
            (void)fdc_recalibrate();
        }
    }
    return 0U;
}

static void fdc_motor_off(void) {
    uint8_t d = 0U;
    boot_write8(0xE000U, 0x0EU);
    (void)fdc_res(&d);
    (void)wait_port(0xE000U, 0xD0U, 0x80U, 10000U);
}

static uint8_t check_disk_header(const volatile uint8_t *hdr, uint8_t expect_type, uint8_t allow_alt_type, char *banner_out) {
    for (uint8_t i = 0U; i < 15U; ++i) {
        if (hdr[i] != k_disk_sig[i]) return 0U;
    }
    if (hdr[15] != expect_type && (!allow_alt_type || hdr[15] != allow_alt_type)) return 0U;
    if (banner_out) {
        for (uint8_t i = 0U; i < 31U; ++i) {
            uint8_t c = hdr[0x20U + i];
            banner_out[i] = (c >= 0x20U && c <= 0x7EU) ? (char)c : ' ';
        }
        banner_out[31] = '\0';
    }
    return 1U;
}

uint8_t boot_load_floppy(char *banner_out, boot_progress_fn on_progress) {
    if (!fdc_init_controller(1U)) { fdc_motor_off(); return 0U; }
    for (uint8_t sp = 0U; sp < 10U; ++sp) boot_delay_ticks(30000U);
    if (!fdc_recalibrate()) { fdc_motor_off(); return 0U; }
    /* Read Sector 0 (CHS 0/0/1, 512 bytes) into Work RAM 0x4800 (phys 0x0FC800) with retry */
    if (!fdc_dma_read_retry(0U, 0U, 1U, 18U, BOOT_SECTOR_BUF_PHYS, 512U)) { fdc_motor_off(); return 0U; }
    if (!check_disk_header((const volatile uint8_t *)BOOT_SECTOR_BUF_ADDR, 0x50U, 0U, banner_out)) {
        fdc_motor_off();
        return 0U;
    }
    /* Stream all 112 tracks (cyl 1..56, heads 0 & 1, 9,216 bytes/track) -> phys 0x000000..0x0FBFFF */
    uint32_t dst = 0x000000UL;
    uint8_t trk = 0U;
    for (uint8_t cyl = 1U; cyl <= 56U; ++cyl) {
        for (uint8_t head = 0U; head < 2U; ++head) {
            if (!fdc_dma_read_retry(cyl, head, 1U, 18U, dst, 0x2400U)) {
                fdc_motor_off();
                return 0U;
            }
            dst += 0x2400UL;
            ++trk;
            if (on_progress && ((trk & 3U) == 0U || trk == 112U)) {
                on_progress((trk == 112U) ? 100U : (uint8_t)(((uint16_t)trk * 229U) >> 8));
            }
        }
    }
    fdc_motor_off();
    return boot_check_os_entry() ? 1U : 0U;
}

/* =========================================================================
 * MB89352A SCSI PIO OS Loader (Targets 0..6)
 * ========================================================================= */
/* Multi-window 1ms timer wait (handles >65ms SCSI-2 SELECT / HDD / BlueSCSI delays)
 * and early-exits when a target jumps to STATUS (0x83) during DATA_IN. */
static uint8_t scsi_phase_wait(uint8_t expected, uint16_t ms) {
    uint16_t elapsed = 0U;
    uint16_t prev = boot_timer_now();
    for (uint32_t guard = 1048576UL; guard > 0UL; --guard) {
        uint8_t s = (uint8_t)boot_read8(0xE40AU);
        if ((s & 0x87U) == expected) return 1U;
        if (expected != 0x83U && (s & 0x87U) == 0x83U) return 0U;
        if (boot_read8(0xE408U) & 0x04U) return 0U;
        uint16_t now = boot_timer_now();
        if ((uint16_t)(now - prev) >= 1000U) {
            prev = now;
            if (++elapsed >= ms) return 0U;
        }
    }
    return 0U;
}

static uint8_t scsi_ack(uint8_t expected) {
    boot_write8(0xE410U, expected);
    boot_write8(0xE404U, 0xE4U); /* SET ACK */
    if (!wait_port(0xE40AU, 0x80U, 0x00U, 8000U)) { boot_write8(0xE404U, 0xC4U); return 0U; }
    boot_write8(0xE404U, 0xC4U); /* RST ACK */
    return wait_port(0xE40AU, 0x40U, 0x00U, 8000U);
}

static uint8_t scsi_abort(void) {
    /* If target jumped to STATUS (0x83), drain STATUS + MSG_IN cleanly first */
    if ((boot_read8(0xE40AU) & 0x87U) == 0x83U) {
        (void)boot_read8(0xE416U); (void)scsi_ack(0x03U);
        if (scsi_phase_wait(0x87U, 50U)) { (void)boot_read8(0xE416U); (void)scsi_ack(0x07U); }
        (void)wait_port(0xE40AU, 0x58U, 0x00U, 8000U);
    }
    /* Only pulse SCSI bus reset (RST OUT) when BSY (0x08) is actually stuck asserted,
     * never on a mere SEL-only timeout during AUTO scan of absent IDs (BR-2). */
    if (boot_read8(0xE40AU) & 0x08U) {
        boot_write8(0xE404U, 0x10U);
        boot_delay_ticks(100U);
        boot_write8(0xE404U, 0x00U);
        (void)wait_port(0xE40AU, 0x18U, 0x00U, 8000U);
    }
    boot_write8(0xE402U, 0x40U);
    boot_write8(0xE402U, 0x00U);
    return 0U;
}

/* Unified MB89352A SCSI PIO executor: handles TUR (nblocks=0, nbytes=0),
 * READ CAPACITY (nblocks=0, nbytes=8), single-sector read (dst_phys=0xFFFFFFFF),
 * and multi-sector streaming READ(10) directly into physical RAM. */
static uint8_t scsi_exec(uint8_t target, const uint8_t *cdb, uint8_t cdb_len,
                         uint8_t *buf, uint16_t nbytes, uint8_t nblocks, uint32_t dst_phys) {
    uint8_t self_id = (*(volatile uint8_t *)(BOOT_CFG_BASE_ADDR + CFG_OFF_SELF_SCSI_ID)) & 7U;
    if (target >= 7U || target == self_id) return 0U;
    boot_write8(0xE402U, 0x40U);
    boot_write8(0xE402U, 0x00U);
    boot_write8(0xE400U, self_id);
    boot_write8(0xE408U, 0xFFU);
    boot_write8(0xE406U, 0x00U);
    boot_write8(0xE410U, 0x00U);
    boot_write8(0xE416U, (uint8_t)((1U << target) | (1U << self_id)));
    boot_write8(0xE418U, 0x10U);
    boot_write8(0xE41AU, 0x00U);
    boot_write8(0xE41CU, 0x04U);
    boot_write8(0xE404U, 0x40U);
    boot_write8(0xE404U, 0x24U); /* SELECT */
    if (!scsi_phase_wait(0x82U, 250U)) return scsi_abort();
    boot_write8(0xE408U, 0xFFU);
    for (uint8_t i = 0U; i < cdb_len; ++i) {
        if (!scsi_phase_wait(0x82U, 250U)) return scsi_abort();
        boot_write8(0xE416U, cdb[i]);
        if (!scsi_ack(0x02U)) return scsi_abort();
    }
    uint8_t loops = nblocks ? nblocks : (nbytes ? 1U : 0U);
    uint16_t per = nblocks ? 512U : nbytes;
    for (uint8_t b = 0U; b < loops; ++b) {
        for (uint16_t i = 0U; i < per; ++i) {
            if (!scsi_phase_wait(0x81U, 500U)) return scsi_abort();
            buf[i] = (uint8_t)boot_read8(0xE416U);
            if (!scsi_ack(0x01U)) return scsi_abort();
        }
        if (dst_phys != 0xFFFFFFFFUL) {
            boot_copy_phys((uint16_t)((dst_phys >> 10) & 0xFFF0U), (uint16_t)(dst_phys & 0x3FFFU), buf, 512U);
            dst_phys += 512UL;
        }
    }
    if (!scsi_phase_wait(0x83U, 500U)) return scsi_abort();
    uint8_t status = (uint8_t)boot_read8(0xE416U);
    if (!scsi_ack(0x03U)) return scsi_abort();
    if (!scsi_phase_wait(0x87U, 250U)) return scsi_abort();
    uint8_t msg = (uint8_t)boot_read8(0xE416U);
    if (!scsi_ack(0x07U)) return scsi_abort();
    /* Wait for Bus Free (BSY=0, SEL=0, ACK=0) before returning so back-to-back SELECT never collides */
    (void)wait_port(0xE40AU, 0x58U, 0x00U, 8000U);
    return (status == 0U && msg == 0U) ? 1U : 0U;
}

uint8_t boot_load_scsi(uint8_t target, char *banner_out, boot_progress_fn on_progress) {
    uint8_t *sec = (uint8_t *)BOOT_SECTOR_BUF_ADDR;
    uint8_t cdb[10];
    for (uint8_t k = 0U; k < 10U; ++k) cdb[k] = 0U;
    uint8_t tur_ok = 0U;
    for (uint8_t t = 0U; t < 3U; ++t) {
        if (scsi_exec(target, cdb, 6U, sec, 0U, 0U, 0xFFFFFFFFUL)) { tur_ok = 1U; break; }
        for (uint8_t ms = 0U; ms < 150U; ++ms) boot_delay_ticks(1000U);
    }
    if (!tur_ok) return 0U;
    cdb[0] = 0x25U; /* READ CAPACITY(10) */
    if (!scsi_exec(target, cdb, 10U, sec, 8U, 0U, 0xFFFFFFFFUL)) return 0U;
    if (sec[4] != 0U || sec[5] != 0U || sec[6] != 2U || sec[7] != 0U) return 0U; /* require 512B blocks */
    {
        uint32_t last_lba = ((uint32_t)sec[0] << 24) | ((uint32_t)sec[1] << 16)
                          | ((uint32_t)sec[2] << 8) | (uint32_t)sec[3];
        if (last_lba < 2051UL) return 0U;
    }
    cdb[0] = 0x28U; /* READ(10) sector 0 */
    cdb[8] = 1U;
    if (!scsi_exec(target, cdb, 10U, sec, 512U, 1U, 0xFFFFFFFFUL)) return 0U;
    /* Accept both standard SCSI OS header (0x40) and floppy .IMG OS header (0x50) for BlueSCSI! */
    if (!check_disk_header(sec, 0x40U, 0x50U, banner_out)) return 0U;
    /* Load 2,016 sectors (LBA 36..2051 = 1,032,192 bytes) in 16-sector (8 KB) bursts with 1 retry */
    uint32_t dst = 0x000000UL;
    cdb[8] = 16U;
    for (uint16_t i = 0U; i < 2016U; i = (uint16_t)(i + 16U)) {
        uint16_t lba = (uint16_t)(36U + i);
        cdb[4] = (uint8_t)(lba >> 8);
        cdb[5] = (uint8_t)lba;
        if (!scsi_exec(target, cdb, 10U, sec, 512U, 16U, dst) &&
            !scsi_exec(target, cdb, 10U, sec, 512U, 16U, dst)) return 0U;
        dst += 8192UL;
        if (on_progress && (((i >> 4) & 1U) == 1U || i + 16U >= 2016U)) {
            uint16_t step = (uint16_t)((i + 16U) >> 4);
            on_progress((step >= 126U) ? 100U : (uint8_t)((step * 204U) >> 8));
        }
    }
    return boot_check_os_entry() ? 1U : 0U;
}

uint8_t boot_scsi_probe_mask(void) {
    static const uint8_t tur[6] = { 0U, 0U, 0U, 0U, 0U, 0U };
    uint8_t self_id = (*(volatile uint8_t *)(BOOT_CFG_BASE_ADDR + CFG_OFF_SELF_SCSI_ID)) & 7U;
    uint8_t mask = 0U;
    for (uint8_t tid = 0U; tid < 7U; ++tid) {
        if (tid == self_id) continue;
        for (uint8_t t = 0U; t < 2U; ++t) {
            if (scsi_exec(tid, tur, 6U, (uint8_t *)BOOT_SECTOR_BUF_ADDR, 0U, 0U, 0xFFFFFFFFUL)) {
                mask |= (uint8_t)(1U << tid);
                break;
            }
        }
    }
    return mask;
}
